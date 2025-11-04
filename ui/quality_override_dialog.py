#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Quality Override Dialog

Pop-up dialog for quality personnel to authorize counter validation overrides.
Requires re-authentication for security (every single override).

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, Dict, Any, Callable
import logging


class QualityOverrideDialog:
    """
    Authentication dialog for quality overrides.
    
    Features:
    - Displays complete error context
    - Requires password re-entry for security
    - Supports keyboard AND barcode input for password
    - Predefined override reasons
    - Optional comment field
    - Clear visual feedback
    
    Requirements:
    - Password required for EVERY override (high security)
    - Cannot override format or duplicate errors (only sequence errors)
    """
    
    def __init__(self, parent, error_info: Dict[str, Any], 
                 authenticate_callback: Callable[[str, str], tuple],
                 quality_override_system = None):
        """
        Initialize the override dialog.
        
        Args:
            parent: Parent window
            error_info: Dictionary with error details:
                {
                    'barcode': 'EB34-00147',
                    'error_type': 'sequence_error',
                    'error_message': 'Expected 00148, scanned 00147',
                    'expected_counter': 148,
                    'scanned_counter': 147,
                    'previous_scan': {...} (for duplicate errors)
                }
            authenticate_callback: Function to authenticate user (username, password) -> (success, message)
            quality_override_system: QualityOverrideSystem instance
        """
        self.logger = logging.getLogger('QualityOverrideDialog')
        self.error_info = error_info
        self.authenticate_callback = authenticate_callback
        self.quality_override_system = quality_override_system
        
        # Result
        self.result = None  # Will be set to override data if successful
        self.authenticated_user = None
        self.authenticated_user_id = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Quality Override Required")
        self.dialog.geometry("600x700")
        self.dialog.resizable(False, False)
        
        # Make modal
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (700 // 2)
        self.dialog.geometry(f"600x700+{x}+{y}")
        
        # Build UI
        self._build_ui()
        
        # Focus on username field
        self.username_entry.focus_set()
    
    def _build_ui(self):
        """Build the dialog UI."""
        # Main container
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text="⚠ Quality Override Required",
            font=("Helvetica", 18, "bold"),
            foreground="#F44336"
        )
        title_label.pack(pady=(0, 20))
        
        # Error Information Section
        error_frame = ttk.LabelFrame(main_frame, text="Error Information", padding="15")
        error_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Barcode
        barcode_label = ttk.Label(error_frame, text="Barcode:", font=("Helvetica", 12, "bold"))
        barcode_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        barcode_value = ttk.Label(
            error_frame,
            text=self.error_info.get('barcode', 'N/A'),
            font=("Helvetica", 12),
            foreground="#1E293B"
        )
        barcode_value.grid(row=0, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Error Type
        error_type_label = ttk.Label(error_frame, text="Error:", font=("Helvetica", 12, "bold"))
        error_type_label.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        error_type_display = self._format_error_type(self.error_info.get('error_type', 'unknown'))
        error_type_value = ttk.Label(
            error_frame,
            text=error_type_display,
            font=("Helvetica", 12),
            foreground="#F44336"
        )
        error_type_value.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Error Message
        error_msg_label = ttk.Label(error_frame, text="Details:", font=("Helvetica", 12, "bold"))
        error_msg_label.grid(row=2, column=0, sticky=tk.NW, pady=5)
        
        error_msg_text = tk.Text(
            error_frame,
            height=4,
            width=50,
            font=("Helvetica", 10),
            wrap=tk.WORD,
            relief=tk.FLAT,
            background="#F8FAFC"
        )
        error_msg_text.grid(row=2, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        error_msg_text.insert('1.0', self.error_info.get('error_message', ''))
        error_msg_text.configure(state='disabled')
        
        # Previous Scan Info (for duplicates)
        if 'previous_scan' in self.error_info and self.error_info['previous_scan']:
            prev_scan = self.error_info['previous_scan']
            
            prev_label = ttk.Label(error_frame, text="Previously scanned:", font=("Helvetica", 10))
            prev_label.grid(row=3, column=0, sticky=tk.W, pady=5)
            
            prev_info = f"{prev_scan.get('scanned_at', 'Unknown')} by {prev_scan.get('username', 'Unknown')}"
            prev_value = ttk.Label(error_frame, text=prev_info, font=("Helvetica", 10))
            prev_value.grid(row=3, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Warning for non-overridable errors
        if not self._can_override_error():
            warning_frame = ttk.Frame(main_frame)
            warning_frame.pack(fill=tk.X, pady=(0, 20))
            
            warning_label = ttk.Label(
                warning_frame,
                text="⚠ This error type cannot be overridden.\nContact your supervisor.",
                font=("Helvetica", 12, "bold"),
                foreground="#F44336",
                justify=tk.CENTER
            )
            warning_label.pack()
            
            # Disable override, only show close button
            close_btn = ttk.Button(
                main_frame,
                text="Close",
                command=self._cancel,
                width=20
            )
            close_btn.pack(pady=10)
            return
        
        # Authentication Section
        auth_frame = ttk.LabelFrame(main_frame, text="Quality Personnel Authentication", padding="15")
        auth_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Info text
        info_label = ttk.Label(
            auth_frame,
            text="Quality or Admin personnel required to authorize override.\n"
                 "Password can be typed or scanned from badge.",
            font=("Helvetica", 10),
            foreground="#64748b"
        )
        info_label.grid(row=0, column=0, columnspan=2, pady=(0, 15))
        
        # Username
        username_label = ttk.Label(auth_frame, text="Username:", font=("Helvetica", 12))
        username_label.grid(row=1, column=0, sticky=tk.W, pady=5)
        self.username_entry = ttk.Entry(auth_frame, font=("Helvetica", 12), width=30)
        self.username_entry.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Password
        password_label = ttk.Label(auth_frame, text="Password:", font=("Helvetica", 12))
        password_label.grid(row=2, column=0, sticky=tk.W, pady=5)
        self.password_entry = ttk.Entry(auth_frame, font=("Helvetica", 12), width=30, show="*")
        self.password_entry.grid(row=2, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Bind Enter key
        self.username_entry.bind('<Return>', lambda e: self.password_entry.focus())
        self.password_entry.bind('<Return>', lambda e: self._authenticate())
        
        # Override Reason Section
        reason_frame = ttk.LabelFrame(main_frame, text="Override Reason", padding="15")
        reason_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Reason dropdown
        reason_label = ttk.Label(reason_frame, text="Select Reason:", font=("Helvetica", 12))
        reason_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.reason_var = tk.StringVar()
        self.reason_combo = ttk.Combobox(
            reason_frame,
            textvariable=self.reason_var,
            font=("Helvetica", 11),
            width=45,
            state='readonly'
        )
        
        # Load reasons from quality override system or use defaults
        reasons = self._get_override_reasons()
        self.reason_combo['values'] = reasons
        if reasons:
            self.reason_combo.current(0)
        
        self.reason_combo.grid(row=0, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Comment (optional)
        comment_label = ttk.Label(reason_frame, text="Comment (optional):", font=("Helvetica", 12))
        comment_label.grid(row=1, column=0, sticky=tk.NW, pady=5)
        
        self.comment_text = tk.Text(
            reason_frame,
            height=3,
            width=45,
            font=("Helvetica", 10),
            wrap=tk.WORD
        )
        self.comment_text.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # Status message
        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(
            main_frame,
            textvariable=self.status_var,
            font=("Helvetica", 11),
            foreground="#F44336"
        )
        self.status_label.pack(pady=(0, 10))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        cancel_btn = ttk.Button(
            button_frame,
            text="Cancel",
            command=self._cancel,
            width=20
        )
        cancel_btn.pack(side=tk.LEFT, padx=5)
        
        self.authorize_btn = ttk.Button(
            button_frame,
            text="Authorize Override",
            command=self._authenticate,
            width=20
        )
        self.authorize_btn.pack(side=tk.RIGHT, padx=5)
        
        # Style the authorize button
        style = ttk.Style()
        style.configure('Override.TButton', foreground='#F44336', font=("Helvetica", 12, "bold"))
        self.authorize_btn.configure(style='Override.TButton')
    
    def _format_error_type(self, error_type: str) -> str:
        """Format error type for display."""
        error_types = {
            'sequence_error': 'Sequence Error',
            'duplicate': 'Duplicate Barcode',
            'format_error': 'Format Error',
            'system_error': 'System Error'
        }
        return error_types.get(error_type, 'Unknown Error')
    
    def _can_override_error(self) -> bool:
        """Check if this error type can be overridden."""
        error_type = self.error_info.get('error_type', '')
        # Only sequence errors can be overridden
        return error_type == 'sequence_error'
    
    def _get_override_reasons(self) -> list:
        """Get list of override reasons."""
        if self.quality_override_system:
            try:
                return self.quality_override_system.get_override_reasons()
            except:
                pass
        
        # Default reasons
        return [
            "Rework - Part returned for retest",
            "Production Issue - Out of sequence manufacturing",
            "System Error - Counter system malfunction",
            "Special Approval - Management authorized",
            "Other - See comments"
        ]
    
    def _authenticate(self):
        """Authenticate user and apply override."""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            self.status_var.set("Please enter username and password")
            return
        
        # Authenticate
        success, message = self.authenticate_callback(username, password)
        
        if not success:
            self.status_var.set(f"Authentication failed: {message}")
            self.password_entry.delete(0, tk.END)
            self.password_entry.focus()
            return
        
        # Get reason and comment
        reason = self.reason_var.get()
        if not reason:
            self.status_var.set("Please select an override reason")
            return
        
        comment = self.comment_text.get('1.0', tk.END).strip()
        
        # Set result
        self.result = {
            'authenticated': True,
            'username': username,
            'user_id': username,  # Will be populated by caller
            'reason': reason,
            'comment': comment if comment else None
        }
        
        self.authenticated_user = username
        
        # Close dialog
        self.dialog.destroy()
    
    def _cancel(self):
        """Cancel override."""
        self.result = None
        self.dialog.destroy()
    
    def show(self) -> Optional[Dict[str, Any]]:
        """
        Show the dialog and wait for result.
        
        Returns:
            Override data if successful, None if cancelled:
            {
                'authenticated': True,
                'username': 'quality_user',
                'user_id': 'Q001',
                'reason': 'Rework - Part returned for retest',
                'comment': 'Additional details...'
            }
        """
        # Wait for dialog to close
        self.dialog.wait_window()
        
        return self.result


def show_override_dialog(parent, error_info: Dict[str, Any],
                        authenticate_callback: Callable[[str, str], tuple],
                        quality_override_system = None) -> Optional[Dict[str, Any]]:
    """
    Convenience function to show override dialog.
    
    Args:
        parent: Parent window
        error_info: Error information dictionary
        authenticate_callback: Authentication function
        quality_override_system: QualityOverrideSystem instance
        
    Returns:
        Override data if successful, None if cancelled
    """
    dialog = QualityOverrideDialog(parent, error_info, authenticate_callback, quality_override_system)
    return dialog.show()

