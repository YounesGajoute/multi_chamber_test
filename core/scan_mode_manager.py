#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scan Mode Manager Module

Controls the system's operating mode and validation behavior.
Manages Simple Mode (legacy) and Counter Mode (new) with safe transitions.

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional
from enum import Enum


class ScanMode(Enum):
    """Enumeration of scan modes"""
    SIMPLE = "simple"      # Legacy mode - no counter validation
    COUNTER = "counter"    # New mode - full counter validation


class ScanModeManager:
    """
    Controls system operating mode and validation behavior.
    
    Features:
    - Two operating modes: Simple (legacy) and Counter (new)
    - Safe mode switching without data loss
    - Configuration persistence
    - Emergency bypass controls
    - Backward compatibility
    
    Mode Comparison:
    
    SIMPLE MODE (Legacy):
    - No counter validation
    - No duplicate detection
    - No sequence enforcement
    - Direct barcode to reference mapping
    - Backward compatible with old workflow
    
    COUNTER MODE (New):
    - Full counter validation
    - Duplicate detection
    - Sequence enforcement (+1 rule)
    - Override system active
    - Complete traceability
    """
    
    DEFAULT_CONFIG = {
        'mode': 'counter',                      # 'simple' or 'counter'
        'counter_validation_enabled': True,     # Enable counter validation
        'enforce_sequential': True,             # Require +1 increment
        'block_duplicates': True,               # Prevent duplicate scans
        'auto_reset': True,                     # Auto reset at 99999
        'allow_manual_counter_set': False,      # Allow admin to set counter manually
        'emergency_bypass': False,              # Emergency bypass flag
        'require_override_auth': True,          # Require password for each override
        'log_all_scans': True,                  # Log scans to scan_history
        'backup_interval_scans': 100,           # Backup every N scans
        'backup_interval_hours': 24,            # Backup every N hours
        'archive_after_days': 30,               # Archive data after N days
        'max_archive_files': 2                  # Keep max N archive files
    }
    
    def __init__(self, config_path: str = "config/scan_mode.json"):
        """
        Initialize the Scan Mode Manager.
        
        Args:
            config_path: Path to configuration file
        """
        self.logger = logging.getLogger('ScanModeManager')
        self.config_path = config_path
        self.config = {}
        
        # Load or create configuration
        self._load_config()
        
        self.logger.info(f"Scan Mode Manager initialized. Mode: {self.get_mode().value}")
    
    # ==================== CONFIGURATION MANAGEMENT ====================
    
    def _load_config(self):
        """Load configuration from file or create default."""
        try:
            if Path(self.config_path).exists():
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
                    self.logger.info(f"Configuration loaded from {self.config_path}")
                    
                    # Merge with defaults (add any missing keys)
                    for key, value in self.DEFAULT_CONFIG.items():
                        if key not in self.config:
                            self.config[key] = value
                            self.logger.warning(f"Added missing config key: {key} = {value}")
            else:
                # Create default configuration
                self.config = self.DEFAULT_CONFIG.copy()
                self._save_config()
                self.logger.info(f"Created default configuration at {self.config_path}")
                
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            self.logger.warning("Using default configuration")
            self.config = self.DEFAULT_CONFIG.copy()
    
    def _save_config(self):
        """Save configuration to file."""
        try:
            # Ensure config directory exists
            Path(self.config_path).parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
            
            self.logger.info(f"Configuration saved to {self.config_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving configuration: {e}")
    
    # ==================== MODE MANAGEMENT ====================
    
    def get_mode(self) -> ScanMode:
        """
        Get current scan mode.
        
        Returns:
            Current ScanMode (SIMPLE or COUNTER)
        """
        mode_str = self.config.get('mode', 'counter').lower()
        try:
            return ScanMode(mode_str)
        except ValueError:
            self.logger.warning(f"Invalid mode '{mode_str}', defaulting to COUNTER")
            return ScanMode.COUNTER
    
    def set_mode(self, mode: ScanMode, admin_user: str = None) -> bool:
        """
        Set scan mode (admin only).
        
        Args:
            mode: New scan mode
            admin_user: Username of admin making change
            
        Returns:
            True if successful
        """
        try:
            old_mode = self.get_mode()
            
            if old_mode == mode:
                self.logger.info(f"Mode already set to {mode.value}")
                return True
            
            # Update configuration
            self.config['mode'] = mode.value
            self._save_config()
            
            log_msg = f"Scan mode changed: {old_mode.value} -> {mode.value}"
            if admin_user:
                log_msg += f" by {admin_user}"
            
            self.logger.warning(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error setting scan mode: {e}")
            return False
    
    def is_counter_mode(self) -> bool:
        """Check if system is in Counter Mode."""
        return self.get_mode() == ScanMode.COUNTER
    
    def is_simple_mode(self) -> bool:
        """Check if system is in Simple Mode."""
        return self.get_mode() == ScanMode.SIMPLE
    
    def enable_counter_mode(self, admin_user: str = None) -> bool:
        """Enable Counter Mode (full validation)."""
        return self.set_mode(ScanMode.COUNTER, admin_user)
    
    def enable_simple_mode(self, admin_user: str = None) -> bool:
        """Enable Simple Mode (legacy, no validation)."""
        return self.set_mode(ScanMode.SIMPLE, admin_user)
    
    # ==================== VALIDATION SETTINGS ====================
    
    def is_validation_enabled(self) -> bool:
        """Check if counter validation is enabled."""
        if self.is_simple_mode():
            return False
        return self.config.get('counter_validation_enabled', True)
    
    def is_sequential_enforced(self) -> bool:
        """Check if sequential +1 rule is enforced."""
        if not self.is_validation_enabled():
            return False
        return self.config.get('enforce_sequential', True)
    
    def is_duplicate_blocking_enabled(self) -> bool:
        """Check if duplicate detection is enabled."""
        if not self.is_validation_enabled():
            return False
        return self.config.get('block_duplicates', True)
    
    def is_auto_reset_enabled(self) -> bool:
        """Check if automatic counter reset is enabled."""
        return self.config.get('auto_reset', True)
    
    def is_manual_counter_set_allowed(self) -> bool:
        """Check if manual counter setting is allowed (dangerous!)."""
        return self.config.get('allow_manual_counter_set', False)
    
    # ==================== OVERRIDE SETTINGS ====================
    
    def is_override_auth_required(self) -> bool:
        """Check if override requires re-authentication."""
        return self.config.get('require_override_auth', True)
    
    # ==================== LOGGING & BACKUP SETTINGS ====================
    
    def should_log_scans(self) -> bool:
        """Check if scans should be logged to history."""
        if self.is_counter_mode():
            return True  # Always log in counter mode
        return self.config.get('log_all_scans', True)
    
    def get_backup_interval_scans(self) -> int:
        """Get backup interval in number of scans."""
        return self.config.get('backup_interval_scans', 100)
    
    def get_backup_interval_hours(self) -> int:
        """Get backup interval in hours."""
        return self.config.get('backup_interval_hours', 24)
    
    def get_archive_retention_days(self) -> int:
        """Get archive retention period in days."""
        return self.config.get('archive_after_days', 30)
    
    def get_max_archive_files(self) -> int:
        """Get maximum number of archive files to keep."""
        return self.config.get('max_archive_files', 2)
    
    # ==================== EMERGENCY CONTROLS ====================
    
    def is_emergency_bypass_active(self) -> bool:
        """
        Check if emergency bypass is active.
        
        Emergency bypass disables ALL validation temporarily.
        Should only be used in critical production situations.
        """
        return self.config.get('emergency_bypass', False)
    
    def enable_emergency_bypass(self, admin_user: str, reason: str) -> bool:
        """
        Enable emergency bypass (admin only, critical situations only).
        
        Args:
            admin_user: Admin authorizing bypass
            reason: Reason for bypass
            
        Returns:
            True if successful
        """
        try:
            self.config['emergency_bypass'] = True
            self._save_config()
            
            self.logger.critical(
                f"EMERGENCY BYPASS ENABLED by {admin_user}\n"
                f"Reason: {reason}\n"
                f"ALL COUNTER VALIDATION DISABLED"
            )
            
            # Log to special alert file
            self._log_emergency_action(admin_user, "ENABLE", reason)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error enabling emergency bypass: {e}")
            return False
    
    def disable_emergency_bypass(self, admin_user: str) -> bool:
        """
        Disable emergency bypass (return to normal operation).
        
        Args:
            admin_user: Admin disabling bypass
            
        Returns:
            True if successful
        """
        try:
            self.config['emergency_bypass'] = False
            self._save_config()
            
            self.logger.warning(
                f"Emergency bypass disabled by {admin_user}\n"
                f"Counter validation restored"
            )
            
            # Log to special alert file
            self._log_emergency_action(admin_user, "DISABLE", "Normal operation resumed")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error disabling emergency bypass: {e}")
            return False
    
    def _log_emergency_action(self, admin_user: str, action: str, reason: str):
        """Log emergency bypass actions to special file."""
        try:
            from datetime import datetime
            alert_file = "data/emergency_bypass.log"
            
            Path(alert_file).parent.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            with open(alert_file, 'a') as f:
                f.write(f"[{timestamp}] {action} by {admin_user}: {reason}\n")
        except Exception as e:
            self.logger.error(f"Error logging emergency action: {e}")
    
    # ==================== SETTINGS ACCESS ====================
    
    def get_all_settings(self) -> Dict[str, Any]:
        """
        Get all configuration settings.
        
        Returns:
            Dictionary with all settings
        """
        return self.config.copy()
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """
        Get specific setting value.
        
        Args:
            key: Setting key
            default: Default value if key not found
            
        Returns:
            Setting value
        """
        return self.config.get(key, default)
    
    def update_setting(self, key: str, value: Any, admin_user: str = None) -> bool:
        """
        Update specific setting (admin only).
        
        Args:
            key: Setting key
            value: New value
            admin_user: Admin making change
            
        Returns:
            True if successful
        """
        try:
            old_value = self.config.get(key)
            self.config[key] = value
            self._save_config()
            
            log_msg = f"Setting updated: {key} = {value} (was: {old_value})"
            if admin_user:
                log_msg += f" by {admin_user}"
            
            self.logger.info(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating setting: {e}")
            return False
    
    def reset_to_defaults(self, admin_user: str = None) -> bool:
        """
        Reset all settings to defaults (admin only).
        
        Args:
            admin_user: Admin resetting settings
            
        Returns:
            True if successful
        """
        try:
            self.config = self.DEFAULT_CONFIG.copy()
            self._save_config()
            
            log_msg = "Settings reset to defaults"
            if admin_user:
                log_msg += f" by {admin_user}"
            
            self.logger.warning(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error resetting settings: {e}")
            return False
    
    # ==================== MODE-SPECIFIC BEHAVIOR ====================
    
    def should_validate_counter(self) -> bool:
        """
        Determine if counter validation should be performed.
        
        Returns:
            True if validation should be performed
        """
        # Emergency bypass disables all validation
        if self.is_emergency_bypass_active():
            return False
        
        # Simple mode doesn't use counter validation
        if self.is_simple_mode():
            return False
        
        # Counter mode with validation enabled
        return self.is_validation_enabled()
    
    def get_validation_rules(self) -> Dict[str, bool]:
        """
        Get current validation rules.
        
        Returns:
            Dictionary with validation rule flags
        """
        return {
            'validate_counter': self.should_validate_counter(),
            'enforce_sequential': self.is_sequential_enforced(),
            'block_duplicates': self.is_duplicate_blocking_enabled(),
            'auto_reset': self.is_auto_reset_enabled(),
            'require_override_auth': self.is_override_auth_required(),
            'log_scans': self.should_log_scans()
        }
    
    def get_mode_description(self) -> str:
        """
        Get human-readable description of current mode.
        
        Returns:
            Mode description string
        """
        mode = self.get_mode()
        
        if self.is_emergency_bypass_active():
            return "EMERGENCY BYPASS - All validation disabled"
        
        if mode == ScanMode.SIMPLE:
            return "Simple Mode - Legacy workflow, no counter validation"
        elif mode == ScanMode.COUNTER:
            status = []
            if self.is_validation_enabled():
                status.append("validation enabled")
            if self.is_sequential_enforced():
                status.append("sequential")
            if self.is_duplicate_blocking_enabled():
                status.append("duplicate prevention")
            
            return f"Counter Mode - {', '.join(status)}"
        
        return "Unknown mode"
    
    # ==================== EXPORT/IMPORT ====================
    
    def export_config(self, filepath: str) -> bool:
        """
        Export configuration to file.
        
        Args:
            filepath: Path to export file
            
        Returns:
            True if successful
        """
        try:
            with open(filepath, 'w') as f:
                json.dump(self.config, f, indent=4)
            
            self.logger.info(f"Configuration exported to {filepath}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting config: {e}")
            return False
    
    def import_config(self, filepath: str, admin_user: str = None) -> bool:
        """
        Import configuration from file (admin only).
        
        Args:
            filepath: Path to import file
            admin_user: Admin importing config
            
        Returns:
            True if successful
        """
        try:
            with open(filepath, 'r') as f:
                new_config = json.load(f)
            
            # Validate configuration has required keys
            for key in ['mode']:
                if key not in new_config:
                    self.logger.error(f"Invalid config file: missing key '{key}'")
                    return False
            
            self.config = new_config
            self._save_config()
            
            log_msg = f"Configuration imported from {filepath}"
            if admin_user:
                log_msg += f" by {admin_user}"
            
            self.logger.warning(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error importing config: {e}")
            return False


# Module-level convenience function
def create_scan_mode_manager(config_path: str = "config/scan_mode.json") -> ScanModeManager:
    """
    Factory function to create ScanModeManager instance.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        ScanModeManager instance
    """
    return ScanModeManager(config_path)

