#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
MainTab Counter Integration Helper

This module provides helper functions to integrate the counter validation
system into the MainTab UI without completely rewriting the existing code.

To integrate into tab_main.py:
1. Import this module
2. Replace handle_barcode_scan() with handle_barcode_scan_with_counter()
3. Add counter status display to UI

Author: Younes Gajoute (Techma)  
Date: October 2025
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from typing import Dict, Any, Optional, Tuple


def handle_barcode_scan_with_counter(main_tab_instance, event=None):
    """
    Enhanced barcode scan handler with counter validation.
    
    This replaces the original handle_barcode_scan() method in MainTab.
    
    Args:
        main_tab_instance: The MainTab instance (self)
        event: Optional event parameter
    """
    logger = logging.getLogger('MainTab.Counter')
    
    # Get barcode
    barcode = main_tab_instance.barcode_var.get().strip()
    if not barcode:
        logger.warning("Empty barcode scanned")
        return
    
    # Get current user info
    try:
        from multi_chamber_test.core.roles import get_role_manager
        role_manager = get_role_manager()
        user_id = role_manager.current_user_id if hasattr(role_manager, 'current_user_id') else role_manager.current_user
        username = role_manager.current_user
    except:
        user_id = "unknown"
        username = "unknown"
    
    # Validate barcode with counter system
    validation_result = main_tab_instance.test_manager.validate_barcode(barcode, user_id, username)
    
    if validation_result['valid']:
        # Validation successful - load reference
        _load_reference_after_validation(main_tab_instance, validation_result)
    else:
        # Validation failed - handle error
        _handle_validation_error(main_tab_instance, validation_result, barcode, user_id, username)


def _load_reference_after_validation(main_tab_instance, validation_result: Dict[str, Any]):
    """Load reference after successful barcode validation."""
    logger = logging.getLogger('MainTab.Counter')
    
    barcode = validation_result['barcode']
    reference_id = validation_result.get('reference_id')
    counter_value = validation_result.get('counter_value')
    
    # Set test mode with barcode
    success = main_tab_instance.test_manager.set_test_mode("reference", reference=reference_id, barcode=barcode)
    
    if success:
        # Store counter info
        main_tab_instance.test_manager.current_barcode = barcode
        main_tab_instance.test_manager.current_counter = counter_value
        
        # Update UI
        main_tab_instance.current_reference.set(f"Current: {reference_id}")
        main_tab_instance.barcode_var.set("")
        
        # Show success with counter info
        override_indicator = " [OVERRIDE]" if validation_result.get('override_applied') else ""
        status_msg = f"✓ Barcode {barcode} validated{override_indicator}"
        
        main_tab_instance.update_status("IDLE", status_msg)
        
        # Update counter status display
        _update_counter_status_display(main_tab_instance, counter_value, reference_id)
        
        # Update all UI elements
        main_tab_instance.update_all()
        
        logger.info(f"Barcode validated and reference loaded: {barcode}")
    else:
        # Reference not found in database
        main_tab_instance.barcode_var.set("")
        main_tab_instance.update_status("ERROR", f"Reference {reference_id} not found in database")


def _handle_validation_error(main_tab_instance, validation_result: Dict[str, Any], 
                             barcode: str, user_id: str, username: str):
    """Handle barcode validation errors."""
    logger = logging.getLogger('MainTab.Counter')
    
    error_type = validation_result.get('error_type')
    error_message = validation_result.get('message', 'Validation failed')
    
    # Clear barcode field
    main_tab_instance.barcode_var.set("")
    
    # Show error
    main_tab_instance.update_status("ERROR", f"❌ {error_message}")
    
    # Check if user can override (only for sequence errors)
    can_override = False
    if error_type == 'sequence_error':
        try:
            from multi_chamber_test.core.roles import check_counter_override_permission
            can_override = check_counter_override_permission()
        except:
            can_override = False
    
    # If user can override, show override option
    if can_override:
        _show_override_option(main_tab_instance, validation_result, barcode, user_id, username)
    else:
        # Show detailed error message
        _show_validation_error_dialog(main_tab_instance, validation_result)


