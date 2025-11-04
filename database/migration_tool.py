#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Database Migration Tool for Multi-Chamber Test Application.

This module provides tools to migrate data from the old fragmented database
architecture to the new unified database.

Migration Steps:
1. Backup existing databases
2. Create unified database
3. Migrate users and roles
4. Migrate test results
5. Migrate references
6. Migrate calibration data
7. Migrate settings
8. Validate migration
"""

import os
import sqlite3
import csv
import shutil
import logging
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

from .unified_db import UnifiedDatabase


class DatabaseMigration:
    """
    Manager for migrating from old database structure to unified database.
    """
    
    def __init__(self, data_dir: Optional[str] = None):
        """
        Initialize the migration manager.
        
        Args:
            data_dir: Directory containing the old database files
        """
        self.logger = logging.getLogger('DatabaseMigration')
        self._setup_logger()
        
        if data_dir is None:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
            data_dir = os.path.join(base_dir, "data")
        
        self.data_dir = data_dir
        
        # Old database paths
        self.old_user_db = os.path.join(data_dir, "techmac_users.db")
        self.old_test_results_db = os.path.join(data_dir, "test_results.db")
        
        # Try to find reference and calibration databases
        desktop_path = os.path.expanduser("~/Desktop")
        self.old_reference_db = self._find_database(
            [os.path.join(desktop_path, "techmac_reference.db"),
             os.path.join(data_dir, "techmac_reference.db")]
        )
        self.old_calibration_db = self._find_database(
            [os.path.join(desktop_path, "techmac_calibration.db"),
             os.path.join(data_dir, "techmac_calibration.db")]
        )
        
        # Old settings file
        self.old_settings_csv = os.path.join(desktop_path, "techmac_settings.csv")
        if not os.path.exists(self.old_settings_csv):
            self.old_settings_csv = None
        
        # Backup directory
        self.backup_dir = os.path.join(data_dir, "migration_backup")
        
        self.logger.info("Database migration manager initialized")
    
    def _setup_logger(self):
        """Configure logging for the migration manager."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def _find_database(self, paths: List[str]) -> Optional[str]:
        """
        Find a database file from a list of possible paths.
        
        Args:
            paths: List of possible database paths
            
        Returns:
            Path to the database if found, None otherwise
        """
        for path in paths:
            if os.path.exists(path):
                return path
        return None
    
    def check_migration_needed(self) -> Tuple[bool, Dict[str, Any]]:
        """
        Check if migration is needed and what databases are available.
        
        Returns:
            Tuple of (migration_needed, database_status)
        """
        status = {
            'user_db_exists': os.path.exists(self.old_user_db),
            'test_results_db_exists': os.path.exists(self.old_test_results_db),
            'reference_db_exists': self.old_reference_db is not None,
            'calibration_db_exists': self.old_calibration_db is not None,
            'settings_csv_exists': self.old_settings_csv is not None,
            'unified_db_exists': os.path.exists(os.path.join(self.data_dir, "techmac_unified.db"))
        }
        
        # Migration is needed if any old databases exist and unified doesn't
        migration_needed = (
            (status['user_db_exists'] or status['test_results_db_exists'] or
             status['reference_db_exists'] or status['calibration_db_exists']) and
            not status['unified_db_exists']
        )
        
        return migration_needed, status
    
    def create_backup(self) -> bool:
        """
        Create backups of all existing databases and settings.
        
        Returns:
            bool: True if backup successful, False otherwise
        """
        try:
            # Create backup directory with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{self.backup_dir}_{timestamp}"
            os.makedirs(backup_path, exist_ok=True)
            
            self.logger.info(f"Creating backup in: {backup_path}")
            
            # Backup each database if it exists
            backups_created = 0
            
            if os.path.exists(self.old_user_db):
                shutil.copy2(self.old_user_db, os.path.join(backup_path, "techmac_users.db"))
                backups_created += 1
                self.logger.info("Backed up user database")
            
            if os.path.exists(self.old_test_results_db):
                shutil.copy2(self.old_test_results_db, os.path.join(backup_path, "test_results.db"))
                backups_created += 1
                self.logger.info("Backed up test results database")
            
            if self.old_reference_db:
                shutil.copy2(self.old_reference_db, os.path.join(backup_path, "techmac_reference.db"))
                backups_created += 1
                self.logger.info("Backed up reference database")
            
            if self.old_calibration_db:
                shutil.copy2(self.old_calibration_db, os.path.join(backup_path, "techmac_calibration.db"))
                backups_created += 1
                self.logger.info("Backed up calibration database")
            
            if self.old_settings_csv:
                shutil.copy2(self.old_settings_csv, os.path.join(backup_path, "techmac_settings.csv"))
                backups_created += 1
                self.logger.info("Backed up settings CSV")
            
            # Create backup manifest
            manifest = {
                'backup_date': datetime.now().isoformat(),
                'files_backed_up': backups_created,
                'backup_path': backup_path
            }
            
            import json
            with open(os.path.join(backup_path, "backup_manifest.json"), 'w') as f:
                json.dump(manifest, f, indent=2)
            
            self.logger.info(f"Backup completed: {backups_created} files backed up")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating backup: {e}")
            return False
    
    def migrate_users(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """
        Migrate users from old user database to unified database.
        
        Args:
            unified_db: Unified database instance
            
        Returns:
            Tuple of (users_migrated, errors)
        """
        if not os.path.exists(self.old_user_db):
            self.logger.warning("Old user database not found, skipping user migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating users...")
            
            # Map role names to role IDs
            role_map = {
                'ADMIN': 1,
                'MAINTENANCE': 2,
                'OPERATOR': 3,
                'NONE': 4
            }
            
            old_conn = sqlite3.connect(self.old_user_db)
            old_cursor = old_conn.cursor()
            
            # Get users from old database
            try:
                old_cursor.execute('''
                    SELECT username, id_number, password_hash, role, created_at, last_login
                    FROM users
                ''')
                users = old_cursor.fetchall()
            except sqlite3.OperationalError as e:
                self.logger.warning(f"Schema mismatch in old database: {e}")
                # Try without id_number
                old_cursor.execute('''
                    SELECT username, password_hash, role, created_at, last_login
                    FROM users
                ''')
                users = [(u[0], u[0], u[1], u[2], u[3], u[4]) for u in old_cursor.fetchall()]
            
            old_conn.close()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                for user in users:
                    try:
                        username = user[0]
                        id_number = user[1] if user[1] else username
                        password_hash = user[2]
                        role = user[3]
                        created_at = user[4]
                        last_login = user[5]
                        
                        role_id = role_map.get(role, 3)  # Default to OPERATOR
                        
                        # Check if user already exists
                        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
                        existing = cursor.fetchone()
                        
                        if existing:
                            self.logger.debug(f"User {username} already exists, skipping")
                            continue
                        
                        # Insert user
                        cursor.execute('''
                            INSERT INTO users (username, id_number, password_hash, role_id, created_at, last_login)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (username, id_number, password_hash, role_id, created_at, last_login))
                        
                        migrated_count += 1
                        self.logger.debug(f"Migrated user: {username}")
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating user {user[0]}: {e}")
                        error_count += 1
                
                conn.commit()
            
            self.logger.info(f"User migration completed: {migrated_count} users migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during user migration: {e}")
            return 0, 1
    
    def migrate_test_results(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """
        Migrate test results from old database to unified database.
        
        Args:
            unified_db: Unified database instance
            
        Returns:
            Tuple of (tests_migrated, errors)
        """
        if not os.path.exists(self.old_test_results_db):
            self.logger.warning("Old test results database not found, skipping test results migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating test results...")
            
            old_conn = sqlite3.connect(self.old_test_results_db)
            old_cursor = old_conn.cursor()
            
            # Get test results
            old_cursor.execute('''
                SELECT id, timestamp, operator_id, operator_name, reference, 
                       test_mode, test_duration, overall_result
                FROM test_results
            ''')
            test_results = old_cursor.fetchall()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                for test in test_results:
                    try:
                        old_test_id = test[0]
                        timestamp = test[1]
                        operator_id_str = test[2]
                        operator_name = test[3]
                        reference_barcode = test[4]
                        test_mode = test[5]
                        test_duration = test[6]
                        overall_result = test[7]
                        
                        # Find operator user ID by username (operator_id was TEXT in old DB)
                        cursor.execute('SELECT id FROM users WHERE username = ? OR id_number = ?', 
                                     (operator_id_str, operator_id_str))
                        operator = cursor.fetchone()
                        operator_id = operator[0] if operator else 1  # Default to first user
                        
                        # Find reference ID by barcode
                        reference_id = None
                        if reference_barcode and reference_barcode != 'N/A':
                            cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (reference_barcode,))
                            ref = cursor.fetchone()
                            reference_id = ref[0] if ref else None
                        
                        # Insert test run
                        cursor.execute('''
                            INSERT INTO test_runs 
                            (timestamp, operator_id, reference_id, reference_barcode, 
                             test_mode, test_duration, overall_result)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        ''', (timestamp, operator_id, reference_id, reference_barcode,
                             test_mode, test_duration, overall_result))
                        
                        new_test_id = cursor.lastrowid
                        
                        # Get chamber results for this test
                        old_cursor.execute('''
                            SELECT chamber_id, enabled, pressure_target, pressure_threshold,
                                   pressure_tolerance, final_pressure, result
                            FROM chamber_results
                            WHERE test_id = ?
                        ''', (old_test_id,))
                        chamber_results = old_cursor.fetchall()
                        
                        # Insert chamber results
                        for chamber in chamber_results:
                            cursor.execute('''
                                INSERT INTO chamber_test_results
                                (test_run_id, chamber_number, is_enabled, pressure_target,
                                 pressure_threshold, pressure_tolerance, final_pressure, result)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (new_test_id, chamber[0], chamber[1], chamber[2],
                                 chamber[3], chamber[4], chamber[5], chamber[6]))
                        
                        migrated_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating test {test[0]}: {e}")
                        error_count += 1
                
                conn.commit()
            
            old_conn.close()
            
            self.logger.info(f"Test results migration completed: {migrated_count} tests migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during test results migration: {e}")
            return 0, 1
    
    def migrate_references(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """
        Migrate reference profiles from old database to unified database.
        
        Args:
            unified_db: Unified database instance
            
        Returns:
            Tuple of (references_migrated, errors)
        """
        if not self.old_reference_db:
            self.logger.warning("Old reference database not found, skipping reference migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating references...")
            
            old_conn = sqlite3.connect(self.old_reference_db)
            old_cursor = old_conn.cursor()
            
            # Get references
            old_cursor.execute('''
                SELECT barcode, 
                       ch1_pressure_target, ch1_pressure_threshold, ch1_pressure_tolerance, ch1_enabled,
                       ch2_pressure_target, ch2_pressure_threshold, ch2_pressure_tolerance, ch2_enabled,
                       ch3_pressure_target, ch3_pressure_threshold, ch3_pressure_tolerance, ch3_enabled,
                       test_duration, created_at, last_used
                FROM ref_table
            ''')
            references = old_cursor.fetchall()
            
            old_conn.close()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                for ref in references:
                    try:
                        barcode = ref[0]
                        test_duration = ref[13]
                        created_at = ref[14]
                        last_used = ref[15]
                        
                        # Check if reference already exists
                        cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (barcode,))
                        existing = cursor.fetchone()
                        
                        if existing:
                            self.logger.debug(f"Reference {barcode} already exists, skipping")
                            continue
                        
                        # Insert reference
                        cursor.execute('''
                            INSERT INTO test_references (barcode, test_duration, created_at, last_used)
                            VALUES (?, ?, ?, ?)
                        ''', (barcode, test_duration, created_at, last_used))
                        
                        reference_id = cursor.lastrowid
                        
                        # Insert chamber settings for this reference
                        chambers = [
                            (1, ref[1], ref[2], ref[3], ref[4]),   # Chamber 1
                            (2, ref[5], ref[6], ref[7], ref[8]),   # Chamber 2
                            (3, ref[9], ref[10], ref[11], ref[12])  # Chamber 3
                        ]
                        
                        for chamber in chambers:
                            cursor.execute('''
                                INSERT INTO reference_chamber_settings
                                (reference_id, chamber_number, pressure_target, pressure_threshold,
                                 pressure_tolerance, is_enabled)
                                VALUES (?, ?, ?, ?, ?, ?)
                            ''', (reference_id, chamber[0], chamber[1], chamber[2], chamber[3], chamber[4]))
                        
                        migrated_count += 1
                        self.logger.debug(f"Migrated reference: {barcode}")
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating reference {ref[0]}: {e}")
                        error_count += 1
                
                conn.commit()
            
            self.logger.info(f"Reference migration completed: {migrated_count} references migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during reference migration: {e}")
            return 0, 1
    
    def migrate_calibration(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """
        Migrate calibration data from old database to unified database.
        
        Args:
            unified_db: Unified database instance
            
        Returns:
            Tuple of (offsets_migrated, errors)
        """
        if not self.old_calibration_db:
            self.logger.warning("Old calibration database not found, skipping calibration migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating calibration data...")
            
            old_conn = sqlite3.connect(self.old_calibration_db)
            old_cursor = old_conn.cursor()
            
            # Get chamber offsets
            old_cursor.execute('''
                SELECT chamber_id, offset_value, offset_date, is_active
                FROM chamber_offsets
            ''')
            offsets = old_cursor.fetchall()
            
            old_conn.close()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Group offsets by date to create calibration events
                events = {}
                for offset in offsets:
                    chamber_id = offset[0]
                    offset_value = offset[1]
                    offset_date = offset[2]
                    is_active = offset[3]
                    
                    if offset_date not in events:
                        events[offset_date] = []
                    
                    events[offset_date].append((chamber_id, offset_value, is_active))
                
                # Create calibration events and offsets
                for date, chamber_offsets in events.items():
                    try:
                        # Create calibration event
                        cursor.execute('''
                            INSERT INTO calibration_events (performed_at, calibration_type, notes)
                            VALUES (?, ?, ?)
                        ''', (date, 'offset', 'Migrated from old database'))
                        
                        event_id = cursor.lastrowid
                        
                        # Insert offsets for this event
                        for chamber_id, offset_value, is_active in chamber_offsets:
                            cursor.execute('''
                                INSERT INTO chamber_offsets
                                (calibration_event_id, chamber_number, offset_value, applied_at, is_active)
                                VALUES (?, ?, ?, ?, ?)
                            ''', (event_id, chamber_id, offset_value, date, is_active))
                            
                            migrated_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating calibration event {date}: {e}")
                        error_count += 1
                
                conn.commit()
            
            self.logger.info(f"Calibration migration completed: {migrated_count} offsets migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during calibration migration: {e}")
            return 0, 1
    
    def migrate_settings(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """
        Migrate settings from CSV file to unified database.
        
        Args:
            unified_db: Unified database instance
            
        Returns:
            Tuple of (settings_migrated, errors)
        """
        if not self.old_settings_csv:
            self.logger.warning("Old settings CSV not found, skipping settings migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating settings...")
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                with open(self.old_settings_csv, 'r', newline='') as csvfile:
                    reader = csv.DictReader(csvfile)
                    
                    for row in reader:
                        try:
                            setting_key = row.get('setting', '').strip()
                            setting_value = row.get('value', '').strip()
                            
                            if not setting_key:
                                continue
                            
                            # Determine setting type
                            setting_type = 'string'
                            if 'enabled' in setting_key or 'require' in setting_key:
                                setting_type = 'boolean'
                            elif 'duration' in setting_key or 'timeout' in setting_key or 'target' in setting_key or 'threshold' in setting_key or 'tolerance' in setting_key:
                                setting_type = 'integer'
                            elif 'offset' in setting_key:
                                setting_type = 'float'
                            
                            # Handle chamber-specific settings vs global settings
                            if setting_key.startswith('chamber'):
                                # Chamber-specific setting
                                parts = setting_key.split('_', 1)
                                if len(parts) == 2:
                                    chamber_part = parts[0]  # e.g., "chamber1"
                                    setting_name = parts[1]  # e.g., "pressure_target"
                                    
                                    chamber_number = int(chamber_part.replace('chamber', ''))
                                    
                                    # Update chamber_configurations table
                                    if setting_name == 'pressure_target':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET pressure_target = ? 
                                            WHERE chamber_number = ?
                                        ''', (float(setting_value), chamber_number))
                                    elif setting_name == 'pressure_threshold':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET pressure_threshold = ? 
                                            WHERE chamber_number = ?
                                        ''', (float(setting_value), chamber_number))
                                    elif setting_name == 'pressure_tolerance':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET pressure_tolerance = ? 
                                            WHERE chamber_number = ?
                                        ''', (float(setting_value), chamber_number))
                                    elif setting_name == 'enabled':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET is_enabled = ? 
                                            WHERE chamber_number = ?
                                        ''', (int(setting_value), chamber_number))
                                    elif setting_name == 'offset':
                                        # Chamber offset is handled in calibration migration
                                        pass
                            else:
                                # Global setting
                                # Update system_settings table
                                cursor.execute('''
                                    INSERT OR REPLACE INTO system_settings 
                                    (setting_key, setting_value, setting_type)
                                    VALUES (?, ?, ?)
                                ''', (setting_key, setting_value, setting_type))
                            
                            migrated_count += 1
                            
                        except Exception as e:
                            self.logger.error(f"Error migrating setting {setting_key}: {e}")
                            error_count += 1
                
                conn.commit()
            
            self.logger.info(f"Settings migration completed: {migrated_count} settings migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during settings migration: {e}")
            return 0, 1
    
    def perform_full_migration(self) -> Dict[str, Any]:
        """
        Perform a full migration of all data to the unified database.
        
        Returns:
            Dictionary containing migration results
        """
        self.logger.info("=" * 70)
        self.logger.info("Starting full database migration")
        self.logger.info("=" * 70)
        
        results = {
            'start_time': datetime.now().isoformat(),
            'backup_created': False,
            'users_migrated': 0,
            'test_results_migrated': 0,
            'references_migrated': 0,
            'calibration_offsets_migrated': 0,
            'settings_migrated': 0,
            'errors': 0,
            'success': False
        }
        
        try:
            # Step 1: Create backup
            self.logger.info("Step 1: Creating backup...")
            results['backup_created'] = self.create_backup()
            if not results['backup_created']:
                self.logger.error("Backup failed, aborting migration")
                return results
            
            # Step 2: Create unified database
            self.logger.info("Step 2: Creating unified database...")
            unified_db = UnifiedDatabase(os.path.join(self.data_dir, "techmac_unified.db"))
            
            # Step 3: Migrate users
            self.logger.info("Step 3: Migrating users...")
            users_migrated, users_errors = self.migrate_users(unified_db)
            results['users_migrated'] = users_migrated
            results['errors'] += users_errors
            
            # Step 4: Migrate references (before test results for FK integrity)
            self.logger.info("Step 4: Migrating references...")
            refs_migrated, refs_errors = self.migrate_references(unified_db)
            results['references_migrated'] = refs_migrated
            results['errors'] += refs_errors
            
            # Step 5: Migrate test results
            self.logger.info("Step 5: Migrating test results...")
            tests_migrated, tests_errors = self.migrate_test_results(unified_db)
            results['test_results_migrated'] = tests_migrated
            results['errors'] += tests_errors
            
            # Step 6: Migrate calibration data
            self.logger.info("Step 6: Migrating calibration data...")
            cal_migrated, cal_errors = self.migrate_calibration(unified_db)
            results['calibration_offsets_migrated'] = cal_migrated
            results['errors'] += cal_errors
            
            # Step 7: Migrate settings
            self.logger.info("Step 7: Migrating settings...")
            settings_migrated, settings_errors = self.migrate_settings(unified_db)
            results['settings_migrated'] = settings_migrated
            results['errors'] += settings_errors
            
            # Step 8: Vacuum database
            self.logger.info("Step 8: Optimizing database...")
            unified_db.vacuum()
            
            results['success'] = True
            results['end_time'] = datetime.now().isoformat()
            
            self.logger.info("=" * 70)
            self.logger.info("Migration completed successfully!")
            self.logger.info(f"Users migrated: {results['users_migrated']}")
            self.logger.info(f"Test results migrated: {results['test_results_migrated']}")
            self.logger.info(f"References migrated: {results['references_migrated']}")
            self.logger.info(f"Calibration offsets migrated: {results['calibration_offsets_migrated']}")
            self.logger.info(f"Settings migrated: {results['settings_migrated']}")
            self.logger.info(f"Total errors: {results['errors']}")
            self.logger.info("=" * 70)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Fatal error during migration: {e}")
            results['fatal_error'] = str(e)
            results['end_time'] = datetime.now().isoformat()
            return results


if __name__ == "__main__":
    # Run migration from command line
    migration = DatabaseMigration()
    
    # Check if migration is needed
    needed, status = migration.check_migration_needed()
    
    print("Database Migration Status:")
    print(f"  User DB exists: {status['user_db_exists']}")
    print(f"  Test Results DB exists: {status['test_results_db_exists']}")
    print(f"  Reference DB exists: {status['reference_db_exists']}")
    print(f"  Calibration DB exists: {status['calibration_db_exists']}")
    print(f"  Settings CSV exists: {status['settings_csv_exists']}")
    print(f"  Unified DB exists: {status['unified_db_exists']}")
    print(f"\nMigration needed: {needed}")
    
    if needed:
        response = input("\nProceed with migration? (yes/no): ")
        if response.lower() in ['yes', 'y']:
            results = migration.perform_full_migration()
            
            print("\nMigration Results:")
            for key, value in results.items():
                print(f"  {key}: {value}")
        else:
            print("Migration cancelled")
    else:
        print("\nNo migration needed.")

