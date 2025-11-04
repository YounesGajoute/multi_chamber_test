#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Enhanced General Settings Section for the Multi-Chamber Test application.

This module provides an improved GeneralSection class for configuring global
test settings such as test duration, mode selection, and login requirements.
Implements the observer pattern for settings synchronization.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import time
import datetime
import subprocess
import os
import platform
from typing import Callable, Optional, Dict, Any

from multi_chamber_test.config.constants import UI_COLORS, UI_FONTS, TIME_DEFAULTS
from multi_chamber_test.config.settings import SettingsManager
from multi_chamber_test.core.test_manager import TestManager
from multi_chamber_test.ui.keypad import show_numeric_keypad
from multi_chamber_test.ui.settings.base_section import BaseSection
from multi_chamber_test.utils.time_manager import get_time_manager


class GeneralSection(BaseSection):
    """
    General settings section for global application settings.
    
    This section allows configuration of:
    - Test mode (Manual/Reference/Sequential)
    - Test duration
    - System date and time
    - Login requirements
    
    Implements efficient UI updating and settings synchronization.
    """
    
    def __init__(self, parent, settings_manager: SettingsManager, test_manager: TestManager):
        """
        Initialize the GeneralSection.

        Args:
            parent: Parent widget
            settings_manager: Manages persistent settings
            test_manager: Manages test state and operations
        """
        # Store manager references
        self.settings_manager = settings_manager
        self.test_manager = test_manager
        self.settings_manager.register_observer(self.on_setting_changed)

        # State variables
        self.duration_var = tk.IntVar(value=settings_manager.get_test_duration())
        self.current_time_var = tk.StringVar()
        self.require_login_var = tk.BooleanVar(value=settings_manager.get_setting('require_login', False))
        self.session_timeout_var = tk.IntVar(value=settings_manager.get_setting('session_timeout', 600))
        self.test_mode_var = tk.StringVar(value=settings_manager.get_setting('test_mode', "reference"))
        self.unsaved_changes = {}

        # Initialize hours and minutes variables
        total_seconds = self.session_timeout_var.get()
        self.timeout_hours = tk.IntVar(value=total_seconds // 3600)
        self.timeout_minutes = tk.IntVar(value=(total_seconds % 3600) // 60)

        # Call base class initialization
        super().__init__(parent)
    
    def on_setting_changed(self, key: str, value: Any):
        """
        Handle settings changes from other components.
        
        Args:
            key: Setting key that changed
            value: New value
        """
        if key == 'test_duration':
            self.duration_var.set(value)
        elif key == 'test_mode':
            self.test_mode_var.set(value)
        elif key == 'require_login':
            self.require_login_var.set(value)
            # Show/hide timeout settings based on new value
            if hasattr(self, 'timeout_frame'):
                if value:
                    self.timeout_frame.pack(fill=tk.X, pady=10)
                else:
                    self.timeout_frame.pack_forget()
        elif key == 'session_timeout':
            self.session_timeout_var.set(value)
            self._update_hours_minutes_from_seconds()
        elif key == 'settings_reset':
            self.refresh_all()
    
    def create_widgets(self):
        """Create UI widgets for the general settings section."""
        
        # Section title with icon
        title_frame = ttk.Frame(self.content_frame, style='Content.TFrame')
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(
            title_frame,
            text="General Settings",
            style='ContentTitle.TLabel'
        ).pack(anchor=tk.W)
        
        # Create each settings card
        self.create_test_mode_card()
        self.create_test_duration_card()
        self.create_datetime_card()
        self.create_login_requirements_card()
        
        # Save/Reset buttons at bottom
        self.create_action_buttons()
        
        # Start time display updater
        self._update_time_display()
    
    def create_test_mode_card(self):
        """Create the test mode selection card with 3 modes."""
        # Create a styled card
        card, content = self.create_card(
            "Test Mode",
            "Select the test mode for the system."
        )
        
        # Test mode selection
        mode_frame = ttk.Frame(content, style='Card.TFrame')
        mode_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(
            mode_frame,
            text="Test Mode:",
            style='CardText.TLabel'
        ).pack(side=tk.LEFT)
        
        # Test mode radio buttons (3 modes)
        test_modes_frame = ttk.Frame(mode_frame, style='Card.TFrame')
        test_modes_frame.pack(side=tk.LEFT, padx=15)
        
        ttk.Radiobutton(
            test_modes_frame,
            text="Manual Mode",
            variable=self.test_mode_var,
            value="manual",
            command=self._on_test_mode_changed
        ).pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Radiobutton(
            test_modes_frame,
            text="Reference Mode",
            variable=self.test_mode_var,
            value="reference",
            command=self._on_test_mode_changed
        ).pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Radiobutton(
            test_modes_frame,
            text="Sequential Mode",
            variable=self.test_mode_var,
            value="sequential",
            command=self._on_test_mode_changed
        ).pack(side=tk.LEFT)
        
        # Description for each mode
        description_frame = ttk.Frame(content, style='Card.TFrame')
        description_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.mode_description = ttk.Label(
            description_frame,
            text="Select a test mode to see its description.",
            font=('Helvetica', 10, 'italic'),
            foreground=UI_COLORS.get('TEXT_SECONDARY', 'gray'),
            wraplength=600
        )
        self.mode_description.pack(anchor=tk.W, padx=15)
        
        # Sequential Mode Configuration (shown only when sequential is selected)
        self.sequential_config_frame = ttk.Frame(content, style='Card.TFrame')
        
        # Configuration Section
        config_label = ttk.Label(
            self.sequential_config_frame,
            text="Configuration",
            font=('Helvetica', 11, 'bold'),
            foreground=UI_COLORS.get('TEXT_PRIMARY', 'black')
        )
        config_label.pack(anchor=tk.W, pady=(10, 5), padx=15)
        
        # Enable/disable validation rules
        self.enforce_sequential_var = tk.BooleanVar(value=True)
        self.block_duplicates_var = tk.BooleanVar(value=True)
        self.auto_reset_var = tk.BooleanVar(value=True)
        
        validation_frame = ttk.Frame(self.sequential_config_frame, style='Card.TFrame')
        validation_frame.pack(fill=tk.X, padx=30, pady=5)
        
        ttk.Checkbutton(
            validation_frame,
            text="Enable sequence validation (+1 enforcement)",
            variable=self.enforce_sequential_var
        ).pack(anchor=tk.W, pady=2)
        
        ttk.Checkbutton(
            validation_frame,
            text="Block duplicate barcodes",
            variable=self.block_duplicates_var
        ).pack(anchor=tk.W, pady=2)
        
        ttk.Checkbutton(
            validation_frame,
            text="Auto-reset counter at 99999",
            variable=self.auto_reset_var
        ).pack(anchor=tk.W, pady=2)
        
        # Override limits
        override_frame = ttk.Frame(self.sequential_config_frame, style='Card.TFrame')
        override_frame.pack(fill=tk.X, padx=30, pady=10)
        
        ttk.Label(
            override_frame,
            text="Override limits:",
            font=('Helvetica', 10)
        ).grid(row=0, column=0, sticky=tk.W, pady=2)
        
        self.override_limit_var = tk.IntVar(value=5)
        override_spin = ttk.Spinbox(
            override_frame,
            from_=1,
            to=20,
            width=10,
            textvariable=self.override_limit_var
        )
        override_spin.grid(row=0, column=1, padx=10)
        
        ttk.Label(
            override_frame,
            text="overrides per hour",
            font=('Helvetica', 10)
        ).grid(row=0, column=2, sticky=tk.W)
        
        # Counter Status Section
        status_label = ttk.Label(
            self.sequential_config_frame,
            text="Counter Status",
            font=('Helvetica', 11, 'bold'),
            foreground=UI_COLORS.get('TEXT_PRIMARY', 'black')
        )
        status_label.pack(anchor=tk.W, pady=(15, 5), padx=15)
        
        status_info_frame = ttk.Frame(self.sequential_config_frame, style='Card.TFrame')
        status_info_frame.pack(fill=tk.X, padx=30, pady=5)
        
        # Current Counter
        counter_frame = ttk.Frame(status_info_frame, style='Card.TFrame')
        counter_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(
            counter_frame,
            text="Current Counter:",
            font=('Helvetica', 10, 'bold')
        ).pack(side=tk.LEFT)
        
        self.current_counter_label = ttk.Label(
            counter_frame,
            text="00000",
            font=('Helvetica', 10),
            foreground=UI_COLORS.get('PRIMARY', '#2196F3')
        )
        self.current_counter_label.pack(side=tk.LEFT, padx=10)
        
        # Last Reference
        reference_frame = ttk.Frame(status_info_frame, style='Card.TFrame')
        reference_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(
            reference_frame,
            text="Last Reference:",
            font=('Helvetica', 10, 'bold')
        ).pack(side=tk.LEFT)
        
        self.last_reference_label = ttk.Label(
            reference_frame,
            text="None",
            font=('Helvetica', 10),
            foreground=UI_COLORS.get('TEXT_SECONDARY', 'gray')
        )
        self.last_reference_label.pack(side=tk.LEFT, padx=10)
        
        # Refresh button
        refresh_btn = ttk.Button(
            self.sequential_config_frame,
            text="Refresh Status",
            command=self._refresh_counter_status
        )
        refresh_btn.pack(pady=10)
        
        # Update description and visibility based on initial mode
        self._update_mode_description()
        self._update_sequential_visibility()
    
    def _on_test_mode_changed(self):
        """
        Handle test mode change with UI updates.
        Tracks changes and updates the mode description.
        """
        # Update the description
        self._update_mode_description()
        
        # Update sequential mode configuration visibility
        self._update_sequential_visibility()
        
        # Track as an unsaved change if different from saved value
        saved_value = self.settings_manager.get_setting('test_mode', "reference")
        current_value = self.test_mode_var.get()
        
        if saved_value != current_value:
            self.unsaved_changes['test_mode'] = current_value
        elif 'test_mode' in self.unsaved_changes:
            del self.unsaved_changes['test_mode']
            
        # Update save button state
        self._update_save_button()
    
    def _create_legacy_test_mode_card(self, content):
        """Legacy 2-mode system fallback (Manual + Reference only)."""
        # Test mode selection
        mode_frame = ttk.Frame(content, style='Card.TFrame')
        mode_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(
            mode_frame,
            text="Test Mode:",
            style='CardText.TLabel'
        ).pack(side=tk.LEFT)
        
        # Test mode radio buttons
        test_modes_frame = ttk.Frame(mode_frame, style='Card.TFrame')
        test_modes_frame.pack(side=tk.LEFT, padx=15)
        
        ttk.Radiobutton(
            test_modes_frame,
            text="Manual Test",
            variable=self.test_mode_var,
            value="manual",
            command=self._on_test_mode_changed
        ).pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Radiobutton(
            test_modes_frame,
            text="Reference Test",
            variable=self.test_mode_var,
            value="reference",
            command=self._on_test_mode_changed
        ).pack(side=tk.LEFT)
        
        # Description for each mode
        description_frame = ttk.Frame(content, style='Card.TFrame')
        description_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.mode_description = ttk.Label(
            description_frame,
            text="In Reference mode, a barcode must be scanned to load test parameters.",
            font=('Helvetica', 10, 'italic'),
            foreground=UI_COLORS.get('TEXT_SECONDARY', 'gray'),
            wraplength=600
        )
        self.mode_description.pack(anchor=tk.W, padx=15)
        
        # Update description based on initial mode
        self._update_mode_description()
    
    def _update_mode_description(self):
        """Update the mode description based on the selected mode."""
        mode = self.test_mode_var.get()
        
        if mode == "manual":
            self.mode_description.config(
                text="Manual mode: Test parameters are set directly from thechamber settings."
            )
        elif mode == "reference":
            self.mode_description.config(
                text="Reference mode: Barcode scanning from a reference."
            )
        elif mode == "sequential":
            self.mode_description.config(
                text="Sequential mode: Barcode scanning with counter validation."
            )
        else:
            self.mode_description.config(
                text="Select a test mode to see its description."
            )
    
    def _update_sequential_visibility(self):
        """Show/hide Sequential Mode configuration based on selected mode."""
        mode = self.test_mode_var.get()
        
        if mode == "sequential":
            # Show sequential configuration and status
            self.sequential_config_frame.pack(fill=tk.X, pady=(10, 0))
            # Refresh counter status when showing
            self._refresh_counter_status()
        else:
            # Hide sequential configuration
            self.sequential_config_frame.pack_forget()
    
    def _refresh_counter_status(self):
        """Refresh the counter status display."""
        try:
            # Try to load counter manager
            from multi_chamber_test.core.global_counter_manager import GlobalCounterManager
            counter_manager = GlobalCounterManager()
            
            # Get counter state
            state = counter_manager.get_counter_state()
            
            if state:
                # Update current counter
                counter_value = state.get('current_counter', 0)
                self.current_counter_label.config(
                    text=f"{counter_value:05d}",
                    foreground=UI_COLORS.get('PRIMARY', '#2196F3')
                )
                
                # Update last reference
                last_ref = state.get('last_reference_id', 'None')
                self.last_reference_label.config(
                    text=last_ref if last_ref else 'None',
                    foreground=UI_COLORS.get('TEXT_SECONDARY', 'gray') if not last_ref else UI_COLORS.get('TEXT_PRIMARY', 'black')
                )
            else:
                # No state available
                self.current_counter_label.config(text="00000")
                self.last_reference_label.config(text="None")
                
        except Exception as e:
            # Counter system not available
            self.current_counter_label.config(
                text="N/A",
                foreground=UI_COLORS.get('ERROR', '#F44336')
            )
            self.last_reference_label.config(
                text="System not available",
                foreground=UI_COLORS.get('ERROR', '#F44336')
            )
            self.logger.warning(f"Could not refresh counter status: {e}")
    
    def create_test_duration_card(self):
        """Create the test duration settings card."""
        # Create a styled card
        card, content = self.create_card(
            "Test Duration",
            "Set the duration for running a test."
        )
        
        # Test duration setting
        self.create_editor_row(
            content,
            "Test Duration:",
            self.duration_var,
            self._edit_test_duration,
            "seconds"
        )
        
        # Track variable changes to detect unsaved changes
        self.duration_var.trace_add("write", self._on_duration_changed)
    
    def _on_duration_changed(self, *args):
        """
        Handle changes to the duration value.
        Tracks unsaved changes.
        """
        # Track as an unsaved change if different from saved value
        saved_value = self.settings_manager.get_test_duration()
        current_value = self.duration_var.get()
        
        if saved_value != current_value:
            self.unsaved_changes['test_duration'] = current_value
        elif 'test_duration' in self.unsaved_changes:
            del self.unsaved_changes['test_duration']
            
        # Update save button state
        self._update_save_button()
    
    def _edit_test_duration(self):
        """Show keypad for editing test duration."""
        def on_duration_set(value):
            # Update variable - trace will handle UI updates
            try:
                self.duration_var.set(int(value))
            except (ValueError, TypeError):
                pass
        
        # Show numeric keypad with appropriate limits
        show_numeric_keypad(
            self.parent,
            self.duration_var,
            "Test Duration",
            min_value=1,
            max_value=600,  # 10 minutes max
            decimal_places=0,
            callback=on_duration_set
        )
    
    def create_datetime_card(self):
        """Create the date & time settings card."""
        # Create a styled card
        card, content = self.create_card(
            "System Date & Time",
            "View and set the system date and time."
        )
        
        # Current date & time display
        time_frame = ttk.Frame(content, style='Card.TFrame')
        time_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(
            time_frame,
            text="Current System Time:",
            font=UI_FONTS['LABEL'],
            background='#FFFFFF'
        ).pack(side=tk.LEFT)
        
        # Current time display
        self.time_display = ttk.Label(
            time_frame,
            textvariable=self.current_time_var,
            font=UI_FONTS['VALUE'],
            foreground=UI_COLORS['PRIMARY'],
            background='#FFFFFF'
        )
        self.time_display.pack(side=tk.LEFT, padx=15)
        
        # Set date & time button
        set_time_button = ttk.Button(
            time_frame,
            text="Set Date & Time",
            command=self._show_datetime_dialog,
            style='Settings.TButton',
            width=18,
            padding=10
        )
        set_time_button.pack(side=tk.RIGHT)
    
    def _update_time_display(self):
        """
        Update the time display with efficient refresh to minimize UI updates.
        Format: YYYY-MM-DD HH:MM
        """
        try:
            # Get current time
            now = datetime.datetime.now()
            formatted_time = now.strftime("%Y-%m-%d %H:%M")
            
            # Only update if it's changed (minute changed)
            if self.current_time_var.get() != formatted_time:
                self.current_time_var.set(formatted_time)
            
            # Schedule next update every 10 seconds to catch minute changes promptly
            timer_id = self.parent.after(10000, self._update_time_display)
            self._register_timer(timer_id)
            
        except Exception as e:
            # Log error and try again later
            self.logger.error(f"Error updating time display: {e}")
            timer_id = self.parent.after(10000, self._update_time_display)
            self._register_timer(timer_id)
    
    def _show_datetime_dialog(self):
        """Show a dialog to set the system date and time with accessible controls."""
        # Create a top-level dialog
        dialog = tk.Toplevel(self.parent)
        dialog.title("Set System Date & Time")
        dialog.transient(self.parent)
        dialog.grab_set()
        
        # Make dialog modal
        dialog.focus_set()
        
        # Center the dialog - optimized size for better accessibility
        # Analysis: Content needs ~410px vertical (padding=30, date_section=~150, 
        # time_section=~130, button_frame=~60) and 450px horizontal for proper spacing
        dialog_width = 450
        dialog_height = 530
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() - dialog_width) // 2
        y = self.parent.winfo_rooty() + (self.parent.winfo_height() - dialog_height) // 2
        dialog.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        
        # Get current date and time
        now = datetime.datetime.now()
        
        # Create variables for the date and time parts (no seconds)
        year_var = tk.IntVar(value=now.year)
        month_var = tk.IntVar(value=now.month)
        day_var = tk.IntVar(value=now.day)
        hour_var = tk.IntVar(value=now.hour)
        minute_var = tk.IntVar(value=now.minute)
        
        # Helper function to create accessible value control
        def create_value_control(parent, label, var, min_val, max_val, width=4):
            """Create a value control with up/down buttons."""
            container = ttk.Frame(parent, style='Card.TFrame')
            container.pack(side=tk.LEFT, padx=4)
            
            # Label
            ttk.Label(
                container,
                text=label,
                font=('Helvetica', 9),
                background='#FFFFFF'
            ).pack()
            
            # Control frame
            control_frame = ttk.Frame(container, style='Card.TFrame')
            control_frame.pack()
            
            # Up button
            up_btn = ttk.Button(
                control_frame,
                text="▲",
                width=5,
                command=lambda: self._increment_value(var, min_val, max_val)
            )
            up_btn.grid(row=0, column=0, sticky='ew', pady=1)
            
            # Value display
            value_label = ttk.Label(
                control_frame,
                textvariable=var,
                font=('Helvetica', 20, 'bold'),
                foreground=UI_COLORS.get('PRIMARY', '#00A7E1'),
                background='#FFFFFF',
                width=width,
                anchor='center',
                relief='solid',
                borderwidth=2
            )
            value_label.grid(row=1, column=0, sticky='ew', pady=1)
            
            # Down button
            down_btn = ttk.Button(
                control_frame,
                text="▼",
                width=5,
                command=lambda: self._decrement_value(var, min_val, max_val)
            )
            down_btn.grid(row=2, column=0, sticky='ew', pady=1)
            
            return container
        
        # Create the form inside the dialog
        content_frame = ttk.Frame(dialog, style='Card.TFrame', padding=15)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # No title - removed per user request
        
        # Date section
        date_section = ttk.Frame(content_frame, style='Card.TFrame')
        date_section.pack(fill=tk.X, pady=7)
        
        ttk.Label(
            date_section,
            text="Date:",
            font=UI_FONTS['LABEL'],
            background='#FFFFFF'
        ).pack(anchor=tk.W, pady=(0, 7))
        
        # Date controls with large buttons
        date_controls = ttk.Frame(date_section, style='Card.TFrame')
        date_controls.pack()
        
        create_value_control(date_controls, "Year", year_var, 2000, 2100, width=6)
        
        ttk.Label(
            date_controls,
            text="-",
            font=('Helvetica', 20),
            background='#FFFFFF'
        ).pack(side=tk.LEFT, padx=4)
        
        create_value_control(date_controls, "Month", month_var, 1, 12, width=4)
        
        ttk.Label(
            date_controls,
            text="-",
            font=('Helvetica', 20),
            background='#FFFFFF'
        ).pack(side=tk.LEFT, padx=4)
        
        create_value_control(date_controls, "Day", day_var, 1, 31, width=4)
        
        # Time section
        time_section = ttk.Frame(content_frame, style='Card.TFrame')
        time_section.pack(fill=tk.X, pady=7)
        
        ttk.Label(
            time_section,
            text="Time:",
            font=UI_FONTS['LABEL'],
            background='#FFFFFF'
        ).pack(anchor=tk.W, pady=(0, 7))
        
        # Time controls with large buttons
        time_controls = ttk.Frame(time_section, style='Card.TFrame')
        time_controls.pack()
        
        create_value_control(time_controls, "Hour", hour_var, 0, 23, width=4)
        
        ttk.Label(
            time_controls,
            text=":",
            font=('Helvetica', 20),
            background='#FFFFFF'
        ).pack(side=tk.LEFT, padx=4)
        
        create_value_control(time_controls, "Minute", minute_var, 0, 59, width=4)
        
        # Button frame
        button_frame = ttk.Frame(content_frame, style='Card.TFrame')
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # Cancel button
        ttk.Button(
            button_frame,
            text="Cancel",
            command=dialog.destroy,
            width=12,
            padding=10
        ).pack(side=tk.LEFT)
        
        # Set time button
        ttk.Button(
            button_frame,
            text="Set Time",
            command=lambda: self._set_system_time(
                year_var.get(),
                month_var.get(),
                day_var.get(),
                hour_var.get(),
                minute_var.get(),
                0,  # Seconds set to 0
                dialog
            ),
            style='Settings.TButton',
            width=12,
            padding=10
        ).pack(side=tk.RIGHT)
    
    def _increment_value(self, var, min_val, max_val):
        """Increment a value with wrapping."""
        current = var.get()
        if current >= max_val:
            var.set(min_val)
        else:
            var.set(current + 1)
    
    def _decrement_value(self, var, min_val, max_val):
        """Decrement a value with wrapping."""
        current = var.get()
        if current <= min_val:
            var.set(max_val)
        else:
            var.set(current - 1)
    
    def _set_system_time(self, year, month, day, hour, minute, second, dialog):
        """
        Set the system time and RTC with improved error handling and security.
        
        Uses the TimeManager utility which automatically handles:
        - System time setting
        - RTC synchronization
        - Multiple fallback methods
        - Comprehensive error handling
        
        Args:
            year, month, day, hour, minute, second: Date and time components
            dialog: Dialog to close when done
        """
        try:
            # Get the TimeManager instance
            time_manager = get_time_manager()
            
            # Close dialog immediately to show we're processing
            dialog.destroy()
            
            # Show a processing message
            processing_msg = messagebox.showinfo(
                "Setting Time",
                "Setting system time and RTC...\nPlease wait.",
                parent=self.parent
            )
            
            # Set the time using TimeManager
            success, message, details = time_manager.set_time(
                year, month, day, hour, minute, second
            )
            
            # Log the result
            if success:
                self.logger.info(f"Time set successfully: {message}")
                self.logger.info(f"Details: {details}")
            else:
                self.logger.error(f"Time set failed: {message}")
                self.logger.error(f"Details: {details}")
            
            # Prepare detailed feedback message
            if success:
                # Build success message with details
                feedback_parts = ["✅ System time updated successfully"]
                
                # Check if RTC was updated
                if details.get('rtc_updated', False):
                    feedback_parts.append("✅ RTC synchronized")
                    feedback_parts.append("✅ Time will persist after reboot")
                else:
                    feedback_parts.append("⚠️ RTC status unknown")
                
                # Mention fallback if used
                if details.get('used_fallback', False):
                    method = details.get('fallback_method', 'unknown')
                    feedback_parts.append(f"\n(Used fallback method: {method})")
                
                feedback_msg = "\n".join(feedback_parts)
                
                messagebox.showinfo(
                    "Success",
                    feedback_msg,
                    parent=self.parent
                )
                
                # Force update the time display
                self._update_time_display()
            else:
                # Build error message with details
                error_info = []
                error_info.append("Failed to update system time.")
                error_info.append(f"\nReason: {message}")
                
                # Add method information if available
                if 'attempted_methods' in details:
                    methods = ", ".join(details['attempted_methods'])
                    error_info.append(f"\nAttempted methods: {methods}")
                
                # Add specific error if available
                if 'stderr' in details:
                    error_info.append(f"\nError: {details['stderr']}")
                
                # Add suggestion
                error_info.append("\n\nPlease check:")
                error_info.append("• System permissions (sudo configuration)")
                error_info.append("• System logs for more details")
                
                messagebox.showerror(
                    "Time Setting Failed",
                    "".join(error_info),
                    parent=self.parent
                )
        
        except Exception as e:
            self.logger.error(f"Exception in _set_system_time: {e}")
            try:
                dialog.destroy()
            except:
                pass  # Dialog might already be destroyed
            
            messagebox.showerror(
                "Error",
                f"An unexpected error occurred:\n{str(e)}\n\n"
                "Please check the logs for more information.",
                parent=self.parent
            )
    
    def create_login_requirements_card(self):
        """Create the login requirements settings card with hours and minutes display."""
        # Enlarge the checkbox via its style
        style = ttk.Style()
        style.configure(
            'Card.TCheckbutton',
            indicatorpadding=20,   # much larger check-square region
            padding=(20, 10)       # extra space around text & indicator
        )
    
        # Create a styled card
        card, content = self.create_card(
            "Login Policy",
            "Configure login requirements and session timeout."
        )
    
        # Require login checkbox
        login_frame = ttk.Frame(content, style='Card.TFrame')
        login_frame.pack(fill=tk.X, pady=10)
    
        require_login_cb = ttk.Checkbutton(
            login_frame,
            text="Require Login on Application Start",
            variable=self.require_login_var,
            command=self._on_require_login_changed,
            style='Card.TCheckbutton'
        )
        require_login_cb.pack(anchor=tk.W)
    
        # Session timeout in hours and minutes
        self.timeout_frame = ttk.Frame(content, style='Card.TFrame')
        self.timeout_frame.pack(fill=tk.X, pady=10)
    
        ttk.Label(
            self.timeout_frame,
            text="Session Timeout:",
            font=UI_FONTS.get('LABEL', ('Helvetica', 12))
        ).pack(side=tk.LEFT)
    
        # Hours and minutes display
        time_display_frame = ttk.Frame(self.timeout_frame)
        time_display_frame.pack(side=tk.LEFT, padx=(10, 0))
    
        # Hours display
        hours_frame = ttk.Frame(time_display_frame)
        hours_frame.pack(side=tk.LEFT)
    
        hours_value = ttk.Label(
            hours_frame,
            textvariable=self.timeout_hours,
            font=UI_FONTS.get('VALUE', ('Helvetica', 12, 'bold')),
            foreground=UI_COLORS.get('PRIMARY', 'blue')
        )
        hours_value.pack(side=tk.LEFT)
    
        ttk.Label(
            hours_frame,
            text=" hours",
            font=UI_FONTS.get('LABEL', ('Helvetica', 12))
        ).pack(side=tk.LEFT)
    
        # Minutes display
        minutes_frame = ttk.Frame(time_display_frame)
        minutes_frame.pack(side=tk.LEFT, padx=(10, 0))
    
        minutes_value = ttk.Label(
            minutes_frame,
            textvariable=self.timeout_minutes,
            font=UI_FONTS.get('VALUE', ('Helvetica', 12, 'bold')),
            foreground=UI_COLORS.get('PRIMARY', 'blue')
        )
        minutes_value.pack(side=tk.LEFT)
    
        ttk.Label(
            minutes_frame,
            text=" minutes",
            font=UI_FONTS.get('LABEL', ('Helvetica', 12))
        ).pack(side=tk.LEFT)
    
        # Edit hours and minutes buttons
        edit_frame = ttk.Frame(self.timeout_frame)
        edit_frame.pack(side=tk.LEFT, padx=(20, 0))
    
        ttk.Button(
            edit_frame,
            text="Edit Hours",
            command=self._edit_timeout_hours,
            width=12,
            padding=10
        ).pack(side=tk.LEFT, padx=(0, 5))
    
        ttk.Button(
            edit_frame,
            text="Edit Minutes",
            command=self._edit_timeout_minutes,
            width=12,
            padding=10
        ).pack(side=tk.LEFT)
    
        # Only show the timeout controls if login is required
        if not self.require_login_var.get():
            self.timeout_frame.pack_forget()
    
    def _on_require_login_changed(self):
        """
        Handle change to the require login checkbox.
        Shows/hides the session timeout and tracks the change.
        """
        # Show/hide timeout setting based on checkbox state
        if self.require_login_var.get():
            self.timeout_frame.pack(fill=tk.X, pady=10)
        else:
            self.timeout_frame.pack_forget()
        
        # Track as an unsaved change
        saved_value = self.settings_manager.get_setting('require_login', False)
        current_value = self.require_login_var.get()
        
        if saved_value != current_value:
            self.unsaved_changes['require_login'] = current_value
        elif 'require_login' in self.unsaved_changes:
            del self.unsaved_changes['require_login']
            
        # Update save button state
        self._update_save_button()
    
    def _update_hours_minutes_from_seconds(self):
        """Update the hours and minutes variables from session_timeout seconds."""
        total_seconds = self.session_timeout_var.get()
        self.timeout_hours.set(total_seconds // 3600)
        self.timeout_minutes.set((total_seconds % 3600) // 60)
    
    def _update_seconds_from_hours_minutes(self):
        """Update session_timeout seconds from hours and minutes variables."""
        hours = self.timeout_hours.get()
        minutes = self.timeout_minutes.get()
        
        total_seconds = (hours * 3600) + (minutes * 60)
        self.session_timeout_var.set(total_seconds)
        
        # Track as an unsaved change
        saved_value = self.settings_manager.get_setting('session_timeout', 600)
        if saved_value != total_seconds:
            self.unsaved_changes['session_timeout'] = total_seconds
        elif 'session_timeout' in self.unsaved_changes:
            del self.unsaved_changes['session_timeout']
            
        # Update save button state
        self._update_save_button()
    
    def _edit_timeout_hours(self):
        """Show keypad to edit timeout hours."""
        def on_hours_set(value):
            try:
                hours = int(value)
                if hours >= 0:
                    self.timeout_hours.set(hours)
                    self._update_seconds_from_hours_minutes()
            except (ValueError, TypeError):
                pass
        
        # Show numeric keypad for hours
        show_numeric_keypad(
            self.parent,
            self.timeout_hours,
            "Session Timeout Hours",
            min_value=0,
            max_value=24,  # Max 24 hours
            decimal_places=0,
            callback=on_hours_set
        )
    
    def _edit_timeout_minutes(self):
        """Show keypad to edit timeout minutes."""
        def on_minutes_set(value):
            try:
                minutes = int(value)
                if 0 <= minutes < 60:
                    self.timeout_minutes.set(minutes)
                    self._update_seconds_from_hours_minutes()
            except (ValueError, TypeError):
                pass
        
        # Show numeric keypad for minutes
        show_numeric_keypad(
            self.parent,
            self.timeout_minutes,
            "Session Timeout Minutes",
            min_value=0,
            max_value=59,  # 0-59 minutes
            decimal_places=0,
            callback=on_minutes_set
        )
    
    def create_action_buttons(self):
        """Create save and reset buttons at the bottom of the section."""
        # Button container
        button_frame = ttk.Frame(self.content_frame, style='Content.TFrame')
        button_frame.pack(fill=tk.X, pady=20)
        
        # Save button - initially disabled until changes are made
        self.save_button = ttk.Button(
            button_frame,
            text="Save Changes",
            command=self._save_changes,
            style='Settings.TButton',
            state='disabled',
            width=18,
            padding=10
        )
        self.save_button.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Reset button - initially disabled until changes are made
        self.reset_button = ttk.Button(
            button_frame,
            text="Reset",
            command=self._reset_changes,
            state='disabled',
            width=12,
            padding=10
        )
        self.reset_button.pack(side=tk.RIGHT)
    
    def _update_save_button(self):
        """Update the state of save/reset buttons based on whether there are unsaved changes."""
        if self.unsaved_changes:
            self.save_button.config(state='normal')
            self.reset_button.config(state='normal')
        else:
            self.save_button.config(state='disabled')
            self.reset_button.config(state='disabled')
    
    def _save_changes(self):
        """Save all changes to settings."""
        try:
            # Handle each type of setting
            for key, value in self.unsaved_changes.items():
                if key == 'test_duration':
                    self.settings_manager.set_test_duration(value)
                    # Also update test manager
                    self.test_manager.set_test_duration(value)
                elif key == 'test_mode':
                    # Save test mode setting
                    self.settings_manager.set_setting(key, value)
                    # For reference mode, don't update test manager until reference is loaded
                    # For manual mode, update test manager immediately
                    if value == "manual":
                        self.test_manager.set_test_mode(value)
                    else:  # reference mode
                        # Clear any existing reference in test manager
                        # The reference will be loaded when user scans barcode in main tab
                        self.test_manager.set_test_mode("manual")  # Reset to manual temporarily
                else:
                    # For other generic settings
                    self.settings_manager.set_setting(key, value)
            
            # Save settings to disk
            self.settings_manager.save_settings()
            
            # Clear unsaved changes list
            self.unsaved_changes.clear()
            
            # Update button states
            self._update_save_button()
            
            # Show success message
            self.show_feedback("Settings saved successfully", duration=3000)
            
        except Exception as e:
            self.logger.error(f"Error saving settings: {e}")
            self.show_feedback(f"Failed to save settings: {e}", is_error=True)
    
    def _reset_changes(self):
        """Reset all changes to last saved values."""
        if not self.unsaved_changes:
            return
            
        # Ask for confirmation
        if not self.show_confirmation("Confirm Reset", "Discard all unsaved changes?"):
            return
            
        # Reset each changed setting
        try:
            # Reset test mode
            if 'test_mode' in self.unsaved_changes:
                self.test_mode_var.set(self.settings_manager.get_setting('test_mode', "reference"))
                self._update_mode_description()
            
            # Reset test duration
            if 'test_duration' in self.unsaved_changes:
                self.duration_var.set(self.settings_manager.get_test_duration())
            
            # Reset login requirement
            if 'require_login' in self.unsaved_changes:
                self.require_login_var.set(self.settings_manager.get_setting('require_login', False))
                
                # Update UI to reflect login state
                if self.require_login_var.get():
                    self.timeout_frame.pack(fill=tk.X, pady=10)
                else:
                    self.timeout_frame.pack_forget()
            
            # Reset session timeout
            if 'session_timeout' in self.unsaved_changes:
                self.session_timeout_var.set(self.settings_manager.get_setting('session_timeout', 600))
                self._update_hours_minutes_from_seconds()
            
            # Clear unsaved changes
            self.unsaved_changes.clear()
            
            # Update button states
            self._update_save_button()
            
            # Show success message
            self.show_feedback("Changes reset successfully", duration=3000)
        
        except Exception as e:
            self.logger.error(f"Error resetting settings: {e}")
            self.show_feedback(f"Failed to reset settings: {e}", is_error=True)
    
    def refresh_all(self):
        """
        Refresh all UI components to reflect current settings.
        Called when the section is shown or needs full refresh.
        """
        # Update test mode
        self.test_mode_var.set(self.settings_manager.get_setting('test_mode', "reference"))
        self._update_mode_description()
        
        # Update test duration
        self.duration_var.set(self.settings_manager.get_test_duration())
        
        # Update login requirements
        self.require_login_var.set(self.settings_manager.get_setting('require_login', False))
        self.session_timeout_var.set(self.settings_manager.get_setting('session_timeout', 600))
        self._update_hours_minutes_from_seconds()
        
        # Show/hide timeout setting based on require login state
        if self.require_login_var.get():
            self.timeout_frame.pack(fill=tk.X, pady=10)
        else:
            self.timeout_frame.pack_forget()
        
        # Clear unsaved changes
        self.unsaved_changes.clear()
        
        # Update button states
        self._update_save_button()
    
    def on_selected(self):
        """Called when this section is selected or settings tab is selected."""
        # Call base class implementation first for common handling
        super().on_selected()
        
        # Ensure time display is active
        self._update_time_display()
    
    def on_deselected(self):
        """Called when this section is deselected or settings tab is deselected."""
        # Check for unsaved changes
        if self.unsaved_changes:
            response = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Do you want to save them before leaving?",
                icon=messagebox.WARNING
            )
            
            if response is None:  # Cancel
                return False  # Prevent navigation
            elif response:  # Yes
                self._save_changes()
            # else: No - discard changes
        
        return super().on_deselected()
    
    def cleanup(self):
        """Perform any cleanup operations before app shutdown."""
        # Unregister observer
        try:
            self.settings_manager.unregister_observer(self.on_setting_changed)
        except Exception:
            pass
        
        # Cancel time display timer
        for timer_id in list(self._timer_ids):
            try:
                self.parent.after_cancel(timer_id)
            except:
                pass
        
        # Call base class cleanup
        super().cleanup()