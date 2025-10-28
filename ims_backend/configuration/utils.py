"""
Utility functions for the configuration app.
"""
from django.db import transaction
from decimal import Decimal
from .models import Farmer, Zone, WUA, TC, Village, OMS, KhasraDetails


def generate_farmer_code():
    """
    Generate the next farmer code in the format F000000001, F000000002, etc.
    
    Returns:
        str: Next available farmer code
    """
    # Get the last farmer code
    last_farmer = Farmer.objects.order_by('-farmer_code').first()
    
    if not last_farmer:
        # First farmer
        return 'F000000001'
    
    # Extract the numeric part and increment
    last_code = last_farmer.farmer_code
    numeric_part = int(last_code[1:])  # Remove 'F' prefix
    next_number = numeric_part + 1
    
    # Format with leading zeros (10 digits total including 'F')
    return f'F{next_number:09d}'


def get_hierarchy_info(oms):
    """
    Get the full hierarchy information for a given OMS.
    
    Args:
        oms: OMS instance
        
    Returns:
        dict: Dictionary containing zone, wua, tc, village, and oms information
    """
    if not oms:
        return {}
    
    hierarchy = {
        'oms_eng': oms.oms_eng,
        'oms_hn': oms.oms_hn,
        'village_eng': '',
        'village_hn': '',
        'tc_eng': '',
        'tc_hn': '',
        'wua_eng': '',
        'wua_hn': '',
        'zone_eng': '',
        'zone_hn': '',
    }
    
    if oms.village:
        hierarchy['village_eng'] = oms.village.village_eng
        hierarchy['village_hn'] = oms.village.village_hn
        
        if oms.village.tc:
            hierarchy['tc_eng'] = oms.village.tc.tc_eng
            hierarchy['tc_hn'] = oms.village.tc.tc_hn
            
            if oms.village.tc.wua:
                hierarchy['wua_eng'] = oms.village.tc.wua.wua_eng
                hierarchy['wua_hn'] = oms.village.tc.wua.wua_hn
                
                if oms.village.tc.wua.zone:
                    hierarchy['zone_eng'] = oms.village.tc.wua.zone.zone_eng
                    hierarchy['zone_hn'] = oms.village.tc.wua.zone.zone_hn
    
    return hierarchy


