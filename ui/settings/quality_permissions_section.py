#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Quality Permissions Section

UI component for managing quality permissions and viewing override activity.
To be integrated into UserSection or as standalone section.

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime


class QualityPermissionsSection(ttk.Frame):
    """
    Section for managing quality permissions and viewing override activity.
    
    Features:
    - User quality level configuration
    - Override activity log viewer
    - Per-user override statistics
    - Admin controls
    """
    
    def __init__(self, parent, role_manager=None, quality_override_system=None):
        """
        Initialize the Quality Permissions Section.
        
        Args:
            parent: Parent widget
            role_manager: RoleManager instance
            quality_override_system: QualityOverrideSystem instance
        """
        super().__init__(parent)
        
        self.logger = logging.getLogger('QualityPermissionsSection')
        self.role_manager = role_manager
        self.quality_override_system = quality_override_system
        
        # Initialize managers if not provided
        self._init_managers()
        
        # Build UI
        self._build_ui()
        
        # Load data
        self.refresh_data()
    
    def _init_managers(self):
        """Initialize manager instances if not provided."""
        try:
            if not self.role_manager:
                from multi_chamber_test.core.roles import get_role_manager
                self.role_manager = get_role_manager()
            
            if not self.quality_override_system:
                from multi_chamber_test.core.quality_override_system import QualityOverrideSystem
                self.quality_override_system = QualityOverrideSystem()
        except Exception as e:
            self.logger.error(f"Error initializing managers: {e}")
    
    def _build_ui(self):
        """Build the UI components."""
        # Title
        title_frame = ttk.Frame(self)
        title_frame.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        title_label = ttk.Label(
            title_frame,
            text="Quality Permissions & Override Activity",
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
        refresh_btn.pack(side=tk.RIGHT)
        
        # Section 1: User Quality Permissions
        self._build_permissions_section()
        
        # Section 2: Override Activity Log
        self._build_activity_log()
        
        # Section 3: User Override Statistics
        self._build_statistics_section()
    
    def _build_permissions_section(self):
        """Build user quality permissions configuration."""
        frame = ttk.LabelFrame(self, text="User Quality Permissions", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Info text
        info_label = ttk.Label(
            frame,
            text="Configure which users have quality control permissions (override, test rerun, etc.)",
            font=("Helvetica", 10),
            foreground="#64748b"
        )
        info_label.pack(anchor=tk.W, pady=(0, 15))
        
        # Users list with quality levels
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.X)
        
        # Table
        columns = ("username", "role", "quality_level", "total_overrides", "last_override")
        self.users_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            height=8
        )
        
        # Headings
        self.users_tree.heading("username", text="Username")
        self.users_tree.heading("role", text="Role")
        self.users_tree.heading("quality_level", text="Quality Level")
        self.users_tree.heading("total_overrides", text="Total Overrides")
        self.users_tree.heading("last_override", text="Last Override")
        
        # Column widths
        self.users_tree.column("username", width=150)
        self.users_tree.column("role", width=120)
        self.users_tree.column("quality_level", width=150)
        self.users_tree.column("total_overrides", width=130)
        self.users_tree.column("last_override", width=180)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)
        
        self.users_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons (admin only)
        if self._is_admin():
            button_frame = ttk.Frame(frame)
            button_frame.pack(fill=tk.X, pady=(10, 0))
            
            ttk.Label(
                button_frame,
                text="Select a user above to manage their quality permissions",
                font=("Helvetica", 9),
                foreground="#64748b"
            ).pack(side=tk.LEFT)
            
            view_btn = ttk.Button(
                button_frame,
                text="View Details",
                command=self._view_user_details,
                width=15
            )
            view_btn.pack(side=tk.RIGHT, padx=5)
    
    def _build_activity_log(self):
        """Build override activity log viewer."""
        frame = ttk.LabelFrame(self, text="Override Activity Log", padding="15")
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Filter controls
        filter_frame = ttk.Frame(frame)
        filter_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(filter_frame, text="Filter by User:").pack(side=tk.LEFT, padx=(0, 5))
        self.filter_user_var = tk.StringVar()
        user_entry = ttk.Entry(filter_frame, textvariable=self.filter_user_var, width=20)
        user_entry.pack(side=tk.LEFT, padx=(0, 15))
        
        filter_btn = ttk.Button(
            filter_frame,
            text="Apply Filter",
            command=self._load_activity_log,
            width=12
        )
        filter_btn.pack(side=tk.LEFT)
        
        export_btn = ttk.Button(
            filter_frame,
            text="📥 Export Report",
            command=self._export_activity_report,
            width=15
        )
        export_btn.pack(side=tk.RIGHT)
        
        # Activity table
        table_frame = ttk.Frame(frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        
        # Treeview
        columns = ("timestamp", "barcode", "user", "reason", "expected", "scanned", "result")
        self.activity_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=10,
            yscrollcommand=scrollbar.set
        )
        
        # Headings
        self.activity_tree.heading("timestamp", text="Date/Time")
        self.activity_tree.heading("barcode", text="Barcode")
        self.activity_tree.heading("user", text="Quality User")
        self.activity_tree.heading("reason", text="Reason")
        self.activity_tree.heading("expected", text="Expected")
        self.activity_tree.heading("scanned", text="Scanned")
        self.activity_tree.heading("result", text="Test Result")
        
        # Column widths
        self.activity_tree.column("timestamp", width=150)
        self.activity_tree.column("barcode", width=120)
        self.activity_tree.column("user", width=120)
        self.activity_tree.column("reason", width=200)
        self.activity_tree.column("expected", width=80)
        self.activity_tree.column("scanned", width=80)
        self.activity_tree.column("result", width=100)
        
        # Pack
        scrollbar.config(command=self.activity_tree.yview)
        self.activity_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Double-click to view details
        self.activity_tree.bind('<Double-Button-1>', self._view_override_details)
    
    def _build_statistics_section(self):
        """Build override statistics section."""
        frame = ttk.LabelFrame(self, text="Override Statistics", padding="15")
        frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Stats grid
        stats_grid = ttk.Frame(frame)
        stats_grid.pack(fill=tk.X)
        
        # Define stats
        stats_items = [
            ("total_overrides", "Total Overrides:", "0"),
            ("overrides_today", "Overrides Today:", "0"),
            ("overrides_this_week", "Overrides This Week:", "0"),
            ("most_common_reason", "Most Common Reason:", "N/A")
        ]
        
        self.stat_labels = {}
        
        for idx, (key, label_text, default) in enumerate(stats_items):
            row = idx // 2
            col = (idx % 2) * 2
            
            # Label
            label = ttk.Label(
                stats_grid,
                text=label_text,
                font=("Helvetica", 11, "bold")
            )
            label.grid(row=row, column=col, sticky=tk.W, padx=(0, 10), pady=8)
            
            # Value
            value_label = ttk.Label(
                stats_grid,
                text=default,
                font=("Helvetica", 11),
                foreground="#1E293B"
            )
            value_label.grid(row=row, column=col+1, sticky=tk.W, padx=(0, 40), pady=8)
            
            self.stat_labels[key] = value_label
    
    # ==================== DATA LOADING ====================
    
    def refresh_data(self):
        """Refresh all data displays."""
        try:
            self._load_users()
            self._load_activity_log()
            self._load_statistics()
        except Exception as e:
            self.logger.error(f"Error refreshing data: {e}")
    
    def _load_users(self):
        """Load users with quality permissions."""
        if not self.role_manager:
            return
        
        try:
            # Clear existing items
            for item in self.users_tree.get_children():
                self.users_tree.delete(item)
            
            # Get all users
            users = self.role_manager.get_all_users_detailed()
            
            for user in users:
                username = user.get('username', 'N/A')
                role = user.get('role', 'OPERATOR')
                
                # Get quality level
                from multi_chamber_test.core.roles import get_user_quality_level
                quality_level = get_user_quality_level(username)
                
                quality_level_text = {
                    0: "None",
                    1: "Quality Controller",
                    2: "Full Admin"
                }.get(quality_level, "Unknown")
                
                # Get override count
                total_overrides = "0"
                last_override = "Never"
                
                if self.quality_override_system:
                    try:
                        user_id = user.get('id', username)
                        override_count = self.quality_override_system.get_user_override_count(user_id)
                        total_overrides = str(override_count)
                        
                        # Get last override date
                        overrides = self.quality_override_system.get_override_history(limit=1, user_id=user_id)
                        if overrides:
                            last_override = overrides[0].get('override_timestamp', 'N/A')
                    except:
                        pass
                
                # Insert row
                values = (username, role, quality_level_text, total_overrides, last_override)
                
                # Tag based on quality level
                tag = "quality" if quality_level > 0 else ""
                self.users_tree.insert("", tk.END, values=values, tags=(tag,))
            
            # Configure tags
            self.users_tree.tag_configure("quality", background="#E8F5E9")
            
        except Exception as e:
            self.logger.error(f"Error loading users: {e}")
    
    def _load_activity_log(self):
        """Load override activity log."""
        if not self.quality_override_system:
            return
        
        try:
            # Clear existing items
            for item in self.activity_tree.get_children():
                self.activity_tree.delete(item)
            
            # Get filter
            user_filter = self.filter_user_var.get().strip() or None
            
            # Load overrides
            overrides = self.quality_override_system.get_override_history(limit=200, user_id=user_filter)
            
            # Populate table
            for record in overrides:
                values = (
                    record.get('override_timestamp', 'N/A'),
                    record.get('barcode', 'N/A'),
                    record.get('override_username', 'N/A'),
                    record.get('reason', 'N/A'),
                    f"{record.get('expected_counter', 0):05d}" if record.get('expected_counter') else 'N/A',
                    f"{record.get('scanned_counter', 0):05d}" if record.get('scanned_counter') else 'N/A',
                    record.get('test_result', 'Pending') if record.get('test_result') else 'Pending'
                )
                self.activity_tree.insert("", tk.END, values=values)
            
        except Exception as e:
            self.logger.error(f"Error loading activity log: {e}")
    
    def _load_statistics(self):
        """Load override statistics."""
        if not self.quality_override_system:
            return
        
        try:
            stats = self.quality_override_system.get_override_statistics()
            
            self.stat_labels['total_overrides'].config(text=str(stats.get('total_overrides', 0)))
            self.stat_labels['overrides_today'].config(text=str(stats.get('overrides_last_day', 0)))
            self.stat_labels['overrides_this_week'].config(text=str(stats.get('overrides_last_week', 0)))
            
            # Most common reason
            top_reasons = stats.get('top_reasons', [])
            if top_reasons:
                most_common = top_reasons[0][0]  # (reason, count)
                self.stat_labels['most_common_reason'].config(text=most_common)
            else:
                self.stat_labels['most_common_reason'].config(text="N/A")
            
        except Exception as e:
            self.logger.error(f"Error loading statistics: {e}")
    
    # ==================== ACTIONS ====================
    
    def _view_user_details(self):
        """View detailed information for selected user."""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showinfo("No Selection", "Please select a user to view details")
            return
        
        item = self.users_tree.item(selection[0])
        username = item['values'][0]
        
        # Show user details dialog
        self._show_user_details_dialog(username)
    
    def _show_user_details_dialog(self, username: str):
        """Show dialog with user details."""
        dialog = tk.Toplevel(self)
        dialog.title(f"User Details - {username}")
        dialog.geometry("600x500")
        dialog.transient(self)
        dialog.grab_set()
        
        # Title
        ttk.Label(
            dialog,
            text=f"Quality Permissions for {username}",
            font=("Helvetica", 16, "bold")
        ).pack(pady=20)
        
        # Details frame
        details_frame = ttk.Frame(dialog, padding=20)
        details_frame.pack(fill=tk.BOTH, expand=True)
        
        # Get user info
        user = self.role_manager.get_user(username) if self.role_manager else {}
        
        # Display info
        info_items = [
            ("Username:", username),
            ("Role:", user.get('role', 'N/A')),
            ("ID Number:", user.get('id_number', 'N/A'))
        ]
        
        for label, value in info_items:
            row_frame = ttk.Frame(details_frame)
            row_frame.pack(fill=tk.X, pady=5)
            
            ttk.Label(row_frame, text=label, font=("Helvetica", 11, "bold")).pack(side=tk.LEFT)
            ttk.Label(row_frame, text=value, font=("Helvetica", 11")).pack(side=tk.LEFT, padx=(10, 0))
        
        # Permissions
        ttk.Label(
            details_frame,
            text="\nPermissions:",
            font=("Helvetica", 12, "bold")
        ).pack(anchor=tk.W, pady=(15, 5))
        
        # Check permissions
        try:
            from multi_chamber_test.core.roles import check_counter_override_permission, check_counter_reset_permission
            
            permissions = [
                ("Counter Override", check_counter_override_permission(username)),
                ("Counter Reset", check_counter_reset_permission(username)),
                ("Counter Configuration", self.role_manager.check_permission(username, 'counter_config')),
                ("View History", self.role_manager.check_permission(username, 'counter_history_view'))
            ]
            
            for perm_name, has_perm in permissions:
                perm_frame = ttk.Frame(details_frame)
                perm_frame.pack(fill=tk.X, pady=2)
                
                symbol = "✓" if has_perm else "✗"
                color = "#4CAF50" if has_perm else "#F44336"
                
                ttk.Label(
                    perm_frame,
                    text=f"{symbol} {perm_name}",
                    font=("Helvetica", 10),
                    foreground=color
                ).pack(side=tk.LEFT, padx=(20, 0))
        except:
            pass
        
        # Close button
        ttk.Button(dialog, text="Close", command=dialog.destroy, width=15).pack(pady=20)
    
    def _view_override_details(self, event):
        """View detailed information for selected override."""
        selection = self.activity_tree.selection()
        if not selection:
            return
        
        item = self.activity_tree.item(selection[0])
        values = item['values']
        
        # Show details
        details = f"""Override Details:

Date/Time: {values[0]}
Barcode: {values[1]}
Quality User: {values[2]}
Reason: {values[3]}
Expected Counter: {values[4]}
Scanned Counter: {values[5]}
Test Result: {values[6]}
"""
        messagebox.showinfo("Override Details", details)
    
    def _export_activity_report(self):
        """Export override activity report."""
        if not self.quality_override_system:
            return
        
        try:
            from tkinter import filedialog
            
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
                messagebox.showinfo("Success", f"Report exported to:\n{filepath}")
            else:
                messagebox.showerror("Error", "Failed to export report")
        except Exception as e:
            self.logger.error(f"Error exporting report: {e}")
            messagebox.showerror("Error", f"Failed to export: {str(e)}")
    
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
TO INTEGRATE INTO user_section.py:

1. Import this module at the top:
   from multi_chamber_test.ui.settings.quality_permissions_section import QualityPermissionsSection

2. In the UserSection class, add a new subsection for quality permissions.
   After the existing user management UI, add:
   
   # Quality Permissions Subsection
   quality_frame = ttk.LabelFrame(parent, text="Quality Permissions", padding="10")
   quality_frame.pack(fill=tk.BOTH, expand=True, pady=10)
   
   self.quality_section = QualityPermissionsSection(
       quality_frame,
       role_manager=self.role_manager,
       quality_override_system=None  # Will auto-initialize
   )
   self.quality_section.pack(fill=tk.BOTH, expand=True)

3. OPTIONAL: Add refresh callback when users are created/modified:
   
   def on_user_modified(self):
       if hasattr(self, 'quality_section'):
           self.quality_section.refresh_data()

That's it! Quality permissions management is now integrated.
"""

