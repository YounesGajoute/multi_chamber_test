#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test Simplified General Section
Verifies that general_section.py shows ONLY the 3 test modes
"""

import sys
import tkinter as tk
from tkinter import ttk
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

# Mock imports for testing
class MockSettingsManager:
    def __init__(self):
        self.settings = {
            'test_duration': 300,
            'test_mode': 'sequential',
            'require_login': False,
            'session_timeout': 600
        }
        self.observers = []
    
    def get_test_duration(self):
        return self.settings.get('test_duration', 300)
    
    def get_setting(self, key, default=None):
        return self.settings.get(key, default)
    
    def set_setting(self, key, value):
        self.settings[key] = value
    
    def register_observer(self, callback):
        self.observers.append(callback)

class MockTestManager:
    def __init__(self):
        pass

def main():
    """Test the simplified General Section with only Test Mode."""
    
    # Create main window
    root = tk.Tk()
    root.title("Simplified General Section Test")
    root.geometry("1000x800")
    root.configure(bg='#f0f0f0')
    
    # Title
    title_label = tk.Label(
        root,
        text="✅ Simplified General Settings Test",
        font=("Helvetica", 18, "bold"),
        bg='#f0f0f0',
        fg='#1e293b'
    )
    title_label.pack(pady=20)
    
    # Instructions
    instructions = tk.Label(
        root,
        text="Expected: Only Test Mode section should appear\n"
             "Should show: 3 radio buttons (Manual, Reference, Sequential)\n"
             "Should NOT show: Test duration, Date/Time, Login settings",
        font=("Helvetica", 11),
        bg='#f0f0f0',
        fg='#64748b',
        justify=tk.CENTER
    )
    instructions.pack(pady=10)
    
    # Container
    container = ttk.Frame(root, padding="20")
    container.pack(fill=tk.BOTH, expand=True)
    
    try:
        # Import GeneralSection
        from ui.settings.general_section import GeneralSection
        
        # Create mock managers
        settings_manager = MockSettingsManager()
        test_manager = MockTestManager()
        
        # Create GeneralSection
        general_section = GeneralSection(
            container,
            settings_manager,
            test_manager
        )
        general_section.pack(fill=tk.BOTH, expand=True)
        
        result_label = tk.Label(
            root,
            text="✅ SUCCESS! General Section loaded\n"
                 "Check above: Should ONLY see Test Mode section",
            font=("Helvetica", 12, "bold"),
            bg='#f0f0f0',
            fg='#10b981'
        )
        result_label.pack(pady=10)
        
    except Exception as e:
        error_label = tk.Label(
            root,
            text=f"❌ ERROR: {str(e)}",
            font=("Helvetica", 12, "bold"),
            bg='#f0f0f0',
            fg='#ef4444'
        )
        error_label.pack(pady=10)
        
        import traceback
        traceback.print_exc()
    
    # Checklist
    checklist_frame = tk.Frame(root, bg='#f0f0f0')
    checklist_frame.pack(pady=10)
    
    tk.Label(
        checklist_frame,
        text="✅ Verification Checklist:",
        font=("Helvetica", 11, "bold"),
        bg='#f0f0f0',
        anchor=tk.W
    ).pack(anchor=tk.W)
    
    checklist_items = [
        "[ ] Title shows 'General Settings - Test Mode'",
        "[ ] Test Mode section is visible",
        "[ ] 3 radio buttons: Manual, Reference, Sequential",
        "[ ] NO test duration settings",
        "[ ] NO date/time settings",
        "[ ] NO login requirement settings",
        "[ ] NO save/reset buttons at bottom"
    ]
    
    for item in checklist_items:
        tk.Label(
            checklist_frame,
            text=item,
            font=("Helvetica", 10),
            bg='#f0f0f0',
            anchor=tk.W
        ).pack(anchor=tk.W, padx=20)
    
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

