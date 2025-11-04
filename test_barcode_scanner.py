#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Comprehensive barcode scanner test for Multi-Chamber Test application.
Tests barcode functionality in test mode.
"""

import os
import sys

# Set test mode BEFORE importing any application modules
os.environ['MULTI_CHAMBER_TEST_MODE'] = 'test'

import sqlite3
from pathlib import Path

def check_database_references():
    """Check what test references are available in the database."""
    print("\n" + "="*60)
    print("CHECKING DATABASE REFERENCES")
    print("="*60)
    
    db_path = Path("data/techmac_unified.db")
    if not db_path.exists():
        print(f"❌ Database not found at: {db_path}")
        return []
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Get all active test references
        cursor.execute("""
            SELECT barcode, description, test_duration, is_active 
            FROM test_references 
            WHERE is_active = 1
            ORDER BY barcode
        """)
        
        refs = cursor.fetchall()
        
        if refs:
            print(f"\n✓ Found {len(refs)} active test reference(s):\n")
            for barcode, desc, duration, active in refs:
                print(f"  📋 Barcode: {barcode}")
                print(f"     Description: {desc or 'N/A'}")
                print(f"     Duration: {duration}s")
                print(f"     Active: {'Yes' if active else 'No'}")
                print()
        else:
            print("\n❌ No active test references found!")
            print("   You need to add test references first.")
        
        conn.close()
        return [r[0] for r in refs]
        
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return []

def test_barcode_formats():
    """Test different barcode formats."""
    print("\n" + "="*60)
    print("BARCODE FORMAT TESTS")
    print("="*60)
    
    test_cases = [
        ("EBA0", "Simple reference barcode (4 chars)"),
        ("EB34", "Another simple reference"),
        ("EB3400150", "Sequential format (RRRRCCCC - 9 chars)"),
        ("GB1200001", "Sequential with different reference"),
    ]
    
    print("\nValid barcode formats:")
    for barcode, description in test_cases:
        print(f"  ✓ {barcode:15s} - {description}")
    
    print("\nInvalid formats:")
    invalid = [
        ("EB34-00150", "Has dash (reject)"),
        ("EB34", "Too short for sequential mode"),
        ("EB340015000", "Too long"),
    ]
    for barcode, reason in invalid:
        print(f"  ❌ {barcode:15s} - {reason}")

def run_interactive_test():
    """Run interactive barcode scanner test."""
    print("\n" + "="*60)
    print("INTERACTIVE BARCODE TEST")
    print("="*60)
    
    import tkinter as tk
    from tkinter import ttk
    
    root = tk.Tk()
    root.title("Barcode Scanner Test (Test Mode)")
    root.geometry("600x400")
    root.configure(bg='white')
    
    # Main frame
    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    # Title
    ttk.Label(
        main_frame, 
        text="🔍 Barcode Scanner Test", 
        font=("Arial", 16, "bold")
    ).pack(pady=(0, 20))
    
    # Mode indicator
    mode_frame = ttk.Frame(main_frame)
    mode_frame.pack(fill=tk.X, pady=10)
    ttk.Label(
        mode_frame, 
        text="Mode: TEST (Mock GPIO)", 
        font=("Arial", 12),
        foreground="green"
    ).pack()
    
    # Barcode input
    input_frame = ttk.Frame(main_frame)
    input_frame.pack(fill=tk.X, pady=20)
    
    ttk.Label(
        input_frame, 
        text="Scan or Type Barcode:", 
        font=("Arial", 12)
    ).pack(anchor=tk.W)
    
    barcode_var = tk.StringVar()
    entry = ttk.Entry(
        input_frame, 
        textvariable=barcode_var, 
        font=("Arial", 14),
        width=30
    )
    entry.pack(fill=tk.X, pady=10)
    entry.focus_set()
    
    # Results display
    result_frame = ttk.Frame(main_frame)
    result_frame.pack(fill=tk.BOTH, expand=True, pady=10)
    
    result_label = tk.Label(
        result_frame, 
        text="", 
        font=("Arial", 12),
        wraplength=500,
        justify=tk.LEFT,
        bg='white'
    )
    result_label.pack(fill=tk.BOTH, expand=True)
    
    scan_count = [0]  # Use list to modify in nested function
    
    def on_scan(event=None):
        """Handle barcode scan."""
        barcode = barcode_var.get().strip()
        scan_count[0] += 1
        
        if not barcode:
            result_label.config(
                text="❌ Empty barcode", 
                foreground="red"
            )
            return
        
        # Analyze barcode
        result_text = f"✓ Scan #{scan_count[0]}\n\n"
        result_text += f"Barcode: {barcode}\n"
        result_text += f"Length: {len(barcode)} characters\n\n"
        
        # Check format
        if len(barcode) == 4:
            result_text += "Format: Simple Reference (4 chars)\n"
            result_text += "Mode: Reference or Manual\n"
            result_text += f"Reference ID: {barcode}"
        elif len(barcode) == 9 and barcode[4:].isdigit():
            ref_id = barcode[0:4]
            counter = int(barcode[4:9])
            result_text += "Format: Sequential (RRRRCCCC)\n"
            result_text += "Mode: Sequential with counter validation\n"
            result_text += f"Reference ID: {ref_id}\n"
            result_text += f"Counter: {counter:05d}"
        else:
            result_text += "Format: Unknown or Invalid\n"
            result_text += "⚠️  May not work in Sequential mode"
        
        result_label.config(text=result_text, foreground="green")
        
        # Clear for next scan
        barcode_var.set("")
        
        print(f"Scanned: {barcode}")
    
    entry.bind('<Return>', on_scan)
    
    # Instructions
    instructions = """
    INSTRUCTIONS:
    1. Click in the text field above (or it should already have focus)
    2. Scan a barcode with your USB barcode scanner
       OR type a barcode manually and press Enter
    3. The scanner acts like a keyboard - it types the barcode
    
    TRY THESE TEST BARCODES:
    • EBA0 (your existing test reference)
    • EB3400001 (sequential format)
    • GB1200025 (another sequential example)
    """
    
    ttk.Label(
        main_frame, 
        text=instructions, 
        font=("Arial", 9),
        justify=tk.LEFT,
        background='#f0f0f0',
        padding=10
    ).pack(fill=tk.X, pady=10)
    
    print("\n📱 Interactive test window opened")
    print("   Scan barcodes or type them manually and press Enter\n")
    
    root.mainloop()

def main():
    """Main test function."""
    print("\n" + "="*60)
    print("MULTI-CHAMBER TEST - BARCODE SCANNER TEST")
    print("="*60)
    print(f"Test Mode: {os.environ.get('MULTI_CHAMBER_TEST_MODE', 'not set')}")
    
    # Run tests
    available_refs = check_database_references()
    test_barcode_formats()
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    if available_refs:
        print(f"\n✓ Database OK: {len(available_refs)} reference(s) available")
        print(f"  Try scanning: {', '.join(available_refs)}")
    else:
        print("\n⚠️  No test references found in database")
        print("  Add references using the Reference tab first")
    
    print("\n📋 Barcode scanner is a USB HID device (acts like keyboard)")
    print("   It should work the same in both test and production modes")
    print("   The scanner types the barcode into the focused text field\n")
    
    # Run interactive test
    try:
        input("\nPress Enter to start interactive test (or Ctrl+C to cancel)...")
        run_interactive_test()
    except KeyboardInterrupt:
        print("\n\nTest cancelled by user.")

if __name__ == "__main__":
    main()

