#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Counter Database Module for Sequential Scan Option

This module manages the dedicated counter.db database with:
- counter_state: Global counter position (single row)
- scan_history: Complete audit trail of all scans
- counter_overrides: Quality override records

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import sqlite3
import logging
import threading
import time
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from pathlib import Path


class CounterDatabase:
    """
    Dedicated database for counter system - separate from test results for performance.
    
    Features:
    - Global counter state management
    - Complete scan history with duplicate detection
    - Override audit trail
    - Automatic backup and archiving
    - Thread-safe operations
    """
    
    def __init__(self, db_path: str = "data/counter.db"):
        """
        Initialize the counter database.
        
        Args:
            db_path: Path to the counter database file
        """
        self.logger = logging.getLogger('CounterDatabase')
        self.db_path = db_path
        self._lock = threading.RLock()
        
        # Ensure data directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
        self.logger.info(f"Counter database initialized: {db_path}")
    
    def _init_database(self):
        """Create database tables and indexes if they don't exist."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                # Enable WAL mode for better concurrency
                cursor.execute("PRAGMA journal_mode=WAL;")
                cursor.execute("PRAGMA synchronous=NORMAL;")
                cursor.execute("PRAGMA wal_autocheckpoint=1000;")
                cursor.execute("PRAGMA foreign_keys=ON;")
                
                # Table 1: counter_state (single row - global state)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS counter_state (
                        id INTEGER PRIMARY KEY CHECK (id = 1),
                        current_counter INTEGER NOT NULL DEFAULT 0,
                        last_barcode TEXT,
                        last_reference_id TEXT,
                        reset_pending BOOLEAN NOT NULL DEFAULT 0,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        scan_count INTEGER NOT NULL DEFAULT 0,
                        version INTEGER NOT NULL DEFAULT 1
                    )
                """)
                
                # Initialize counter_state if empty
                cursor.execute("SELECT COUNT(*) FROM counter_state")
                if cursor.fetchone()[0] == 0:
                    cursor.execute("""
                        INSERT INTO counter_state 
                        (id, current_counter, last_barcode, last_reference_id, reset_pending, scan_count, version)
                        VALUES (1, 0, NULL, NULL, 0, 0, 1)
                    """)
                    self.logger.info("Initialized counter_state with counter = 0")
                
                # Table 2: scan_history (one record per scan)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS scan_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        barcode TEXT UNIQUE NOT NULL,
                        reference_id TEXT NOT NULL,
                        counter_value INTEGER NOT NULL,
                        scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        user_id TEXT,
                        username TEXT,
                        override_applied BOOLEAN NOT NULL DEFAULT 0,
                        override_reason TEXT,
                        test_result_id INTEGER,
                        test_result TEXT,
                        reset_event BOOLEAN NOT NULL DEFAULT 0,
                        created_at INTEGER NOT NULL
                    )
                """)
                
                # Indexes for scan_history
                cursor.execute("""
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_scan_barcode 
                    ON scan_history(barcode)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_counter 
                    ON scan_history(counter_value)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_time 
                    ON scan_history(scanned_at DESC)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_reference 
                    ON scan_history(reference_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_user 
                    ON scan_history(user_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_override 
                    ON scan_history(override_applied) WHERE override_applied = 1
                """)
                
                # Table 3: counter_overrides (one record per override)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS counter_overrides (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        barcode TEXT NOT NULL,
                        override_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        override_user_id TEXT NOT NULL,
                        override_username TEXT NOT NULL,
                        reason TEXT NOT NULL,
                        comment TEXT,
                        original_error TEXT NOT NULL,
                        expected_counter INTEGER,
                        scanned_counter INTEGER,
                        test_result_id INTEGER,
                        created_at INTEGER NOT NULL
                    )
                """)
                
                # Indexes for counter_overrides
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_user 
                    ON counter_overrides(override_user_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_time 
                    ON counter_overrides(override_timestamp DESC)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_barcode 
                    ON counter_overrides(barcode)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_reason 
                    ON counter_overrides(reason)
                """)
                
                conn.commit()
                self.logger.info("Counter database schema initialized successfully")
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error initializing database: {e}")
                raise
            finally:
                conn.close()
    
    # ==================== COUNTER STATE OPERATIONS ====================
    
    def get_counter_state(self) -> Dict[str, Any]:
        """
        Get the current global counter state.
        
        Returns:
            Dictionary with counter state information
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    SELECT current_counter, last_barcode, last_reference_id, 
                           reset_pending, last_updated, scan_count, version
                    FROM counter_state WHERE id = 1
                """)
                
                row = cursor.fetchone()
                if row:
                    return {
                        'current_counter': row['current_counter'],
                        'last_barcode': row['last_barcode'],
                        'last_reference_id': row['last_reference_id'],
                        'reset_pending': bool(row['reset_pending']),
                        'last_updated': row['last_updated'],
                        'scan_count': row['scan_count'],
                        'version': row['version']
                    }
                else:
                    # Should never happen due to initialization
                    self.logger.error("Counter state row missing!")
                    return {
                        'current_counter': 0,
                        'last_barcode': None,
                        'last_reference_id': None,
                        'reset_pending': False,
                        'last_updated': None,
                        'scan_count': 0,
                        'version': 1
                    }
            finally:
                conn.close()
    
    def update_counter_state(self, new_counter: int, barcode: str, 
                           reference_id: str, expected_version: int) -> bool:
        """
        Update the global counter state with optimistic locking.
        
        Args:
            new_counter: New counter value (0-99999)
            barcode: Full 9-digit barcode
            reference_id: 4-digit reference ID
            expected_version: Current version for optimistic locking
            
        Returns:
            True if update successful, False if version conflict
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                # Check for automatic reset (99999 -> 00001)
                reset_pending = (new_counter >= 99999)
                if reset_pending:
                    new_counter = 0  # Will be incremented to 1 on next scan
                    self.logger.info("Counter reached 99999 - automatic reset to 00000")
                
                # Update with version check (optimistic locking)
                cursor.execute("""
                    UPDATE counter_state 
                    SET current_counter = ?,
                        last_barcode = ?,
                        last_reference_id = ?,
                        reset_pending = ?,
                        last_updated = CURRENT_TIMESTAMP,
                        scan_count = scan_count + 1,
                        version = version + 1
                    WHERE id = 1 AND version = ?
                """, (new_counter, barcode, reference_id, reset_pending, expected_version))
                
                if cursor.rowcount == 0:
                    # Version conflict - another scan occurred
                    self.logger.warning(f"Version conflict updating counter state (expected v{expected_version})")
                    conn.rollback()
                    return False
                
                conn.commit()
                self.logger.debug(f"Counter updated: {new_counter}, barcode: {barcode}")
                return True
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error updating counter state: {e}")
                return False
            finally:
                conn.close()
    
    def reset_counter(self, admin_user: str, reason: str = "Manual reset") -> bool:
        """
        Manually reset the counter to 0 (admin only).
        
        Args:
            admin_user: Username of admin performing reset
            reason: Reason for manual reset
            
        Returns:
            True if successful
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                # Log the reset event
                self.logger.warning(f"Manual counter reset by {admin_user}: {reason}")
                
                # Reset counter
                cursor.execute("""
                    UPDATE counter_state 
                    SET current_counter = 0,
                        reset_pending = 0,
                        last_updated = CURRENT_TIMESTAMP,
                        version = version + 1
                    WHERE id = 1
                """)
                
                conn.commit()
                return True
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error resetting counter: {e}")
                return False
            finally:
                conn.close()
    
    # ==================== SCAN HISTORY OPERATIONS ====================
    
    def add_scan_record(self, barcode: str, reference_id: str, counter_value: int,
                       user_id: str, username: str, override_applied: bool = False,
                       override_reason: str = None, test_result_id: int = None,
                       test_result: str = None, reset_event: bool = False) -> bool:
        """
        Add a scan record to history.
        
        Args:
            barcode: Full 9-digit barcode
            reference_id: 4-digit reference ID
            counter_value: 5-digit counter value
            user_id: User ID who scanned
            username: Username who scanned
            override_applied: Whether quality override was used
            override_reason: Override reason if applicable
            test_result_id: Link to test_results table
            test_result: PASS/FAIL result
            reset_event: Whether this was a counter reset scan
            
        Returns:
            True if successful
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                created_at = int(time.time())
                
                cursor.execute("""
                    INSERT INTO scan_history 
                    (barcode, reference_id, counter_value, user_id, username,
                     override_applied, override_reason, test_result_id, test_result,
                     reset_event, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (barcode, reference_id, counter_value, user_id, username,
                      override_applied, override_reason, test_result_id, test_result,
                      reset_event, created_at))
                
                conn.commit()
                self.logger.debug(f"Scan record added: {barcode}")
                return True
                
            except sqlite3.IntegrityError as e:
                conn.rollback()
                if "UNIQUE constraint failed" in str(e):
                    self.logger.warning(f"Duplicate barcode detected: {barcode}")
                else:
                    self.logger.error(f"Integrity error adding scan record: {e}")
                return False
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error adding scan record: {e}")
                return False
            finally:
                conn.close()
    
    def check_barcode_exists(self, barcode: str) -> bool:
        """
        Check if a barcode already exists in history (duplicate detection).
        
        Args:
            barcode: Full 9-digit barcode to check
            
        Returns:
            True if barcode exists (duplicate)
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM scan_history WHERE barcode = ?
                """, (barcode,))
                
                count = cursor.fetchone()[0]
                return count > 0
                
            finally:
                conn.close()
    
    def get_scan_record(self, barcode: str) -> Optional[Dict[str, Any]]:
        """
        Get scan record details for a specific barcode.
        
        Args:
            barcode: Full 9-digit barcode
            
        Returns:
            Dictionary with scan record details or None
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    SELECT * FROM scan_history WHERE barcode = ?
                """, (barcode,))
                
                row = cursor.fetchone()
                if row:
                    return dict(row)
                return None
                
            finally:
                conn.close()
    
    def get_scan_history(self, limit: int = 100, offset: int = 0,
                        reference_id: str = None, user_id: str = None,
                        override_only: bool = False) -> List[Dict[str, Any]]:
        """
        Get scan history with optional filtering.
        
        Args:
            limit: Maximum number of records to return
            offset: Number of records to skip
            reference_id: Filter by reference ID
            user_id: Filter by user
            override_only: Only show overridden scans
            
        Returns:
            List of scan records
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                query = "SELECT * FROM scan_history WHERE 1=1"
                params = []
                
                if reference_id:
                    query += " AND reference_id = ?"
                    params.append(reference_id)
                
                if user_id:
                    query += " AND user_id = ?"
                    params.append(user_id)
                
                if override_only:
                    query += " AND override_applied = 1"
                
                query += " ORDER BY scanned_at DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                cursor.execute(query, params)
                
                return [dict(row) for row in cursor.fetchall()]
                
            finally:
                conn.close()
    
    def get_scan_count(self, reference_id: str = None, user_id: str = None,
                      override_only: bool = False) -> int:
        """
        Get total scan count with optional filtering.
        
        Args:
            reference_id: Filter by reference ID
            user_id: Filter by user
            override_only: Only count overridden scans
            
        Returns:
            Total count
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                query = "SELECT COUNT(*) FROM scan_history WHERE 1=1"
                params = []
                
                if reference_id:
                    query += " AND reference_id = ?"
                    params.append(reference_id)
                
                if user_id:
                    query += " AND user_id = ?"
                    params.append(user_id)
                
                if override_only:
                    query += " AND override_applied = 1"
                
                cursor.execute(query, params)
                
                return cursor.fetchone()[0]
                
            finally:
                conn.close()
    
    # ==================== OVERRIDE OPERATIONS ====================
    
    def add_override_record(self, barcode: str, override_user_id: str,
                          override_username: str, reason: str, original_error: str,
                          expected_counter: int = None, scanned_counter: int = None,
                          comment: str = None, test_result_id: int = None) -> bool:
        """
        Record a quality override action.
        
        Args:
            barcode: Barcode that was overridden
            override_user_id: User ID who authorized override
            override_username: Username who authorized
            reason: Override reason (from predefined list)
            original_error: Original validation error message
            expected_counter: Expected counter value
            scanned_counter: Actual scanned counter value
            comment: Optional additional comment
            test_result_id: Link to test result
            
        Returns:
            True if successful
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                created_at = int(time.time())
                
                cursor.execute("""
                    INSERT INTO counter_overrides
                    (barcode, override_user_id, override_username, reason, original_error,
                     expected_counter, scanned_counter, comment, test_result_id, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (barcode, override_user_id, override_username, reason, original_error,
                      expected_counter, scanned_counter, comment, test_result_id, created_at))
                
                conn.commit()
                self.logger.warning(f"Override recorded: {barcode} by {override_username} - {reason}")
                return True
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error adding override record: {e}")
                return False
            finally:
                conn.close()
    
    def get_override_history(self, limit: int = 100, offset: int = 0,
                            user_id: str = None) -> List[Dict[str, Any]]:
        """
        Get override history with optional filtering.
        
        Args:
            limit: Maximum number of records
            offset: Number of records to skip
            user_id: Filter by user
            
        Returns:
            List of override records
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                query = "SELECT * FROM counter_overrides WHERE 1=1"
                params = []
                
                if user_id:
                    query += " AND override_user_id = ?"
                    params.append(user_id)
                
                query += " ORDER BY override_timestamp DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                cursor.execute(query, params)
                
                return [dict(row) for row in cursor.fetchall()]
                
            finally:
                conn.close()
    
    def get_user_override_count(self, user_id: str, hours: int = None) -> int:
        """
        Get override count for a specific user.
        
        Args:
            user_id: User ID to check
            hours: Optional - only count overrides within last N hours
            
        Returns:
            Override count
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                if hours:
                    # Count overrides within time window
                    cutoff_time = int(time.time()) - (hours * 3600)
                    cursor.execute("""
                        SELECT COUNT(*) FROM counter_overrides 
                        WHERE override_user_id = ? AND created_at >= ?
                    """, (user_id, cutoff_time))
                else:
                    # Count all overrides
                    cursor.execute("""
                        SELECT COUNT(*) FROM counter_overrides 
                        WHERE override_user_id = ?
                    """, (user_id,))
                
                return cursor.fetchone()[0]
                
            finally:
                conn.close()
    
    # ==================== UTILITY OPERATIONS ====================
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get counter system statistics.
        
        Returns:
            Dictionary with various statistics
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                stats = {}
                
                # Current counter state
                state = self.get_counter_state()
                stats['current_counter'] = state['current_counter']
                stats['last_barcode'] = state['last_barcode']
                stats['total_scans'] = state['scan_count']
                
                # Today's scans
                cursor.execute("""
                    SELECT COUNT(*) FROM scan_history 
                    WHERE DATE(scanned_at) = DATE('now')
                """)
                stats['scans_today'] = cursor.fetchone()[0]
                
                # Total overrides
                cursor.execute("SELECT COUNT(*) FROM counter_overrides")
                stats['total_overrides'] = cursor.fetchone()[0]
                
                # Overrides today
                cursor.execute("""
                    SELECT COUNT(*) FROM counter_overrides 
                    WHERE DATE(override_timestamp) = DATE('now')
                """)
                stats['overrides_today'] = cursor.fetchone()[0]
                
                # Database size (approximate)
                cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
                stats['db_size_bytes'] = cursor.fetchone()[0]
                
                return stats
                
            except Exception as e:
                self.logger.error(f"Error getting statistics: {e}")
                return {}
            finally:
                conn.close()
    
    def backup_database(self, backup_path: str = None) -> bool:
        """
        Create a backup of the counter database.
        
        Args:
            backup_path: Path for backup file (default: auto-generated)
            
        Returns:
            True if successful
        """
        if not backup_path:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_path = f"data/backups/counter_backup_{timestamp}.db"
        
        # Ensure backup directory exists
        Path(backup_path).parent.mkdir(parents=True, exist_ok=True)
        
        with self._lock:
            try:
                source_conn = sqlite3.connect(self.db_path)
                backup_conn = sqlite3.connect(backup_path)
                
                source_conn.backup(backup_conn)
                
                backup_conn.close()
                source_conn.close()
                
                self.logger.info(f"Database backup created: {backup_path}")
                return True
                
            except Exception as e:
                self.logger.error(f"Error backing up database: {e}")
                return False
    
    def close(self):
        """Close database connections (cleanup)."""
        # SQLite connections are opened/closed per operation
        # Nothing to do here, but included for interface completeness
        self.logger.info("Counter database closed")

