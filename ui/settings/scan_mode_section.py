#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scan Mode Section UI

Settings panel for configuring and monitoring the sequential counter system.
Provides counter status dashboard, scan history viewer, and admin controls.

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Optional, Callable
import logging
from datetime import datetime, timedelta


class ScanModeSection(ttk.Frame):
    """
    Settings panel for counter system configuration and monitoring.
    
    Features:
    - Mode selection (Simple vs Counter)
    - Counter status dashboard
    - Scan history viewer with filtering
    - Override activity log
    - Admin controls (reset, backup)
    """
    
    def __init__(self, parent, role_manager=None, scan_mode_manager=None, 
                 counter_manager=None, quality_override_system=None):
        """
        Initialize the Scan Mode Section.
        
        Args:
            parent: Parent widget
            role_manager: RoleManager instance
            scan_mode_manager: ScanModeManager instance
            counter_manager: GlobalCounterManager instance
            quality_override_system: QualityOverrideSystem instance
        """
        super().__init__(parent)
        
        self.logger = logging.getLogger('ScanModeSection')
        self.role_manager = role_manager
        self.scan_mode_manager = scan_mode_manager
        self.counter_manager = counter_manager
        self.quality_override_system = quality_override_system
        
        # Initialize managers if not provided
        self._init_managers()
        
        # Auto-refresh timer
        self.refresh_timer = None
        
        # Build UI
        self._build_ui()
        
        # Initial load
        self.refresh_data()
    
    def _init_managers(self):
        """Initialize manager instances if not provided."""
        try:
            if not self.scan_mode_manager:
                from multi_chamber_test.core.scan_mode_manager import ScanModeManager
                self.scan_mode_manager = ScanModeManager()
            
            if not self.counter_manager:
                from multi_chamber_test.core.global_counter_manager import GlobalCounterManager
                self.counter_manager = GlobalCounterManager()
            
            if not self.quality_override_system:
                from multi_chamber_test.core.quality_override_system import QualityOverrideSystem
                self.quality_override_system = QualityOverrideSystem()
        except Exception as e:
            self.logger.error(f"Error initializing managers: {e}")
    
    def _build_ui(self):
        """Build the UI components."""
        # Main container with scrollbar
        canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Title
        title_frame = ttk.Frame(scrollable_frame)
        title_frame.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        title_label = ttk.Label(
            title_frame,
            text="Sequential Scan Configuration",
            font=("Helvetica", 18, "bold")
        )
        title_label.pack(side=tk.LEFT)
        
        # Refresh button
        refresh_btn = ttk.Button(
            title_frame,
            text="🔄 Refresh",
            command=self.refresh_data,
            width=12
        )
        refresh_btn.pack(side=tk.RIGHT, padx=5)
        
        # Section 1: Mode Configuration
        self._build_mode_section(scrollable_frame)
        
        # Section 2: Counter Status Dashboard
        self._build_status_dashboard(scrollable_frame)
        
        # Section 3: Scan History Viewer
        self._build_history_viewer(scrollable_frame)
        
        # Section 4: Override Activity Log
        self._build_override_log(scrollable_frame)
        
        # Section 5: Admin Controls
        self._build_admin_controls(scrollable_frame)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def _build_mode_section(self, parent):
        """Build mode configuration section."""
        frame = ttk.LabelFrame(parent, text="Operating Mode", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Current mode display
        mode_frame = ttk.Frame(frame)
        mode_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(mode_frame, text="Current Mode:", font=("Helvetica", 12, "bold")).pack(side=tk.LEFT)
        
        self.mode_label = ttk.Label(
            mode_frame,
            text="Loading...",
            font=("Helvetica", 12),
            foreground="#00A7E1"
        )
        self.mode_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # Mode description
        self.mode_desc_label = ttk.Label(
            frame,
            text="",
            font=("Helvetica", 10),
            foreground="#64748b"
        )
        self.mode_desc_label.pack(fill=tk.X, pady=(0, 15))
        
        # Mode selection (Admin only)
        if self._is_admin():
            select_frame = ttk.Frame(frame)
            select_frame.pack(fill=tk.X)
            
            ttk.Label(select_frame, text="Change Mode:", font=("Helvetica", 11)).pack(side=tk.LEFT)
            
            self.mode_var = tk.StringVar()
            
            counter_radio = ttk.Radiobutton(
                select_frame,
                text="Counter Mode (Full Validation)",
                variable=self.mode_var,
                value="counter"
            )
            counter_radio.pack(side=tk.LEFT, padx=(15, 10))
            
            simple_radio = ttk.Radiobutton(
                select_frame,
                text="Simple Mode (Legacy)",
                variable=self.mode_var,
                value="simple"
            )
            simple_radio.pack(side=tk.LEFT, padx=10)
            
            apply_btn = ttk.Button(
                select_frame,
                text="Apply",
                command=self._change_mode,
                width=12
            )
            apply_btn.pack(side=tk.RIGHT, padx=5)
    
    def _build_status_dashboard(self, parent):
        """Build counter status dashboard."""
        frame = ttk.LabelFrame(parent, text="Counter Status Dashboard", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Create grid for status items
        status_grid = ttk.Frame(frame)
        status_grid.pack(fill=tk.X)
        
        # Status items
        items = [
            ("current_counter", "Current Counter:", "00000"),
            ("last_barcode", "Last Barcode:", "N/A"),
            ("last_reference", "Last Reference:", "N/A"),
            ("total_scans", "Total Scans:", "0"),
            ("scans_today", "Scans Today:", "0"),
            ("overrides_today", "Overrides Today:", "0")
        ]
        
        self.status_labels = {}
        
        for idx, (key, label_text, default) in enumerate(items):
            row = idx // 2
            col = (idx % 2) * 2
            
            # Label
            label = ttk.Label(
                status_grid,
                text=label_text,
                font=("Helvetica", 11, "bold")
            )
            label.grid(row=row, column=col, sticky=tk.W, padx=(0, 10), pady=8)
            
            # Value
            value_label = ttk.Label(
                status_grid,
                text=default,
                font=("Helvetica", 11),
                foreground="#1E293B"
            )
            value_label.grid(row=row, column=col+1, sticky=tk.W, padx=(0, 40), pady=8)
            
            self.status_labels[key] = value_label
    
    def _build_history_viewer(self, parent):
        """Build scan history viewer."""
        frame = ttk.LabelFrame(parent, text="Scan History", padding="15")
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Filter controls
        filter_frame = ttk.Frame(frame)
        filter_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Reference filter
        ttk.Label(filter_frame, text="Reference:").pack(side=tk.LEFT, padx=(0, 5))
        self.history_ref_var = tk.StringVar()
        ref_entry = ttk.Entry(filter_frame, textvariable=self.history_ref_var, width=10)
        ref_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        # User filter
        ttk.Label(filter_frame, text="User:").pack(side=tk.LEFT, padx=(0, 5))
        self.history_user_var = tk.StringVar()
        user_entry = ttk.Entry(filter_frame, textvariable=self.history_user_var, width=15)
        user_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        # Override only checkbox
        self.history_override_var = tk.BooleanVar()
        override_check = ttk.Checkbutton(
            filter_frame,
            text="Overrides Only",
            variable=self.history_override_var
        )
        override_check.pack(side=tk.LEFT, padx=(0, 15))
        
        # Filter button
        filter_btn = ttk.Button(
            filter_frame,
            text="Apply Filter",
            command=self._load_scan_history,
            width=12
        )
        filter_btn.pack(side=tk.LEFT)
        
        # Export button
        export_btn = ttk.Button(
            filter_frame,
            text="📥 Export CSV",
            command=self._export_scan_history,
            width=12
        )
        export_btn.pack(side=tk.RIGHT)
        
        # History table
        table_frame = ttk.Frame(frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        h_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        
        # Treeview
        columns = ("timestamp", "barcode", "reference", "counter", "user", "result", "override")
        self.history_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=8,
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set
        )
        
        # Column headings
        self.history_tree.heading("timestamp", text="Date/Time")
        self.history_tree.heading("barcode", text="Barcode")
        self.history_tree.heading("reference", text="Reference")
        self.history_tree.heading("counter", text="Counter")
        self.history_tree.heading("user", text="User")
        self.history_tree.heading("result", text="Result")
        self.history_tree.heading("override", text="Override")
        
        # Column widths
        self.history_tree.column("timestamp", width=150)
        self.history_tree.column("barcode", width=120)
        self.history_tree.column("reference", width=80)
        self.history_tree.column("counter", width=80)
        self.history_tree.column("user", width=120)
        self.history_tree.column("result", width=70)
        self.history_tree.column("override", width=80)
        
        # Pack
        v_scroll.config(command=self.history_tree.yview)
        h_scroll.config(command=self.history_tree.xview)
        
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
    
    def _build_override_log(self, parent):
        """Build override activity log."""
        frame = ttk.LabelFrame(parent, text="Override Activity Log", padding="15")
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Info text
        info_label = ttk.Label(
            frame,
            text="Recent quality overrides (last 50)",
            font=("Helvetica", 10),
            foreground="#64748b"
        )
        info_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Override table
        table_frame = ttk.Frame(frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar
        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        
        # Treeview
        columns = ("timestamp", "barcode", "user", "reason", "result")
        self.override_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=6,
            yscrollcommand=v_scroll.set
        )
        
        # Column headings
        self.override_tree.heading("timestamp", text="Date/Time")
        self.override_tree.heading("barcode", text="Barcode")
        self.override_tree.heading("user", text="Quality User")
        self.override_tree.heading("reason", text="Reason")
        self.override_tree.heading("result", text="Test Result")
        
        # Column widths
        self.override_tree.column("timestamp", width=150)
        self.override_tree.column("barcode", width=120)
        self.override_tree.column("user", width=150)
        self.override_tree.column("reason", width=250)
        self.override_tree.column("result", width=100)
        
        # Pack
        v_scroll.config(command=self.override_tree.yview)
        
        self.override_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Export button
        export_frame = ttk.Frame(frame)
        export_frame.pack(fill=tk.X, pady=(10, 0))
        
        export_btn = ttk.Button(
            export_frame,
            text="📥 Export Override Report",
            command=self._export_override_report,
            width=20
        )
        export_btn.pack(side=tk.RIGHT)
    
    def _build_admin_controls(self, parent):
        """Build admin control panel."""
        if not self._is_admin():
            return  # Admin only
        
        frame = ttk.LabelFrame(parent, text="⚙️ Admin Controls", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Warning
        warning_label = ttk.Label(
            frame,
            text="⚠️ These controls affect system operation. Use with caution.",
            font=("Helvetica", 10, "bold"),
            foreground="#F44336"
        )
        warning_label.pack(anchor=tk.W, pady=(0, 15))
        
        # Control buttons in grid
        control_grid = ttk.Frame(frame)
        control_grid.pack(fill=tk.X)
        
        # Reset Counter
        reset_btn = ttk.Button(
            control_grid,
            text="🔄 Reset Counter",
            command=self._reset_counter,
            width=20
        )
        reset_btn.grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        
        ttk.Label(
            control_grid,
            text="Reset counter to 0 (requires reason)",
            font=("Helvetica", 9),
            foreground="#64748b"
        ).grid(row=0, column=1, padx=(10, 0), pady=5, sticky=tk.W)
        
        # Backup Database
        backup_btn = ttk.Button(
            control_grid,
            text="💾 Backup Database",
            command=self._backup_database,
            width=20
        )
        backup_btn.grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        
        ttk.Label(
            control_grid,
            text="Create manual backup of counter database",
            font=("Helvetica", 9),
            foreground="#64748b"
        ).grid(row=1, column=1, padx=(10, 0), pady=5, sticky=tk.W)
        
        # Emergency Bypass
        bypass_btn = ttk.Button(
            control_grid,
            text="🚨 Emergency Bypass",
            command=self._toggle_emergency_bypass,
            width=20
        )
        bypass_btn.grid(row=2, column=0, padx=5, pady=5, sticky=tk.W)
        
        self.bypass_status_label = ttk.Label(
            control_grid,
            text="Status: Disabled",
            font=("Helvetica", 9),
            foreground="#4CAF50"
        )
        self.bypass_status_label.grid(row=2, column=1, padx=(10, 0), pady=5, sticky=tk.W)
    
    # ==================== DATA LOADING ====================
    
    def refresh_data(self):
        """Refresh all data displays."""
        try:
            self._load_mode_info()
            self._load_status_dashboard()
            self._load_scan_history()
            self._load_override_log()
            self._update_bypass_status()
        except Exception as e:
            self.logger.error(f"Error refreshing data: {e}")
    
    def _load_mode_info(self):
        """Load current mode information."""
        if not self.scan_mode_manager:
            return
        
        try:
            mode = self.scan_mode_manager.get_mode()
            mode_desc = self.scan_mode_manager.get_mode_description()
            
            self.mode_label.config(text=mode.value.upper())
            self.mode_desc_label.config(text=mode_desc)
            
            if hasattr(self, 'mode_var'):
                self.mode_var.set(mode.value)
        except Exception as e:
            self.logger.error(f"Error loading mode info: {e}")
    
    def _load_status_dashboard(self):
        """Load counter status data."""
        if not self.counter_manager:
            return
        
        try:
            # Get counter state
            state = self.counter_manager.get_counter_state()
            stats = self.counter_manager.get_statistics()
            
            # Update labels
            self.status_labels['current_counter'].config(
                text=f"{state['current_counter']:05d}"
            )
            self.status_labels['last_barcode'].config(
                text=state['last_barcode'] or "N/A"
            )
            self.status_labels['last_reference'].config(
                text=state['last_reference_id'] or "N/A"
            )
            self.status_labels['total_scans'].config(
                text=str(stats.get('total_scans', 0))
            )
            self.status_labels['scans_today'].config(
                text=str(stats.get('scans_today', 0))
            )
            self.status_labels['overrides_today'].config(
                text=str(stats.get('overrides_today', 0))
            )
        except Exception as e:
            self.logger.error(f"Error loading status: {e}")
    
    def _load_scan_history(self):
        """Load scan history into table."""
        if not self.counter_manager:
            return
        
        try:
            # Clear existing items
            for item in self.history_tree.get_children():
                self.history_tree.delete(item)
            
            # Get filters
            reference_filter = self.history_ref_var.get().strip() or None
            user_filter = self.history_user_var.get().strip() or None
            override_only = self.history_override_var.get()
            
            # Load history
            history = self.counter_manager.get_scan_history(
                limit=100,
                reference_id=reference_filter,
                user_id=user_filter
            )
            
            # Filter by override if needed
            if override_only:
                history = [h for h in history if h.get('override_applied')]
            
            # Populate table
            for record in history:
                values = (
                    record.get('scanned_at', 'N/A'),
                    record.get('barcode', 'N/A'),
                    record.get('reference_id', 'N/A'),
                    f"{record.get('counter_value', 0):05d}",
                    record.get('username', 'N/A'),
                    record.get('test_result', 'N/A'),
                    "YES" if record.get('override_applied') else "NO"
                )
                
                # Color code based on result
                tag = ""
                if record.get('override_applied'):
                    tag = "override"
                elif record.get('test_result') == 'PASS':
                    tag = "pass"
                elif record.get('test_result') == 'FAIL':
                    tag = "fail"
                
                self.history_tree.insert("", tk.END, values=values, tags=(tag,))
            
            # Configure tags
            self.history_tree.tag_configure("pass", foreground="#4CAF50")
            self.history_tree.tag_configure("fail", foreground="#F44336")
            self.history_tree.tag_configure("override", background="#FFF3CD")
            
        except Exception as e:
            self.logger.error(f"Error loading scan history: {e}")
    
    def _load_override_log(self):
        """Load override activity log."""
        if not self.quality_override_system:
            return
        
        try:
            # Clear existing items
            for item in self.override_tree.get_children():
                self.override_tree.delete(item)
            
            # Load overrides
            overrides = self.quality_override_system.get_override_history(limit=50)
            
            # Populate table
            for record in overrides:
                values = (
                    record.get('override_timestamp', 'N/A'),
                    record.get('barcode', 'N/A'),
                    record.get('override_username', 'N/A'),
                    record.get('reason', 'N/A'),
                    record.get('test_result', 'N/A') if record.get('test_result') else 'Pending'
                )
                self.override_tree.insert("", tk.END, values=values)
            
        except Exception as e:
            self.logger.error(f"Error loading override log: {e}")
    
    def _update_bypass_status(self):
        """Update emergency bypass status."""
        if not self.scan_mode_manager or not hasattr(self, 'bypass_status_label'):
            return
        
        try:
            bypass_active = self.scan_mode_manager.is_emergency_bypass_active()
            
            if bypass_active:
                self.bypass_status_label.config(
                    text="Status: ACTIVE (All validation disabled)",
                    foreground="#F44336"
                )
            else:
                self.bypass_status_label.config(
                    text="Status: Disabled",
                    foreground="#4CAF50"
                )
        except Exception as e:
            self.logger.error(f"Error updating bypass status: {e}")
    
    # ==================== ACTIONS ====================
    
    def _change_mode(self):
        """Change scan mode (admin only)."""
        if not self._is_admin() or not self.scan_mode_manager:
            return
        
        new_mode = self.mode_var.get()
        
        # Confirm
        confirm = messagebox.askyesno(
            "Change Scan Mode",
            f"Are you sure you want to change to {new_mode.upper()} mode?\n\n"
            "This will affect how barcodes are validated."
        )
        
        if not confirm:
            return
        
        try:
            from multi_chamber_test.core.scan_mode_manager import ScanMode
            mode_enum = ScanMode.COUNTER if new_mode == 'counter' else ScanMode.SIMPLE
            
            username = self.role_manager.current_user if self.role_manager else "admin"
            
            success = self.scan_mode_manager.set_mode(mode_enum, username)
            
            if success:
                messagebox.showinfo("Success", f"Scan mode changed to {new_mode.upper()}")
                self.refresh_data()
            else:
                messagebox.showerror("Error", "Failed to change scan mode")
        except Exception as e:
            self.logger.error(f"Error changing mode: {e}")
            messagebox.showerror("Error", f"Failed to change mode: {str(e)}")
    
    def _reset_counter(self):
        """Reset counter to 0 (admin only)."""
        if not self._is_admin() or not self.counter_manager:
            return
        
        # Get reason
        reason_dialog = tk.Toplevel(self)
        reason_dialog.title("Reset Counter - Reason Required")
        reason_dialog.geometry("400x200")
        reason_dialog.transient(self)
        reason_dialog.grab_set()
        
        ttk.Label(
            reason_dialog,
            text="⚠️ Resetting the counter will create a gap in traceability.\n"
                 "Please provide a detailed reason:",
            font=("Helvetica", 10)
        ).pack(padx=20, pady=20)
        
        reason_text = tk.Text(reason_dialog, height=5, width=40)
        reason_text.pack(padx=20, pady=10)
        reason_text.focus()
        
        result = {'reason': None}
        
        def submit():
            result['reason'] = reason_text.get('1.0', tk.END).strip()
            reason_dialog.destroy()
        
        def cancel():
            reason_dialog.destroy()
        
        btn_frame = ttk.Frame(reason_dialog)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="Cancel", command=cancel).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Reset Counter", command=submit).pack(side=tk.LEFT, padx=5)
        
        reason_dialog.wait_window()
        
        if not result['reason']:
            return
        
        # Confirm
        confirm = messagebox.askyesno(
            "Confirm Counter Reset",
            "Are you ABSOLUTELY SURE you want to reset the counter to 0?\n\n"
            "This action cannot be undone and will create a gap in the audit trail."
        )
        
        if not confirm:
            return
        
        try:
            username = self.role_manager.current_user if self.role_manager else "admin"
            success = self.counter_manager.reset_counter(username, result['reason'])
            
            if success:
                messagebox.showinfo("Success", "Counter has been reset to 0")
                self.refresh_data()
            else:
                messagebox.showerror("Error", "Failed to reset counter")
        except Exception as e:
            self.logger.error(f"Error resetting counter: {e}")
            messagebox.showerror("Error", f"Failed to reset counter: {str(e)}")
    
    def _backup_database(self):
        """Create database backup."""
        if not self._is_admin() or not self.counter_manager:
            return
        
        try:
            # Ask for save location
            filepath = filedialog.asksaveasfilename(
                title="Save Backup",
                defaultextension=".db",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")],
                initialfile=f"counter_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            )
            
            if not filepath:
                return
            
            success = self.counter_manager.backup_database(filepath)
            
            if success:
                messagebox.showinfo("Success", f"Database backed up to:\n{filepath}")
            else:
                messagebox.showerror("Error", "Failed to create backup")
        except Exception as e:
            self.logger.error(f"Error backing up database: {e}")
            messagebox.showerror("Error", f"Failed to backup database: {str(e)}")
    
    def _toggle_emergency_bypass(self):
        """Toggle emergency bypass."""
        if not self._is_admin() or not self.scan_mode_manager:
            return
        
        try:
            bypass_active = self.scan_mode_manager.is_emergency_bypass_active()
            username = self.role_manager.current_user if self.role_manager else "admin"
            
            if bypass_active:
                # Disable bypass
                confirm = messagebox.askyesno(
                    "Disable Emergency Bypass",
                    "Disable emergency bypass and restore normal validation?"
                )
                
                if confirm:
                    self.scan_mode_manager.disable_emergency_bypass(username)
                    messagebox.showinfo("Success", "Emergency bypass disabled")
                    self.refresh_data()
            else:
                # Enable bypass
                messagebox.showwarning(
                    "Emergency Bypass",
                    "⚠️ WARNING ⚠️\n\n"
                    "Emergency bypass will DISABLE ALL counter validation.\n"
                    "Use only in critical production situations.\n\n"
                    "All scans will be accepted without validation."
                )
                
                # Get reason
                reason = tk.simpledialog.askstring(
                    "Emergency Bypass - Reason",
                    "Enter detailed reason for emergency bypass:",
                    parent=self
                )
                
                if reason and reason.strip():
                    self.scan_mode_manager.enable_emergency_bypass(username, reason.strip())
                    messagebox.showinfo("Success", "Emergency bypass enabled")
                    self.refresh_data()
        except Exception as e:
            self.logger.error(f"Error toggling bypass: {e}")
            messagebox.showerror("Error", f"Failed to toggle bypass: {str(e)}")
    
    def _export_scan_history(self):
        """Export scan history to CSV."""
        try:
            filepath = filedialog.asksaveasfilename(
                title="Export Scan History",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"scan_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if not filepath:
                return
            
            # Get all history records
            history = self.counter_manager.get_scan_history(limit=10000)
            
            # Write to CSV
            import csv
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Barcode', 'Reference', 'Counter', 'User', 'Result', 'Override'])
                
                for record in history:
                    writer.writerow([
                        record.get('scanned_at', ''),
                        record.get('barcode', ''),
                        record.get('reference_id', ''),
                        record.get('counter_value', ''),
                        record.get('username', ''),
                        record.get('test_result', ''),
                        'YES' if record.get('override_applied') else 'NO'
                    ])
            
            messagebox.showinfo("Success", f"Scan history exported to:\n{filepath}")
        except Exception as e:
            self.logger.error(f"Error exporting history: {e}")
            messagebox.showerror("Error", f"Failed to export: {str(e)}")
    
    def _export_override_report(self):
        """Export override report."""
        if not self.quality_override_system:
            return
        
        try:
            filepath = filedialog.asksaveasfilename(
                title="Export Override Report",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"override_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if not filepath:
                return
            
            success = self.quality_override_system.export_override_report(filepath)
            
            if success:
                messagebox.showinfo("Success", f"Override report exported to:\n{filepath}")
            else:
                messagebox.showerror("Error", "Failed to export report")
        except Exception as e:
            self.logger.error(f"Error exporting report: {e}")
            messagebox.showerror("Error", f"Failed to export report: {str(e)}")
    
    # ==================== UTILITIES ====================
    
    def _is_admin(self):
        """Check if current user is admin."""
        if not self.role_manager:
            return False
        
        try:
            from multi_chamber_test.core.roles import check_counter_config_permission
            return check_counter_config_permission()
        except:
            return False

