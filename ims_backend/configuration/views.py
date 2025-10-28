from django.http import HttpResponse, JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.conf import settings
import os
import traceback
import pandas as pd
import re
import time
import io
from typing import Dict, List, Optional, Tuple
import google.generativeai as genai

from .models import Zone, UploadSession
from .utils import import_payload_to_database



def index(request):
    return HttpResponse("Configuration")


@csrf_exempt  # Remove this in production and handle CSRF properly
@require_POST
@login_required
def import_excel(request):
    """
    POST endpoint to import Hindi Excel file.
    
    Expected request:
    - file: Excel file (multipart/form-data)
    - zone_id: Zone ID (integer)
    
    Process:
    1. Validate zone_id and file
    2. Create UploadSession
    3. Run full pipeline (extract, translate, convert, reorder)
    4. Map DataFrame to database models
    5. Return statistics
    
    Returns:
        JSON response with import statistics or error
    """
    try:
        # Validate zone_id
        zone_id = request.POST.get('zone_id')
        if not zone_id:
            return JsonResponse({
                'success': False,
                'error': 'zone_id is required'
            }, status=400)
        
        try:
            zone_id = int(zone_id)
        except (ValueError, TypeError):
            return JsonResponse({
                'success': False,
                'error': 'zone_id must be a valid integer'
            }, status=400)
        
        # Get zone
        zone = get_object_or_404(Zone, id=zone_id)
        
        # Validate file
        if 'file' not in request.FILES:
            return JsonResponse({
                'success': False,
                'error': 'No file uploaded'
            }, status=400)
        
        uploaded_file = request.FILES['file']
        
        # Validate file extension
        if not uploaded_file.name.endswith(('.xlsx', '.xls')):
            return JsonResponse({
                'success': False,
                'error': 'Only Excel files (.xlsx, .xls) are allowed'
            }, status=400)
        
        # Create UploadSession
        upload_session = UploadSession.objects.create(
            filename=uploaded_file.name,
            uploaded_by=request.user,
            zone=zone,
            status='processing'
        )
        
        try:
            # Get API key from settings or use default
            api_key = getattr(settings, 'GEMINI_API_KEY', None)
            if not api_key:
                # Fallback to hardcoded key (not recommended for production)
                api_key = "AIzaSyDqJtklAIdkbUbU7jeFsP9Q0I2HYYywAfM"
            
            # Get cache directory
            cache_dir = getattr(settings, 'TRANSLATION_CACHE_DIR', None)
            if not cache_dir:
                cache_dir = os.path.join(settings.BASE_DIR, 'cache')
                os.makedirs(cache_dir, exist_ok=True)
            
            # Run full pipeline (Stages 1-4)
            df_final, metadata = run_full_pipeline_from_uploaded(
                uploaded_file,
                cache_dir=cache_dir,
                api_key=api_key
            )
            
            # Import into database
            stats = import_excel_dataframe(
                df=df_final,
                metadata=metadata,
                zone=zone,
                upload_session=upload_session
            )
            
            # Update upload session status
            upload_session.status = 'completed'
            upload_session.save()
            
            # Return success response
            return JsonResponse({
                'success': True,
                'message': 'Excel file imported successfully',
                'upload_session_id': upload_session.id,
                'statistics': {
                    'zone': zone.zone_eng,
                    'wua': upload_session.wua.wua_eng if upload_session.wua else None,
                    'wuas_created': stats['wuas_created'],
                    'tcs_created': stats['tcs_created'],
                    'villages_created': stats['villages_created'],
                    'oms_created': stats['oms_created'],
                    'farmers_created': stats['farmers_created'],
                    'farmers_updated': stats['farmers_updated'],
                    'rows_processed': stats['rows_processed'],
                    'rows_skipped': stats['rows_skipped']
                },
                'metadata': {
                    'wua_number': metadata.get('WUA'),
                    'tc_total': metadata.get('TC_total'),
                    'tc_number': metadata.get('TC_number')
                }
            }, status=200)
        
        except Exception as e:
            # Update upload session status
            upload_session.status = 'failed'
            upload_session.save()
            
            # Log error
            error_trace = traceback.format_exc()
            print(f"Error during Excel import: {error_trace}")
            
            return JsonResponse({
                'success': False,
                'error': f'Error processing Excel file: {str(e)}',
                'upload_session_id': upload_session.id
            }, status=500)
    
    except Exception as e:
        # Unexpected error
        error_trace = traceback.format_exc()
        print(f"Unexpected error in import_excel: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': f'Unexpected error: {str(e)}'
        }, status=500)


# ============================================
# HINDI EXCEL PROCESSOR - JSON OUTPUT ENDPOINT
# ============================================

# Configuration constants
GEMINI_API_KEY = "AIzaSyDqJtklAIdkbUbU7jeFsP9Q0I2HYYywAfM"
SHEET_KA = "Parup -KA"
SHEET_GA = "Parup -Ga"
BATCH_SIZE = 10
RETRY_DELAY = 20
REQUEST_DELAY = 5
MAX_RETRIES = 3
GA_EXTRACT_COLUMNS = ["भू खातेदार का नाम", "मतदाता के पिता/पति का नाम"]
COLUMN_RENAME_MAP = {
    "अनुक्रमांक": "Index",
    "स्लूस द्वार की स्थिति": "OMS ID",
    "खसरा क्रमांक": "Land ID",
    "विस्तार (हेक्टर)": "Area (Hectar)",
    "गांव का नाम": "Village Name",
    "Farmer Name": "Farmer Name"
}


# ============================================
# STAGE 1: EXTRACT AND MERGE DATA
# ============================================

def extract_metadata(df: pd.DataFrame) -> Dict[str, Optional[str]]:
    """Extract WUA, TC_total, and TC_number from sheet metadata rows."""
    row3 = " ".join(df.iloc[2].dropna().astype(str))
    row4 = " ".join(df.iloc[3].dropna().astype(str))
    row5 = " ".join(df.iloc[4].dropna().astype(str))
    
    WUA = re.search(r"जल उपभोक्ता संस्था\s*-\s*क्रमांक\s*-\s*([0-9०-९]+)", row3)
    TC_total = re.search(r"प्रादेशिक निर्वाचन क्षेत्रों की कुल संख्या\s*-\s*([0-9०-९]+)", row4)
    TC_number = re.search(r"प्रादेशिक निर्वाचन क्षेत्र का क्रमांक\s*-\s*([0-9०-९]+)", row5)
    
    return {
        'WUA': WUA.group(1) if WUA else None,
        'TC_total': TC_total.group(1) if TC_total else None,
        'TC_number': TC_number.group(1) if TC_number else None
    }


def combine_headers(df: pd.DataFrame) -> List[str]:
    """Combine row 7 and row 8 to create final column headers."""
    row7 = df.iloc[6].fillna("").astype(str).tolist()
    row8 = df.iloc[7].fillna("").astype(str).tolist()
    
    combined_headers = []
    for h7, h8 in zip(row7, row8):
        h7 = h7.strip()
        h8 = h8.strip()
        combined_headers.append(h8 if h8 else h7)
    
    return combined_headers


