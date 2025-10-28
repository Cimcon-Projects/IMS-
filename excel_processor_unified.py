"""
Unified Excel Processor for Hindi Data
=======================================
Processes Hindi Excel files through 4 stages:
1. Extract & merge data from multiple sheets with formatted WUA/TC columns
2. Translate Hindi text to English using Gemini API
3. Convert OMS ID format to standardized codes
4. Reorder and rename columns to final format

Input: Hindi Excel file with Parup-Ka and Parup-Ga sheets
Output: Final processed Excel with standardized column names:
        index, wua_eng, wua_hn, total_tc, tc_eng, tc_hn,
        village_eng, village_hn, oms_eng, oms_hn,
        farmer_eng, farmer_hn, land_id, area_ha
"""

import pandas as pd
import re
import time
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import google.generativeai as genai


# Default configuration
GEMINI_API_KEY = "AIzaSyDqJtklAIdkbUbU7jeFsP9Q0I2HYYywAfM"
INPUT_FILE = "D:/IMS/application/ims_10102025/sample_data.xlsx"
OUTPUT_DIR = "D:/IMS/application/ims_10102025/"
# CACHE_FILE removed - using in-memory cache instead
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
    """
    Extract WUA, TC_total, and TC_number from sheet metadata rows.
    
    Args:
        df: DataFrame with metadata in first few rows
        
    Returns:
        Dictionary with extracted metadata values
    """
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
    """
    Combine row 7 and row 8 to create final column headers.
    
    Args:
        df: DataFrame with headers in rows 7-8
        
    Returns:
        List of combined header names
    """
    row7 = df.iloc[6].fillna("").astype(str).tolist()
    row8 = df.iloc[7].fillna("").astype(str).tolist()
    
    combined_headers = []
    for h7, h8 in zip(row7, row8):
        h7 = h7.strip()
        h8 = h8.strip()
        combined_headers.append(h8 if h8 else h7)
    
    return combined_headers


