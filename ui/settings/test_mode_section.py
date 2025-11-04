#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test Mode Section UI

Settings panel for selecting and managing test modes (Manual, Reference, Sequential).

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from typing import Optional


class TestModeSection(ttk.Frame):
    """
    Settings section for test mode configuration.
    
    Provides:
    - Current mode display
    - 3 radio buttons for mode selection
    - Feature comparison table
    - Mode change confirmation
    """
    
    def __init__(self, parent, test_mode_manager=None, role_manager=None):
        """
        Initialize the Test Mode Section.
        
        Args:
            parent: Parent widget
            test_mode_manager: TestModeManager instance
            role_manager: RoleManager instance
        """
        super().__init__(parent)
        
        self.logger = logging.getLogger('TestModeSection')
        self.test_mode_manager = test_mode_manager
        self.role_manager = role_manager
        
        # Initialize managers if not provided
        self._init_managers()
        
        # Build UI
        self._build_ui()
        
        # Load current mode
        self.refresh_mode_display()
    
    def _init_managers(self):
        """Initialize manager instances if not provided."""
        try:
            if not self.test_mode_manager:
                from multi_chamber_test.core.test_mode_manager import get_test_mode_manager
                self.test_mode_manager = get_test_mode_manager()
            
            if not self.role_manager:
                from multi_chamber_test.core.roles import get_role_manager
                self.role_manager = get_role_manager()
        except Exception as e:
            self.logger.error(f"Error initializing managers: {e}")
    
    def _build_ui(self):
        """Build the UI components."""
        # Title
        title_frame = ttk.Frame(self)
        title_frame.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        title_label = ttk.Label(
            title_frame,
            text="Test Mode Configuration",
            font=("Helvetica", 18, "bold")
        )
        title_label.pack(side=tk.LEFT)
        
        # Current mode display
        self._build_current_mode_section()
        
        # Mode selection
        self._build_mode_selection_section()
        
        # Feature comparison
        self._build_comparison_section()
    
    def _build_current_mode_section(self):
        """Build current mode display."""
        frame = ttk.LabelFrame(self, text="Current Test Mode", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Mode name
        mode_name_frame = ttk.Frame(frame)
        mode_name_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(
            mode_name_frame,
            text="Active Mode:",
            font=("Helvetica", 12, "bold")
        ).pack(side=tk.LEFT)
        
        self.current_mode_label = ttk.Label(
            mode_name_frame,
            text="Loading...",
            font=("Helvetica", 12),
            foreground="#00A7E1"
        )
        self.current_mode_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # Mode description
        self.current_mode_desc = tk.Text(
            frame,
            height=7,
            width=80,
            font=("Helvetica", 10),
            wrap=tk.WORD,
            relief=tk.FLAT,
            background="#F8FAFC",
            padx=10,
            pady=10
        )
        self.current_mode_desc.pack(fill=tk.X)
        self.current_mode_desc.configure(state='disabled')
    
    def _build_mode_selection_section(self):
        """Build mode selection radio buttons."""
        frame = ttk.LabelFrame(self, text="Change Test Mode", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Check if mode switching is allowed
        if not self.test_mode_manager or not self.test_mode_manager.is_mode_switching_allowed():
            ttk.Label(
                frame,
                text="⚠️ Mode switching is disabled by administrator",
                font=("Helvetica", 11),
                foreground="#F44336"
            ).pack(pady=20)
            return
        
        # Check if admin permission required
        requires_admin = self.test_mode_manager.requires_admin_to_switch()
        if requires_admin and not self._is_admin():
            ttk.Label(
                frame,
                text="⚠️ Admin permission required to change test mode",
                font=("Helvetica", 11),
                foreground="#F44336"
            ).pack(pady=20)
            return
        
        # Info text
        ttk.Label(
            frame,
            text="Select the desired test mode from the options below:",
            font=("Helvetica", 10),
            foreground="#64748b"
        ).pack(anchor=tk.W, pady=(0, 15))
        
        # Radio buttons
        self.mode_var = tk.StringVar()
        
        from multi_chamber_test.core.test_mode_manager import TestMode
        
        # Manual Test
        if self.test_mode_manager.is_mode_enabled(TestMode.MANUAL):
            self._create_mode_radio(
                frame,
                TestMode.MANUAL,
                "Manual Test",
                "No barcode required • Manual parameters • Best for testing"
            )
        
        # Reference Test  
        if self.test_mode_manager.is_mode_enabled(TestMode.REFERENCE):
            self._create_mode_radio(
                frame,
                TestMode.REFERENCE,
                "Reference Test (Legacy)",
                "Barcode loads reference • No counter validation • Backward compatible"
            )
        
        # Sequential Test
        if self.test_mode_manager.is_mode_enabled(TestMode.SEQUENTIAL):
            self._create_mode_radio(
                frame,
                TestMode.SEQUENTIAL,
                "Sequential Test (Recommended)",
                "Full traceability • Counter validation • Complete audit trail"
            )
        
        # Set current mode
        current = self.test_mode_manager.get_mode()
        self.mode_var.set(current.value)
        
        # Buttons
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        ttk.Button(
            button_frame,
            text="Cancel",
            command=self._cancel_mode_change,
            width=15
        ).pack(side=tk.LEFT)
        
        ttk.Button(
            button_frame,
            text="Apply Mode Change",
            command=self._apply_mode_change,
            width=20
        ).pack(side=tk.RIGHT)
    
    def _create_mode_radio(self, parent, mode, title, description):
        """Create a mode selection radio button."""
        mode_frame = ttk.Frame(parent)
        mode_frame.pack(fill=tk.X, pady=5)
        
        # Radio button with title
        radio = ttk.Radiobutton(
            mode_frame,
            text=title,
            variable=self.mode_var,
            value=mode.value
        )
        radio.pack(anchor=tk.W)
        
        # Description
        desc_label = ttk.Label(
            mode_frame,
            text=f"  {description}",
            font=("Helvetica", 9),
            foreground="#64748b"
        )
        desc_label.pack(anchor=tk.W, padx=(25, 0))
    
    def _build_comparison_section(self):
        """Build mode comparison table."""
        frame = ttk.LabelFrame(self, text="Mode Comparison", padding="15")
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Info
        ttk.Label(
            frame,
            text="Compare features across test modes:",
            font=("Helvetica", 10),
            foreground="#64748b"
        ).pack(anchor=tk.W, pady=(0, 10))
        
        # Create comparison table
        table_frame = ttk.Frame(frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Headers
        headers = ["Feature", "Manual", "Reference", "Sequential"]
        features = [
            ("Barcode Required", "❌ No", "✅ Yes", "✅ Yes"),
            ("Reference Database", "❌ No", "✅ Yes", "✅ Yes"),
            ("Counter Validation", "❌ No", "❌ No", "✅ Yes"),
            ("Duplicate Detection", "❌ No", "❌ No", "✅ Yes"),
            ("Sequence Enforcement", "❌ No", "❌ No", "✅ Yes (+1)"),
            ("Override System", "❌ No", "❌ No", "✅ Yes"),
            ("Complete Audit Trail", "Basic", "Basic", "✅ Complete"),
            ("Best For", "Testing", "Legacy", "Production")
        ]
        
        # Create grid
        for col, header in enumerate(headers):
            label = ttk.Label(
                table_frame,
                text=header,
                font=("Helvetica", 10, "bold"),
                background="#E8F5E9" if col > 0 else "#FFFFFF"
            )
            label.grid(row=0, column=col, sticky="ew", padx=2, pady=2, ipadx=10, ipady=5)
        
        # Add feature rows
        for row, feature_data in enumerate(features, start=1):
            for col, cell_data in enumerate(feature_data):
                # Determine background color
                bg_color = "#FFFFFF"
                if col > 0:  # Mode columns
                    if col == 3:  # Sequential column
                        bg_color = "#E8F5E9"  # Light green
                    elif col == 2:  # Reference column
                        bg_color = "#FFF3E0"  # Light orange
                    elif col == 1:  # Manual column
                        bg_color = "#F5F5F5"  # Light gray
                
                label = ttk.Label(
                    table_frame,
                    text=cell_data,
                    font=("Helvetica", 9),
                    background=bg_color
                )
                label.grid(row=row, column=col, sticky="ew", padx=2, pady=1, ipadx=10, ipady=5)
        
        # Make columns expand
        for col in range(len(headers)):
            table_frame.grid_columnconfigure(col, weight=1)
    
    # ==================== DATA LOADING ====================
    
    def refresh_mode_display(self):
        """Refresh current mode display."""
        if not self.test_mode_manager:
            return
        
        try:
            mode = self.test_mode_manager.get_mode()
            mode_name = self.test_mode_manager.get_mode_name(mode)
            mode_desc = self.test_mode_manager.get_mode_description(mode)
            
            self.current_mode_label.config(text=mode_name)
            
            # Update description
            self.current_mode_desc.configure(state='normal')
            self.current_mode_desc.delete('1.0', tk.END)
            self.current_mode_desc.insert('1.0', mode_desc)
            self.current_mode_desc.configure(state='disabled')
            
        except Exception as e:
            self.logger.error(f"Error refreshing mode display: {e}")
    
    # ==================== ACTIONS ====================
    
    def _cancel_mode_change(self):
        """Cancel mode change and reset to current mode."""
        current = self.test_mode_manager.get_mode()
        self.mode_var.set(current.value)
    
    def _apply_mode_change(self):
        """Apply the selected mode change."""
        if not self.test_mode_manager:
            messagebox.showerror("Error", "Test mode manager not available")
            return
        
        # Get selected mode
        selected_mode_str = self.mode_var.get()
        from multi_chamber_test.core.test_mode_manager import TestMode
        
        try:
            selected_mode = TestMode(selected_mode_str)
        except ValueError:
            messagebox.showerror("Error", f"Invalid mode: {selected_mode_str}")
            return
        
        # Check if mode changed
        current_mode = self.test_mode_manager.get_mode()
        if selected_mode == current_mode:
            messagebox.showinfo("No Change", "Selected mode is already active")
            return
        
        # Show warning if configured
        if self.test_mode_manager.should_show_mode_warning():
            mode_name = self.test_mode_manager.get_mode_name(selected_mode)
            
            warning_messages = {
                TestMode.MANUAL: (
                    "⚠️ Switching to Manual Test Mode\n\n"
                    "This will disable:\n"
                    "• Barcode scanning\n"
                    "• Reference database\n"
                    "• Counter validation\n"
                    "• Audit trail\n\n"
                    "Use only for testing or calibration.\n\n"
                    "Continue?"
                ),
                TestMode.REFERENCE: (
                    "⚠️ Switching to Reference Test Mode (Legacy)\n\n"
                    "This will disable:\n"
                    "• Counter validation\n"
                    "• Duplicate detection\n"
                    "• Sequence enforcement\n"
                    "• Override system\n\n"
                    "This mode is for backward compatibility only.\n\n"
                    "Continue?"
                ),
                TestMode.SEQUENTIAL: (
                    "✅ Switching to Sequential Test Mode\n\n"
                    "This will enable:\n"
                    "• Full counter validation\n"
                    "• Duplicate detection\n"
                    "• Sequence enforcement\n"
                    "• Quality override system\n"
                    "• Complete audit trail\n\n"
                    "This is the recommended mode for production.\n\n"
                    "Continue?"
                )
            }
            
            message = warning_messages.get(selected_mode, f"Switch to {mode_name}?")
            
            confirmed = messagebox.askyesno(
                "Confirm Mode Change",
                message
            )
            
            if not confirmed:
                return
        
        # Apply mode change
        try:
            username = None
            if self.role_manager:
                username = self.role_manager.current_user
            
            success = self.test_mode_manager.set_mode(selected_mode, username)
            
            if success:
                mode_name = self.test_mode_manager.get_mode_name(selected_mode)
                messagebox.showinfo(
                    "Success",
                    f"Test mode changed to: {mode_name}\n\n"
                    "The new mode is now active."
                )
                
                # Refresh display
                self.refresh_mode_display()
            else:
                messagebox.showerror(
                    "Error",
                    "Failed to change test mode.\n"
                    "Check logs for details."
                )
        except Exception as e:
            self.logger.error(f"Error applying mode change: {e}")
            messagebox.showerror("Error", f"Failed to change mode: {str(e)}")
    
    # ==================== UTILITIES ====================
    
    def _is_admin(self):
        """Check if current user is admin."""
        if not self.role_manager:
            return False
        
        try:
            return self.role_manager.is_admin()
        except:
            return False


# ==================== INTEGRATION INSTRUCTIONS ====================

"""
TO INTEGRATE INTO GENERAL SETTINGS:

1. Import this module:
   from multi_chamber_test.ui.settings.test_mode_section import TestModeSection

2. Add to your settings UI (e.g., in general_section.py or settings_tab.py):
   
   # Test Mode Section
   test_mode_frame = ttk.LabelFrame(parent, text="Test Mode", padding="10")
   test_mode_frame.pack(fill=tk.BOTH, expand=True, pady=10)
   
   test_mode_section = TestModeSection(
       test_mode_frame,
       test_mode_manager=None,  # Auto-initializes
       role_manager=role_manager
   )
   test_mode_section.pack(fill=tk.BOTH, expand=True)

3. The 3 modes are now available in General Settings!
"""
