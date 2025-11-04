#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test UI - 3 Test Modes Display
Verifies that all 3 modes show up correctly in the UI
"""

import sys
import tkinter as tk
from tkinter import ttk
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Direct imports
from ui.settings.test_mode_section import TestModeSection

def main():
    """Create a test window to verify 3 modes display."""
    
    # Create main window
    root = tk.Tk()
    root.title("Test Mode Section - 3 Modes Test")
    root.geometry("900x700")
    root.configure(bg='#f5f5f5')
    
    # Title
    title_label = tk.Label(
        root,
        text="Test Mode Section UI Test",
        font=("Helvetica", 18, "bold"),
        bg='#f5f5f5',
        fg='#1e293b'
    )
    title_label.pack(pady=20)
    
    # Instructions
    instructions = tk.Label(
        root,
        text="✅ You should see 3 radio buttons below:\n"
             "   • Manual Test\n"
             "   • Reference Test (Legacy)\n"
             "   • Sequential Test (Recommended)\n\n"
             "If you see all 3, the UI is working correctly!",
        font=("Helvetica", 11),
        bg='#f5f5f5',
        fg='#64748b',
        justify=tk.LEFT
    )
    instructions.pack(pady=10)
    
    # Container frame
    container = ttk.Frame(root)
    container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
    
    # Create TestModeSection
    try:
        test_mode_section = TestModeSection(
            container,
            test_mode_manager=None,  # Auto-initializes
            role_manager=None        # No role manager for test
        )
        test_mode_section.pack(fill=tk.BOTH, expand=True)
        
        result_label = tk.Label(
            root,
            text="✅ SUCCESS! TestModeSection created successfully",
            font=("Helvetica", 12, "bold"),
            bg='#f5f5f5',
            fg='#10b981'
        )
        result_label.pack(pady=10)
        
    except Exception as e:
        error_label = tk.Label(
            root,
            text=f"❌ ERROR: {str(e)}",
            font=("Helvetica", 12, "bold"),
            bg='#f5f5f5',
            fg='#ef4444'
        )
        error_label.pack(pady=10)
        
        import traceback
        traceback.print_exc()
    
    # Close button
    close_btn = tk.Button(
        root,
        text="Close",
        command=root.quit,
        font=("Helvetica", 11),
        bg='#3b82f6',
        fg='white',
        padx=20,
        pady=10,
        relief=tk.FLAT,
        cursor='hand2'
    )
    close_btn.pack(pady=20)
    
    # Run
    root.mainloop()

if __name__ == "__main__":
    main()