def forward_fill_sluice_column(df: pd.DataFrame) -> pd.DataFrame:
    """Detect sluice column and forward-fill empty values."""
    sluice_col = None
    candidates = [c for c in df.columns if ("स्लूस" in c) or ("द्वार" in c) or ("sluice" in str(c).lower())]
    
    if candidates:
        sluice_col = candidates[0]
    elif len(df.columns) >= 2:
        sluice_col = df.columns[1]
    
    if sluice_col is not None:
        s_raw = df[sluice_col]
        s_str = s_raw.fillna("").astype(str).str.replace("\u00A0", " ", regex=False).str.strip()
        
        placeholder_mask = (
            s_str.eq("") |
            s_str.str.lower().isin(["nan", "none"]) |
            s_str.str.match(r"^[-\s'\"\.]+$")
        )
        
        df[sluice_col] = s_raw.where(~placeholder_mask, other=pd.NA)
        df[sluice_col] = df[sluice_col].ffill()
    
    return df


def extract_and_clean_sheet(
    df: pd.DataFrame,
    sheet_name: str,
    extract_columns: Optional[List[str]] = None
) -> Dict:
    """Extract metadata and clean data from a sheet."""
    metadata = extract_metadata(df)
    combined_headers = combine_headers(df)
    
    df_data = df.iloc[9:].copy()
    df_data.columns = combined_headers + [f"extra_{i}" for i in range(len(df_data.columns) - len(combined_headers))]
    
    df_data.dropna(how="all", inplace=True)
    df_data = df_data.loc[:, ~df_data.columns.str.contains("^extra_")]
    df_data.columns = [str(c).replace("\u00A0", " ").strip() for c in df_data.columns]
    
    df_data = forward_fill_sluice_column(df_data)
    
    if extract_columns:
        available_cols = [col for col in extract_columns if col in df_data.columns]
        anukramank_col = [c for c in df_data.columns if "अनुक्रमांक" in c]
        
        if anukramank_col:
            cols_to_keep = list(set(anukramank_col + available_cols))
            df_data = df_data[cols_to_keep]
    
    return {
        'WUA': metadata['WUA'],
        'TC_total': metadata['TC_total'],
        'TC_number': metadata['TC_number'],
        'data': df_data
    }


def merge_sheets(df_ka: pd.DataFrame, df_ga: pd.DataFrame) -> pd.DataFrame:
    """Merge Parup-Ka and Parup-Ga sheets on Index column."""
    anukramank_ka = [c for c in df_ka.columns if c in ["अनुक्रमांक", "Index"]]
    anukramank_ga = [c for c in df_ga.columns if c in ["अनुक्रमांक", "Index"]]
    
    if not anukramank_ka or not anukramank_ga:
        raise ValueError("Index column not found in one or both sheets")
    
    anukramank_col_ka = anukramank_ka[0]
    anukramank_col_ga = anukramank_ga[0]
    
    df_ka[anukramank_col_ka] = df_ka[anukramank_col_ka].astype(str).str.strip()
    df_ga[anukramank_col_ga] = df_ga[anukramank_col_ga].astype(str).str.strip()
    
    df_merged = df_ka.merge(
        df_ga,
        left_on=anukramank_col_ka,
        right_on=anukramank_col_ga,
        how='left',
        suffixes=('', '_ga')
    )
    
    if anukramank_col_ga + '_ga' in df_merged.columns:
        df_merged.drop(columns=[anukramank_col_ga + '_ga'], inplace=True)
    
    return df_merged


def process_and_merge_data(file_bytes: bytes) -> Tuple[pd.DataFrame, Dict]:
    """Main function to extract and merge data from both sheets."""
    df_ka_raw = pd.read_excel(io.BytesIO(file_bytes), sheet_name=SHEET_KA, header=None)
    ka_result = extract_and_clean_sheet(df_ka_raw, SHEET_KA)
    df_ka = ka_result['data']
    
    df_ga_raw = pd.read_excel(io.BytesIO(file_bytes), sheet_name=SHEET_GA, header=None)
    ga_result = extract_and_clean_sheet(
        df_ga_raw,
        SHEET_GA,
        extract_columns=GA_EXTRACT_COLUMNS
    )
    df_ga = ga_result['data']
    
    if all(col in df_ga.columns for col in GA_EXTRACT_COLUMNS):
        df_ga["Farmer Name"] = (
            df_ga[GA_EXTRACT_COLUMNS[0]].fillna("").astype(str).str.strip() + " " +
            df_ga[GA_EXTRACT_COLUMNS[1]].fillna("").astype(str).str.strip()
        ).str.strip()
        df_ga.drop(columns=GA_EXTRACT_COLUMNS, inplace=True)
    
    df_ka.rename(columns=COLUMN_RENAME_MAP, inplace=True)
    df_ga.rename(columns=COLUMN_RENAME_MAP, inplace=True)
    
    df_merged = merge_sheets(df_ka, df_ga)
    
    wua_number = ka_result['WUA']
    tc_total = ka_result['TC_total']
    tc_number = ka_result['TC_number']
    
    wua_eng = f"WUA - {wua_number}" if wua_number else None
    tc_eng = f"TC - {tc_number}" if tc_number else None
    wua_hn = f"जल उपभोक्ता संस्था - {wua_number}" if wua_number else None
    tc_hn = f"प्रादेशिक निर्वाचन क्षेत्र - {tc_number}" if tc_number else None
    
    df_merged.insert(0, 'WUA_ENG', wua_eng)
    df_merged.insert(1, 'WUA_HN', wua_hn)
    df_merged.insert(2, 'Total_TC', tc_total)
    df_merged.insert(3, 'TC_ENG', tc_eng)
    df_merged.insert(4, 'TC_HN', tc_hn)
    
    metadata = {
        'WUA': wua_number,
        'TC_total': tc_total,
        'TC_number': tc_number
    }
    
    return df_merged, metadata


# ============================================
# STAGE 2: TRANSLATE HINDI TO ENGLISH
# ============================================

def is_hindi(text) -> bool:
    """Check if text contains Hindi characters."""
    return isinstance(text, str) and bool(re.search(r'[\u0900-\u097F]', text))


def fix_transliteration(text: str) -> str:
    """Apply post-processing fixes to common transliteration errors."""
    if not isinstance(text, str):
        return text
    
    words = text.split()
    corrected_words = []
    
    for word in words:
        if word and word[0].isupper() and word.endswith('ri'):
            if word not in ['Sri', 'Shri']:
                corrected_words.append(word[:-2] + 'di')
            else:
                corrected_words.append(word)
        else:
            corrected_words.append(word)
    
    return ' '.join(corrected_words)


def translate_batch(texts: List[str], model) -> List[str]:
    """Translate a batch of Hindi texts to English using Gemini API."""
    if not texts:
        return []
    
    joined_texts = "\n".join([f"{i+1}. {t}" for i, t in enumerate(texts)])
    prompt = f"""
Translate each numbered line below from Hindi to English.

CRITICAL TRANSLITERATION RULES:
- Keep numbering same
- Keep all numbers and codes unchanged
- For proper nouns (village names, person names, place names): Transliterate phonetically with precision
- When transliterating, pay attention to these common Hindi sounds:
  • ड़ (retroflex flap) sounds like "d" or "r" - use "d" in most village names
  • ख sounds like "kh" (aspirated)
  • Preserve all syllables exactly as pronounced
- Common village name patterns: words ending in ड़ी should end in "di" not "ri"
- Do NOT translate proper nouns, only transliterate them accurately
- Only return translated lines, no explanations

Input:
{joined_texts}

Output format:
1. <English translation>
2. <English translation>
...
"""
    
    for attempt in range(MAX_RETRIES):
        try:
            print(f"      API call attempt {attempt + 1}/{MAX_RETRIES}...")
            response = model.generate_content(prompt)
            print(f"      API response received")
            output = response.text.strip()
            
            lines = []
            for line in output.split("\n"):
                line = line.strip()
                if not line:
                    continue
                line = re.sub(r"^\d+[\.\)]\s*", "", line)
                if "translate" in line.lower() or "formal english" in line.lower():
                    continue
                lines.append(line)
            
            if len(lines) != len(texts):
                lines += [""] * (len(texts) - len(lines))
            
            return lines
        
        except Exception as e:
            print(f"      ERROR: {str(e)}")
            if "429" in str(e):
                print(f"      Rate limit hit, waiting {RETRY_DELAY}s...")
                time.sleep(RETRY_DELAY)
            else:
                if attempt == MAX_RETRIES - 1:
                    print(f"      Max retries reached, giving up on this batch")
                    break
                print(f"      Retrying in 5s...")
                time.sleep(5)
    
    return [""] * len(texts)


