#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Database Adapter Classes for Multi-Chamber Test Application.

This module provides adapter classes that wrap the unified database
and provide the same interface as the old database modules. This allows
for backward compatibility during the migration period.

These adapters can be used as drop-in replacements for:
- UserDB
- ReferenceDatabase
- TestResultDatabase
- CalibrationDatabase

Usage:
    from database.adapters import UnifiedUserDB, UnifiedReferenceDB, etc.
    
    # Drop-in replacement for old UserDB
    user_db = UnifiedUserDB()
    role = user_db.authenticate_user(username, password)
"""

import logging
import hashlib
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Union

from .unified_db import get_unified_database


class UnifiedUserDB:
    """
    Adapter class that provides UserDB interface using unified database.
    
    This class wraps the unified database and provides the same methods
    as the old UserDB class, allowing for seamless migration.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the unified user database adapter."""
        self.logger = logging.getLogger('UnifiedUserDB')
        self.db = get_unified_database(db_path)
        
    def authenticate_user(self, username: str, password: str) -> Optional[str]:
        """
        Authenticate a user with username and password.
        
        Args:
            username: User's username
            password: User's password
            
        Returns:
            str: User's role if authentication successful, None otherwise
        """
        if not username or not password:
            return None
            
        try:
            # Hash the password
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get role with JOIN
                cursor.execute('''
                    SELECT r.role_name, u.id
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    WHERE u.username = ? AND u.password_hash = ? AND u.is_active = 1
                ''', (username, password_hash))
                
                result = cursor.fetchone()
                
                # Log authentication attempt
                cursor.execute('''
                    INSERT INTO audit_log (user_id, username, event_type, event_category, success)
                    VALUES (?, ?, 'login', 'AUTH', ?)
                ''', (result[1] if result else None, username, 1 if result else 0))
                
                # Update last login if successful
                if result:
                    cursor.execute('''
                        UPDATE users SET last_login = CURRENT_TIMESTAMP
                        WHERE id = ?
                    ''', (result[1],))
                
                conn.commit()
                
                return result[0] if result else None
                
        except Exception as e:
            self.logger.error(f"Error authenticating user: {e}")
            return None
    
    def create_user(self, username: str, id_number: str, password: str, role: str) -> bool:
        """Create or update a user."""
        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get role_id
                cursor.execute('SELECT id FROM roles WHERE role_name = ?', (role,))
                role_row = cursor.fetchone()
                if not role_row:
                    self.logger.error(f"Invalid role: {role}")
                    return False
                role_id = role_row[0]
                
                # Check if user exists
                cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
                existing = cursor.fetchone()
                
                if existing:
                    # Update existing user
                    cursor.execute('''
                        UPDATE users 
                        SET password_hash = ?, role_id = ?, id_number = ?
                        WHERE username = ?
                    ''', (password_hash, role_id, id_number, username))
                else:
                    # Insert new user
                    cursor.execute('''
                        INSERT INTO users (username, id_number, password_hash, role_id)
                        VALUES (?, ?, ?, ?)
                    ''', (username, id_number, password_hash, role_id))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error creating user: {e}")
            return False
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get information about a user."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT u.id, u.username, u.id_number, r.role_name, u.created_at, u.last_login
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    WHERE u.username = ?
                ''', (username,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'username': row[1],
                        'id_number': row[2],
                        'role': row[3],
                        'created_at': row[4],
                        'last_login': row[5]
                    }
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting user: {e}")
            return None
    
    def get_all_users(self) -> List[Tuple[str, str]]:
        """Get all users in the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT u.username, r.role_name
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    ORDER BY u.username
                ''')
                return cursor.fetchall()
                
        except Exception as e:
            self.logger.error(f"Error getting all users: {e}")
            return []
    
    def reset_user_password(self, username: str, new_password: str) -> bool:
        """Reset a user's password."""
        try:
            password_hash = hashlib.sha256(new_password.encode()).hexdigest()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE users SET password_hash = ? WHERE username = ?
                ''', (password_hash, username))
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error resetting password: {e}")
            return False
    
    def update_user_role(self, username: str, new_role: str) -> bool:
        """Update a user's role."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get role_id
                cursor.execute('SELECT id FROM roles WHERE role_name = ?', (new_role,))
                role_row = cursor.fetchone()
                if not role_row:
                    return False
                role_id = role_row[0]
                
                # Update user
                cursor.execute('''
                    UPDATE users SET role_id = ? WHERE username = ?
                ''', (role_id, username))
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error updating user role: {e}")
            return False
    
    def delete_user(self, username: str) -> bool:
        """Delete a user."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM users WHERE username = ?', (username,))
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error deleting user: {e}")
            return False
    
    def get_role_permissions(self, role: str) -> Optional[Dict[str, Any]]:
        """Get permissions for a specific role."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get role info
                cursor.execute('''
                    SELECT id, level FROM roles WHERE role_name = ?
                ''', (role,))
                role_row = cursor.fetchone()
                if not role_row:
                    return None
                
                role_id, level = role_row
                
                # Get permissions
                cursor.execute('''
                    SELECT permission_type, permission_value
                    FROM role_permissions
                    WHERE role_id = ?
                ''', (role_id,))
                
                permissions = {}
                tabs = []
                perms = []
                
                for perm_row in cursor.fetchall():
                    perm_type, perm_value = perm_row
                    if perm_type == 'tabs':
                        tabs = json.loads(perm_value)
                    elif perm_type == 'permissions':
                        perms = json.loads(perm_value)
                
                return {
                    'role': role,
                    'level': level,
                    'permissions': perms,
                    'tabs': tabs
                }
                
        except Exception as e:
            self.logger.error(f"Error getting role permissions: {e}")
            return None
    
    def get_all_role_permissions(self) -> Dict[str, Dict[str, Any]]:
        """Get permissions for all roles."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get all roles
                cursor.execute('SELECT id, role_name, level FROM roles')
                roles = cursor.fetchall()
                
                result = {}
                for role_id, role_name, level in roles:
                    # Get permissions for this role
                    cursor.execute('''
                        SELECT permission_type, permission_value
                        FROM role_permissions
                        WHERE role_id = ?
                    ''', (role_id,))
                    
                    tabs = []
                    perms = []
                    for perm_row in cursor.fetchall():
                        perm_type, perm_value = perm_row
                        if perm_type == 'tabs':
                            tabs = json.loads(perm_value)
                        elif perm_type == 'permissions':
                            perms = json.loads(perm_value)
                    
                    result[role_name] = {
                        'level': level,
                        'permissions': perms,
                        'tabs': tabs
                    }
                
                return result
                
        except Exception as e:
            self.logger.error(f"Error getting all role permissions: {e}")
            return {}
    
    def update_role_permissions(self, role: str, level: Optional[int] = None, 
                               permissions: Optional[List[str]] = None,
                               tabs: Optional[List[str]] = None) -> bool:
        """Update permissions for a specific role."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get role_id
                cursor.execute('SELECT id FROM roles WHERE role_name = ?', (role,))
                role_row = cursor.fetchone()
                if not role_row:
                    return False
                role_id = role_row[0]
                
                # Update level if provided
                if level is not None:
                    cursor.execute('UPDATE roles SET level = ? WHERE id = ?', (level, role_id))
                
                # Update permissions
                if permissions is not None:
                    cursor.execute('''
                        INSERT OR REPLACE INTO role_permissions (role_id, permission_type, permission_value)
                        VALUES (?, 'permissions', ?)
                    ''', (role_id, json.dumps(permissions)))
                
                # Update tabs
                if tabs is not None:
                    cursor.execute('''
                        INSERT OR REPLACE INTO role_permissions (role_id, permission_type, permission_value)
                        VALUES (?, 'tabs', ?)
                    ''', (role_id, json.dumps(tabs)))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error updating role permissions: {e}")
            return False


class UnifiedReferenceDB:
    """
    Adapter class that provides ReferenceDatabase interface using unified database.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the unified reference database adapter."""
        self.logger = logging.getLogger('UnifiedReferenceDB')
        self.db = get_unified_database(db_path)
    
    def save_reference(self, barcode: str, chamber_settings: List[Dict[str, Any]], 
                      test_duration: int = 90) -> bool:
        """Save a reference profile to the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if reference exists
                cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (barcode,))
                existing = cursor.fetchone()
                
                if existing:
                    # Update existing reference
                    reference_id = existing[0]
                    cursor.execute('''
                        UPDATE test_references 
                        SET test_duration = ?, last_modified = CURRENT_TIMESTAMP
                        WHERE id = ?
                    ''', (test_duration, reference_id))
                    
                    # Delete old chamber settings
                    cursor.execute('''
                        DELETE FROM reference_chamber_settings WHERE reference_id = ?
                    ''', (reference_id,))
                else:
                    # Insert new reference
                    cursor.execute('''
                        INSERT INTO test_references (barcode, test_duration)
                        VALUES (?, ?)
                    ''', (barcode, test_duration))
                    reference_id = cursor.lastrowid
                
                # Insert chamber settings
                for i, settings in enumerate(chamber_settings, 1):
                    cursor.execute('''
                        INSERT INTO reference_chamber_settings
                        (reference_id, chamber_number, pressure_target, pressure_threshold,
                         pressure_tolerance, is_enabled)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (reference_id, i, 
                          settings['pressure_target'],
                          settings['pressure_threshold'],
                          settings['pressure_tolerance'],
                          1 if settings['enabled'] else 0))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving reference: {e}")
            return False
    
    def load_reference(self, barcode: str) -> Optional[Dict[str, Any]]:
        """Load a reference profile from the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get reference
                cursor.execute('''
                    SELECT id, test_duration
                    FROM test_references
                    WHERE barcode = ? AND is_active = 1
                ''', (barcode,))
                
                ref_row = cursor.fetchone()
                if not ref_row:
                    return None
                
                reference_id, test_duration = ref_row
                
                # Update last used
                cursor.execute('''
                    UPDATE test_references SET last_used = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (reference_id,))
                
                # Get chamber settings
                cursor.execute('''
                    SELECT chamber_number, pressure_target, pressure_threshold,
                           pressure_tolerance, is_enabled
                    FROM reference_chamber_settings
                    WHERE reference_id = ?
                    ORDER BY chamber_number
                ''', (reference_id,))
                
                chambers = []
                for row in cursor.fetchall():
                    chambers.append({
                        'pressure_target': row[1],
                        'pressure_threshold': row[2],
                        'pressure_tolerance': row[3],
                        'enabled': bool(row[4])
                    })
                
                conn.commit()
                
                return {
                    'barcode': barcode,
                    'test_duration': test_duration,
                    'chambers': chambers
                }
                
        except Exception as e:
            self.logger.error(f"Error loading reference: {e}")
            return None
    
    def get_all_references(self) -> List[Dict[str, Any]]:
        """Get all reference profiles from the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get all references
                cursor.execute('''
                    SELECT id, barcode, test_duration, created_at, last_used
                    FROM test_references
                    WHERE is_active = 1
                    ORDER BY last_used DESC
                ''')
                
                references = []
                for row in cursor.fetchall():
                    ref_id, barcode, test_duration, created_at, last_used = row
                    
                    # Get chamber settings
                    cursor.execute('''
                        SELECT chamber_number, pressure_target, pressure_threshold,
                               pressure_tolerance, is_enabled
                        FROM reference_chamber_settings
                        WHERE reference_id = ?
                        ORDER BY chamber_number
                    ''', (ref_id,))
                    
                    chambers = []
                    for ch_row in cursor.fetchall():
                        chambers.append({
                            'pressure_target': ch_row[1],
                            'pressure_threshold': ch_row[2],
                            'pressure_tolerance': ch_row[3],
                            'enabled': bool(ch_row[4])
                        })
                    
                    references.append({
                        'barcode': barcode,
                        'test_duration': test_duration,
                        'created_at': created_at,
                        'last_used': last_used,
                        'chambers': chambers
                    })
                
                return references
                
        except Exception as e:
            self.logger.error(f"Error getting all references: {e}")
            return []
    
    def delete_reference(self, barcode: str) -> bool:
        """Delete a reference profile."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Soft delete by setting is_active = 0
                cursor.execute('''
                    UPDATE test_references SET is_active = 0
                    WHERE barcode = ?
                ''', (barcode,))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error deleting reference: {e}")
            return False
    
    def reference_exists(self, barcode: str) -> bool:
        """Check if a reference exists."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 1 FROM test_references 
                    WHERE barcode = ? AND is_active = 1
                ''', (barcode,))
                return cursor.fetchone() is not None
                
        except Exception as e:
            self.logger.error(f"Error checking reference existence: {e}")
            return False


class UnifiedCalibrationDB:
    """
    Adapter class that provides CalibrationDatabase interface using unified database.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the unified calibration database adapter."""
        self.logger = logging.getLogger('UnifiedCalibrationDB')
        self.db = get_unified_database(db_path)
    
    def save_chamber_offset(self, chamber_id: int, offset: float) -> bool:
        """
        Save an offset value for a chamber.
        
        Args:
            chamber_id: 0-based chamber index (0, 1, 2)
            offset: Offset value in mbar
        """
        try:
            # Convert 0-based chamber_id to 1-based chamber_number for database
            chamber_number = chamber_id + 1
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create calibration event
                cursor.execute('''
                    INSERT INTO calibration_events (calibration_type, notes)
                    VALUES ('offset', 'Automated chamber offset calibration')
                ''')
                event_id = cursor.lastrowid
                
                # Deactivate old offsets
                cursor.execute('''
                    UPDATE chamber_offsets 
                    SET is_active = 0
                    WHERE chamber_number = ? AND is_active = 1
                ''', (chamber_number,))
                
                # Insert new offset
                cursor.execute('''
                    INSERT INTO chamber_offsets
                    (calibration_event_id, chamber_number, offset_value, is_active)
                    VALUES (?, ?, ?, 1)
                ''', (event_id, chamber_number, offset))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving chamber offset: {e}")
            return False
    
    def get_active_chamber_offset(self, chamber_id: int) -> Optional[float]:
        """
        Get the active offset for a chamber.
        
        Args:
            chamber_id: 0-based chamber index (0, 1, 2)
        """
        try:
            # Convert 0-based chamber_id to 1-based chamber_number for database
            chamber_number = chamber_id + 1
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT offset_value
                    FROM chamber_offsets
                    WHERE chamber_number = ? AND is_active = 1
                    ORDER BY applied_at DESC
                    LIMIT 1
                ''', (chamber_number,))
                
                row = cursor.fetchone()
                return row[0] if row else None
                
        except Exception as e:
            self.logger.error(f"Error getting active chamber offset: {e}")
            return None
    
    def get_chamber_offset_history(self, chamber_id: int, limit: int = 10) -> List[dict]:
        """
        Get offset history for a chamber.
        
        Args:
            chamber_id: 0-based chamber index (0, 1, 2)
            limit: Maximum number of history entries to return
        """
        try:
            # Convert 0-based chamber_id to 1-based chamber_number for database
            chamber_number = chamber_id + 1
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT offset_value, applied_at, is_active
                    FROM chamber_offsets
                    WHERE chamber_number = ?
                    ORDER BY applied_at DESC
                    LIMIT ?
                ''', (chamber_number, limit))
                
                offsets = []
                for row in cursor.fetchall():
                    offsets.append({
                        'offset': row[0],
                        'date': datetime.fromisoformat(row[1]),
                        'is_active': bool(row[2])
                    })
                
                return offsets
                
        except Exception as e:
            self.logger.error(f"Error getting chamber offset history: {e}")
            return []


# =============================================================================
# Test Result Database Adapter
# =============================================================================

class UnifiedTestResultDB:
    """
    Adapter class that provides TestResultDatabase interface using unified database.
    
    This adapter maps the old test_results/chamber_results schema to the new
    test_runs/chamber_test_results schema in the unified database.
    """
    
    # Default maximum records to keep
    MAX_RECORDS = 1000
    
    def __init__(self, db_path: Optional[str] = None, max_records: int = MAX_RECORDS):
        """
        Initialize the unified test result database adapter.
        
        Args:
            db_path: Path to the unified database (None for default)
            max_records: Maximum number of records to keep
        """
        self.logger = logging.getLogger('UnifiedTestResultDB')
        self._setup_logger()
        self.db = get_unified_database(db_path)
        self.max_records = max_records
        self.db_path = self.db.db_path  # For compatibility
        self.logger.info(f"UnifiedTestResultDB initialized with max {max_records} records")
    
    def _setup_logger(self):
        """Configure logging for the adapter."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def save_test_result(self, record: Dict[str, Any]) -> bool:
        """
        Save a test result to the unified database.
        
        Args:
            record: Dictionary containing test result data
            
        Returns:
            bool: True if save was successful
        """
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get operator_id - if it's a string (old format), try to find user ID
                operator_id = record.get('operator_id', 'N/A')
                if isinstance(operator_id, str) and operator_id != 'N/A':
                    # Try to find user by username
                    cursor.execute('SELECT id FROM users WHERE username = ?', (operator_id,))
                    user_row = cursor.fetchone()
                    if user_row:
                        operator_id = user_row[0]
                    else:
                        # Default to admin user (ID 1) if user not found
                        operator_id = 1
                elif operator_id == 'N/A':
                    operator_id = 1  # Default to admin
                
                # Get reference_id if reference is provided
                reference_barcode = record.get('reference', 'N/A')
                reference_id = None
                if reference_barcode and reference_barcode != 'N/A':
                    cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (reference_barcode,))
                    ref_row = cursor.fetchone()
                    if ref_row:
                        reference_id = ref_row[0]
                
                # Insert test run
                cursor.execute('''
                    INSERT INTO test_runs 
                    (timestamp, operator_id, reference_id, reference_barcode, test_mode, test_duration, overall_result)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    record['timestamp'],
                    operator_id,
                    reference_id,
                    reference_barcode,
                    record.get('test_mode', 'manual'),
                    record.get('test_duration', 0),
                    1 if record.get('overall_result', False) else 0
                ))
                
                test_run_id = cursor.lastrowid
                
                # Insert chamber results
                for chamber in record.get('chambers', []):
                    # Convert 0-based chamber_id to 1-based chamber_number
                    chamber_id = chamber.get('chamber_id', 0)
                    chamber_number = chamber_id + 1 if chamber_id < 3 else chamber_id
                    
                    cursor.execute('''
                        INSERT INTO chamber_test_results
                        (test_run_id, chamber_number, is_enabled, pressure_target,
                         pressure_threshold, pressure_tolerance, final_pressure, result)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        test_run_id,
                        chamber_number,
                        1 if chamber.get('enabled', False) else 0,
                        chamber.get('pressure_target', 0.0),
                        chamber.get('pressure_threshold', 0.0),
                        chamber.get('pressure_tolerance', 0.0),
                        chamber.get('final_pressure', 0.0),
                        1 if chamber.get('result', False) else 0
                    ))
                
                # Rotate old records if needed
                cursor.execute('SELECT COUNT(*) FROM test_runs')
                total = cursor.fetchone()[0]
                
                if total > self.max_records:
                    overflow = total - self.max_records
                    self.logger.info(f"Rotating {overflow} old test records")
                    
                    cursor.execute('''
                        DELETE FROM test_runs
                        WHERE id IN (
                            SELECT id FROM test_runs
                            ORDER BY timestamp ASC, id ASC
                            LIMIT ?
                        )
                    ''', (overflow,))
                
                conn.commit()
                self.logger.info(f"Saved test result with ID {test_run_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving test result: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _convert_row_to_dict(self, test_row: tuple, chambers: List[tuple]) -> Dict[str, Any]:
        """Convert database rows to the expected dictionary format."""
        test_id, timestamp, operator_id, reference_id, reference_barcode, test_mode, test_duration, overall_result = test_row[:8]
        
        # Get operator name from users table
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT username FROM users WHERE id = ?', (operator_id,))
                user_row = cursor.fetchone()
                operator_name = user_row[0] if user_row else 'N/A'
        except:
            operator_name = 'N/A'
        
        return {
            'id': test_id,
            'timestamp': timestamp,
            'operator_id': str(operator_id),  # Convert to string for backward compatibility
            'operator_name': operator_name,
            'reference': reference_barcode or 'N/A',
            'test_mode': test_mode,
            'test_duration': test_duration,
            'overall_result': bool(overall_result),
            'chambers': [
                {
                    'chamber_id': chamber[1] - 1,  # Convert 1-based to 0-based
                    'enabled': bool(chamber[2]),
                    'pressure_target': chamber[3],
                    'pressure_threshold': chamber[4],
                    'pressure_tolerance': chamber[5],
                    'final_pressure': chamber[6],
                    'result': bool(chamber[7])
                }
                for chamber in chambers
            ]
        }
    
    def get_all_results(self) -> List[Dict[str, Any]]:
        """Get all test results."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    ORDER BY timestamp ASC, id ASC
                ''')
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    # Get chamber results
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting all results: {e}")
            return []
    
    def get_recent_results(self, count: int = 10) -> List[Dict[str, Any]]:
        """Get most recent test results."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    ORDER BY timestamp DESC, id DESC
                    LIMIT ?
                ''', (count,))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting recent results: {e}")
            return []
    
    def get_results_by_operator(self, operator_id: str) -> List[Dict[str, Any]]:
        """Get results for a specific operator."""
        try:
            # Convert string operator_id to integer if needed
            if isinstance(operator_id, str) and operator_id != 'N/A':
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT id FROM users WHERE username = ?', (operator_id,))
                    user_row = cursor.fetchone()
                    if user_row:
                        operator_id = user_row[0]
                    else:
                        return []
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    WHERE operator_id = ?
                    ORDER BY timestamp DESC, id DESC
                ''', (operator_id,))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting results by operator: {e}")
            return []
    
    def get_results_by_reference(self, reference: str) -> List[Dict[str, Any]]:
        """Get results for a specific reference."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    WHERE reference_barcode = ?
                    ORDER BY timestamp DESC, id DESC
                ''', (reference,))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting results by reference: {e}")
            return []
    
    def get_results_by_date_range(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Get results within a date range."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp DESC, id DESC
                ''', (start_date, end_date))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting results by date range: {e}")
            return []
    
    def get_test_statistics(self) -> Dict[str, Any]:
        """Get overall test statistics."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM test_runs')
                total_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE overall_result = 1')
                passed_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE overall_result = 0')
                failed_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT MAX(timestamp) FROM test_runs')
                last_test_time = cursor.fetchone()[0]
                
                return {
                    'total_tests': total_tests,
                    'passed_tests': passed_tests,
                    'failed_tests': failed_tests,
                    'pass_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0,
                    'last_test_time': last_test_time
                }
                
        except Exception as e:
            self.logger.error(f"Error getting test statistics: {e}")
            return {
                'total_tests': 0,
                'passed_tests': 0,
                'failed_tests': 0,
                'pass_rate': 0,
                'last_test_time': None
            }
    
    def get_operator_statistics(self, operator_id: str) -> Dict[str, Any]:
        """Get statistics for a specific operator."""
        try:
            # Convert string operator_id to integer if needed
            if isinstance(operator_id, str) and operator_id != 'N/A':
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT id FROM users WHERE username = ?', (operator_id,))
                    user_row = cursor.fetchone()
                    if user_row:
                        operator_id = user_row[0]
                    else:
                        return {'total_tests': 0, 'passed_tests': 0, 'failed_tests': 0, 'pass_rate': 0}
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE operator_id = ?', (operator_id,))
                total_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE operator_id = ? AND overall_result = 1', (operator_id,))
                passed_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE operator_id = ? AND overall_result = 0', (operator_id,))
                failed_tests = cursor.fetchone()[0]
                
                return {
                    'total_tests': total_tests,
                    'passed_tests': passed_tests,
                    'failed_tests': failed_tests,
                    'pass_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0
                }
                
        except Exception as e:
            self.logger.error(f"Error getting operator statistics: {e}")
            return {'total_tests': 0, 'passed_tests': 0, 'failed_tests': 0, 'pass_rate': 0}
    
    def delete_old_records(self, days_old: int = 90) -> int:
        """Delete records older than specified days."""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_old)).isoformat()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM test_runs WHERE timestamp < ?', (cutoff_date,))
                deleted_count = cursor.rowcount
                conn.commit()
                
                self.logger.info(f"Deleted {deleted_count} old test records")
                return deleted_count
                
        except Exception as e:
            self.logger.error(f"Error deleting old records: {e}")
            return 0
    
    def vacuum_database(self) -> bool:
        """Vacuum the database to reclaim space."""
        try:
            with self.db.get_connection() as conn:
                conn.execute('VACUUM')
            self.logger.info("Database vacuumed successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error vacuuming database: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get database information."""
        return self.db.get_database_info()
    
    def export_to_json(self, filepath: str, test_ids: Optional[List[int]] = None) -> bool:
        """Export test results to JSON file."""
        try:
            results = self.get_all_results() if test_ids is None else [
                r for r in self.get_all_results() if r['id'] in test_ids
            ]
            
            with open(filepath, 'w') as f:
                json.dump(results, f, indent=2)
            
            self.logger.info(f"Exported {len(results)} test results to {filepath}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting to JSON: {e}")
            return False
    
    def import_from_json(self, filepath: str) -> int:
        """Import test results from JSON file."""
        try:
            with open(filepath, 'r') as f:
                results = json.load(f)
            
            imported_count = 0
            for result in results:
                if self.save_test_result(result):
                    imported_count += 1
            
            self.logger.info(f"Imported {imported_count} test results from {filepath}")
            return imported_count
            
        except Exception as e:
            self.logger.error(f"Error importing from JSON: {e}")
            return 0