def _show_override_option(main_tab_instance, validation_result: Dict[str, Any],
                          barcode: str, operator_user_id: str, operator_username: str):
    """Show override option for quality personnel."""
    logger = logging.getLogger('MainTab.Counter')
    
    # Create error info for override dialog
    error_info = {
        'barcode': validation_result.get('barcode', barcode),
        'error_type': validation_result.get('error_type'),
        'error_message': validation_result.get('message'),
        'expected_counter': validation_result.get('expected_counter'),
        'scanned_counter': validation_result.get('counter_value'),
        'previous_scan': validation_result.get('previous_scan')
    }
    
    # Show override dialog
    try:
        from multi_chamber_test.ui.quality_override_dialog import show_override_dialog
        from multi_chamber_test.core.roles import get_role_manager
        
        role_manager = get_role_manager()
        
        # Create authenticate callback
        def authenticate_callback(username, password):
            user_id = role_manager.authenticate(username, password)
            if user_id:
                # Check override permission
                from multi_chamber_test.core.roles import check_counter_override_permission
                if check_counter_override_permission(username):
                    return (True, "Authentication successful")
                else:
                    return (False, "User does not have override permission")
            else:
                return (False, "Invalid username or password")
        
        # Get quality override system
        quality_override_system = None
        if hasattr(main_tab_instance.test_manager, 'quality_override_system'):
            quality_override_system = main_tab_instance.test_manager.quality_override_system
        else:
            try:
                from multi_chamber_test.core.quality_override_system import QualityOverrideSystem
                quality_override_system = QualityOverrideSystem()
            except:
                pass
        
        # Show dialog
        override_result = show_override_dialog(
            parent=main_tab_instance.main_frame,
            error_info=error_info,
            authenticate_callback=authenticate_callback,
            quality_override_system=quality_override_system
        )
        
        if override_result and override_result.get('authenticated'):
            # Override authorized - apply it
            _apply_override(
                main_tab_instance,
                barcode,
                operator_user_id,
                operator_username,
                override_result['user_id'],
                override_result['username'],
                override_result['reason'],
                override_result.get('comment')
            )
        
    except Exception as e:
        logger.error(f"Error showing override dialog: {e}")
        messagebox.showerror("Error", f"Failed to show override dialog: {str(e)}")


def _apply_override(main_tab_instance, barcode: str, operator_user_id: str, operator_username: str,
                   quality_user_id: str, quality_username: str, reason: str, comment: str = None):
    """Apply quality override and load reference."""
    logger = logging.getLogger('MainTab.Counter')
    
    try:
        # Apply override through test manager
        override_result = main_tab_instance.test_manager.apply_override(
            barcode=barcode,
            operator_user_id=operator_user_id,
            operator_username=operator_username,
            quality_user_id=quality_user_id,
            quality_username=quality_username,
            reason=reason,
            comment=comment
        )
        
        if override_result.get('valid'):
            # Override successful - load reference
            _load_reference_after_validation(main_tab_instance, override_result)
            
            logger.warning(f"Override applied by {quality_username} for barcode {barcode}: {reason}")
        else:
            # Override failed
            messagebox.showerror(
                "Override Failed",
                override_result.get('message', 'Failed to apply override')
            )
    except Exception as e:
        logger.error(f"Error applying override: {e}")
        messagebox.showerror("Error", f"Failed to apply override: {str(e)}")


def _show_validation_error_dialog(main_tab_instance, validation_result: Dict[str, Any]):
    """Show detailed validation error dialog to operator."""
    error_type = validation_result.get('error_type')
    error_message = validation_result.get('message')
    
    # Customize title based on error type
    titles = {
        'sequence_error': 'Counter Sequence Error',
        'duplicate': 'Duplicate Barcode',
        'format_error': 'Invalid Barcode Format',
        'system_error': 'System Error'
    }
    title = titles.get(error_type, 'Validation Error')
    
    messagebox.showerror(title, error_message)


def _update_counter_status_display(main_tab_instance, counter_value: int, reference_id: str):
    """Update counter status display on MainTab."""
    # Check if counter status label exists
    if not hasattr(main_tab_instance, 'counter_status_label'):
        # Create counter status label if it doesn't exist
        # This should be created in the create_status_section() or similar
        return
    
    try:
        # Build complete barcode (Reference + Counter)
        # Format: RRRRCCCC (e.g., EBA000157)
        complete_barcode = f"{reference_id}{counter_value:05d}"
        status_text = f"Last Reference: {complete_barcode}"
        
        # Update label
        main_tab_instance.counter_status_label.config(text=status_text)
    except Exception as e:
        logging.getLogger('MainTab.Counter').error(f"Error updating counter display: {e}")