def translate_dataframe(df: pd.DataFrame, api_key: str, translation_cache: Optional[Dict[str, str]] = None) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """Translate all Hindi columns in DataFrame to English."""
    print("\n" + "="*60)
    print("STAGE 2: TRANSLATION STARTED")
    print("="*60)
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    if translation_cache is None:
        translation_cache = {}
    
    translated_df = df.copy()
    
    # CRITICAL FIX: Store original columns BEFORE the loop to prevent infinite loop
    original_columns = list(df.columns)
    print(f"Total columns to process: {len(original_columns)}")
    print(f"Columns: {original_columns}")
    
    for idx, col in enumerate(original_columns, 1):
        print(f"\n[{idx}/{len(original_columns)}] Processing column: {col}")
        unique_texts = df[col].dropna().unique()
        print(f"  - Unique values: {len(unique_texts)}")
        
        hindi_texts = [txt for txt in unique_texts if is_hindi(txt)]
        print(f"  - Hindi texts found: {len(hindi_texts)}")
        
        if not hindi_texts:
            print(f"  - Skipping (no Hindi text)")
            continue
        
        pending_texts = [txt for txt in hindi_texts if txt not in translation_cache]
        print(f"  - Texts to translate: {len(pending_texts)} (cached: {len(hindi_texts) - len(pending_texts)})")
        
        for i in range(0, len(pending_texts), BATCH_SIZE):
            batch_num = (i // BATCH_SIZE) + 1
            total_batches = (len(pending_texts) + BATCH_SIZE - 1) // BATCH_SIZE
            print(f"  - Translating batch {batch_num}/{total_batches} (size: {min(BATCH_SIZE, len(pending_texts) - i)})")
            batch = pending_texts[i:i+BATCH_SIZE]
            translations = translate_batch(batch, model)
            
            for original, translated in zip(batch, translations):
                fixed_translation = fix_transliteration(translated) if translated else original
                translation_cache[original] = fixed_translation
            
            if i + BATCH_SIZE < len(pending_texts):
                print(f"    Waiting {REQUEST_DELAY}s before next batch...")
                time.sleep(REQUEST_DELAY)
        
        eng_col_name = f"{col} (English)"
        translated_df[eng_col_name] = df[col].map(translation_cache).fillna(df[col])
        print(f"  ✓ Created column: {eng_col_name}")
    
    print("\n" + "="*60)
    print(f"STAGE 2: TRANSLATION COMPLETED")
    print(f"Total translations in cache: {len(translation_cache)}")
    print(f"Final columns: {len(translated_df.columns)}")
    print("="*60 + "\n")
    
    return translated_df, translation_cache


# ============================================
# STAGE 3: CONVERT OMS ID FORMAT
# ============================================

def extract_oms_code(value) -> Optional[str]:
    """
    Extract and standardize OMS ID code.
    
    Process:
    1. Find the '/' separator
    2. Take everything after the '/'
    3. Remove all spaces, dashes, and special characters
    4. Keep only letters and numbers in sequence
    
    Examples:
        'D Y 1/ V -72- C - 16' -> 'V72C16'
        'ABC / W - 123 - B - 32' -> 'W123B32'
        'XYZ/V72C16' -> 'V72C16'
        'Test / A - 5 - D - 9' -> 'A5D9'
        'Something / V 1 C 1' -> 'V1C1'
        'V - 72 - C - 16' -> 'V72C16' (no slash)
        'W 5 B 3' -> 'W5B3' (no slash)
    
    Args:
        value: Raw OMS ID string
        
    Returns:
        Standardized OMS code (e.g., 'V72C16', 'W123B32') or None if invalid
    """
    if pd.isna(value):
        return None
    
    # Convert to string and strip whitespace
    text = str(value).strip()
    
    if not text:
        return None
    
    # Step 1: Find the '/' and take everything after it
    if '/' in text:
        # Take the part after the last '/'
        text = text.split('/')[-1]
    
    # Step 2: Remove all spaces, dashes, and special characters
    # Keep only alphanumeric characters (letters and numbers)
    cleaned = re.sub(r'[^A-Z0-9a-z]', '', text)
    
    # Convert to uppercase
    cleaned = cleaned.upper()
    
    # Step 3: Validate that we have a reasonable OMS code
    # Should have at least one letter and one number
    if not cleaned:
        return None
    
    has_letter = bool(re.search(r'[A-Z]', cleaned))
    has_number = bool(re.search(r'\d', cleaned))
    
    if has_letter and has_number:
        return cleaned
    
    # If no valid pattern found, return None
    return None


def convert_oms_ids(df: pd.DataFrame) -> pd.DataFrame:
    """Convert OMS ID column to standardized format."""
    print(f"\n  Looking for OMS ID column...")
    print(f"  Available columns: {list(df.columns)}")
    
    target_col = next(
        (c for c in df.columns if 'OMS ID' in c.upper() and 'ENGLISH' in c.upper()),
        None
    )
    
    if not target_col:
        print(f"  ⚠️ WARNING: Could not find OMS ID (English) column!")
        print(f"  Searched for columns containing 'OMS ID' and 'ENGLISH'")
        return df
    
    print(f"  ✓ Found OMS column: {target_col}")
    
    # Show sample OMS values for debugging
    sample_values = df[target_col].dropna().head(10).tolist()
    print(f"  📋 Sample OMS values (first 10):")
    for i, val in enumerate(sample_values, 1):
        print(f"     {i}. '{val}'")
    
    converted_col_name = target_col + ' (Converted)'
    df[converted_col_name] = df[target_col].apply(extract_oms_code)
    
    converted_count = df[converted_col_name].notna().sum()
    total_count = df[target_col].notna().sum()
    print(f"  ✓ Converted {converted_count}/{total_count} OMS IDs")
    
    # Show sample converted values
    if converted_count > 0:
        sample_converted = df[converted_col_name].dropna().head(5).tolist()
        print(f"  📋 Sample converted OMS codes (first 5):")
        for i, val in enumerate(sample_converted, 1):
            print(f"     {i}. '{val}'")
    
    # If conversion failed for all, use original values as fallback
    if converted_count == 0:
        print(f"  ⚠️ WARNING: No OMS IDs were converted! Using original values as fallback.")
        df[converted_col_name] = df[target_col]
        print(f"  ✓ Using {df[converted_col_name].notna().sum()} original OMS values")
    
    return df


# ============================================
# STAGE 4: REORDER AND RENAME COLUMNS
# ============================================

def reorder_and_rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Reorder and rename columns to final format."""
    column_mapping = {}
    final_columns = []
    
    index_col = next((c for c in df.columns if 'Index' in c and 'English' not in c), None)
    if index_col:
        column_mapping[index_col] = 'index'
        final_columns.append(index_col)
    
    if 'WUA_ENG' in df.columns:
        column_mapping['WUA_ENG'] = 'wua_eng'
        final_columns.append('WUA_ENG')
    
    if 'WUA_HN' in df.columns:
        column_mapping['WUA_HN'] = 'wua_hn'
        final_columns.append('WUA_HN')
    
    if 'Total_TC' in df.columns:
        column_mapping['Total_TC'] = 'total_tc'
        final_columns.append('Total_TC')
    
    if 'TC_ENG' in df.columns:
        column_mapping['TC_ENG'] = 'tc_eng'
        final_columns.append('TC_ENG')
    
    if 'TC_HN' in df.columns:
        column_mapping['TC_HN'] = 'tc_hn'
        final_columns.append('TC_HN')
    
    village_hn_col = next((c for c in df.columns if 'Village' in c and 'English' not in c), None)
    village_eng_col = next((c for c in df.columns if 'Village' in c and 'English' in c), None)
    
    if village_eng_col:
        column_mapping[village_eng_col] = 'village_eng'
        final_columns.append(village_eng_col)
    
    if village_hn_col:
        column_mapping[village_hn_col] = 'village_hn'
        final_columns.append(village_hn_col)
    
    # Handle OMS columns
    print(f"\n  Looking for OMS columns in reorder...")
    oms_converted_col = next((c for c in df.columns if 'OMS' in c and 'Converted' in c), None)
    print(f"  OMS Converted column: {oms_converted_col}")
    
    if oms_converted_col:
        print(f"  ✓ Using converted OMS column: {oms_converted_col}")
        df['__oms_eng_tmp__'] = df[oms_converted_col]
        df['__oms_hn_tmp__'] = (
            df[oms_converted_col]
            .fillna('')
            .astype(str)
            .str.replace('V', 'वी', regex=False)
            .str.replace('C', 'सी', regex=False)
        )
        column_mapping['__oms_eng_tmp__'] = 'oms_eng'
        final_columns.append('__oms_eng_tmp__')
        column_mapping['__oms_hn_tmp__'] = 'oms_hn'
        final_columns.append('__oms_hn_tmp__')
        print(f"  ✓ Created oms_eng and oms_hn from converted column")
    else:
        print(f"  ⚠️ No converted OMS column found, looking for fallback...")
        oms_eng_col = next((c for c in df.columns if 'OMS' in c and 'English' in c and 'Converted' not in c), None)
        oms_hn_col = next((c for c in df.columns if 'OMS' in c and 'English' not in c), None)
        print(f"  OMS English column: {oms_eng_col}")
        print(f"  OMS Hindi column: {oms_hn_col}")
        
        if oms_eng_col:
            column_mapping[oms_eng_col] = 'oms_eng'
            final_columns.append(oms_eng_col)
            print(f"  ✓ Mapped {oms_eng_col} -> oms_eng")
        if oms_hn_col:
            column_mapping[oms_hn_col] = 'oms_hn'
            final_columns.append(oms_hn_col)
            print(f"  ✓ Mapped {oms_hn_col} -> oms_hn")
    
    farmer_eng_col = next((c for c in df.columns if 'Farmer' in c and 'English' in c), None)
    farmer_hn_col = next((c for c in df.columns if 'Farmer' in c and 'English' not in c), None)
    
    if farmer_eng_col:
        column_mapping[farmer_eng_col] = 'farmer_eng'
        final_columns.append(farmer_eng_col)
    
    if farmer_hn_col:
        column_mapping[farmer_hn_col] = 'farmer_hn'
        final_columns.append(farmer_hn_col)
    
    land_id_col = next((c for c in df.columns if 'Land ID' in c), None)
    if land_id_col:
        column_mapping[land_id_col] = 'land_id'
        final_columns.append(land_id_col)
    
    area_col = next((c for c in df.columns if 'Area' in c and 'Hectar' in c), None)
    if area_col:
        column_mapping[area_col] = 'area_ha'
        final_columns.append(area_col)
    
    df_final = df[final_columns].copy()
    df_final.rename(columns=column_mapping, inplace=True)
    
    return df_final


# ============================================
# API ENDPOINT - PROCESS HINDI EXCEL TO JSON
# ============================================

@csrf_exempt
@require_POST
def process_hindi_excel_to_json(request):
    """
    POST endpoint to process Hindi Excel file and import data directly into database.
    
    This is the main endpoint that orchestrates the entire data processing and import pipeline:
    1. Extract and merge data from KA and GA sheets
    2. Translate Hindi text to English using Gemini API
    3. Convert OMS ID format to standardized codes
    4. Reorder and rename columns to final format
    5. Validate all required fields
    6. Import data into database tables (Zone → WUA → TC → Village → OMS → Farmer)
    
    Expected request:
    - file: Excel file (multipart/form-data) - Required
    - zone_name: Zone name (e.g., "DC-1", "DC-2", "DC-3", "DC-4") - Required
    - sheet_ka: Sheet name for KA data (optional, default: "Parup -KA")
    - sheet_ga: Sheet name for GA data (optional, default: "Parup -Ga")
    
    Process Flow:
    [STAGE 1] Extract and merge data from both sheets
    [STAGE 2] Translate Hindi text to English using Gemini API
    [STAGE 3] Convert OMS ID format to standardized codes
    [STAGE 4] Reorder and rename columns to final format
    [STAGE 5] Convert to JSON format
    [STAGE 6] Import data to database with validation
    
    Database Import Logic:
    - WUA: Get or create by (wua_eng, zone_id)
    - TC: Get or create by (tc_eng, wua_id)
    - Village: Get or create by (village_eng, tc_id)
    - OMS: Get or create by (oms_eng, village_id)
    - Farmer: Create new with auto-generated farmer_code (F000000001, F000000002...)
    
    Returns:
        JSON response with processing and import statistics:
        {
            "success": true/false,
            "zone": {"id": 1, "zone_eng": "DC-1", "zone_hn": "डीसी-1"},
            "metadata": {
                "wua": "WUA Name",
                "tc_total": 5,
                "tc_number": "TC-01"
            },
            "processing_stats": {
                "total_rows": 5000,
                "total_columns": 14,
                "translations_cached": 150,
                "farmer_rows": 4990
            },
            "import_stats": {
                "wuas_created": 14,
                "wuas_existing": 0,
                "tcs_created": 5,
                "tcs_existing": 0,
                "villages_created": 120,
                "villages_existing": 0,
                "oms_created": 450,
                "oms_existing": 0,
                "farmers_created": 5000,
                "farmers_skipped": 10,
                "errors": []
            },
            "message": "Data processed and imported successfully. Created 5000 farmers across 14 WUAs.",
            "error": "..."  // Only if failed
        }
    
    Example Excel format: merged_WUA_14_TC_05_FINAL.xlsx
    Expected columns: index, wua_eng, wua_hn, total_tc, tc_eng, tc_hn,
                     village_eng, village_hn, oms_eng, oms_hn,
                     farmer_eng, farmer_hn, land_id, area_ha
    """
    print("\n" + "#"*60)
    print("# NEW REQUEST: PROCESS HINDI EXCEL AND IMPORT TO DATABASE")
    print("#"*60)
    
    try:
        # Validate zone_name parameter
        zone_name = request.POST.get('zone_name')
        if not zone_name:
            return JsonResponse({
                "success": False,
                "error": "zone_name is required. Please provide a zone name (e.g., 'DC-1', 'DC-2', etc.)."
            }, status=400)
        
        # Get zone from database
        try:
            zone = Zone.objects.get(zone_eng=zone_name)
            print(f"[ZONE] ✓ Found zone: {zone.zone_eng} (ID: {zone.id})")
        except Zone.DoesNotExist:
            return JsonResponse({
                "success": False,
                "error": f"Zone '{zone_name}' not found. Available zones: DC-1, DC-2, DC-3, DC-4"
            }, status=404)
        
        # Validate file upload
        if 'file' not in request.FILES:
            return JsonResponse({
                "success": False,
                "error": "No file uploaded. Please provide a file with field name 'file'."
            }, status=400)
        
        uploaded_file = request.FILES['file']
        
        # Validate file type
        if not uploaded_file.name.endswith(('.xlsx', '.xls')):
            return JsonResponse({
                "success": False,
                "error": "Invalid file type. Please upload an Excel file (.xlsx or .xls)."
            }, status=400)
        
        # Read file bytes
        file_bytes = uploaded_file.read()
        
        # Declare global variables first
        global SHEET_KA, SHEET_GA
        
        # Get optional sheet names from request
        sheet_ka = request.POST.get('sheet_ka', SHEET_KA)
        sheet_ga = request.POST.get('sheet_ga', SHEET_GA)
        
        # Store original values to restore later
        original_sheet_ka = SHEET_KA
        original_sheet_ga = SHEET_GA
        
        # Update global sheet names for this request
        SHEET_KA = sheet_ka
        SHEET_GA = sheet_ga
        
        try:
            # Stage 1: Extract and merge
            print("\n[STAGE 1] Extracting and merging data...")
            df_merged, metadata = process_and_merge_data(file_bytes)
            print(f"[STAGE 1] ✓ Merged data: {len(df_merged)} rows, {len(df_merged.columns)} columns")
            
            # Stage 2: Translate
            print("\n[STAGE 2] Starting translation...")
            api_key = getattr(settings, 'GEMINI_API_KEY', GEMINI_API_KEY)
            df_translated, translation_cache = translate_dataframe(df_merged, api_key)
            print(f"[STAGE 2] ✓ Translation complete: {len(df_translated.columns)} columns")
            
            # Stage 3: Convert OMS IDs
            print("\n[STAGE 3] Converting OMS IDs...")
            df_converted = convert_oms_ids(df_translated)
            print(f"[STAGE 3] ✓ OMS conversion complete")
            
            # Stage 4: Reorder and rename columns
            print("\n[STAGE 4] Reordering and renaming columns...")
            df_final = reorder_and_rename_columns(df_converted)
            print(f"[STAGE 4] ✓ Final structure: {len(df_final)} rows, {len(df_final.columns)} columns")
            print(f"[STAGE 4] Final columns: {list(df_final.columns)}")
            
            # Stage 4.5: Merge area_ha by land_id and OMS
            print("\n[STAGE 4.5] Merging area_ha by land_id and OMS...")
            if 'land_id' in df_final.columns and 'area_ha' in df_final.columns and 'oms_eng' in df_final.columns:
                # Convert area_ha to numeric, replacing non-numeric values with 0
                df_final['area_ha'] = pd.to_numeric(df_final['area_ha'], errors='coerce').fillna(0)
                
                # Group by both land_id AND oms_eng (since khasra is unique per OMS)
                # Calculate sum of area_ha for each (land_id, oms_eng) combination
                land_oms_area = df_final.groupby(['land_id', 'oms_eng'])['area_ha'].sum().reset_index()
                
                # Create a mapping dictionary: (land_id, oms_eng) -> total_area
                area_mapping = {}
                for _, row in land_oms_area.iterrows():
                    key = (row['land_id'], row['oms_eng'])
                    area_mapping[key] = row['area_ha']
                
                # Assign the merged sum to all farmers with the same (land_id, oms_eng)
                df_final['area_ha'] = df_final.apply(
                    lambda row: area_mapping.get((row['land_id'], row['oms_eng']), 0),
                    axis=1
                )
                
                print(f"[STAGE 4.5] ✓ Merged area_ha for {len(area_mapping)} unique (land_id, OMS) combinations")
                print(f"[STAGE 4.5] Sample merged areas: {dict(list(area_mapping.items())[:5])}")
            else:
                print(f"[STAGE 4.5] ⚠️ Skipped - land_id, area_ha, or oms_eng column not found")
            
            # Convert DataFrame to JSON-serializable format
            print("\n[STAGE 5] Converting to JSON...")
            df_json = df_final.copy()
            
            # Replace NaN with None for JSON serialization
            df_json = df_json.where(pd.notnull(df_json), None)
            
            # Convert to list of dictionaries
            records = df_json.to_dict(orient='records')
            
            # Prepare processing statistics
            processing_stats = {
                "total_rows": len(df_final),
                "total_columns": len(df_final.columns),
                "translations_cached": len(translation_cache),
                "farmer_rows": int(df_final['farmer_eng'].notna().sum()) if "farmer_eng" in df_final.columns else 0
            }
            
            # Stage 6: Import data to database
            print("\n[STAGE 6] Importing data to database...")
            import_stats = import_payload_to_database(records, zone.id)
            print(f"[STAGE 6] ✓ Database import complete")
            
            # Return success response
            print("\n" + "#"*60)
            print("# REQUEST COMPLETED SUCCESSFULLY")
            print("#"*60 + "\n")
            
            return JsonResponse({
                "success": True,
                "zone": {
                    "id": zone.id,
                    "zone_eng": zone.zone_eng,
                    "zone_hn": zone.zone_hn
                },
                "metadata": {
                    "wua": metadata['WUA'],
                    "tc_total": metadata['TC_total'],
                    "tc_number": metadata['TC_number']
                },
                "processing_stats": processing_stats,
                "import_stats": import_stats,
                "message": f"Data processed and imported successfully. Created {import_stats['farmers_created']} farmers across {import_stats['wuas_created']} WUAs."
            }, status=200)
        
        finally:
            # Restore original sheet names
            SHEET_KA = original_sheet_ka
            SHEET_GA = original_sheet_ga
        
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error processing Hindi Excel file: {error_trace}")
        
        return JsonResponse({
            "success": False,
            "error": str(e),
            "traceback": error_trace
        }, status=500)


# Note: The import_data_to_database endpoint has been removed.
# Data import now happens automatically in process_hindi_excel_to_json endpoint.


# ============================================
# GET ENDPOINT - FETCH CONFIGURATION DATA
# ============================================

@csrf_exempt
def get_configuration_data(request):
    """
    GET endpoint to fetch configuration data with language support.
    
    Query Parameters:
    - entity: Required. One of ['zones', 'wua', 'tc', 'villages', 'oms', 'farmers']
    - lang: Optional. Language preference ('en' or 'hi'). Default: 'en'
    - zone_id: Optional. Filter by zone ID
    - wua_id: Optional. Filter by WUA ID
    - tc_id: Optional. Filter by TC ID
    - village_id: Optional. Filter by Village ID
    - oms_id: Optional. Filter by OMS ID
    
    Returns:
        JSON response with requested data in the specified language
        
    Examples:
        GET /configuration/data/?entity=zones&lang=en
        GET /configuration/data/?entity=wua&zone_id=1&lang=hi
        GET /configuration/data/?entity=farmers&oms_id=5&lang=en
    """
    try:
        # Get query parameters
        entity = request.GET.get('entity', '').lower()
        lang = request.GET.get('lang', 'en').lower()
        
        # Validate entity parameter
        valid_entities = ['zones', 'wua', 'tc', 'villages', 'oms', 'farmers']
        if not entity:
            return JsonResponse({
                'success': False,
                'error': 'entity parameter is required',
                'valid_entities': valid_entities
            }, status=400)
        
        if entity not in valid_entities:
            return JsonResponse({
                'success': False,
                'error': f'Invalid entity: {entity}',
                'valid_entities': valid_entities
            }, status=400)
        
        # Validate language parameter
        if lang not in ['en', 'hi']:
            lang = 'en'  # Default to English
        
        # Get filter parameters
        zone_id = request.GET.get('zone_id')
        wua_id = request.GET.get('wua_id')
        tc_id = request.GET.get('tc_id')
        village_id = request.GET.get('village_id')
        oms_id = request.GET.get('oms_id')
        
        # Fetch data based on entity type
        if entity == 'zones':
            data = fetch_zones(lang)
        elif entity == 'wua':
            data = fetch_wua(lang, zone_id)
        elif entity == 'tc':
            data = fetch_tc(lang, wua_id)
        elif entity == 'villages':
            data = fetch_villages(lang, tc_id)
        elif entity == 'oms':
            data = fetch_oms(lang, village_id)
        elif entity == 'farmers':
            data = fetch_farmers(lang, oms_id)
        
        return JsonResponse({
            'success': True,
            'entity': entity,
            'language': lang,
            'count': len(data),
            'data': data
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error fetching configuration data: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


def fetch_zones(lang):
    """Fetch all zones with language-specific fields."""
    from .models import Zone
    
    zones = Zone.objects.all()
    data = []
    
    for zone in zones:
        if lang == 'hi':
            data.append({
                'id': zone.id,
                'name': zone.zone_hn if zone.zone_hn else zone.zone_eng,
                'name_display': zone.zone_hn if zone.zone_hn else zone.zone_eng
            })
        else:  # English
            data.append({
                'id': zone.id,
                'name': zone.zone_eng,
                'name_display': zone.zone_eng
            })
    
    return data


def fetch_wua(lang, zone_id=None):
    """Fetch WUA data with language-specific fields."""
    from .models import WUA
    
    queryset = WUA.objects.select_related('zone').all()
    
    if zone_id:
        queryset = queryset.filter(zone_id=zone_id)
    
    data = []
    for wua in queryset:
        if lang == 'hi':
            data.append({
                'id': wua.id,
                'name': wua.wua_hn if wua.wua_hn else wua.wua_eng,
                'name_display': wua.wua_hn if wua.wua_hn else wua.wua_eng,
                'total_tc': wua.total_tc,
                'zone_id': wua.zone.id,
                'zone_name': wua.zone.zone_hn if wua.zone.zone_hn else wua.zone.zone_eng
            })
        else:  # English
            data.append({
                'id': wua.id,
                'name': wua.wua_eng,
                'name_display': wua.wua_eng,
                'total_tc': wua.total_tc,
                'zone_id': wua.zone.id,
                'zone_name': wua.zone.zone_eng
            })
    
    return data


def fetch_tc(lang, wua_id=None):
    """Fetch TC data with language-specific fields."""
    from .models import TC
    
    queryset = TC.objects.select_related('wua', 'wua__zone').all()
    
    if wua_id:
        queryset = queryset.filter(wua_id=wua_id)
    
    data = []
    for tc in queryset:
        if lang == 'hi':
            data.append({
                'id': tc.id,
                'name': tc.tc_hn if tc.tc_hn else tc.tc_eng,
                'name_display': tc.tc_hn if tc.tc_hn else tc.tc_eng,
                'wua_id': tc.wua.id,
                'wua_name': tc.wua.wua_hn if tc.wua.wua_hn else tc.wua.wua_eng,
                'zone_id': tc.wua.zone.id,
                'zone_name': tc.wua.zone.zone_hn if tc.wua.zone.zone_hn else tc.wua.zone.zone_eng
            })
        else:  # English
            data.append({
                'id': tc.id,
                'name': tc.tc_eng,
                'name_display': tc.tc_eng,
                'wua_id': tc.wua.id,
                'wua_name': tc.wua.wua_eng,
                'zone_id': tc.wua.zone.id,
                'zone_name': tc.wua.zone.zone_eng
            })
    
    return data


def fetch_villages(lang, tc_id=None):
    """Fetch village data with language-specific fields."""
    from .models import Village
    
    queryset = Village.objects.select_related('tc', 'tc__wua', 'tc__wua__zone').all()
    
    if tc_id:
        queryset = queryset.filter(tc_id=tc_id)
    
    data = []
    for village in queryset:
        if lang == 'hi':
            data.append({
                'id': village.id,
                'name': village.village_hn if village.village_hn else village.village_eng,
                'name_display': village.village_hn if village.village_hn else village.village_eng,
                'tc_id': village.tc.id,
                'tc_name': village.tc.tc_hn if village.tc.tc_hn else village.tc.tc_eng,
                'wua_id': village.tc.wua.id,
                'wua_name': village.tc.wua.wua_hn if village.tc.wua.wua_hn else village.tc.wua.wua_eng,
                'zone_id': village.tc.wua.zone.id,
                'zone_name': village.tc.wua.zone.zone_hn if village.tc.wua.zone.zone_hn else village.tc.wua.zone.zone_eng
            })
        else:  # English
            data.append({
                'id': village.id,
                'name': village.village_eng,
                'name_display': village.village_eng,
                'tc_id': village.tc.id,
                'tc_name': village.tc.tc_eng,
                'wua_id': village.tc.wua.id,
                'wua_name': village.tc.wua.wua_eng,
                'zone_id': village.tc.wua.zone.id,
                'zone_name': village.tc.wua.zone.zone_eng
            })
    
    return data


def fetch_oms(lang, village_id=None):
    """Fetch OMS data with language-specific fields."""
    from .models import OMS
    
    queryset = OMS.objects.select_related(
        'village', 
        'village__tc', 
        'village__tc__wua', 
        'village__tc__wua__zone'
    ).all()
    
    if village_id:
        queryset = queryset.filter(village_id=village_id)
    
    data = []
    for oms in queryset:
        if lang == 'hi':
            data.append({
                'id': oms.id,
                'name': oms.oms_hn if oms.oms_hn else oms.oms_eng,
                'name_display': oms.oms_hn if oms.oms_hn else oms.oms_eng,
                'village_id': oms.village.id,
                'village_name': oms.village.village_hn if oms.village.village_hn else oms.village.village_eng,
                'tc_id': oms.village.tc.id,
                'tc_name': oms.village.tc.tc_hn if oms.village.tc.tc_hn else oms.village.tc.tc_eng,
                'wua_id': oms.village.tc.wua.id,
                'wua_name': oms.village.tc.wua.wua_hn if oms.village.tc.wua.wua_hn else oms.village.tc.wua.wua_eng,
                'zone_id': oms.village.tc.wua.zone.id,
                'zone_name': oms.village.tc.wua.zone.zone_hn if oms.village.tc.wua.zone.zone_hn else oms.village.tc.wua.zone.zone_eng
            })
        else:  # English
            data.append({
                'id': oms.id,
                'name': oms.oms_eng,
                'name_display': oms.oms_eng,
                'village_id': oms.village.id,
                'village_name': oms.village.village_eng,
                'tc_id': oms.village.tc.id,
                'tc_name': oms.village.tc.tc_eng,
                'wua_id': oms.village.tc.wua.id,
                'wua_name': oms.village.tc.wua.wua_eng,
                'zone_id': oms.village.tc.wua.zone.id,
                'zone_name': oms.village.tc.wua.zone.zone_eng
            })
    
    return data


def fetch_farmers(lang, oms_id=None):
    """Fetch farmer data with all related information including khasra details."""
    from .models import Farmer
    
    queryset = Farmer.objects.select_related(
        'khasra_id',
        'khasra_id__oms',
        'oms_code',
        'oms_code__village',
        'oms_code__village__tc',
        'oms_code__village__tc__wua',
        'oms_code__village__tc__wua__zone'
    ).all()
    
    if oms_id:
        queryset = queryset.filter(oms_code_id=oms_id)
    
    data = []
    for farmer in queryset:
        # Get khasra details
        khasra_no = farmer.khasra_id.khasra_no if farmer.khasra_id else ''
        area_ha = float(farmer.khasra_id.area_hectar) if farmer.khasra_id else 0
        
        if lang == 'hi':
            data.append({
                'id': farmer.id,
                'farmer_code': farmer.farmer_code,
                'name': farmer.name_hn if farmer.name_hn else farmer.name_eng,
                'name_display': farmer.name_hn if farmer.name_hn else farmer.name_eng,
                'khasra_no': khasra_no,
                'area_ha': area_ha,
                'khasra_id': farmer.khasra_id.id if farmer.khasra_id else None,
                'oms_id': farmer.oms_code.id,
                'oms_name': farmer.oms_code.oms_hn if farmer.oms_code.oms_hn else farmer.oms_code.oms_eng,
                'village_id': farmer.oms_code.village.id,
                'village_name': farmer.oms_code.village.village_hn if farmer.oms_code.village.village_hn else farmer.oms_code.village.village_eng,
                'tc_id': farmer.oms_code.village.tc.id,
                'tc_name': farmer.oms_code.village.tc.tc_hn if farmer.oms_code.village.tc.tc_hn else farmer.oms_code.village.tc.tc_eng,
                'wua_id': farmer.oms_code.village.tc.wua.id,
                'wua_name': farmer.oms_code.village.tc.wua.wua_hn if farmer.oms_code.village.tc.wua.wua_hn else farmer.oms_code.village.tc.wua.wua_eng,
                'zone_id': farmer.oms_code.village.tc.wua.zone.id,
                'zone_name': farmer.oms_code.village.tc.wua.zone.zone_hn if farmer.oms_code.village.tc.wua.zone.zone_hn else farmer.oms_code.village.tc.wua.zone.zone_eng
            })
        else:  # English
            data.append({
                'id': farmer.id,
                'farmer_code': farmer.farmer_code,
                'name': farmer.name_eng,
                'name_display': farmer.name_eng,
                'khasra_no': khasra_no,
                'area_ha': area_ha,
                'khasra_id': farmer.khasra_id.id if farmer.khasra_id else None,
                'oms_id': farmer.oms_code.id,
                'oms_name': farmer.oms_code.oms_eng,
                'village_id': farmer.oms_code.village.id,
                'village_name': farmer.oms_code.village.village_eng,
                'tc_id': farmer.oms_code.village.tc.id,
                'tc_name': farmer.oms_code.village.tc.tc_eng,
                'wua_id': farmer.oms_code.village.tc.wua.id,
                'wua_name': farmer.oms_code.village.tc.wua.wua_eng,
                'zone_id': farmer.oms_code.village.tc.wua.zone.id,
                'zone_name': farmer.oms_code.village.tc.wua.zone.zone_eng
            })
    
    return data


# ============================================
# UPDATE ENDPOINT - UPDATE ZONE NAME
# ============================================

@csrf_exempt
def update_zone(request, zone_id):
    """
    PATCH endpoint to update zone name.
    
    Path Parameters:
    - zone_id: ID of the zone to update
    
    Request Body (JSON):
    - zone_eng: Zone name in English (optional)
    - zone_hn: Zone name in Hindi (optional)
    
    Returns:
        JSON response with updated zone data
        
    Example:
        PATCH /configuration/zones/1/
        Body: {"zone_eng": "DC-1 Updated", "zone_hn": "डीसी-1 अपडेटेड"}
    """
    if request.method != 'PATCH':
        return JsonResponse({
            'success': False,
            'error': 'Method not allowed. Use PATCH.'
        }, status=405)
    
    try:
        import json
        
        # Get zone
        zone = get_object_or_404(Zone, id=zone_id)
        
        # Parse request body
        try:
            body = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON in request body'
            }, status=400)
        
        # Get new values
        zone_eng = body.get('zone_eng')
        zone_hn = body.get('zone_hn')
        
        # Validate that at least one field is provided
        if zone_eng is None and zone_hn is None:
            return JsonResponse({
                'success': False,
                'error': 'At least one field (zone_eng or zone_hn) must be provided'
            }, status=400)
        
        # Update fields
        if zone_eng is not None:
            zone.zone_eng = zone_eng
        if zone_hn is not None:
            zone.zone_hn = zone_hn
        
        # Save changes
        zone.save()
        
        # Return updated zone data
        return JsonResponse({
            'success': True,
            'message': 'Zone updated successfully',
            'data': {
                'id': zone.id,
                'zone_eng': zone.zone_eng,
                'zone_hn': zone.zone_hn,
                'updated_at': zone.updated_at.isoformat()
            }
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error updating zone: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ============================================
# UPDATE ENDPOINT - UPDATE WUA NAME AND ZONE
# ============================================

@csrf_exempt
def update_wua(request, wua_id):
    """
    PATCH endpoint to update WUA name and/or zone.
    
    Path Parameters:
    - wua_id: ID of the WUA to update
    
    Request Body (JSON):
    - wua_eng: WUA name in English (optional)
    - wua_hn: WUA name in Hindi (optional)
    - zone_id: Zone ID to reassign WUA (optional)
    
    Returns:
        JSON response with updated WUA data
    """
    if request.method != 'PATCH':
        return JsonResponse({
            'success': False,
            'error': 'Method not allowed. Use PATCH.'
        }, status=405)
    
    try:
        import json
        from .models import WUA
        
        # Get WUA
        wua = get_object_or_404(WUA, id=wua_id)
        
        # Parse request body
        try:
            body = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON in request body'
            }, status=400)
        
        # Get new values
        wua_eng = body.get('wua_eng')
        wua_hn = body.get('wua_hn')
        zone_id = body.get('zone_id')
        
        # Validate that at least one field is provided
        if wua_eng is None and wua_hn is None and zone_id is None:
            return JsonResponse({
                'success': False,
                'error': 'At least one field (wua_eng, wua_hn, or zone_id) must be provided'
            }, status=400)
        
        # Update fields
        if wua_eng is not None:
            wua.wua_eng = wua_eng
        if wua_hn is not None:
            wua.wua_hn = wua_hn
        if zone_id is not None:
            zone = get_object_or_404(Zone, id=zone_id)
            wua.zone = zone
        
        # Save changes
        wua.save()
        
        # Return updated WUA data
        return JsonResponse({
            'success': True,
            'message': 'WUA updated successfully',
            'data': {
                'id': wua.id,
                'wua_eng': wua.wua_eng,
                'wua_hn': wua.wua_hn,
                'zone_id': wua.zone.id,
                'zone_name': wua.zone.zone_eng,
                'updated_at': wua.updated_at.isoformat()
            }
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error updating WUA: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ============================================
# UPDATE ENDPOINT - UPDATE TC NAME AND WUA
# ============================================

@csrf_exempt
def update_tc(request, tc_id):
    """
    PATCH endpoint to update TC name and/or WUA.
    
    Path Parameters:
    - tc_id: ID of the TC to update
    
    Request Body (JSON):
    - tc_eng: TC name in English (optional)
    - tc_hn: TC name in Hindi (optional)
    - wua_id: WUA ID to reassign TC (optional)
    
    Returns:
        JSON response with updated TC data
    """
    if request.method != 'PATCH':
        return JsonResponse({
            'success': False,
            'error': 'Method not allowed. Use PATCH.'
        }, status=405)
    
    try:
        import json
        from .models import TC, WUA
        
        # Get TC
        tc = get_object_or_404(TC, id=tc_id)
        
        # Parse request body
        try:
            body = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON in request body'
            }, status=400)
        
        # Get new values
        tc_eng = body.get('tc_eng')
        tc_hn = body.get('tc_hn')
        wua_id = body.get('wua_id')
        
        # Validate that at least one field is provided
        if tc_eng is None and tc_hn is None and wua_id is None:
            return JsonResponse({
                'success': False,
                'error': 'At least one field (tc_eng, tc_hn, or wua_id) must be provided'
            }, status=400)
        
        # Update fields
        if tc_eng is not None:
            tc.tc_eng = tc_eng
        if tc_hn is not None:
            tc.tc_hn = tc_hn
        if wua_id is not None:
            wua = get_object_or_404(WUA, id=wua_id)
            tc.wua = wua
        
        # Save changes
        tc.save()
        
        # Return updated TC data
        return JsonResponse({
            'success': True,
            'message': 'TC updated successfully',
            'data': {
                'id': tc.id,
                'tc_eng': tc.tc_eng,
                'tc_hn': tc.tc_hn,
                'wua_id': tc.wua.id,
                'wua_name': tc.wua.wua_eng,
                'updated_at': tc.updated_at.isoformat()
            }
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error updating TC: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ============================================
# UPDATE ENDPOINT - UPDATE VILLAGE NAME AND TC
# ============================================

@csrf_exempt
def update_village(request, village_id):
    """
    PATCH endpoint to update Village name and/or TC.
    
    Path Parameters:
    - village_id: ID of the Village to update
    
    Request Body (JSON):
    - village_eng: Village name in English (optional)
    - village_hn: Village name in Hindi (optional)
    - tc_id: TC ID to reassign Village (optional)
    
    Returns:
        JSON response with updated Village data
    """
    if request.method != 'PATCH':
        return JsonResponse({
            'success': False,
            'error': 'Method not allowed. Use PATCH.'
        }, status=405)
    
    try:
        import json
        from .models import Village, TC
        
        # Get Village
        village = get_object_or_404(Village, id=village_id)
        
        # Parse request body
        try:
            body = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON in request body'
            }, status=400)
        
        # Get new values
        village_eng = body.get('village_eng')
        village_hn = body.get('village_hn')
        tc_id = body.get('tc_id')
        
        # Validate that at least one field is provided
        if village_eng is None and village_hn is None and tc_id is None:
            return JsonResponse({
                'success': False,
                'error': 'At least one field (village_eng, village_hn, or tc_id) must be provided'
            }, status=400)
        
        # Update fields
        if village_eng is not None:
            village.village_eng = village_eng
        if village_hn is not None:
            village.village_hn = village_hn
        if tc_id is not None:
            tc = get_object_or_404(TC, id=tc_id)
            village.tc = tc
        
        # Save changes
        village.save()
        
        # Return updated Village data
        return JsonResponse({
            'success': True,
            'message': 'Village updated successfully',
            'data': {
                'id': village.id,
                'village_eng': village.village_eng,
                'village_hn': village.village_hn,
                'tc_id': village.tc.id,
                'tc_name': village.tc.tc_eng,
                'updated_at': village.updated_at.isoformat()
            }
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error updating Village: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ============================================
# UPDATE ENDPOINT - UPDATE OMS NAME AND VILLAGE
# ============================================

@csrf_exempt
def update_oms(request, oms_id):
    """
    PATCH endpoint to update OMS name and/or Village.
    
    Path Parameters:
    - oms_id: ID of the OMS to update
    
    Request Body (JSON):
    - oms_eng: OMS name in English (optional)
    - oms_hn: OMS name in Hindi (optional)
    - village_id: Village ID to reassign OMS (optional)
    
    Returns:
        JSON response with updated OMS data
    """
    if request.method != 'PATCH':
        return JsonResponse({
            'success': False,
            'error': 'Method not allowed. Use PATCH.'
        }, status=405)
    
    try:
        import json
        from .models import OMS, Village
        
        # Get OMS
        oms = get_object_or_404(OMS, id=oms_id)
        
        # Parse request body
        try:
            body = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON in request body'
            }, status=400)
        
        # Get new values
        oms_eng = body.get('oms_eng')
        oms_hn = body.get('oms_hn')
        village_id = body.get('village_id')
        
        # Validate that at least one field is provided
        if oms_eng is None and oms_hn is None and village_id is None:
            return JsonResponse({
                'success': False,
                'error': 'At least one field (oms_eng, oms_hn, or village_id) must be provided'
            }, status=400)
        
        # Update fields
        if oms_eng is not None:
            oms.oms_eng = oms_eng
        if oms_hn is not None:
            oms.oms_hn = oms_hn
        if village_id is not None:
            village = get_object_or_404(Village, id=village_id)
            oms.village = village
        
        # Save changes
        oms.save()
        
        # Return updated OMS data
        return JsonResponse({
            'success': True,
            'message': 'OMS updated successfully',
            'data': {
                'id': oms.id,
                'oms_eng': oms.oms_eng,
                'oms_hn': oms.oms_hn,
                'village_id': oms.village.id,
                'village_name': oms.village.village_eng,
                'updated_at': oms.updated_at.isoformat()
            }
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error updating OMS: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ============================================
# UPDATE ENDPOINT - UPDATE FARMER NAME AND OMS
# ============================================

@csrf_exempt
def update_farmer(request, farmer_id):
    """
    PATCH endpoint to update Farmer name and/or OMS.
    
    Path Parameters:
    - farmer_id: ID of the Farmer to update
    
    Request Body (JSON):
    - farmer_eng: Farmer name in English (optional)
    - farmer_hn: Farmer name in Hindi (optional)
    - oms_id: OMS ID to reassign Farmer (optional)
    
    Returns:
        JSON response with updated Farmer data
    """
    if request.method != 'PATCH':
        return JsonResponse({
            'success': False,
            'error': 'Method not allowed. Use PATCH.'
        }, status=405)
    
    try:
        import json
        from .models import Farmer, OMS
        
        # Get Farmer
        farmer = get_object_or_404(Farmer, id=farmer_id)
        
        # Parse request body
        try:
            body = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON in request body'
            }, status=400)
        
        # Get new values
        farmer_eng = body.get('farmer_eng')
        farmer_hn = body.get('farmer_hn')
        oms_id = body.get('oms_id')
        
        # Validate that at least one field is provided
        if farmer_eng is None and farmer_hn is None and oms_id is None:
            return JsonResponse({
                'success': False,
                'error': 'At least one field (farmer_eng, farmer_hn, or oms_id) must be provided'
            }, status=400)
        
        # Update fields
        if farmer_eng is not None:
            farmer.name_eng = farmer_eng
        if farmer_hn is not None:
            farmer.name_hn = farmer_hn
        if oms_id is not None:
            oms = get_object_or_404(OMS, id=oms_id)
            farmer.oms_code = oms
        
        # Save changes
        farmer.save()
        
        # Return updated Farmer data
        return JsonResponse({
            'success': True,
            'message': 'Farmer updated successfully',
            'data': {
                'id': farmer.id,
                'farmer_code': farmer.farmer_code,
                'name_eng': farmer.name_eng,
                'name_hn': farmer.name_hn,
                'oms_id': farmer.oms_code.id,
                'oms_name': farmer.oms_code.oms_eng,
                'updated_at': farmer.updated_at.isoformat()
            }
        }, status=200)
    
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error updating Farmer: {error_trace}")
        
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
