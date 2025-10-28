"""
Test script for OMS ID extraction function
Demonstrates how the function handles various input formats
"""
import re
import pandas as pd
from typing import Optional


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
    
    Args:
        value: Raw OMS ID string
        
    Returns:
        Standardized OMS code (e.g., 'V72C16') or None if invalid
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


# Test cases
test_cases = [
    # Format: (input, expected_output, description)
    ('D Y 1/ V -72- C - 16', 'V72C16', 'Standard format with spaces and dashes'),
    ('ABC / W - 123 - B - 32', 'W123B32', 'Different letters with spaces'),
    ('XYZ/V72C16', 'V72C16', 'Already clean after slash'),
    ('Test / A - 5 - D - 9', 'A5D9', 'Single digit numbers'),
    ('Something / V 1 C 1', 'V1C1', 'Single digits with spaces'),
    ('Random Text / V - 100 - C - 25', 'V100C25', 'Three digit number'),
    ('/ V72C16', 'V72C16', 'Slash at beginning'),
    ('V - 72 - C - 16', 'V72C16', 'No slash, just spaces and dashes'),
    ('V72C16', 'V72C16', 'Already clean, no slash'),
    ('W 5 B 3', 'W5B3', 'No slash, spaces only'),
    ('A/B/C/V72C16', 'V72C16', 'Multiple slashes'),
    ('PREFIX / W - 1 - B - 2', 'W1B2', 'With prefix before slash'),
    ('  / V - 5 - C - 10  ', 'V5C10', 'Extra whitespace'),
    ('D Y 1 / V-72-C-16', 'V72C16', 'No spaces around dashes'),
    ('Something/A10B20C30', 'A10B20C30', 'Multiple numbers'),
]

print("="*80)
print("OMS ID EXTRACTION TEST RESULTS")
print("="*80)
print()

passed = 0
failed = 0

for input_val, expected, description in test_cases:
    result = extract_oms_code(input_val)
    status = "✓ PASS" if result == expected else "✗ FAIL"
    
    if result == expected:
        passed += 1
    else:
        failed += 1
    
    print(f"{status}")
    print(f"  Input:       '{input_val}'")
    print(f"  Expected:    '{expected}'")
    print(f"  Got:         '{result}'")
    print(f"  Description: {description}")
    print()

print("="*80)
print(f"SUMMARY: {passed} passed, {failed} failed out of {len(test_cases)} tests")
print("="*80)

# Additional edge cases
print("\n" + "="*80)
print("EDGE CASES")
print("="*80)
print()

edge_cases = [
    (None, None, 'None value'),
    ('', None, 'Empty string'),
    ('   ', None, 'Only whitespace'),
    ('/', None, 'Only slash'),
    ('ABC', None, 'Only letters (no numbers)'),
    ('123', None, 'Only numbers (no letters)'),
    ('/ ABC', None, 'Letters only after slash'),
    ('/ 123', None, 'Numbers only after slash'),
]

for input_val, expected, description in edge_cases:
    result = extract_oms_code(input_val)
    status = "✓ PASS" if result == expected else "✗ FAIL"
    
    print(f"{status}")
    print(f"  Input:       {repr(input_val)}")
    print(f"  Expected:    {repr(expected)}")
    print(f"  Got:         {repr(result)}")
    print(f"  Description: {description}")
    print()
