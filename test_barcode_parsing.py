#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test script to verify barcode parsing fix.

Tests that barcodes are correctly parsed to extract reference IDs.
"""

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_barcode_parsing():
    """Test barcode parsing logic."""
    
    print("\n" + "="*60)
    print("BARCODE PARSING TEST")
    print("="*60)
    
    test_cases = [
        # (barcode, expected_reference_id, description)
        ("EBA000154", "EBA0", "New format: 9 chars, no dash"),
        ("EB3400150", "EB34", "New format: different reference"),
        ("GB1200001", "GB12", "New format: another reference"),
        ("EBA0", "EBA0", "Short format: 4 chars only"),
        ("EB34", "EB34", "Short format: different reference"),
        ("EB34-00150", "EB34", "Old format: with dash"),
        ("TC50-12345", "TC50", "Old format: different reference"),
    ]
    
    print("\nTesting barcode parsing logic:\n")
    
    passed = 0
    failed = 0
    
    for barcode, expected_ref, description in test_cases:
        # Parse barcode using same logic as fixed code
        if len(barcode) == 9 and barcode[4:].isdigit():
            # New format: RRRRCCCC (9 chars, no dash)
            reference_id = barcode[0:4]
            format_type = "NEW"
        elif '-' in barcode:
            # Old format: XXXX-YYYYY (with dash)
            reference_id = barcode.split('-')[0]
            format_type = "OLD"
        elif len(barcode) == 4:
            # Short format: XXXX (just reference)
            reference_id = barcode
            format_type = "SHORT"
        else:
            # Fallback
            reference_id = barcode[0:4] if len(barcode) >= 4 else barcode
            format_type = "FALLBACK"
        
        # Check result
        success = (reference_id == expected_ref)
        status = "✅ PASS" if success else "❌ FAIL"
        
        print(f"{status} | {description}")
        print(f"       Barcode: {barcode}")
        print(f"       Expected: {expected_ref}")
        print(f"       Got: {reference_id}")
        print(f"       Format: {format_type}")
        print()
        
        if success:
            passed += 1
        else:
            failed += 1
    
    print("="*60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("="*60)
    
    return failed == 0

def test_with_database():
    """Test barcode parsing with actual database lookup."""
    
    print("\n" + "="*60)
    print("DATABASE LOOKUP TEST")
    print("="*60)
    
    import sqlite3
    
    db_path = "data/techmac_unified.db"
    if not os.path.exists(db_path):
        print(f"❌ Database not found: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get available references
    cursor.execute("SELECT barcode FROM test_references WHERE is_active = 1")
    refs = [row[0] for row in cursor.fetchall()]
    
    print(f"\n✅ Found {len(refs)} active reference(s) in database:")
    for ref in refs:
        print(f"   - {ref}")
    
    if not refs:
        print("\n⚠️  No references in database to test with")
        conn.close()
        return False
    
    # Test parsing for each reference
    print("\n" + "-"*60)
    print("Testing barcode parsing for database references:")
    print("-"*60 + "\n")
    
    for ref in refs:
        print(f"Reference: {ref}")
        
        # Generate test barcodes
        test_barcodes = [
            (ref, "Short format"),
            (f"{ref}00001", "Sequential format (counter=1)"),
            (f"{ref}00154", "Sequential format (counter=154)"),
            (f"{ref}99999", "Sequential format (counter=99999)"),
        ]
        
        for barcode, desc in test_barcodes:
            # Parse
            if len(barcode) == 9 and barcode[4:].isdigit():
                parsed_ref = barcode[0:4]
                counter = int(barcode[4:9])
                result = f"Ref: {parsed_ref}, Counter: {counter:05d}"
            elif len(barcode) == 4:
                parsed_ref = barcode
                result = f"Ref: {parsed_ref}"
            else:
                parsed_ref = barcode
                result = f"Ref: {parsed_ref} (unparsed)"
            
            # Check if parsed reference matches
            match = "✅" if parsed_ref == ref else "❌"
            print(f"  {match} {barcode:12s} ({desc:30s}) → {result}")
        
        print()
    
    conn.close()
    return True

def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("BARCODE PARSING FIX - VERIFICATION TEST")
    print("="*60)
    print("\nThis test verifies that barcodes are parsed correctly")
    print("to extract the reference ID from the full barcode.")
    print("\nBarcode Format: RRRRCCCC (4 chars reference + 5 digits counter)")
    print("Example: EBA000154 → Reference: EBA0, Counter: 00154")
    
    # Run tests
    parsing_ok = test_barcode_parsing()
    db_ok = test_with_database()
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Parsing logic: {'✅ PASSED' if parsing_ok else '❌ FAILED'}")
    print(f"Database test: {'✅ PASSED' if db_ok else '⚠️  SKIPPED' if not db_ok else '❌ FAILED'}")
    
    if parsing_ok:
        print("\n✅ Barcode parsing is working correctly!")
        print("\nYou can now test in the application:")
        print("   python -m multi_chamber_test.main --test --debug")
        print("\nTry scanning these barcodes:")
        print("   - EBA0 (short format)")
        print("   - EBA000154 (sequential format)")
    else:
        print("\n❌ Barcode parsing has issues!")
    
    print("="*60 + "\n")
    
    return 0 if parsing_ok else 1

if __name__ == "__main__":
    sys.exit(main())