def load_counter_status_from_database(main_tab_instance):
    """
    Load current counter status from database and update display.
    
    This function should be called:
    - When switching to Sequential mode
    - On tab selection (if in Sequential mode)
    - On application startup (if in Sequential mode)
    
    Args:
        main_tab_instance: The MainTab instance (self)
    """
    logger = logging.getLogger('MainTab.Counter')
    
    # Check if we're in sequential mode
    test_mode = main_tab_instance.settings_manager.get_setting('test_mode', 'reference')
    if test_mode != 'sequential':
        # Not in sequential mode, hide counter display
        if hasattr(main_tab_instance, 'counter_status_label'):
            main_tab_instance.counter_status_label.pack_forget()
        return
    
    # Check if counter status label exists
    if not hasattr(main_tab_instance, 'counter_status_label'):
        logger.warning("Counter status label not created yet")
        return
    
    try:
        # Make sure counter status label is visible in Sequential mode
        if not main_tab_instance.counter_status_label.winfo_ismapped():
            main_tab_instance.counter_status_label.pack(pady=8)
        
        # Get counter manager
        if not hasattr(main_tab_instance.test_manager, 'counter_manager'):
            logger.warning("Counter manager not available")
            main_tab_instance.counter_status_label.config(
                text="Last Reference: ---------"
            )
            return
        
        counter_manager = main_tab_instance.test_manager.counter_manager
        
        # Get counter state (contains current counter and last reference)
        state = counter_manager.get_counter_state()
        
        # Get statistics (contains scans_today)
        stats = counter_manager.get_statistics()
        
        # Extract data from counter state (this is always accurate)
        current_counter = state.get('current_counter', 0)
        last_reference_id = state.get('last_reference_id', '')
        
        # Build complete barcode (Reference + Counter)
        if last_reference_id and current_counter > 0:
            # Format: RRRRCCCC (e.g., EBA000157)
            complete_barcode = f"{last_reference_id}{current_counter:05d}"
            status_text = f"Last Reference: {complete_barcode}"
        else:
            # No barcode scanned yet
            status_text = "Last Reference: ---------"
        
        # Update display
        main_tab_instance.counter_status_label.config(text=status_text)
        
        logger.info(f"Loaded counter status from database: Last Reference={status_text}")
        
    except Exception as e:
        logger.error(f"Error loading counter status from database: {e}")
        main_tab_instance.counter_status_label.config(
            text="Last Reference: ERROR"
        )


def add_counter_status_display_to_ui(main_tab_instance, parent_frame):
    """
    Add counter status display to MainTab UI.
    
    Call this from create_status_section() in MainTab.__init__()
    
    Args:
        main_tab_instance: The MainTab instance (self)
        parent_frame: Frame to add status display to
    """
    # Create counter status frame
    counter_frame = ttk.Frame(parent_frame, style='StatusBg.TFrame')
    counter_frame.pack(fill=tk.X, pady=(5, 0))
    
    # Counter status label
    counter_status_label = ttk.Label(
        counter_frame,
        text="Last Reference: Loading...",
        font=("Helvetica", 11),
        foreground="#1E293B",
        background="#e0f2f7"
    )
    counter_status_label.pack(pady=8)
    
    # Store reference for updates
    main_tab_instance.counter_status_label = counter_status_label
    
    # Load initial data from database (after a short delay to allow full initialization)
    main_tab_instance.parent.after(500, lambda: load_counter_status_from_database(main_tab_instance))
    
    return counter_frame


# ==================== INTEGRATION INSTRUCTIONS ====================

"""
TO INTEGRATE INTO tab_main.py:

1. At the top of tab_main.py, add:
   from multi_chamber_test.ui.main_tab_counter_integration import (
       handle_barcode_scan_with_counter,
       add_counter_status_display_to_ui,
       load_counter_status_from_database
   )

2. In the __init__ method, after line with register_observer, add:
   # Initialize counter status display reference
   self.counter_status_label = None

3. In create_status_section() method, after creating status frame, add:
   # Add counter status display (auto-loads from database)
   add_counter_status_display_to_ui(self, status_frame)

4. Replace the handle_barcode_scan() method with:
   def handle_barcode_scan(self, event=None):
       '''Handle barcode scanner input with counter validation.'''
       # Get current test mode
       test_mode = self.settings_manager.get_setting('test_mode', "reference")
       
       if test_mode == "sequential":
           # Use counter validation for Sequential mode
           handle_barcode_scan_with_counter(self, event)
       else:
           # Use simple barcode handling for Reference mode (legacy)
           # ... existing code ...

5. In on_setting_changed() method, when test_mode changes to 'sequential', add:
   # Load counter status from database if switching to Sequential mode
   if new_value == "sequential":
       self.parent.after(200, lambda: load_counter_status_from_database(self))

6. In on_tab_selected() method, add:
   # Reload counter status from database if in sequential mode
   if current_mode == "sequential":
       self.parent.after(100, lambda: load_counter_status_from_database(self))

7. OPTIONAL: Add visual feedback for override sessions.
   After start_test() succeeds, check if counter_override flag is set:
   
   if self.test_manager.counter_override:
       # Show override badge
       self.show_override_badge()

That's it! The counter system will now be fully integrated with database loading.
"""