def forward_fill_sluice_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detect sluice column and forward-fill empty values.
    
    Args:
        df: DataFrame with potential sluice column
        
    Returns:
        DataFrame with sluice column forward-filled
    """
    # Detect sluice column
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
    """
    Extract metadata and clean data from a sheet.
    
    Args:
        df: Raw DataFrame from Excel sheet
        sheet_name: Name of the sheet (for logging)
        extract_columns: Optional list of specific columns to extract
        
    Returns:
        Dictionary with metadata and cleaned DataFrame
    """
    # Extract metadata
    metadata = extract_metadata(df)
    
    # Combine headers
    combined_headers = combine_headers(df)
    
    # Prepare data (skip first 9 rows)
    df_data = df.iloc[9:].copy()
    df_data.columns = combined_headers + [f"extra_{i}" for i in range(len(df_data.columns) - len(combined_headers))]
    
    # Clean data
    df_data.dropna(how="all", inplace=True)
    df_data = df_data.loc[:, ~df_data.columns.str.contains("^extra_")]
    df_data.columns = [str(c).replace("\u00A0", " ").strip() for c in df_data.columns]
    
    # Forward-fill sluice column
    df_data = forward_fill_sluice_column(df_data)
    
    # Extract specific columns if requested
    if extract_columns:
        available_cols = [col for col in extract_columns if col in df_data.columns]
        anukramank_col = [c for c in df_data.columns if "अनुक्रमांक" in c]
        
        if anukramank_col:
            cols_to_keep = list(set(anukramank_col + available_cols))
            df_data = df_data[cols_to_keep]
        else:
            print(f"⚠️ Warning: 'अनुक्रमांक' column not found in {sheet_name}")
    
    return {
        'WUA': metadata['WUA'],
        'TC_total': metadata['TC_total'],
        'TC_number': metadata['TC_number'],
        'data': df_data
    }


def merge_sheets(df_ka: pd.DataFrame, df_ga: pd.DataFrame) -> pd.DataFrame:
    """
    Merge Parup-Ka and Parup-Ga sheets on Index column.
    
    Args:
        df_ka: Cleaned DataFrame from Parup-Ka sheet
        df_ga: Cleaned DataFrame from Parup-Ga sheet
        
    Returns:
        Merged DataFrame
    """
    # Find Index columns
    anukramank_ka = [c for c in df_ka.columns if c in ["अनुक्रमांक", "Index"]]
    anukramank_ga = [c for c in df_ga.columns if c in ["अनुक्रमांक", "Index"]]
    
    if not anukramank_ka or not anukramank_ga:
        raise ValueError("❌ Error: 'Index' column not found in one or both sheets")
    
    anukramank_col_ka = anukramank_ka[0]
    anukramank_col_ga = anukramank_ga[0]
    
    # Normalize Index columns
    df_ka[anukramank_col_ka] = df_ka[anukramank_col_ka].astype(str).str.strip()
    df_ga[anukramank_col_ga] = df_ga[anukramank_col_ga].astype(str).str.strip()
    
    # Merge
    df_merged = df_ka.merge(
        df_ga,
        left_on=anukramank_col_ka,
        right_on=anukramank_col_ga,
        how='left',
        suffixes=('', '_ga')
    )
    
    # Remove duplicate Index column
    if anukramank_col_ga + '_ga' in df_merged.columns:
        df_merged.drop(columns=[anukramank_col_ga + '_ga'], inplace=True)
    
    return df_merged


def process_and_merge_data(file_path: str) -> Tuple[pd.DataFrame, Dict]:
    """
    Main function to extract and merge data from both sheets.
    
    Args:
        file_path: Path to input Excel file
        
    Returns:
        Tuple of (merged DataFrame, metadata dictionary)
    """
    print("=" * 60)
    print("STAGE 1: EXTRACT AND MERGE DATA")
    print("=" * 60)
    
    # Process Parup-Ka
    print(f"\n🔄 Processing {SHEET_KA}...")
    df_ka_raw = pd.read_excel(file_path, sheet_name=SHEET_KA, header=None)
    ka_result = extract_and_clean_sheet(df_ka_raw, SHEET_KA)
    df_ka = ka_result['data']
    print(f"✅ {SHEET_KA} extracted: {len(df_ka)} rows, {len(df_ka.columns)} columns")
    
    # Process Parup-Ga
    print(f"\n🔄 Processing {SHEET_GA}...")
    df_ga_raw = pd.read_excel(file_path, sheet_name=SHEET_GA, header=None)
    ga_result = extract_and_clean_sheet(
        df_ga_raw,
        SHEET_GA,
        extract_columns=GA_EXTRACT_COLUMNS
    )
    df_ga = ga_result['data']
    
    # Merge farmer name columns
    if all(col in df_ga.columns for col in GA_EXTRACT_COLUMNS):
        df_ga["Farmer Name"] = (
            df_ga[GA_EXTRACT_COLUMNS[0]].fillna("").astype(str).str.strip() + " " +
            df_ga[GA_EXTRACT_COLUMNS[1]].fillna("").astype(str).str.strip()
        ).str.strip()
        df_ga.drop(columns=GA_EXTRACT_COLUMNS, inplace=True)
    
    print(f"✅ {SHEET_GA} extracted: {len(df_ga)} rows, {len(df_ga.columns)} columns")
    
    # Rename columns using config
    df_ka.rename(columns=COLUMN_RENAME_MAP, inplace=True)
    df_ga.rename(columns=COLUMN_RENAME_MAP, inplace=True)
    
    # Merge sheets
    print(f"\n🔗 Merging sheets...")
    df_merged = merge_sheets(df_ka, df_ga)
    
    # Format WUA and TC with prefixes
    wua_number = ka_result['WUA']
    tc_total = ka_result['TC_total']
    tc_number = ka_result['TC_number']
    
    # Create formatted English versions
    wua_eng = f"WUA - {wua_number}" if wua_number else None
    tc_eng = f"TC - {tc_number}" if tc_number else None
    
    # Create Hindi versions
    wua_hn = f"जल उपभोक्ता संस्था - {wua_number}" if wua_number else None
    tc_hn = f"प्रादेशिक निर्वाचन क्षेत्र - {tc_number}" if tc_number else None
    
    # Add metadata columns with formatted values
    df_merged.insert(0, 'WUA_ENG', wua_eng)
    df_merged.insert(1, 'WUA_HN', wua_hn)
    df_merged.insert(2, 'Total_TC', tc_total)
    df_merged.insert(3, 'TC_ENG', tc_eng)
    df_merged.insert(4, 'TC_HN', tc_hn)
    
    print(f"✅ Merged data: {len(df_merged)} rows, {len(df_merged.columns)} columns")
    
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


# Cache functions removed - using in-memory cache instead


def fix_transliteration(text: str) -> str:
    """
    Apply post-processing fixes to common transliteration errors.
    
    Args:
        text: Transliterated text
        
    Returns:
        Corrected text
    """
    if not isinstance(text, str):
        return text
    
    # Common patterns for village names ending in ड़ी
    # Pattern: ends with "ri" but should be "di" for ड़ी
    # Only apply to words that look like village names (capitalized)
    words = text.split()
    corrected_words = []
    
    for word in words:
        # If word ends with "ri" and starts with capital (likely a village name)
        if word and word[0].isupper() and word.endswith('ri'):
            # Check if it's likely a village name pattern (not common English words)
            if word not in ['Sri', 'Shri']:  # Preserve honorifics
                corrected_words.append(word[:-2] + 'di')
            else:
                corrected_words.append(word)
        else:
            corrected_words.append(word)
    
    return ' '.join(corrected_words)


def translate_batch(texts: List[str], model) -> List[str]:
    """
    Translate a batch of Hindi texts to English using Gemini API.
    
    Args:
        texts: List of Hindi texts to translate
        model: Gemini model instance
        
    Returns:
        List of English translations
    """
    if not texts:
        return []
    
    # Build prompt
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
            response = model.generate_content(prompt)
            output = response.text.strip()
            
            # Clean Gemini output
            lines = []
            for line in output.split("\n"):
                line = line.strip()
                if not line:
                    continue
                # Remove numbering like "1." or "1)"
                line = re.sub(r"^\d+[\.\)]\s*", "", line)
                # Skip unwanted boilerplate
                if "translate" in line.lower() or "formal english" in line.lower():
                    continue
                lines.append(line)
            
            # Adjust if mismatch
            if len(lines) != len(texts):
                print(f"⚠️ Mismatch: expected {len(texts)}, got {len(lines)}. Adjusting.")
                lines += [""] * (len(texts) - len(lines))
            
            return lines
        
        except Exception as e:
            if "429" in str(e):
                print(f"⚠️ Rate limit hit (attempt {attempt+1}/{MAX_RETRIES}). Waiting {RETRY_DELAY} seconds...")
                time.sleep(RETRY_DELAY)
            else:
                print(f"❌ Error in batch translation (attempt {attempt+1}/{MAX_RETRIES}): {e}")
                if attempt == MAX_RETRIES - 1:
                    break
                time.sleep(5)
    
    return [""] * len(texts)


def translate_dataframe(df: pd.DataFrame, api_key: str, translation_cache: Optional[Dict[str, str]] = None) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """
    Translate all Hindi columns in DataFrame to English.
    
    Args:
        df: Input DataFrame with Hindi text
        api_key: Gemini API key
        translation_cache: Optional existing translation cache dictionary
        
    Returns:
        Tuple of (DataFrame with additional English columns, updated translation cache)
    """
    print("\n" + "=" * 60)
    print("STAGE 2: TRANSLATE HINDI TO ENGLISH")
    print("=" * 60)
    
    # Configure Gemini
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.0-flash")
    
    # Initialize cache if not provided
    if translation_cache is None:
        translation_cache = {}
    
    translated_df = df.copy()
    
    # Process each column
    for col in df.columns:
        print(f"\n🔹 Processing column: {col}")
        unique_texts = df[col].dropna().unique()
        hindi_texts = [txt for txt in unique_texts if is_hindi(txt)]
        
        if not hindi_texts:
            print(f"  No Hindi text found, skipping.")
            continue
        
        print(f"  Found {len(hindi_texts)} Hindi values")
        
        # Only translate missing ones
        pending_texts = [txt for txt in hindi_texts if txt not in translation_cache]
        print(f"  Need to translate {len(pending_texts)} new values")
        
        # Translate in batches
        for i in range(0, len(pending_texts), BATCH_SIZE):
            batch = pending_texts[i:i+BATCH_SIZE]
            batch_num = i // BATCH_SIZE + 1
            total_batches = (len(pending_texts) // BATCH_SIZE) + 1
            
            print(f"  🔸 Translating batch {batch_num}/{total_batches} ...")
            translations = translate_batch(batch, model)
            
            # Update cache with post-processing fix
            for original, translated in zip(batch, translations):
                fixed_translation = fix_transliteration(translated) if translated else original
                translation_cache[original] = fixed_translation
            
            # Rate limiting
            if i + BATCH_SIZE < len(pending_texts):
                time.sleep(REQUEST_DELAY)
        
        # Add English column
        eng_col_name = f"{col} (English)"
        translated_df[eng_col_name] = df[col].map(translation_cache).fillna(df[col])
    
    print(f"\n✅ Translation completed successfully.")
    print(f"📊 Cache size: {len(translation_cache)} translations stored in memory")
    return translated_df, translation_cache


# ============================================
# STAGE 3: CONVERT OMS ID FORMAT
# ============================================

def extract_oms_code(value) -> Optional[str]:
    """
    Extract and standardize OMS ID code.
    
    Examples:
        DY 1/ V-72-C-16  ->  V72C16
        DY1/V72C20       ->  V72C20
        V-72-C-16        ->  V72C16
        v72c16           ->  V72C16
    
    Args:
        value: Raw OMS ID value
        
    Returns:
        Standardized OMS code or None
    """
    if pd.isna(value):
        return None
    
    text = str(value).upper().strip()
    
    # Keep only safe characters
    text = re.sub(r'[^A-Z0-9/ -]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Remove everything before the first 'V'
    text = re.sub(r'^.*?V', 'V', text)
    
    # Primary pattern: V 72 C 16 (flexible spacing or dashes)
    pattern = r'V\s*[-/ ]?\s*(\d+)\s*[-/ ]?\s*([A-Z])\s*[-/ ]?\s*(\d+)'
    match = re.search(pattern, text)
    if match:
        vnum, letter, num = match.groups()
        return f"V{vnum}{letter}{num}"
    
    # Fallback: already compact form like V72C16
    fallback = re.search(r'(V\d+[A-Z]\d+)', text)
    if fallback:
        return fallback.group(1)
    
    return None


def convert_oms_ids(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert OMS ID column to standardized format.
    
    Args:
        df: DataFrame with OMS ID column
        
    Returns:
        DataFrame with converted OMS ID column
    """
    print("\n" + "=" * 60)
    print("STAGE 3: CONVERT OMS ID FORMAT")
    print("=" * 60)
    
    # Auto-detect OMS ID column
    target_col = next(
        (c for c in df.columns if 'OMS ID' in c.upper() and 'ENGLISH' in c.upper()),
        None
    )
    
    if not target_col:
        print("⚠️ Warning: Could not find 'OMS ID (English)' column. Skipping conversion.")
        return df
    
    print(f"🔍 Found column: {target_col}")
    
    # Apply conversion
    converted_col_name = target_col + ' (Converted)'
    df[converted_col_name] = df[target_col].apply(extract_oms_code)
    
    converted_count = df[converted_col_name].notna().sum()
    print(f"✅ Converted {converted_count} OMS IDs successfully.")
    
    return df


