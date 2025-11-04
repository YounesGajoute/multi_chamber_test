#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Database Migration: Add Sequential Mode Support
Version: 2.0
Date: 2025-10-31

This script performs the complete database migration to add Sequential mode
support to the Multi-Chamber Test System.

Usage:
    python migrate_sequential_mode.py [--dry-run] [--no-backup]

Options:
    --dry-run       Test migration without making changes
    --no-backup     Skip backup creation (not recommended)
"""

import sqlite3
import os
import sys
import shutil
import logging
import argparse
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('migration.log')
    ]
)

logger = logging.getLogger('DatabaseMigration')


class SequentialModeMigration:
    """Complete database migration for sequential mode feature"""
    
    # Database version
    CURRENT_VERSION = 1
    NEW_VERSION = 2
    
    def __init__(self, dry_run=False, no_backup=False):
        """
        Initialize migration.
        
        Args:
            dry_run: If True, test migration without making changes
            no_backup: If True, skip backup creation
        """
        self.dry_run = dry_run
        self.no_backup = no_backup
        
        # Determine database paths
        base_dir = os.path.abspath(os.path.dirname(__file__))
        data_dir = os.path.join(base_dir, "data")
        
        self.unified_db_path = os.path.join(data_dir, "techmac_unified.db")
        self.counter_db_path = os.path.join(data_dir, "counter.db")
        self.backup_dir = os.path.join("backups", f"migration_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        
        # Ensure data directory exists
        os.makedirs(data_dir, exist_ok=True)
        
        # Check if main database exists
        if not os.path.exists(self.unified_db_path):
            raise FileNotFoundError(f"Main database not found: {self.unified_db_path}")
    
    def run(self):
        """Execute complete migration"""
        
        try:
            if self.dry_run:
                logger.info("🔍 DRY RUN MODE - No changes will be made")
            
            logger.info("=" * 60)
            logger.info("Starting Sequential Mode Migration...")
            logger.info("=" * 60)
            
            # Step 1: Pre-flight checks
            self.pre_flight_checks()
            
            # Step 2: Backup
            if not self.no_backup:
                self.create_backup()
            else:
                logger.warning("⚠️  Backup skipped (--no-backup flag)")
            
            # Step 3: Migrate techmac_unified.db
            self.migrate_unified_database()
            
            # Step 4: Create counter.db
            self.create_counter_database()
            
            # Step 5: Verify
            self.verify_migration()
            
            # Step 6: Update version
            if not self.dry_run:
                self.update_database_version()
            
            logger.info("=" * 60)
            logger.info("✅ Migration completed successfully!")
            logger.info("=" * 60)
            
            if self.dry_run:
                logger.info("🔍 This was a dry run - no changes were made")
            
            return True
            
        except Exception as e:
            logger.error("=" * 60)
            logger.error(f"❌ Migration failed: {e}")
            logger.error("=" * 60)
            
            if not self.dry_run and not self.no_backup:
                logger.info("Attempting rollback...")
                self.rollback()
            
            return False
    
    def pre_flight_checks(self):
        """Perform pre-migration checks"""
        logger.info("Step 1: Pre-flight checks...")
        
        # Check main database exists
        if not os.path.exists(self.unified_db_path):
            raise FileNotFoundError(f"Main database not found: {self.unified_db_path}")
        
        # Check database version
        conn = sqlite3.connect(self.unified_db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT version FROM database_version WHERE id = 1")
            current_version = cursor.fetchone()[0]
            
            if current_version >= self.NEW_VERSION:
                logger.warning(f"⚠️  Database already at version {current_version}")
                logger.warning("Migration may have already been applied")
                
                response = input("Continue anyway? (yes/no): ")
                if response.lower() != 'yes':
                    raise Exception("Migration cancelled by user")
            
            logger.info(f"  Current database version: {current_version}")
            logger.info(f"  Target version: {self.NEW_VERSION}")
            
        finally:
            conn.close()
        
        # Check disk space (need at least 100MB free)
        stat = os.statvfs(os.path.dirname(self.unified_db_path))
        free_space_mb = (stat.f_bavail * stat.f_frsize) / (1024 * 1024)
        
        if free_space_mb < 100:
            raise Exception(f"Insufficient disk space: {free_space_mb:.1f} MB free (need 100 MB)")
        
        logger.info(f"  Disk space available: {free_space_mb:.1f} MB")
        logger.info("  ✅ Pre-flight checks passed")
    
    def create_backup(self):
        """Backup databases before migration"""
        logger.info("Step 2: Creating backup...")
        
        if self.dry_run:
            logger.info("  (Skipped in dry run mode)")
            return
        
        os.makedirs(self.backup_dir, exist_ok=True)
        
        # Backup unified database
        backup_path = os.path.join(self.backup_dir, "techmac_unified.db")
        shutil.copy2(self.unified_db_path, backup_path)
        logger.info(f"  ✓ Backed up: techmac_unified.db")
        
        # Backup counter database if exists
        if os.path.exists(self.counter_db_path):
            backup_path = os.path.join(self.backup_dir, "counter.db")
            shutil.copy2(self.counter_db_path, backup_path)
            logger.info(f"  ✓ Backed up: counter.db")
        
        # Create checksums
        import hashlib
        checksums = []
        for filename in os.listdir(self.backup_dir):
            if filename.endswith('.db'):
                filepath = os.path.join(self.backup_dir, filename)
                with open(filepath, 'rb') as f:
                    checksum = hashlib.md5(f.read()).hexdigest()
                    checksums.append(f"{checksum}  {filename}\n")
        
        with open(os.path.join(self.backup_dir, "checksums.txt"), 'w') as f:
            f.writelines(checksums)
        
        logger.info(f"  ✅ Backup created: {self.backup_dir}")
    
    def migrate_unified_database(self):
        """Add counter support to techmac_unified.db"""
        logger.info("Step 3: Migrating techmac_unified.db...")
        
        if self.dry_run:
            logger.info("  (Testing in read-only mode)")
        
        conn = sqlite3.connect(self.unified_db_path)
        cursor = conn.cursor()
        
        try:
            # Check if migration already applied
            cursor.execute("PRAGMA table_info(users)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'quality_level' in columns:
                logger.warning("  ⚠️  Migration appears to already be applied to users table")
                response = input("  Continue anyway? (yes/no): ")
                if response.lower() != 'yes':
                    raise Exception("Migration cancelled by user")
            
            if not self.dry_run:
                # M002: Add quality tracking to users table
                logger.info("  M002: Adding quality columns to users...")
                cursor.execute("ALTER TABLE users ADD COLUMN quality_level INTEGER NOT NULL DEFAULT 0")
                cursor.execute("ALTER TABLE users ADD COLUMN total_overrides INTEGER NOT NULL DEFAULT 0")
                cursor.execute("ALTER TABLE users ADD COLUMN last_override_date TIMESTAMP NULL")
                cursor.execute("ALTER TABLE users ADD COLUMN override_limit_daily INTEGER NULL")
                cursor.execute("CREATE INDEX idx_users_quality_level ON users(quality_level)")
                logger.info("    ✓ Users table updated (4 columns, 1 index)")
                
                # M003: Add QUALITY role
                logger.info("  M003: Adding QUALITY role...")
                cursor.execute("""
                    INSERT OR IGNORE INTO roles (id, role_name, level, description) 
                    VALUES (5, 'QUALITY', 2.5, 'Quality control personnel with override authority')
                """)
                
                # Verify role was inserted
                cursor.execute("SELECT COUNT(*) FROM roles WHERE role_name = 'QUALITY'")
                if cursor.fetchone()[0] == 0:
                    raise Exception("Failed to insert QUALITY role")
                
                logger.info("    ✓ QUALITY role created")
                
                # Update existing users with appropriate quality levels
                cursor.execute("""
                    UPDATE users 
                    SET quality_level = 2 
                    WHERE role_id = (SELECT id FROM roles WHERE role_name = 'QUALITY')
                """)
                
                cursor.execute("""
                    UPDATE users 
                    SET quality_level = 3 
                    WHERE role_id = (SELECT id FROM roles WHERE role_name = 'ADMIN')
                """)
                logger.info("    ✓ Existing users updated with quality levels")
                
                # M004: Add counter permissions
                logger.info("  M004: Adding counter permissions...")
                
                # Add QUALITY role permissions
                cursor.execute("""
                    INSERT OR IGNORE INTO role_permissions (role_id, permission_type, permission_value)
                    VALUES (
                        (SELECT id FROM roles WHERE role_name = 'QUALITY'),
                        'permissions',
                        '["basic_operations", "counter_override", "test_rerun", "counter_history_view", "settings"]'
                    )
                """)
                
                cursor.execute("""
                    INSERT OR IGNORE INTO role_permissions (role_id, permission_type, permission_value)
                    VALUES (
                        (SELECT id FROM roles WHERE role_name = 'QUALITY'),
                        'tabs',
                        '["login", "main", "settings"]'
                    )
                """)
                
                logger.info("    ✓ QUALITY role permissions added")
                
                # M005: Add counter tracking to test_runs
                logger.info("  M005: Adding counter columns to test_runs...")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN scanned_barcode TEXT NULL")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN counter_value INTEGER NULL")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN counter_override BOOLEAN NOT NULL DEFAULT 0")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN override_by_user_id INTEGER NULL")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN override_reason TEXT NULL")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN override_timestamp TIMESTAMP NULL")
                cursor.execute("ALTER TABLE test_runs ADD COLUMN validation_bypassed BOOLEAN NOT NULL DEFAULT 0")
                
                # Create indexes
                cursor.execute("CREATE INDEX idx_test_runs_scanned_barcode ON test_runs(scanned_barcode)")
                cursor.execute("CREATE INDEX idx_test_runs_counter_value ON test_runs(counter_value)")
                cursor.execute("CREATE INDEX idx_test_runs_override ON test_runs(counter_override)")
                cursor.execute("CREATE INDEX idx_test_runs_override_user ON test_runs(override_by_user_id)")
                
                logger.info("    ✓ Test_runs table updated (7 columns, 4 indexes)")
                
                # Set validation_bypassed for existing tests
                cursor.execute("UPDATE test_runs SET validation_bypassed = 1 WHERE scanned_barcode IS NULL")
                updated_count = cursor.rowcount
                logger.info(f"    ✓ Marked {updated_count} existing tests as validation_bypassed")
                
                conn.commit()
                logger.info("  ✅ techmac_unified.db migration complete")
            else:
                logger.info("  ✅ Dry run validation passed")
            
        except Exception as e:
            if not self.dry_run:
                conn.rollback()
            raise Exception(f"Unified database migration failed: {e}")
        finally:
            conn.close()
    
    def create_counter_database(self):
        """Create new counter.db with 3 tables"""
        logger.info("Step 4: Creating counter.db...")
        
        if self.dry_run:
            logger.info("  (Would create counter.db)")
            return
        
        # Remove existing if present (backup already created)
        if os.path.exists(self.counter_db_path):
            logger.info("  Removing existing counter.db...")
            os.remove(self.counter_db_path)
        
        conn = sqlite3.connect(self.counter_db_path)
        cursor = conn.cursor()
        
        try:
            # Enable WAL mode for better concurrency
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            logger.info("  ✓ WAL mode enabled")
            
            # Table 1: counter_state
            logger.info("  Creating counter_state table...")
            cursor.execute("""
                CREATE TABLE counter_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    current_counter INTEGER NOT NULL DEFAULT 0,
                    last_barcode TEXT,
                    last_reference_id TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reset_pending BOOLEAN NOT NULL DEFAULT 0,
                    scan_count INTEGER NOT NULL DEFAULT 0,
                    version INTEGER NOT NULL DEFAULT 1,
                    CHECK (current_counter >= 0 AND current_counter <= 99999),
                    CHECK (reset_pending IN (0, 1))
                )
            """)
            
            # Initialize counter state
            cursor.execute("INSERT INTO counter_state (id, current_counter) VALUES (1, 0)")
            logger.info("    ✓ counter_state table created and initialized")
            
            # Table 2: scan_history
            logger.info("  Creating scan_history table...")
            cursor.execute("""
                CREATE TABLE scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    barcode TEXT NOT NULL UNIQUE,
                    reference_id TEXT NOT NULL,
                    counter_value INTEGER NOT NULL,
                    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    user_id TEXT NOT NULL,
                    username TEXT NOT NULL,
                    override_applied BOOLEAN NOT NULL DEFAULT 0,
                    override_reason TEXT,
                    override_by_user TEXT,
                    test_result_id INTEGER,
                    test_result TEXT,
                    reset_event BOOLEAN NOT NULL DEFAULT 0,
                    CHECK (counter_value >= 0 AND counter_value <= 99999),
                    CHECK (override_applied IN (0, 1)),
                    CHECK (reset_event IN (0, 1))
                )
            """)
            
            # Indexes for scan_history
            cursor.execute("CREATE INDEX idx_scan_barcode ON scan_history(barcode)")
            cursor.execute("CREATE INDEX idx_scan_counter ON scan_history(counter_value)")
            cursor.execute("CREATE INDEX idx_scan_reference ON scan_history(reference_id)")
            cursor.execute("CREATE INDEX idx_scan_timestamp ON scan_history(scanned_at)")
            cursor.execute("CREATE INDEX idx_scan_user ON scan_history(user_id)")
            cursor.execute("CREATE INDEX idx_scan_override ON scan_history(override_applied, scanned_at)")
            cursor.execute("CREATE INDEX idx_scan_test_result ON scan_history(test_result_id)")
            cursor.execute("CREATE INDEX idx_scan_reset ON scan_history(reset_event)")
            logger.info("    ✓ scan_history table created (8 indexes)")
            
            # Table 3: counter_overrides
            logger.info("  Creating counter_overrides table...")
            cursor.execute("""
                CREATE TABLE counter_overrides (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    barcode TEXT NOT NULL,
                    reference_id TEXT NOT NULL,
                    scanned_counter INTEGER NOT NULL,
                    expected_counter INTEGER NOT NULL,
                    operator_user_id TEXT NOT NULL,
                    operator_username TEXT NOT NULL,
                    quality_user_id TEXT NOT NULL,
                    quality_username TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    reason_category TEXT NOT NULL,
                    comment TEXT,
                    override_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    validation_error TEXT NOT NULL,
                    test_result_id INTEGER,
                    test_passed BOOLEAN,
                    system_version TEXT,
                    CHECK (scanned_counter >= 0 AND scanned_counter <= 99999),
                    CHECK (expected_counter >= 0 AND expected_counter <= 99999),
                    CHECK (reason_category IN ('rework', 'production_issue', 'system_error', 'special_approval', 'other'))
                )
            """)
            
            # Indexes for counter_overrides
            cursor.execute("CREATE INDEX idx_override_barcode ON counter_overrides(barcode)")
            cursor.execute("CREATE INDEX idx_override_timestamp ON counter_overrides(override_timestamp)")
            cursor.execute("CREATE INDEX idx_override_quality_user ON counter_overrides(quality_user_id)")
            cursor.execute("CREATE INDEX idx_override_operator ON counter_overrides(operator_user_id)")
            cursor.execute("CREATE INDEX idx_override_category ON counter_overrides(reason_category)")
            cursor.execute("CREATE INDEX idx_override_test_result ON counter_overrides(test_result_id)")
            logger.info("    ✓ counter_overrides table created (6 indexes)")
            
            conn.commit()
            
            # Get database size
            db_size = os.path.getsize(self.counter_db_path) / 1024  # KB
            logger.info(f"  ✅ counter.db created successfully ({db_size:.1f} KB)")
            
        except Exception as e:
            raise Exception(f"Counter database creation failed: {e}")
        finally:
            conn.close()
    
    def verify_migration(self):
        """Verify migration completed successfully"""
        logger.info("Step 5: Verifying migration...")
        
        errors = []
        
        # Verify techmac_unified.db
        conn = sqlite3.connect(self.unified_db_path)
        cursor = conn.cursor()
        
        try:
            # Check users table
            cursor.execute("PRAGMA table_info(users)")
            columns = [row[1] for row in cursor.fetchall()]
            required_columns = ['quality_level', 'total_overrides', 'last_override_date', 'override_limit_daily']
            
            for col in required_columns:
                if col not in columns:
                    errors.append(f"users.{col} missing")
                else:
                    logger.info(f"  ✓ users.{col} exists")
            
            # Check test_runs table
            cursor.execute("PRAGMA table_info(test_runs)")
            columns = [row[1] for row in cursor.fetchall()]
            required_columns = [
                'scanned_barcode', 'counter_value', 'counter_override',
                'override_by_user_id', 'override_reason', 'override_timestamp',
                'validation_bypassed'
            ]
            
            for col in required_columns:
                if col not in columns:
                    errors.append(f"test_runs.{col} missing")
                else:
                    logger.info(f"  ✓ test_runs.{col} exists")
            
            # Check QUALITY role exists
            cursor.execute("SELECT COUNT(*) FROM roles WHERE role_name = 'QUALITY'")
            if cursor.fetchone()[0] != 1:
                errors.append("QUALITY role not found")
            else:
                logger.info("  ✓ QUALITY role exists")
            
            # Check QUALITY permissions exist
            cursor.execute("""
                SELECT COUNT(*) FROM role_permissions 
                WHERE role_id = (SELECT id FROM roles WHERE role_name = 'QUALITY')
            """)
            if cursor.fetchone()[0] < 2:
                errors.append("QUALITY role permissions incomplete")
            else:
                logger.info("  ✓ QUALITY permissions configured")
            
        finally:
            conn.close()
        
        # Verify counter.db (skip in dry run)
        if not self.dry_run:
            if not os.path.exists(self.counter_db_path):
                errors.append("counter.db not created")
            else:
                conn = sqlite3.connect(self.counter_db_path)
                cursor = conn.cursor()
                
                try:
                    # Check tables exist
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = [row[0] for row in cursor.fetchall()]
                    
                    required_tables = ['counter_state', 'scan_history', 'counter_overrides']
                    for table in required_tables:
                        if table not in tables:
                            errors.append(f"counter.db.{table} missing")
                        else:
                            logger.info(f"  ✓ {table} table exists")
                    
                    # Check counter_state initialized
                    cursor.execute("SELECT COUNT(*) FROM counter_state")
                    if cursor.fetchone()[0] != 1:
                        errors.append("counter_state not initialized")
                    else:
                        logger.info("  ✓ counter_state initialized")
                    
                    # Check WAL mode enabled
                    cursor.execute("PRAGMA journal_mode")
                    journal_mode = cursor.fetchone()[0]
                    if journal_mode.upper() != 'WAL':
                        logger.warning(f"  ⚠️  Journal mode is {journal_mode}, expected WAL")
                    else:
                        logger.info("  ✓ WAL mode enabled")
                    
                finally:
                    conn.close()
        
        if errors:
            raise Exception(f"Migration verification failed: {', '.join(errors)}")
        
        logger.info("  ✅ Migration verification passed")
    
    def update_database_version(self):
        """Update database version number"""
        logger.info("Step 6: Updating database version...")
        
        conn = sqlite3.connect(self.unified_db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE database_version 
                SET version = ?, 
                    migration_date = ?,
                    description = ?
                WHERE id = 1
            """, (self.NEW_VERSION, datetime.now(), 'Sequential mode support added'))
            
            conn.commit()
            logger.info(f"  ✓ Database version updated to {self.NEW_VERSION}")
            
        finally:
            conn.close()
    
    def rollback(self):
        """Rollback migration by restoring from backup"""
        logger.warning("=" * 60)
        logger.warning("Attempting rollback...")
        logger.warning("=" * 60)
        
        try:
            # Restore unified database
            backup_path = os.path.join(self.backup_dir, "techmac_unified.db")
            if os.path.exists(backup_path):
                shutil.copy2(backup_path, self.unified_db_path)
                logger.info("✓ Restored techmac_unified.db from backup")
            
            # Remove counter database if created
            if os.path.exists(self.counter_db_path):
                os.remove(self.counter_db_path)
                logger.info("✓ Removed counter.db")
            
            logger.info("=" * 60)
            logger.info("✅ Rollback completed successfully")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error("=" * 60)
            logger.error(f"❌ Rollback failed: {e}")
            logger.error(f"Manual restore required from: {self.backup_dir}")
            logger.error("=" * 60)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Database Migration for Sequential Mode',
        epilog='For detailed information, see DATABASE_SCHEMA_UPGRADE_ANALYSIS.md'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Test migration without making changes'
    )
    
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Skip backup creation (not recommended)'
    )
    
    args = parser.parse_args()
    
    # Warning for no-backup
    if args.no_backup and not args.dry_run:
        logger.warning("⚠️  WARNING: --no-backup specified")
        logger.warning("⚠️  No backup will be created!")
        response = input("Continue without backup? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("Migration cancelled")
            return 1
    
    # Run migration
    migration = SequentialModeMigration(
        dry_run=args.dry_run,
        no_backup=args.no_backup
    )
    
    success = migration.run()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