@transaction.atomic
def import_payload_to_database(payload_data, zone_id):
    """
    Import processed payload data into the database tables.
    Creates WUA, TC, Village, OMS, and Farmer records with proper foreign key relationships.
    
    Args:
        payload_data: List of dictionaries containing the processed Excel data
        zone_id: ID of the zone to associate with the data
        
    Returns:
        dict: Statistics about the import operation
        
    Raises:
        Zone.DoesNotExist: If the specified zone doesn't exist
        ValueError: If required fields are missing or invalid
    """
    # Validate zone exists
    try:
        zone = Zone.objects.get(id=zone_id)
    except Zone.DoesNotExist:
        raise ValueError(f"Zone with ID {zone_id} does not exist")
    
    # Initialize statistics
    stats = {
        'wuas_created': 0,
        'wuas_existing': 0,
        'tcs_created': 0,
        'tcs_existing': 0,
        'villages_created': 0,
        'villages_existing': 0,
        'oms_created': 0,
        'oms_existing': 0,
        'khasras_created': 0,
        'khasras_existing': 0,
        'farmers_created': 0,
        'farmers_skipped': 0,
        'errors': []
    }
    
    # Caches to avoid repeated database queries
    wua_cache = {}  # {wua_eng: WUA instance}
    tc_cache = {}   # {(wua_id, tc_eng): TC instance}
    village_cache = {}  # {(tc_id, village_eng): Village instance}
    oms_cache = {}  # {(village_id, oms_eng): OMS instance}
    khasra_cache = {}  # {khasra_no: KhasraDetails instance}
    
    print(f"\n[IMPORT] Starting import for zone: {zone.zone_eng} (ID: {zone_id})")
    print(f"[IMPORT] Total records to process: {len(payload_data)}")
    
    for idx, record in enumerate(payload_data, 1):
        try:
            # Extract data from record - handle both strings and integers
            def safe_strip(value):
                """Convert value to string and strip, handle None and numeric types"""
                if value is None:
                    return ''
                return str(value).strip()
            
            wua_eng = safe_strip(record.get('wua_eng', ''))
            wua_hn = safe_strip(record.get('wua_hn', ''))
            
            # Handle total_tc - convert to int safely
            try:
                total_tc = int(record.get('total_tc', 0)) if record.get('total_tc') else 0
            except (ValueError, TypeError):
                total_tc = 0
            
            tc_eng = safe_strip(record.get('tc_eng', ''))
            tc_hn = safe_strip(record.get('tc_hn', ''))
            village_eng = safe_strip(record.get('village_eng', ''))
            village_hn = safe_strip(record.get('village_hn', ''))
            oms_eng = safe_strip(record.get('oms_eng', ''))
            oms_hn = safe_strip(record.get('oms_hn', ''))
            farmer_eng = safe_strip(record.get('farmer_eng', ''))
            farmer_hn = safe_strip(record.get('farmer_hn', ''))
            land_id = safe_strip(record.get('land_id', ''))
            
            # Handle area_ha - convert to float/decimal safely
            try:
                area_ha = float(record.get('area_ha', 0)) if record.get('area_ha') else 0
            except (ValueError, TypeError):
                area_ha = 0
            
            # Validate required fields
            if not wua_eng:
                stats['errors'].append(f"Row {idx}: Missing WUA name")
                continue
            if not tc_eng:
                stats['errors'].append(f"Row {idx}: Missing TC name")
                continue
            if not village_eng:
                stats['errors'].append(f"Row {idx}: Missing Village name")
                continue
            if not oms_eng:
                stats['errors'].append(f"Row {idx}: Missing OMS name")
                continue
            
            # Step 1: Get or create WUA
            if wua_eng in wua_cache:
                wua = wua_cache[wua_eng]
                stats['wuas_existing'] += 1
            else:
                wua, created = WUA.objects.get_or_create(
                    wua_eng=wua_eng,
                    zone=zone,
                    defaults={
                        'wua_hn': wua_hn,
                        'total_tc': total_tc if total_tc else 0
                    }
                )
                if created:
                    stats['wuas_created'] += 1
                    print(f"[IMPORT] ✓ Created WUA: {wua_eng}")
                else:
                    stats['wuas_existing'] += 1
                    # Update total_tc if provided and different
                    if total_tc and wua.total_tc != total_tc:
                        wua.total_tc = total_tc
                        wua.save()
                
                wua_cache[wua_eng] = wua
            
            # Step 2: Get or create TC
            tc_key = (wua.id, tc_eng)
            if tc_key in tc_cache:
                tc = tc_cache[tc_key]
                stats['tcs_existing'] += 1
            else:
                tc, created = TC.objects.get_or_create(
                    tc_eng=tc_eng,
                    wua=wua,
                    defaults={
                        'tc_hn': tc_hn
                    }
                )
                if created:
                    stats['tcs_created'] += 1
                    print(f"[IMPORT] ✓ Created TC: {tc_eng} under {wua_eng}")
                else:
                    stats['tcs_existing'] += 1
                
                tc_cache[tc_key] = tc
            
            # Step 3: Get or create Village
            village_key = (tc.id, village_eng)
            if village_key in village_cache:
                village = village_cache[village_key]
                stats['villages_existing'] += 1
            else:
                village, created = Village.objects.get_or_create(
                    village_eng=village_eng,
                    tc=tc,
                    defaults={
                        'village_hn': village_hn
                    }
                )
                if created:
                    stats['villages_created'] += 1
                    print(f"[IMPORT] ✓ Created Village: {village_eng} under {tc_eng}")
                else:
                    stats['villages_existing'] += 1
                
                village_cache[village_key] = village
            
            # Step 4: Get or create OMS
            oms_key = (village.id, oms_eng)
            if oms_key in oms_cache:
                oms = oms_cache[oms_key]
                stats['oms_existing'] += 1
            else:
                oms, created = OMS.objects.get_or_create(
                    oms_eng=oms_eng,
                    village=village,
                    defaults={
                        'oms_hn': oms_hn,
                        'raw_oms': None
                    }
                )
                if created:
                    stats['oms_created'] += 1
                    print(f"[IMPORT] ✓ Created OMS: {oms_eng} under {village_eng}")
                else:
                    stats['oms_existing'] += 1
                
                oms_cache[oms_key] = oms
            
            # Step 5: Get or create KhasraDetails (if land_id exists)
            khasra = None
            if land_id:
                # Create cache key using both land_id and oms.id for uniqueness
                khasra_cache_key = f"{land_id}_{oms.id}"
                
                if khasra_cache_key in khasra_cache:
                    khasra = khasra_cache[khasra_cache_key]
                    stats['khasras_existing'] += 1
                else:
                    try:
                        # Convert area_ha to Decimal
                        area_decimal = Decimal(str(area_ha)) if area_ha else Decimal('0')
                        
                        # Get or create khasra (unique per khasra_no + oms combination)
                        khasra, created = KhasraDetails.objects.get_or_create(
                            khasra_no=land_id,
                            oms=oms,
                            defaults={
                                'area_hectar': area_decimal
                            }
                        )
                        if created:
                            stats['khasras_created'] += 1
                            print(f"[IMPORT] ✓ Created Khasra: {land_id} in OMS {oms_eng} with area {area_decimal} ha")
                        else:
                            stats['khasras_existing'] += 1
                            # Update area if different (in case of data correction)
                            if khasra.area_hectar != area_decimal and area_decimal > 0:
                                khasra.area_hectar = area_decimal
                                khasra.save()
                        
                        khasra_cache[khasra_cache_key] = khasra
                    
                    except Exception as e:
                        stats['errors'].append(f"Row {idx}: Failed to create/get khasra '{land_id}' for OMS '{oms_eng}': {str(e)}")
            
            # Step 6: Create Farmer (if farmer data exists and khasra is available)
            if farmer_eng and khasra:
                try:
                    # Generate unique farmer code
                    farmer_code = generate_farmer_code()
                    
                    # Create farmer
                    farmer = Farmer.objects.create(
                        farmer_code=farmer_code,
                        name_eng=farmer_eng,
                        name_hn=farmer_hn,
                        khasra_id=khasra,
                        oms_code=oms
                    )
                    stats['farmers_created'] += 1
                    
                    if idx % 100 == 0:
                        print(f"[IMPORT] Progress: {idx}/{len(payload_data)} records processed, {stats['farmers_created']} farmers created")
                
                except Exception as e:
                    stats['farmers_skipped'] += 1
                    stats['errors'].append(f"Row {idx}: Failed to create farmer '{farmer_eng}': {str(e)}")
            elif farmer_eng and not khasra:
                stats['farmers_skipped'] += 1
                stats['errors'].append(f"Row {idx}: Farmer '{farmer_eng}' skipped - no khasra data")
            else:
                stats['farmers_skipped'] += 1
        
        except Exception as e:
            stats['errors'].append(f"Row {idx}: Unexpected error: {str(e)}")
            continue
    
    # Final summary
    print("\n" + "="*60)
    print("IMPORT SUMMARY")
    print("="*60)
    print(f"WUAs - Created: {stats['wuas_created']}, Existing: {stats['wuas_existing']}")
    print(f"TCs - Created: {stats['tcs_created']}, Existing: {stats['tcs_existing']}")
    print(f"Villages - Created: {stats['villages_created']}, Existing: {stats['villages_existing']}")
    print(f"OMS - Created: {stats['oms_created']}, Existing: {stats['oms_existing']}")
    print(f"Khasras - Created: {stats['khasras_created']}, Existing: {stats['khasras_existing']}")
    print(f"Farmers - Created: {stats['farmers_created']}, Skipped: {stats['farmers_skipped']}")
    print(f"Errors: {len(stats['errors'])}")
    print("="*60 + "\n")
    
    return stats
