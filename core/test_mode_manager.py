#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test Mode Manager

Manages 3 test modes: Manual, Reference, and Sequential.
Replaces the Simple/Counter mode system with a clearer 3-mode approach.

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import logging
import json
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum


class TestMode(Enum):
    """Enumeration of test modes"""
    MANUAL = "manual"           # No barcode, manual parameters
    REFERENCE = "reference"     # Barcode loads reference (legacy, no counter validation)
    SEQUENTIAL = "sequential"   # Barcode with counter validation (full traceability)


class TestModeManager:
    """
    Manages the system's test mode (Manual, Reference, or Sequential).
    
    This replaces the old Simple/Counter mode distinction with a clearer
    3-mode system:
    
    1. MANUAL: No barcode, manual parameter entry
       - Use for: Testing, calibration, development
       - No reference database
       - No counter validation
       
    2. REFERENCE: Barcode loads reference (legacy mode)
       - Use for: Backward compatibility, migration period
       - Uses reference database
       - NO counter validation (legacy behavior)
       
    3. SEQUENTIAL: Barcode with full counter validation (production mode)
       - Use for: Normal production, ISO compliance
       - Uses reference database  
       - Full counter validation (+1 sequence, duplicates, etc.)
       - Complete audit trail
    """
    
    DEFAULT_CONFIG = {
        'test_mode': 'sequential',           # Current mode
        'default_mode': 'sequential',        # Default on startup
        'manual_mode_enabled': True,         # Allow manual mode
        'reference_mode_enabled': True,      # Allow reference mode (legacy)
        'sequential_mode_enabled': True,     # Allow sequential mode
        'allow_mode_switching': True,        # Allow users to switch modes
        'require_admin_to_switch': True,     # Require admin permission
        'show_mode_warning': True            # Show warning when switching
    }
    
    def __init__(self, config_path: str = "config/test_mode.json"):
        """
        Initialize the Test Mode Manager.
        
        Args:
            config_path: Path to configuration file
        """
        self.logger = logging.getLogger('TestModeManager')
        self.config_path = config_path
        self.config = {}
        
        # Load configuration
        self._load_config()
        
        current_mode = self.get_mode()
        self.logger.info(f"Test Mode Manager initialized. Current mode: {current_mode.value}")
    
    # ==================== CONFIGURATION ====================
    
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
    
    def get_mode(self) -> TestMode:
        """
        Get current test mode.
        
        Returns:
            Current TestMode (MANUAL, REFERENCE, or SEQUENTIAL)
        """
        mode_str = self.config.get('test_mode', 'sequential').lower()
        try:
            return TestMode(mode_str)
        except ValueError:
            self.logger.warning(f"Invalid mode '{mode_str}', defaulting to SEQUENTIAL")
            return TestMode.SEQUENTIAL
    
    def set_mode(self, mode: TestMode, user: str = None) -> bool:
        """
        Set test mode.
        
        Args:
            mode: New test mode
            user: Username of person changing mode
            
        Returns:
            True if successful
        """
        try:
            old_mode = self.get_mode()
            
            if old_mode == mode:
                self.logger.info(f"Mode already set to {mode.value}")
                return True
            
            # Check if mode is enabled
            if not self.is_mode_enabled(mode):
                self.logger.error(f"Mode {mode.value} is not enabled")
                return False
            
            # Update configuration
            self.config['test_mode'] = mode.value
            self._save_config()
            
            log_msg = f"Test mode changed: {old_mode.value} → {mode.value}"
            if user:
                log_msg += f" by {user}"
            
            self.logger.warning(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error setting test mode: {e}")
            return False
    
    # ==================== MODE CHECKING ====================
    
    def is_manual_mode(self) -> bool:
        """Check if system is in Manual mode."""
        return self.get_mode() == TestMode.MANUAL
    
    def is_reference_mode(self) -> bool:
        """Check if system is in Reference mode (legacy)."""
        return self.get_mode() == TestMode.REFERENCE
    
    def is_sequential_mode(self) -> bool:
        """Check if system is in Sequential mode (full validation)."""
        return self.get_mode() == TestMode.SEQUENTIAL
    
    # ==================== FEATURE DETECTION ====================
    
    def requires_barcode(self) -> bool:
        """Check if current mode requires barcode."""
        mode = self.get_mode()
        return mode in [TestMode.REFERENCE, TestMode.SEQUENTIAL]
    
    def uses_reference_database(self) -> bool:
        """Check if current mode uses reference database."""
        mode = self.get_mode()
        return mode in [TestMode.REFERENCE, TestMode.SEQUENTIAL]
    
    def requires_counter_validation(self) -> bool:
        """Check if current mode requires counter validation."""
        return self.is_sequential_mode()
    
    def has_duplicate_detection(self) -> bool:
        """Check if current mode has duplicate detection."""
        return self.is_sequential_mode()
    
    def has_sequence_enforcement(self) -> bool:
        """Check if current mode enforces +1 sequence."""
        return self.is_sequential_mode()
    
    def has_override_system(self) -> bool:
        """Check if current mode has quality override system."""
        return self.is_sequential_mode()
    
    def has_complete_audit_trail(self) -> bool:
        """Check if current mode has complete audit trail."""
        return self.is_sequential_mode()
    
    # ==================== MODE CONFIGURATION ====================
    
    def is_mode_enabled(self, mode: TestMode) -> bool:
        """
        Check if a specific mode is enabled.
        
        Args:
            mode: Mode to check
            
        Returns:
            True if mode is enabled
        """
        mode_keys = {
            TestMode.MANUAL: 'manual_mode_enabled',
            TestMode.REFERENCE: 'reference_mode_enabled',
            TestMode.SEQUENTIAL: 'sequential_mode_enabled'
        }
        
        key = mode_keys.get(mode)
        if not key:
            return False
        
        return self.config.get(key, True)
    
    def get_enabled_modes(self) -> list:
        """
        Get list of enabled modes.
        
        Returns:
            List of TestMode enums that are enabled
        """
        enabled = []
        for mode in TestMode:
            if self.is_mode_enabled(mode):
                enabled.append(mode)
        return enabled
    
    def is_mode_switching_allowed(self) -> bool:
        """Check if mode switching is allowed."""
        return self.config.get('allow_mode_switching', True)
    
    def requires_admin_to_switch(self) -> bool:
        """Check if admin permission is required to switch modes."""
        return self.config.get('require_admin_to_switch', True)
    
    def should_show_mode_warning(self) -> bool:
        """Check if warning should be shown when switching modes."""
        return self.config.get('show_mode_warning', True)
    
    # ==================== MODE DESCRIPTIONS ====================
    
    def get_mode_name(self, mode: TestMode = None) -> str:
        """
        Get human-readable name for a mode.
        
        Args:
            mode: Mode to get name for (None = current mode)
            
        Returns:
            Mode name string
        """
        if mode is None:
            mode = self.get_mode()
        
        names = {
            TestMode.MANUAL: "Manual Test",
            TestMode.REFERENCE: "Reference Test",
            TestMode.SEQUENTIAL: "Sequential Test"
        }
        
        return names.get(mode, "Unknown")
    
    def get_mode_description(self, mode: TestMode = None) -> str:
        """
        Get detailed description of a mode.
        
        Args:
            mode: Mode to describe (None = current mode)
            
        Returns:
            Description string
        """
        if mode is None:
            mode = self.get_mode()
        
        descriptions = {
            TestMode.MANUAL: (
                "Manual Test Mode\n"
                "• No barcode required\n"
                "• Manual parameter entry\n"
                "• No reference database\n"
                "• Best for: Testing, calibration, development"
            ),
            TestMode.REFERENCE: (
                "Reference Test Mode (Legacy)\n"
                "• Barcode required\n"
                "• Loads parameters from reference database\n"
                "• No counter validation\n"
                "• Best for: Backward compatibility, migration"
            ),
            TestMode.SEQUENTIAL: (
                "Sequential Test Mode (Full Traceability)\n"
                "• Barcode required (XXXX-YYYYY format)\n"
                "• Loads parameters from reference database\n"
                "• Counter validation (+1 sequence)\n"
                "• Duplicate detection\n"
                "• Quality override system\n"
                "• Complete audit trail\n"
                "• Best for: Normal production, ISO compliance"
            )
        }
        
        return descriptions.get(mode, "Unknown mode")
    
    def get_mode_features(self, mode: TestMode) -> Dict[str, bool]:
        """
        Get feature flags for a specific mode.
        
        Args:
            mode: Mode to get features for
            
        Returns:
            Dictionary with feature flags
        """
        if mode == TestMode.MANUAL:
            return {
                'barcode_required': False,
                'reference_database': False,
                'counter_validation': False,
                'duplicate_detection': False,
                'sequence_enforcement': False,
                'override_system': False,
                'audit_trail': False
            }
        elif mode == TestMode.REFERENCE:
            return {
                'barcode_required': True,
                'reference_database': True,
                'counter_validation': False,
                'duplicate_detection': False,
                'sequence_enforcement': False,
                'override_system': False,
                'audit_trail': False
            }
        elif mode == TestMode.SEQUENTIAL:
            return {
                'barcode_required': True,
                'reference_database': True,
                'counter_validation': True,
                'duplicate_detection': True,
                'sequence_enforcement': True,
                'override_system': True,
                'audit_trail': True
            }
        else:
            return {}
    
    def get_mode_best_for(self, mode: TestMode) -> str:
        """Get recommendation for when to use this mode."""
        recommendations = {
            TestMode.MANUAL: "Testing, calibration, troubleshooting, development",
            TestMode.REFERENCE: "Backward compatibility, migration period, emergency fallback",
            TestMode.SEQUENTIAL: "Normal production, ISO 9001 compliance, full traceability"
        }
        return recommendations.get(mode, "Unknown")
    
    # ==================== SETTINGS ACCESS ====================
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Get all configuration settings."""
        return self.config.copy()
    
    def update_setting(self, key: str, value: Any, user: str = None) -> bool:
        """
        Update a specific setting.
        
        Args:
            key: Setting key
            value: New value
            user: User making change
            
        Returns:
            True if successful
        """
        try:
            old_value = self.config.get(key)
            self.config[key] = value
            self._save_config()
            
            log_msg = f"Setting updated: {key} = {value} (was: {old_value})"
            if user:
                log_msg += f" by {user}"
            
            self.logger.info(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating setting: {e}")
            return False
    
    def reset_to_defaults(self, user: str = None) -> bool:
        """
        Reset all settings to defaults.
        
        Args:
            user: User resetting settings
            
        Returns:
            True if successful
        """
        try:
            self.config = self.DEFAULT_CONFIG.copy()
            self._save_config()
            
            log_msg = "Settings reset to defaults"
            if user:
                log_msg += f" by {user}"
            
            self.logger.warning(log_msg)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error resetting settings: {e}")
            return False
    
    # ==================== MODE COMPARISON ====================
    
    def get_mode_comparison_table(self) -> Dict[str, Dict[str, Any]]:
        """
        Get comparison table of all modes.
        
        Returns:
            Dictionary with mode features for comparison
        """
        return {
            'manual': {
                'name': self.get_mode_name(TestMode.MANUAL),
                'features': self.get_mode_features(TestMode.MANUAL),
                'best_for': self.get_mode_best_for(TestMode.MANUAL),
                'enabled': self.is_mode_enabled(TestMode.MANUAL)
            },
            'reference': {
                'name': self.get_mode_name(TestMode.REFERENCE),
                'features': self.get_mode_features(TestMode.REFERENCE),
                'best_for': self.get_mode_best_for(TestMode.REFERENCE),
                'enabled': self.is_mode_enabled(TestMode.REFERENCE)
            },
            'sequential': {
                'name': self.get_mode_name(TestMode.SEQUENTIAL),
                'features': self.get_mode_features(TestMode.SEQUENTIAL),
                'best_for': self.get_mode_best_for(TestMode.SEQUENTIAL),
                'enabled': self.is_mode_enabled(TestMode.SEQUENTIAL)
            }
        }


# ==================== SINGLETON PATTERN ====================

_test_mode_manager_instance = None

def get_test_mode_manager() -> TestModeManager:
    """
    Get singleton instance of TestModeManager.
    
    Returns:
        TestModeManager instance
    """
    global _test_mode_manager_instance
    if _test_mode_manager_instance is None:
        _test_mode_manager_instance = TestModeManager()
    return _test_mode_manager_instance


# ==================== CONVENIENCE FUNCTIONS ====================

def get_current_mode() -> TestMode:
    """Get current test mode."""
    return get_test_mode_manager().get_mode()

def is_manual_mode() -> bool:
    """Check if system is in Manual mode."""
    return get_test_mode_manager().is_manual_mode()

def is_reference_mode() -> bool:
    """Check if system is in Reference mode."""
    return get_test_mode_manager().is_reference_mode()

def is_sequential_mode() -> bool:
    """Check if system is in Sequential mode."""
    return get_test_mode_manager().is_sequential_mode()

def requires_counter_validation() -> bool:
    """Check if current mode requires counter validation."""
    return get_test_mode_manager().requires_counter_validation()