# ============================================
# STAGE 4: REORDER AND RENAME COLUMNS
# ============================================

def reorder_and_rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Reorder and rename columns to final format.
    
    Expected final columns:
    index, wua_eng, wua_hn, total_tc, tc_eng, tc_hn, 
    village_eng, village_hn, oms_eng, oms_hn, 
    farmer_eng, farmer_hn, land_id, area_ha
    
    Args:
        df: DataFrame with translated columns
        
    Returns:
        DataFrame with reordered and renamed columns
    """
    print("\n" + "=" * 60)
    print("STAGE 4: REORDER AND RENAME COLUMNS")
    print("=" * 60)
    
    # Create column mapping
    column_mapping = {}
    final_columns = []
    
    # Index
    index_col = next((c for c in df.columns if 'Index' in c and 'English' not in c), None)
    if index_col:
        column_mapping[index_col] = 'index'
        final_columns.append(index_col)
    
    # WUA columns
    if 'WUA_ENG' in df.columns:
        column_mapping['WUA_ENG'] = 'wua_eng'
        final_columns.append('WUA_ENG')
    
    if 'WUA_HN' in df.columns:
        column_mapping['WUA_HN'] = 'wua_hn'
        final_columns.append('WUA_HN')
    
    # Total TC
    if 'Total_TC' in df.columns:
        column_mapping['Total_TC'] = 'total_tc'
        final_columns.append('Total_TC')
    
    # TC columns
    if 'TC_ENG' in df.columns:
        column_mapping['TC_ENG'] = 'tc_eng'
        final_columns.append('TC_ENG')
    
    if 'TC_HN' in df.columns:
        column_mapping['TC_HN'] = 'tc_hn'
        final_columns.append('TC_HN')
    
    # Village columns
    village_hn_col = next((c for c in df.columns if 'Village' in c and 'English' not in c), None)
    village_eng_col = next((c for c in df.columns if 'Village' in c and 'English' in c), None)
    
    if village_eng_col:
        column_mapping[village_eng_col] = 'village_eng'
        final_columns.append(village_eng_col)
    
    if village_hn_col:
        column_mapping[village_hn_col] = 'village_hn'
        final_columns.append(village_hn_col)
    
    # OMS columns
    # Prefer the converted OMS column for English, and derive Hindi from it
    oms_converted_col = next((c for c in df.columns if 'OMS' in c and 'Converted' in c), None)
    if oms_converted_col:
        # Create temporary columns to be renamed later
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
    else:
        # Fallback to raw columns if converted is not available
        oms_eng_col = next((c for c in df.columns if 'OMS' in c and 'English' in c and 'Converted' not in c), None)
        oms_hn_col = next((c for c in df.columns if 'OMS' in c and 'English' not in c), None)
        if oms_eng_col:
            column_mapping[oms_eng_col] = 'oms_eng'
            final_columns.append(oms_eng_col)
        if oms_hn_col:
            column_mapping[oms_hn_col] = 'oms_hn'
            final_columns.append(oms_hn_col)
    
    # Farmer columns
    farmer_eng_col = next((c for c in df.columns if 'Farmer' in c and 'English' in c), None)
    farmer_hn_col = next((c for c in df.columns if 'Farmer' in c and 'English' not in c), None)
    
    if farmer_eng_col:
        column_mapping[farmer_eng_col] = 'farmer_eng'
        final_columns.append(farmer_eng_col)
    
    if farmer_hn_col:
        column_mapping[farmer_hn_col] = 'farmer_hn'
        final_columns.append(farmer_hn_col)
    
    # Land ID
    land_id_col = next((c for c in df.columns if 'Land ID' in c), None)
    if land_id_col:
        column_mapping[land_id_col] = 'land_id'
        final_columns.append(land_id_col)
    
    # Area
    area_col = next((c for c in df.columns if 'Area' in c and 'Hectar' in c), None)
    if area_col:
        column_mapping[area_col] = 'area_ha'
        final_columns.append(area_col)
    
    # Select and reorder columns
    df_final = df[final_columns].copy()
    
    # Rename columns
    df_final.rename(columns=column_mapping, inplace=True)
    
    print(f"✅ Columns reordered and renamed:")
    print(f"   Final columns: {list(df_final.columns)}")
    
    return df_final


# ============================================
# MAIN PIPELINE
# ============================================

def process_excel_file(
    input_file_path: str,
    output_dir: str,
    api_key: str,
    sheet_ka: str = "Parup -KA",
    sheet_ga: str = "Parup -Ga"
) -> Dict:
    """
    Process Hindi Excel file and return results (API-ready function).
    
    Args:
        input_file_path: Path to input Excel file
        output_dir: Directory to save output file
        api_key: Gemini API key for translation
        sheet_ka: Name of the first sheet (default: "Parup -KA")
        sheet_ga: Name of the second sheet (default: "Parup -Ga")
        
    Returns:
        Dictionary containing:
            - success: Boolean indicating success
            - output_file: Path to generated Excel file
            - metadata: WUA and TC information
            - stats: Processing statistics
            - error: Error message (if failed)
    """
    # Update global sheet names
    global SHEET_KA, SHEET_GA
    SHEET_KA = sheet_ka
    SHEET_GA = sheet_ga
    
    try:
        print("\n" + "=" * 60)
        print("UNIFIED EXCEL PROCESSOR FOR HINDI DATA")
        print("=" * 60)
        print(f"Input file: {input_file_path}")
        print(f"Output directory: {output_dir}")
        print("=" * 60)
        
        # Stage 1: Extract and merge
        df_merged, metadata = process_and_merge_data(input_file_path)
        
        # Stage 2: Translate (using in-memory cache - no file storage)
        df_translated, translation_cache = translate_dataframe(df_merged, api_key)
        
        # Stage 3: Convert OMS IDs
        df_converted = convert_oms_ids(df_translated)
        
        # Stage 4: Reorder and rename columns
        df_final = reorder_and_rename_columns(df_converted)
        
        # Save final output
        output_filename = f"merged_WUA_{metadata['WUA']}_TC_{metadata['TC_number']}_FINAL.xlsx"
        output_path = Path(output_dir) / output_filename
        df_final.to_excel(output_path, index=False)
        
        print("\n" + "=" * 60)
        print("PROCESSING COMPLETE")
        print("=" * 60)
        print(f"✅ Final file saved: {output_path}")
        print(f"📊 Statistics:")
        print(f"   - Total rows: {len(df_final)}")
        print(f"   - Total columns: {len(df_final.columns)}")
        print(f"   - WUA: WUA - {metadata['WUA']}")
        print(f"   - TC Total: {metadata['TC_total']}")
        print(f"   - TC Number: TC - {metadata['TC_number']}")
        
        if "farmer_eng" in df_final.columns:
            print(f"   - Rows with Farmer Name: {df_final['farmer_eng'].notna().sum()}")
        
        print(f"   - Translations cached: {len(translation_cache)}")
        print("\n🎉 All stages completed successfully!")
        
        # Return success response
        return {
            "success": True,
            "output_file": str(output_path),
            "metadata": {
                "wua": metadata['WUA'],
                "tc_total": metadata['TC_total'],
                "tc_number": metadata['TC_number']
            },
            "stats": {
                "total_rows": len(df_final),
                "total_columns": len(df_final.columns),
                "translations_cached": len(translation_cache),
                "farmer_rows": df_final['farmer_eng'].notna().sum() if "farmer_eng" in df_final.columns else 0
            }
        }
        
    except Exception as e:
        print(f"\n❌ Error during processing: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }


def main():
    """
    Main pipeline to process Hindi Excel file (CLI usage).
    """
    result = process_excel_file(
        input_file_path=INPUT_FILE,
        output_dir=OUTPUT_DIR,
        api_key=GEMINI_API_KEY
    )
    
    if not result["success"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
