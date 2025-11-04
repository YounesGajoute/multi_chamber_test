#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Simple test script to verify barcode input functionality
in test mode vs production mode.
"""

import os
import sys

# Set test mode
os.environ['MULTI_CHAMBER_TEST_MODE'] = 'test'

import tkinter as tk
from tkinter import ttk

def test_barcode_input():
    """Test if barcode input works in test mode."""
    
    root = tk.Tk()
    root.title("Barcode Input Test")
    root.geometry("400x200")
    
    # Create barcode input
    frame = ttk.Frame(root, padding=20)
    frame.pack(fill=tk.BOTH, expand=True)
    
    ttk.Label(frame, text="Test Barcode Scanner:").pack(pady=10)
    
    barcode_var = tk.StringVar()
    entry = ttk.Entry(frame, textvariable=barcode_var, font=("Arial", 14))
    entry.pack(fill=tk.X, pady=10)
    entry.focus_set()
    
    result_label = ttk.Label(frame, text="", font=("Arial", 12), foreground="green")
    result_label.pack(pady=10)
    
    def on_scan(event=None):
        """Handle barcode scan."""
        barcode = barcode_var.get().strip()
        if barcode:
            result_label.config(text=f"✓ Scanned: {barcode}")
            print(f"Barcode scanned successfully: {barcode}")
            barcode_var.set("")  # Clear for next scan
        else:
            result_label.config(text="✗ Empty barcode", foreground="red")
    
    entry.bind('<Return>', on_scan)
    
    # Instructions
    ttk.Label(
        frame, 
        text="Scan a barcode or type and press Enter",
        font=("Arial", 10)
    ).pack(pady=10)
    
    print("Test Mode Barcode Input Test")
    print("=" * 40)
    print("1. Type a barcode manually and press Enter")
    print("2. Or scan a barcode with your scanner")
    print("=" * 40)
    
    root.mainloop()

if __name__ == "__main__":
    test_barcode_input()

