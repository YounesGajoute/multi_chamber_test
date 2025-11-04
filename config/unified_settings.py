#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Database-Backed Settings Manager for the Multi-Chamber Test Application.

This module provides a UnifiedSettingsManager that stores all settings in the
unified database (system_settings and chamber_configurations tables) instead
of CSV files. This ensures:
- Data integrity with foreign keys
- Concurrent access safety
- Audit trail of changes
- Integration with the unified database architecture
"""

import logging
import json
from typing import Callable, Any, Dict, List, Optional, Tuple
from datetime import datetime

from .constants import PRESSURE_DEFAULTS, TIME_DEFAULTS, CALIBRATION_CONFIG


class UnifiedSettingsManager:
    """
    Database-backed settings manager using the unified database.
    
    This class provides the same API as the CSV-based SettingsManager but
    stores all settings in the unified database for better data integrity
    and integration.
    
    Settings are stored in two tables:
    - system_settings: Global settings (test_duration, require_login, etc.)
    - chamber_configurations: Per-chamber settings (target, threshold, offset, etc.)
    """
    
    def __init__(self, db_path: Optional[str] = None, user_id: Optional[int] = None):
        """
        Initialize the database-backed settings manager.
        
        Args:
            db_path: Path to the unified database. If None, uses default.
            user_id: ID of the user making changes (for audit trail)
        """
        self.logger = logging.getLogger('UnifiedSettingsManager')
        self._setup_logger()
        
        # Import UnifiedDatabase here to avoid circular imports
        try:
            from multi_chamber_test.database.unified_db import get_unified_database
            self.db = get_unified_database(db_path)
        except ImportError:
            from database.unified_db import get_unified_database
            self.db = get_unified_database(db_path)
        
        self.user_id = user_id
        self._observers = []
        
        # Cache for settings (reduces database queries)
        self.settings = {}
        
        # Initialize default settings if database is empty
        self._ensure_default_settings()
        
        # Load settings from database into cache
        self._load_all_settings()
        
        self.logger.info(f"UnifiedSettingsManager initialized with {len(self.settings)} settings")
    
    def _setup_logger(self):
        """Configure logging for the settings manager."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def _ensure_default_settings(self):
        """Ensure default settings exist in the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if any settings exist
                cursor.execute('SELECT COUNT(*) FROM system_settings')
                settings_count = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM chamber_configurations')
                chambers_count = cursor.fetchone()[0]
                
                # Initialize default settings if empty
                if settings_count == 0:
                    self._create_default_system_settings(cursor)
                    self.logger.info("Created default system settings in database")
                
                if chambers_count == 0:
                    self._create_default_chamber_configurations(cursor)
                    self.logger.info("Created default chamber configurations in database")
                
                conn.commit()
                
        except Exception as e:
            self.logger.error(f"Error ensuring default settings: {e}")
    
    def _create_default_system_settings(self, cursor):
        """Create default system settings in the database."""
        default_settings = [
            ('test_duration', str(TIME_DEFAULTS['TEST_DURATION']), 'integer', 'Default test duration in seconds'),
            ('test_mode', 'reference', 'string', 'Test mode (reference or custom)'),
            ('require_login', 'false', 'boolean', 'Whether login is required'),
            ('session_timeout', '600', 'integer', 'Session timeout in seconds'),
            ('calibration_method', CALIBRATION_CONFIG['METHOD'], 'string', 'Calibration method'),
        ]
        
        for setting_key, setting_value, setting_type, description in default_settings:
            try:
                cursor.execute('''
                    INSERT INTO system_settings (setting_key, setting_value, setting_type, description, modified_by)
                    VALUES (?, ?, ?, ?, ?)
                ''', (setting_key, setting_value, setting_type, description, self.user_id))
            except Exception as e:
                self.logger.warning(f"Could not insert default setting {setting_key}: {e}")
    
    def _create_default_chamber_configurations(self, cursor):
        """Create default chamber configurations in the database."""
        for chamber_num in range(1, 4):  # Chambers 1-3
            try:
                cursor.execute('''
                    INSERT INTO chamber_configurations 
                    (chamber_number, pressure_target, pressure_threshold, pressure_tolerance, is_enabled, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    chamber_num,
                    PRESSURE_DEFAULTS['TARGET'],
                    PRESSURE_DEFAULTS['THRESHOLD'],
                    PRESSURE_DEFAULTS['TOLERANCE'],
                    1,  # Enabled by default
                    f'Chamber {chamber_num} configuration'
                ))
                
                # Also create offset in calibration table
                cursor.execute('''
                    INSERT OR IGNORE INTO chamber_offsets (chamber_number, offset_value, is_active)
                    VALUES (?, ?, ?)
                ''', (chamber_num, CALIBRATION_CONFIG['DEFAULT_OFFSET'], 1))
                
            except Exception as e:
                self.logger.warning(f"Could not insert default chamber {chamber_num} config: {e}")
    
    def _load_all_settings(self):
        """Load all settings from database into cache."""
        self.settings = {}
        
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Load system settings
                cursor.execute('SELECT setting_key, setting_value, setting_type FROM system_settings')
                for row in cursor.fetchall():
                    setting_key, setting_value, setting_type = row
                    self.settings[setting_key] = self._convert_from_db(setting_value, setting_type)
                
                # Load chamber configurations
                cursor.execute('''
                    SELECT chamber_number, pressure_target, pressure_threshold, 
                           pressure_tolerance, is_enabled
                    FROM chamber_configurations
                ''')
                for row in cursor.fetchall():
                    chamber_num, target, threshold, tolerance, enabled = row
                    prefix = f'chamber{chamber_num}_'
                    self.settings[f'{prefix}pressure_target'] = int(target)
                    self.settings[f'{prefix}pressure_threshold'] = int(threshold)
                    self.settings[f'{prefix}pressure_tolerance'] = int(tolerance)
                    self.settings[f'{prefix}enabled'] = bool(enabled)
                
                # Load chamber offsets
                cursor.execute('''
                    SELECT chamber_number, offset_value 
                    FROM chamber_offsets 
                    WHERE is_active = 1
                ''')
                for row in cursor.fetchall():
                    chamber_num, offset = row
                    self.settings[f'chamber{chamber_num}_offset'] = float(offset)
                
                self.logger.debug(f"Loaded {len(self.settings)} settings from database")
                
        except Exception as e:
            self.logger.error(f"Error loading settings from database: {e}")
            # Initialize with defaults on error
            self._init_default_settings_memory()
    
    def _init_default_settings_memory(self):
        """Initialize settings cache with default values (fallback)."""
        self.settings['test_duration'] = TIME_DEFAULTS['TEST_DURATION']
        self.settings['test_mode'] = "reference"
        self.settings['require_login'] = False
        self.settings['session_timeout'] = 600
        self.settings['calibration_method'] = CALIBRATION_CONFIG['METHOD']
        
        for i in range(1, 4):
            prefix = f'chamber{i}_'
            self.settings[f'{prefix}pressure_target'] = PRESSURE_DEFAULTS['TARGET']
            self.settings[f'{prefix}pressure_threshold'] = PRESSURE_DEFAULTS['THRESHOLD']
            self.settings[f'{prefix}pressure_tolerance'] = PRESSURE_DEFAULTS['TOLERANCE']
            self.settings[f'{prefix}enabled'] = 1
            self.settings[f'{prefix}offset'] = CALIBRATION_CONFIG['DEFAULT_OFFSET']
    
    def _convert_from_db(self, value: str, value_type: str) -> Any:
        """
        Convert database string value to appropriate Python type.
        
        Args:
            value: String value from database
            value_type: Type indicator ('string', 'integer', 'float', 'boolean', 'json')
            
        Returns:
            Converted value
        """
        try:
            if value_type == 'boolean':
                return value.lower() in ('true', '1', 'yes', 'on', 'enabled')
            elif value_type == 'integer':
                return int(float(value))
            elif value_type == 'float':
                return float(value)
            elif value_type == 'json':
                return json.loads(value)
            else:  # string
                return str(value)
        except Exception as e:
            self.logger.warning(f"Error converting value '{value}' of type {value_type}: {e}")
            return value
    
    def _convert_to_db(self, value: Any) -> Tuple[str, str]:
        """
        Convert Python value to database string format.
        
        Args:
            value: Python value
            
        Returns:
            Tuple of (string_value, type_indicator)
        """
        if isinstance(value, bool):
            return ('true' if value else 'false', 'boolean')
        elif isinstance(value, int):
            return (str(value), 'integer')
        elif isinstance(value, float):
            return (str(value), 'float')
        elif isinstance(value, (dict, list)):
            return (json.dumps(value), 'json')
        else:
            return (str(value), 'string')
    
    def load_settings(self) -> bool:
        """
        Load settings from database (for compatibility with old SettingsManager).
        
        Returns:
            bool: True if settings were loaded successfully
        """
        try:
            self._load_all_settings()
            return True
        except Exception as e:
            self.logger.error(f"Error loading settings: {e}")
            return False
    
    def save_settings(self) -> bool:
        """
        Save current cached settings to database.
        
        This method is provided for compatibility with the old CSV-based
        SettingsManager. In the new implementation, each set_setting call
        immediately saves to the database, so this method is less critical.
        
        Returns:
            bool: True if settings were saved successfully
        """
        try:
            # In database-backed mode, settings are saved immediately
            # This method can be used to force a reload or verify integrity
            self.logger.info("Settings are already persisted in database")
            return True
        except Exception as e:
            self.logger.error(f"Error in save_settings: {e}")
            return False
    
    def set_setting(self, key: str, value: Any, notify: bool = True):
        """
        Set a setting in the database and cache.
        
        Args:
            key: Setting key to update
            value: New value to set
            notify: Whether to notify observers (default: True)
        """
        old_value = self.settings.get(key)
        
        try:
            # Determine if this is a system setting or chamber setting
            if key.startswith('chamber'):
                self._set_chamber_setting(key, value)
            else:
                self._set_system_setting(key, value)
            
            # Update cache
            self.settings[key] = value
            
            # Log critical setting changes
            if key in ['require_login', 'session_timeout']:
                self.logger.info(f"Setting {key}: {old_value} -> {value}")
            
            # Notify observers if value changed
            if notify and old_value != value:
                self._notify_observers(key, value)
                
        except Exception as e:
            self.logger.error(f"Error setting {key}={value}: {e}")
            raise
    
    def _set_system_setting(self, key: str, value: Any):
        """Set a system-level setting in the database."""
        str_value, value_type = self._convert_to_db(value)
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO system_settings (setting_key, setting_value, setting_type, modified_by)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(setting_key) DO UPDATE SET
                    setting_value = excluded.setting_value,
                    setting_type = excluded.setting_type,
                    last_modified = CURRENT_TIMESTAMP,
                    modified_by = excluded.modified_by
            ''', (key, str_value, value_type, self.user_id))
            conn.commit()
    
    def _set_chamber_setting(self, key: str, value: Any):
        """Set a chamber-specific setting in the database."""
        # Parse key: chamber{N}_{setting_name}
        parts = key.split('_', 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid chamber setting key: {key}")
        
        chamber_num = int(parts[0].replace('chamber', ''))
        setting_name = parts[1]
        
        if setting_name == 'offset':
            # Update chamber_offsets table
            # Note: The chamber_offsets table doesn't have a UNIQUE constraint on chamber_number
            # because it tracks historical offsets. We need to update the active offset or insert a new one.
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Deactivate any existing active offsets for this chamber
                cursor.execute('''
                    UPDATE chamber_offsets 
                    SET is_active = 0 
                    WHERE chamber_number = ? AND is_active = 1
                ''', (chamber_num,))
                
                # Insert the new offset as active
                cursor.execute('''
                    INSERT INTO chamber_offsets (chamber_number, offset_value, is_active)
                    VALUES (?, ?, 1)
                ''', (chamber_num, float(value)))
                
                conn.commit()
        else:
            # Update chamber_configurations table
            db_column = {
                'pressure_target': 'pressure_target',
                'pressure_threshold': 'pressure_threshold',
                'pressure_tolerance': 'pressure_tolerance',
                'enabled': 'is_enabled'
            }.get(setting_name)
            
            if not db_column:
                raise ValueError(f"Unknown chamber setting: {setting_name}")
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f'''
                    UPDATE chamber_configurations 
                    SET {db_column} = ?, last_modified = CURRENT_TIMESTAMP
                    WHERE chamber_number = ?
                ''', (value, chamber_num))
                conn.commit()
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """
        Get a setting by key.
        
        Args:
            key: Setting key to retrieve
            default: Default value if setting doesn't exist
            
        Returns:
            The setting value or default if not found
        """
        return self.settings.get(key, default)
    
    def register_observer(self, callback: Callable[[str, Any], None]):
        """Register a callback to be called when settings are changed."""
        if callback not in self._observers:
            self._observers.append(callback)
            self.logger.debug(f"Registered observer {callback.__qualname__}")
    
    def unregister_observer(self, callback: Callable[[str, Any], None]):
        """Unregister a previously registered callback."""
        if callback in self._observers:
            self._observers.remove(callback)
            self.logger.debug(f"Unregistered observer {callback.__qualname__}")
    
    def _notify_observers(self, key: str, value: Any):
        """Notify all observers of a setting change."""
        self.logger.debug(f"Notifying observers of change to {key}")
        for callback in self._observers:
            try:
                callback(key, value)
            except Exception as e:
                self.logger.error(f"Error in observer callback {callback.__qualname__}: {e}")
    
    # =========================================================================
    # High-level API (compatible with old SettingsManager)
    # =========================================================================
    
    def get_test_duration(self) -> int:
        """Get the current test duration setting in seconds."""
        return int(self.settings.get('test_duration', TIME_DEFAULTS['TEST_DURATION']))
    
    def set_test_duration(self, duration: int, notify: bool = True) -> None:
        """Set the test duration with observer notification."""
        duration = max(1, int(duration))
        if self.settings.get('test_duration') != duration:
            self.set_setting('test_duration', duration, notify)
    
    def get_chamber_settings(self, chamber_index: int) -> Dict[str, Any]:
        """Get all settings for a specific chamber."""
        if not 1 <= chamber_index <= 3:
            raise ValueError(f"Invalid chamber index: {chamber_index}. Must be 1-3.")
        
        prefix = f'chamber{chamber_index}_'
        return {
            'pressure_target': int(self.settings.get(f'{prefix}pressure_target', PRESSURE_DEFAULTS['TARGET'])),
            'pressure_threshold': int(self.settings.get(f'{prefix}pressure_threshold', PRESSURE_DEFAULTS['THRESHOLD'])),
            'pressure_tolerance': int(self.settings.get(f'{prefix}pressure_tolerance', PRESSURE_DEFAULTS['TOLERANCE'])),
            'enabled': bool(self.settings.get(f'{prefix}enabled', True)),
            'offset': float(self.settings.get(f'{prefix}offset', CALIBRATION_CONFIG['DEFAULT_OFFSET']))
        }
    
    def set_chamber_settings(self, chamber_index: int, settings: Dict[str, Any], notify: bool = True) -> None:
        """Update settings for a specific chamber."""
        if not 1 <= chamber_index <= 3:
            raise ValueError(f"Invalid chamber index: {chamber_index}. Must be 1-3.")
        
        prefix = f'chamber{chamber_index}_'
        changes = {}
        
        for setting_key, setting_value in settings.items():
            full_key = f'{prefix}{setting_key}'
            if self.settings.get(full_key) != setting_value:
                self.set_setting(full_key, setting_value, notify=False)
                changes[full_key] = setting_value
        
        # Notify about changes
        if notify and changes:
            for key, value in changes.items():
                self._notify_observers(key, value)
            
            chamber_key = f'chamber{chamber_index}'
            self._notify_observers(chamber_key, settings)
    
    def get_chamber_offset(self, chamber_index: int) -> float:
        """Get the calibration offset for a specific chamber."""
        if not 1 <= chamber_index <= 3:
            raise ValueError(f"Invalid chamber index: {chamber_index}. Must be 1-3.")
        
        return float(self.settings.get(f'chamber{chamber_index}_offset', CALIBRATION_CONFIG['DEFAULT_OFFSET']))
    
    def set_chamber_offset(self, chamber_index: int, offset: float, notify: bool = True) -> None:
        """Set the calibration offset for a specific chamber."""
        if not 1 <= chamber_index <= 3:
            raise ValueError(f"Invalid chamber index: {chamber_index}. Must be 1-3.")
        
        offset = max(CALIBRATION_CONFIG['MIN_OFFSET'], 
                    min(CALIBRATION_CONFIG['MAX_OFFSET'], float(offset)))
        
        key = f'chamber{chamber_index}_offset'
        old_value = self.settings.get(key, CALIBRATION_CONFIG['DEFAULT_OFFSET'])
        
        if abs(old_value - offset) > 0.01:
            self.set_setting(key, offset, notify)
    
    def get_all_chamber_offsets(self) -> List[float]:
        """Get offsets for all chambers."""
        return [self.get_chamber_offset(i) for i in range(1, 4)]
    
    def set_all_chamber_offsets(self, offsets: List[float], notify: bool = True) -> None:
        """Set offsets for all chambers at once."""
        if len(offsets) != 3:
            raise ValueError(f"Expected 3 offsets, got {len(offsets)}")
        
        for i, offset in enumerate(offsets, 1):
            self.set_chamber_offset(i, offset, notify=False)
        
        if notify:
            self._notify_observers('all_chamber_offsets', offsets)
    
    def reset_chamber_offsets(self, notify: bool = True) -> None:
        """Reset all chamber offsets to default values."""
        default_offsets = [CALIBRATION_CONFIG['DEFAULT_OFFSET']] * 3
        self.set_all_chamber_offsets(default_offsets, notify)
    
    def get_all_chamber_settings(self) -> List[Dict[str, Any]]:
        """Get settings for all chambers."""
        return [self.get_chamber_settings(i) for i in range(1, 4)]
    
    def set_all_chamber_settings(self, settings_list: List[Dict[str, Any]], notify: bool = True) -> None:
        """Update settings for all chambers at once."""
        if len(settings_list) != 3:
            raise ValueError(f"Expected 3 chamber settings, got {len(settings_list)}")
        
        for i, chamber_settings in enumerate(settings_list, 1):
            self.set_chamber_settings(i, chamber_settings, notify=False)
        
        if notify:
            self._notify_observers('all_chambers', settings_list)
    
    def reset_to_defaults(self, notify: bool = True) -> None:
        """Reset all settings to their default values."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Reset system settings
                cursor.execute('DELETE FROM system_settings')
                self._create_default_system_settings(cursor)
                
                # Reset chamber configurations
                cursor.execute('DELETE FROM chamber_configurations')
                self._create_default_chamber_configurations(cursor)
                
                conn.commit()
            
            # Reload settings
            self._load_all_settings()
            
            self.logger.info("Settings reset to defaults")
            
            if notify:
                self._notify_observers('settings_reset', None)
                
        except Exception as e:
            self.logger.error(f"Error resetting to defaults: {e}")
    
    def validate_chamber_offset(self, offset: float) -> Tuple[bool, str]:
        """Validate a chamber offset value."""
        try:
            offset = float(offset)
            
            if offset < CALIBRATION_CONFIG['MIN_OFFSET']:
                return False, f"Offset cannot be less than {CALIBRATION_CONFIG['MIN_OFFSET']} mbar"
            
            if offset > CALIBRATION_CONFIG['MAX_OFFSET']:
                return False, f"Offset cannot be greater than {CALIBRATION_CONFIG['MAX_OFFSET']} mbar"
            
            return True, "Valid offset"
            
        except ValueError:
            return False, "Offset must be a valid number"
    
    def get_calibration_config(self) -> Dict[str, Any]:
        """Get the current calibration configuration."""
        return {
            'method': self.settings.get('calibration_method', CALIBRATION_CONFIG['METHOD']),
            'max_offset': CALIBRATION_CONFIG['MAX_OFFSET'],
            'min_offset': CALIBRATION_CONFIG['MIN_OFFSET'],
            'default_offset': CALIBRATION_CONFIG['DEFAULT_OFFSET'],
            'precision': CALIBRATION_CONFIG['OFFSET_PRECISION']
        }
    
    def validate_settings_integrity(self) -> Dict[str, Any]:
        """Validate settings integrity and return diagnostics."""
        diagnostics = {
            'database_accessible': False,
            'critical_settings_present': False,
            'type_validation_passed': False,
            'require_login_value': None,
            'require_login_type': None,
            'session_timeout_value': None,
            'session_timeout_type': None,
            'total_settings': len(self.settings),
            'issues': [],
            'warnings': []
        }
        
        try:
            # Check database accessibility
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT COUNT(*) FROM system_settings')
                diagnostics['database_accessible'] = True
            
            # Check critical settings
            require_login = self.get_setting('require_login')
            session_timeout = self.get_setting('session_timeout')
            
            diagnostics['require_login_value'] = require_login
            diagnostics['require_login_type'] = type(require_login).__name__
            diagnostics['session_timeout_value'] = session_timeout
            diagnostics['session_timeout_type'] = type(session_timeout).__name__
            
            if require_login is not None and session_timeout is not None:
                diagnostics['critical_settings_present'] = True
            else:
                diagnostics['issues'].append("Critical settings missing or None")
            
            # Type validation
            type_issues = []
            if not isinstance(require_login, bool):
                type_issues.append(f"require_login should be bool, got {type(require_login).__name__}")
            
            if not isinstance(session_timeout, (int, float)):
                type_issues.append(f"session_timeout should be int/float, got {type(session_timeout).__name__}")
            elif session_timeout < 0:
                type_issues.append("session_timeout is negative")
            
            if not type_issues:
                diagnostics['type_validation_passed'] = True
            else:
                diagnostics['issues'].extend(type_issues)
            
        except Exception as e:
            diagnostics['issues'].append(f"Validation error: {e}")
        
        return diagnostics

