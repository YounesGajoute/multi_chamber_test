#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Unified Database Manager for the Multi-Chamber Test Application.

This module provides a centralized database manager that consolidates all
application data into a single SQLite database with proper schema design,
foreign keys, and indexes.

Database: techmac_unified.db
Location: multi_chamber_test/data/techmac_unified.db
Version: 1.0.0
"""

import sqlite3
import os
import logging
import hashlib
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Union
from contextlib import contextmanager


class UnifiedDatabase:
    """
    Unified database manager for all application data.
    
    This class provides a single interface for managing users, test results,
    references, calibration data, and system settings.
    """
    
    # Database version for schema migrations
    CURRENT_VERSION = 1
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize the unified database manager.
        
        Args:
            db_path: Path to the database file. If None, uses default path.
        """
        self.logger = logging.getLogger('UnifiedDatabase')
        self._setup_logger()
        
        if db_path is None:
            # Default path in data directory
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
            data_dir = os.path.join(base_dir, "data")
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, "techmac_unified.db")
        
        self.db_path = db_path
        self.logger.info(f"Initializing unified database at: {db_path}")
        
        # Initialize database schema
        self._init_database()
    
    def _setup_logger(self):
        """Configure logging for the database manager."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections.
        
        Ensures proper connection handling and enables foreign keys.
        
        Yields:
            sqlite3.Connection: Database connection
        """
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            self.logger.error(f"Database operation failed: {e}")
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize the database schema if it doesn't exist."""
        try:
            # Check if database exists
            db_exists = os.path.exists(self.db_path)
            
            if db_exists:
                # Check version and migrate if needed
                current_version = self._get_database_version()
                if current_version < self.CURRENT_VERSION:
                    self.logger.info(f"Migrating database from version {current_version} to {self.CURRENT_VERSION}")
                    self._migrate_database(current_version, self.CURRENT_VERSION)
                    return
                elif current_version == self.CURRENT_VERSION:
                    self.logger.info("Database is up to date")
                    return
                else:
                    self.logger.warning(f"Database version {current_version} is newer than expected {self.CURRENT_VERSION}")
                    return
            
            self.logger.info("Creating new unified database schema")
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create all tables
                self._create_core_tables(cursor)
                self._create_reference_tables(cursor)
                self._create_calibration_tables(cursor)
                self._create_test_result_tables(cursor)
                self._create_configuration_tables(cursor)
                self._create_utility_tables(cursor)
                
                # Create default data
                self._insert_default_data(cursor)
                
                conn.commit()
                self.logger.info("Unified database schema created successfully")
                
        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
            raise
    
    def _create_core_tables(self, cursor):
        """Create core user and authentication tables."""
        
        # roles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_name TEXT UNIQUE NOT NULL,
                level INTEGER NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CHECK (role_name IN ('ADMIN', 'MAINTENANCE', 'OPERATOR', 'NONE'))
            )
        ''')
        
        # users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                id_number TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role_id INTEGER NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                created_by INTEGER,
                FOREIGN KEY (role_id) REFERENCES roles(id),
                FOREIGN KEY (created_by) REFERENCES users(id),
                CHECK (username != ''),
                CHECK (id_number != '')
            )
        ''')
        
        # role_permissions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS role_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                permission_type TEXT NOT NULL,
                permission_value TEXT NOT NULL,
                FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
                UNIQUE (role_id, permission_type)
            )
        ''')
        
        # sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # audit_log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER,
                username TEXT,
                event_type TEXT NOT NULL,
                event_category TEXT NOT NULL,
                event_details TEXT,
                success INTEGER NOT NULL DEFAULT 1,
                ip_address TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (event_type != ''),
                CHECK (event_category IN ('AUTH', 'TEST', 'CALIBRATION', 'SETTINGS', 'REFERENCE', 'SYSTEM'))
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_role ON users(role_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_active ON users(is_active)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_role_permissions_role ON role_permissions(role_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(session_token)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_active ON sessions(is_active, expires_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_category ON audit_log(event_category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_type ON audit_log(event_type)')
    
    def _create_reference_tables(self, cursor):
        """Create reference profile tables."""
        
        # test_references table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_references (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                barcode TEXT UNIQUE NOT NULL,
                description TEXT,
                test_duration INTEGER NOT NULL DEFAULT 90,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by INTEGER,
                last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (barcode != ''),
                CHECK (test_duration > 0)
            )
        ''')
        
        # reference_chamber_settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reference_chamber_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference_id INTEGER NOT NULL,
                chamber_number INTEGER NOT NULL,
                pressure_target REAL NOT NULL DEFAULT 150.0,
                pressure_threshold REAL NOT NULL DEFAULT 5.0,
                pressure_tolerance REAL NOT NULL DEFAULT 2.0,
                is_enabled INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (reference_id) REFERENCES test_references(id) ON DELETE CASCADE,
                UNIQUE (reference_id, chamber_number),
                CHECK (chamber_number BETWEEN 1 AND 3),
                CHECK (pressure_target >= 0),
                CHECK (pressure_threshold >= 0),
                CHECK (pressure_tolerance >= 0)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_references_barcode ON test_references(barcode)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_references_active ON test_references(is_active)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_references_last_used ON test_references(last_used)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ref_chamber_reference ON reference_chamber_settings(reference_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ref_chamber_number ON reference_chamber_settings(chamber_number)')
    
    def _create_calibration_tables(self, cursor):
        """Create calibration tables."""
        
        # calibration_events table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS calibration_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                performed_by INTEGER,
                calibration_type TEXT NOT NULL DEFAULT 'offset',
                notes TEXT,
                FOREIGN KEY (performed_by) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (calibration_type IN ('offset', 'full', 'verification'))
            )
        ''')
        
        # chamber_offsets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chamber_offsets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                calibration_event_id INTEGER,
                chamber_number INTEGER NOT NULL,
                offset_value REAL NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (calibration_event_id) REFERENCES calibration_events(id) ON DELETE SET NULL,
                CHECK (chamber_number BETWEEN 1 AND 3),
                CHECK (offset_value BETWEEN -100.0 AND 100.0)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_calibration_timestamp ON calibration_events(performed_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_calibration_user ON calibration_events(performed_by)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_offsets_chamber ON chamber_offsets(chamber_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_offsets_active ON chamber_offsets(chamber_number, is_active)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_offsets_event ON chamber_offsets(calibration_event_id)')
    
    def _create_test_result_tables(self, cursor):
        """Create test result tables."""
        
        # test_runs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                operator_id INTEGER NOT NULL,
                reference_id INTEGER,
                reference_barcode TEXT,
                test_mode TEXT NOT NULL DEFAULT 'manual',
                test_duration INTEGER NOT NULL,
                overall_result INTEGER NOT NULL DEFAULT 0,
                notes TEXT,
                exported INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (operator_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (reference_id) REFERENCES test_references(id) ON DELETE SET NULL,
                CHECK (test_mode IN ('manual', 'reference', 'calibration')),
                CHECK (test_duration > 0)
            )
        ''')
        
        # chamber_test_results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chamber_test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_run_id INTEGER NOT NULL,
                chamber_number INTEGER NOT NULL,
                is_enabled INTEGER NOT NULL DEFAULT 0,
                pressure_target REAL NOT NULL DEFAULT 0.0,
                pressure_threshold REAL NOT NULL DEFAULT 0.0,
                pressure_tolerance REAL NOT NULL DEFAULT 0.0,
                initial_pressure REAL NOT NULL DEFAULT 0.0,
                final_pressure REAL NOT NULL DEFAULT 0.0,
                min_pressure REAL NOT NULL DEFAULT 0.0,
                max_pressure REAL NOT NULL DEFAULT 0.0,
                average_pressure REAL NOT NULL DEFAULT 0.0,
                result INTEGER NOT NULL DEFAULT 0,
                failure_reason TEXT,
                FOREIGN KEY (test_run_id) REFERENCES test_runs(id) ON DELETE CASCADE,
                UNIQUE (test_run_id, chamber_number),
                CHECK (chamber_number BETWEEN 1 AND 3)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_timestamp ON test_runs(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_operator ON test_runs(operator_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_reference ON test_runs(reference_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_barcode ON test_runs(reference_barcode)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_result ON test_runs(overall_result)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chamber_results_test ON chamber_test_results(test_run_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chamber_results_chamber ON chamber_test_results(chamber_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chamber_results_result ON chamber_test_results(result)')
    
    def _create_configuration_tables(self, cursor):
        """Create configuration and settings tables."""
        
        # system_settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT UNIQUE NOT NULL,
                setting_value TEXT NOT NULL,
                setting_type TEXT NOT NULL DEFAULT 'string',
                description TEXT,
                last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                modified_by INTEGER,
                FOREIGN KEY (modified_by) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (setting_key != ''),
                CHECK (setting_type IN ('string', 'integer', 'float', 'boolean', 'json'))
            )
        ''')
        
        # chamber_configurations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chamber_configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chamber_number INTEGER UNIQUE NOT NULL,
                pressure_target REAL NOT NULL DEFAULT 150.0,
                pressure_threshold REAL NOT NULL DEFAULT 5.0,
                pressure_tolerance REAL NOT NULL DEFAULT 2.0,
                is_enabled INTEGER NOT NULL DEFAULT 1,
                inlet_pin INTEGER,
                outlet_pin INTEGER,
                description TEXT,
                last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CHECK (chamber_number BETWEEN 1 AND 3)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_settings_key ON system_settings(setting_key)')
    
    def _create_utility_tables(self, cursor):
        """Create utility tables."""
        
        # database_version table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS database_version (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                version INTEGER NOT NULL,
                migration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                description TEXT
            )
        ''')
    
    def _insert_default_data(self, cursor):
        """Insert default data into the database."""
        
        # Insert default roles
        default_roles = [
            (1, 'ADMIN', 3, 'Full system access'),
            (2, 'MAINTENANCE', 2, 'Calibration and settings access'),
            (3, 'OPERATOR', 1, 'Basic test operation'),
            (4, 'NONE', 0, 'No access (login only)')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO roles (id, role_name, level, description) VALUES (?, ?, ?, ?)',
            default_roles
        )
        
        # Insert default role permissions
        default_permissions = [
            # ADMIN - full access
            (1, 'tabs', json.dumps(['login', 'main', 'settings', 'calibration', 'reference'])),
            (1, 'permissions', json.dumps(['basic_operations', 'calibration', 'settings', 'user_management'])),
            # MAINTENANCE - calibration and settings
            (2, 'tabs', json.dumps(['login', 'main', 'settings', 'calibration', 'reference'])),
            (2, 'permissions', json.dumps(['basic_operations', 'calibration', 'settings'])),
            # OPERATOR - basic operations only
            (3, 'tabs', json.dumps(['login', 'main'])),
            (3, 'permissions', json.dumps(['basic_operations'])),
            # NONE - login only
            (4, 'tabs', json.dumps(['login'])),
            (4, 'permissions', json.dumps([]))
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO role_permissions (role_id, permission_type, permission_value) VALUES (?, ?, ?)',
            default_permissions
        )
        
        # Insert default users (with password "9012")
        default_password_hash = hashlib.sha256("9012".encode()).hexdigest()
        default_users = [
            ('admin', 'admin', default_password_hash, 1),
            ('maintenance', 'maintenance', default_password_hash, 2),
            ('operator', 'operator', default_password_hash, 3)
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO users (username, id_number, password_hash, role_id) VALUES (?, ?, ?, ?)',
            default_users
        )
        
        # Insert default system settings
        default_settings = [
            ('test_duration', '90', 'integer', 'Default test duration in seconds'),
            ('test_mode', 'reference', 'string', 'Default test mode'),
            ('require_login', 'false', 'boolean', 'Require login for system access'),
            ('session_timeout', '600', 'integer', 'Session timeout in seconds'),
            ('max_pressure', '600', 'integer', 'Maximum allowable pressure in mbar'),
            ('auto_export', 'false', 'boolean', 'Automatically export test results'),
            ('calibration_method', 'offset_only', 'string', 'Calibration method')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO system_settings (setting_key, setting_value, setting_type, description) VALUES (?, ?, ?, ?)',
            default_settings
        )
        
        # Insert default chamber configurations
        default_chambers = [
            (1, 150.0, 5.0, 2.0, 1, 24, 27, 'Chamber 1'),
            (2, 150.0, 5.0, 2.0, 1, 6, 22, 'Chamber 2'),
            (3, 150.0, 5.0, 2.0, 1, 13, 17, 'Chamber 3')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO chamber_configurations (chamber_number, pressure_target, pressure_threshold, pressure_tolerance, is_enabled, inlet_pin, outlet_pin, description) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            default_chambers
        )
        
        # Insert database version
        cursor.execute(
            'INSERT OR IGNORE INTO database_version (id, version, description) VALUES (?, ?, ?)',
            (1, self.CURRENT_VERSION, 'Initial unified database schema')
        )
        
        self.logger.info("Default data inserted successfully")
    
    def _get_database_version(self) -> int:
        """Get the current database version."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT version FROM database_version WHERE id = 1')
                result = cursor.fetchone()
                return result[0] if result else 0
        except sqlite3.OperationalError:
            return 0
    
    def _migrate_database(self, from_version: int, to_version: int):
        """
        Migrate database from one version to another.
        
        Args:
            from_version: Current database version
            to_version: Target database version
        """
        self.logger.info(f"Migrating database from version {from_version} to {to_version}")
        
        # Placeholder for future migrations
        # Each migration would be implemented as a separate method
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE database_version SET version = ?, migration_date = ? WHERE id = 1',
                (to_version, datetime.now())
            )
            conn.commit()
        
        self.logger.info("Database migration completed successfully")
    
    # ==========================================================================
    # Public API Methods
    # ==========================================================================
    
    def vacuum(self) -> bool:
        """
        Vacuum the database to optimize storage and performance.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                conn.execute('VACUUM')
            self.logger.info("Database vacuumed successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error vacuuming database: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        Get information about the database.
        
        Returns:
            Dictionary containing database information
        """
        try:
            info = {
                'database_path': self.db_path,
                'file_size': os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0,
                'version': self._get_database_version()
            }
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get table counts
                tables = [
                    'users', 'test_runs', 'chamber_test_results',
                    'test_references', 'reference_chamber_settings',
                    'calibration_events', 'chamber_offsets',
                    'audit_log', 'sessions'
                ]
                
                for table in tables:
                    cursor.execute(f'SELECT COUNT(*) FROM {table}')
                    info[f'{table}_count'] = cursor.fetchone()[0]
                
                # Get SQLite version
                cursor.execute('SELECT sqlite_version()')
                info['sqlite_version'] = cursor.fetchone()[0]
            
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting database info: {e}")
            return {
                'database_path': self.db_path,
                'error': str(e)
            }
    
    def backup_database(self, backup_path: str) -> bool:
        """
        Create a backup of the database.
        
        Args:
            backup_path: Path to save the backup file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            import shutil
            shutil.copy2(self.db_path, backup_path)
            self.logger.info(f"Database backed up to: {backup_path}")
            return True
        except Exception as e:
            self.logger.error(f"Error backing up database: {e}")
            return False


# Singleton instance
_unified_db_instance = None

def get_unified_database(db_path: Optional[str] = None) -> UnifiedDatabase:
    """
    Get the singleton instance of the unified database.
    
    Args:
        db_path: Path to the database file (only used on first call)
        
    Returns:
        UnifiedDatabase: The unified database instance
    """
    global _unified_db_instance
    if _unified_db_instance is None:
        _unified_db_instance = UnifiedDatabase(db_path)
    return _unified_db_instance

