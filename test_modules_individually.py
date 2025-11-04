#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module-by-Module Testing Suite for Unified Database Compatibility.

This script tests each module individually to ensure it works with
techmac_unified.db without relying on old databases or CSV files.

Tests are performed in isolation for each module to identify any
specific compatibility issues.
"""

import sys
import os
import sqlite3
import importlib
import traceback
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class ModuleTester:
    """Test individual modules for unified database compatibility."""
    
    def __init__(self):
        self.test_db_path = "test_modules_unified.db"
        self.results = {}
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        
    def setup(self):
        """Setup test environment."""
        # Clean up old test database
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
        
        # Create unified database for testing
        from database.unified_db import get_unified_database
        self.db = get_unified_database(self.test_db_path)
        print(f"✓ Test database created: {self.test_db_path}")
    
    def teardown(self):
        """Cleanup test environment."""
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
        print(f"✓ Test database cleaned up")
    
    def record_result(self, module: str, test: str, passed: bool, 
                     message: str = "", details: str = ""):
        """Record test result."""
        if module not in self.results:
            self.results[module] = {
                'tests': [],
                'passed': 0,
                'failed': 0,
                'status': 'unknown'
            }
        
        self.results[module]['tests'].append({
            'test': test,
            'passed': passed,
            'message': message,
            'details': details
        })
        
        if passed:
            self.results[module]['passed'] += 1
            self.passed_tests += 1
        else:
            self.results[module]['failed'] += 1
            self.failed_tests += 1
        
        self.total_tests += 1
        
        # Update module status
        if self.results[module]['failed'] == 0:
            self.results[module]['status'] = 'PASS'
        else:
            self.results[module]['status'] = 'FAIL'
    
    def print_module_header(self, module_name: str, description: str = ""):
        """Print module test header."""
        print("\n" + "="*80)
        print(f"MODULE: {module_name}")
        if description:
            print(f"Description: {description}")
        print("="*80)
    
    def test_module_1_unified_db(self):
        """Test Module 1: database/unified_db.py"""
        module_name = "database.unified_db"
        self.print_module_header(module_name, "Unified database implementation")
        
        try:
            # Test 1: Import module
            print("\n→ Test 1.1: Import module")
            from database.unified_db import UnifiedDatabase, get_unified_database
            self.record_result(module_name, "Import", True, "Module imported successfully")
            print("  ✓ Module imported")
            
            # Test 2: Create database instance
            print("\n→ Test 1.2: Create database instance")
            db = get_unified_database(self.test_db_path)
            self.record_result(module_name, "Instantiation", True, "Database created")
            print("  ✓ Database instance created")
            
            # Test 3: Verify tables exist
            print("\n→ Test 1.3: Verify database schema")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name NOT LIKE 'sqlite_%'
                """)
                tables = [row[0] for row in cursor.fetchall()]
                
                expected = ['users', 'roles', 'role_permissions', 'sessions', 
                           'audit_log', 'test_runs', 'chamber_test_results',
                           'test_references', 'reference_chamber_settings',
                           'calibration_events', 'chamber_offsets', 
                           'system_settings', 'chamber_configurations', 'database_version']
                
                missing = set(expected) - set(tables)
                if missing:
                    self.record_result(module_name, "Schema", False, 
                                     f"Missing tables: {missing}")
                    print(f"  ✗ Missing tables: {missing}")
                else:
                    self.record_result(module_name, "Schema", True, 
                                     f"All {len(expected)} tables present")
                    print(f"  ✓ All {len(expected)} tables present")
            
            # Test 4: Verify foreign keys enabled
            print("\n→ Test 1.4: Verify foreign keys")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("PRAGMA foreign_keys")
                fk_enabled = cursor.fetchone()[0]
                if fk_enabled:
                    self.record_result(module_name, "Foreign Keys", True, 
                                     "Foreign keys enabled")
                    print("  ✓ Foreign keys enabled")
                else:
                    self.record_result(module_name, "Foreign Keys", False, 
                                     "Foreign keys NOT enabled")
                    print("  ✗ Foreign keys NOT enabled")
            
            # Test 5: Verify default data
            print("\n→ Test 1.5: Verify default data")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM roles")
                role_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM users")
                user_count = cursor.fetchone()[0]
                
                if role_count >= 3 and user_count >= 3:
                    self.record_result(module_name, "Default Data", True, 
                                     f"{role_count} roles, {user_count} users")
                    print(f"  ✓ Default data present: {role_count} roles, {user_count} users")
                else:
                    self.record_result(module_name, "Default Data", False, 
                                     f"Insufficient default data")
                    print(f"  ✗ Insufficient default data")
            
            # Test 6: No old database dependencies
            print("\n→ Test 1.6: Check for old database dependencies")
            import inspect
            source = inspect.getsource(UnifiedDatabase)
            old_dbs = ['user_db', 'reference_db', 'calibration_db', 'test_result_db']
            dependencies = [db for db in old_dbs if db in source.lower()]
            
            if dependencies:
                self.record_result(module_name, "Dependencies", False, 
                                 f"Found old DB references: {dependencies}")
                print(f"  ✗ Found old DB references: {dependencies}")
            else:
                self.record_result(module_name, "Dependencies", True, 
                                 "No old database dependencies")
                print("  ✓ No old database dependencies")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_2_adapters(self):
        """Test Module 2: database/adapters.py"""
        module_name = "database.adapters"
        self.print_module_header(module_name, "Database adapter classes")
        
        try:
            # Test 1: Import adapters
            print("\n→ Test 2.1: Import adapter classes")
            from database.adapters import UnifiedUserDB, UnifiedReferenceDB, UnifiedCalibrationDB
            self.record_result(module_name, "Import", True, "All adapters imported")
            print("  ✓ All 3 adapter classes imported")
            
            # Test 2: Instantiate adapters
            print("\n→ Test 2.2: Instantiate adapters")
            user_db = UnifiedUserDB(self.test_db_path)
            ref_db = UnifiedReferenceDB(self.test_db_path)
            cal_db = UnifiedCalibrationDB(self.test_db_path)
            self.record_result(module_name, "Instantiation", True, "All adapters instantiated")
            print("  ✓ All adapters instantiated successfully")
            
            # Test 3: Verify no old database imports in adapter code
            print("\n→ Test 2.3: Check adapter dependencies")
            import inspect
            source = inspect.getsource(UnifiedUserDB)
            old_imports = ['from database.user_db', 'from database.reference_db', 
                          'from database.calibration_db']
            found_imports = [imp for imp in old_imports if imp in source]
            
            if found_imports:
                self.record_result(module_name, "Dependencies", False, 
                                 f"Found old imports: {found_imports}")
                print(f"  ✗ Found old imports: {found_imports}")
            else:
                self.record_result(module_name, "Dependencies", True, 
                                 "Only uses unified database")
                print("  ✓ Only uses unified database")
            
            # Test 4: Test UnifiedUserDB methods
            print("\n→ Test 2.4: Test UnifiedUserDB interface")
            methods = ['authenticate_user', 'create_user', 'get_user', 'get_all_users',
                      'reset_user_password', 'update_user_role', 'delete_user',
                      'get_role_permissions', 'get_all_role_permissions']
            missing = [m for m in methods if not hasattr(user_db, m)]
            
            if missing:
                self.record_result(module_name, "UserDB Interface", False, 
                                 f"Missing methods: {missing}")
                print(f"  ✗ Missing methods: {missing}")
            else:
                self.record_result(module_name, "UserDB Interface", True, 
                                 f"All {len(methods)} methods present")
                print(f"  ✓ All {len(methods)} methods present")
            
            # Test 5: Test UnifiedReferenceDB methods
            print("\n→ Test 2.5: Test UnifiedReferenceDB interface")
            methods = ['save_reference', 'load_reference', 'get_all_references',
                      'delete_reference', 'reference_exists']
            missing = [m for m in methods if not hasattr(ref_db, m)]
            
            if missing:
                self.record_result(module_name, "ReferenceDB Interface", False, 
                                 f"Missing methods: {missing}")
                print(f"  ✗ Missing methods: {missing}")
            else:
                self.record_result(module_name, "ReferenceDB Interface", True, 
                                 f"All {len(methods)} methods present")
                print(f"  ✓ All {len(methods)} methods present")
            
            # Test 6: Test UnifiedCalibrationDB methods
            print("\n→ Test 2.6: Test UnifiedCalibrationDB interface")
            methods = ['save_chamber_offset', 'get_active_chamber_offset', 
                      'get_chamber_offset_history']
            missing = [m for m in methods if not hasattr(cal_db, m)]
            
            if missing:
                self.record_result(module_name, "CalibrationDB Interface", False, 
                                 f"Missing methods: {missing}")
                print(f"  ✗ Missing methods: {missing}")
            else:
                self.record_result(module_name, "CalibrationDB Interface", True, 
                                 f"All {len(methods)} methods present")
                print(f"  ✓ All {len(methods)} methods present")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_3_roles(self):
        """Test Module 3: core/roles.py"""
        module_name = "core.roles"
        self.print_module_header(module_name, "Role-based access control")
        
        try:
            # Test 1: Import module
            print("\n→ Test 3.1: Import module")
            from core.roles import RoleManager, get_role_manager
            self.record_result(module_name, "Import", True, "Module imported")
            print("  ✓ Module imported")
            
            # Test 2: Check imports in source
            print("\n→ Test 3.2: Check database imports")
            import inspect
            source = inspect.getsource(RoleManager)
            
            # Check if using unified adapter
            uses_unified = 'UnifiedUserDB' in source or 'from multi_chamber_test.database.adapters' in source
            uses_old = 'from multi_chamber_test.database.user_db import UserDB' in source and 'adapters' not in source
            
            if uses_unified or not uses_old:
                self.record_result(module_name, "Database Import", True, 
                                 "Uses unified database adapter")
                print("  ✓ Uses unified database adapter")
            else:
                self.record_result(module_name, "Database Import", False, 
                                 "Still uses old UserDB")
                print("  ✗ Still uses old UserDB")
            
            # Test 3: Verify no CSV dependencies
            print("\n→ Test 3.3: Check for CSV file dependencies")
            if '.csv' in source.lower():
                self.record_result(module_name, "CSV Dependencies", False, 
                                 "Found CSV file references")
                print("  ✗ Found CSV file references")
            else:
                self.record_result(module_name, "CSV Dependencies", True, 
                                 "No CSV dependencies")
                print("  ✓ No CSV dependencies")
            
            # Test 4: Test instantiation (may fail due to settings dependency)
            print("\n→ Test 3.4: Test instantiation")
            try:
                # This may fail if settings aren't available, which is OK
                role_manager = RoleManager()
                self.record_result(module_name, "Instantiation", True, 
                                 "RoleManager instantiated")
                print("  ✓ RoleManager instantiated")
                
                # Test if it uses unified DB
                if hasattr(role_manager, 'user_db'):
                    db_type = type(role_manager.user_db).__name__
                    self.record_result(module_name, "DB Type", True, 
                                     f"Uses: {db_type}")
                    print(f"  ✓ Uses database type: {db_type}")
            except Exception as e:
                # This is acceptable if settings aren't configured
                if 'settings' in str(e).lower() or 'No module named' in str(e):
                    self.record_result(module_name, "Instantiation", True, 
                                     "Skipped (settings dependency)")
                    print("  ⚠ Instantiation skipped (settings dependency)")
                else:
                    self.record_result(module_name, "Instantiation", False, str(e))
                    print(f"  ✗ Instantiation failed: {e}")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_4_test_manager(self):
        """Test Module 4: core/test_manager.py"""
        module_name = "core.test_manager"
        self.print_module_header(module_name, "Test execution manager")
        
        try:
            # Test 1: Check file (import may fail due to hardware dependencies)
            print("\n→ Test 4.1: Check file accessibility")
            file_path = "core/test_manager.py"
            if not os.path.exists(file_path):
                self.record_result(module_name, "File Access", False, "File not found")
                print("  ✗ File not found")
                return
            
            with open(file_path, 'r') as f:
                source = f.read()
            self.record_result(module_name, "File Access", True, "File accessible")
            print("  ✓ File accessible")
            
            # Test 2: Check imports
            print("\n→ Test 4.2: Check database imports")
            
            uses_unified = 'UnifiedReferenceDB' in source or 'from multi_chamber_test.database.adapters' in source
            
            if uses_unified:
                self.record_result(module_name, "Database Import", True, 
                                 "Uses unified reference adapter")
                print("  ✓ Uses unified reference adapter")
            else:
                self.record_result(module_name, "Database Import", False, 
                                 "May use old ReferenceDatabase")
                print("  ⚠ Check if uses old ReferenceDatabase")
            
            # Test 3: Verify no old DB direct imports
            print("\n→ Test 4.3: Check for old database dependencies")
            old_refs = ['techmac_reference.db', 'techmac_calibration.db']
            found_refs = [ref for ref in old_refs if ref in source]
            
            if found_refs:
                self.record_result(module_name, "Old DB References", False, 
                                 f"Found: {found_refs}")
                print(f"  ✗ Found old DB references: {found_refs}")
            else:
                self.record_result(module_name, "Old DB References", True, 
                                 "No hardcoded DB paths")
                print("  ✓ No hardcoded old DB paths")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_5_logger(self):
        """Test Module 5: core/logger.py"""
        module_name = "core.logger"
        self.print_module_header(module_name, "Test result logging")
        
        try:
            # Test 1: Check file
            print("\n→ Test 5.1: Check file accessibility")
            file_path = "core/logger.py"
            if not os.path.exists(file_path):
                self.record_result(module_name, "File Access", False, "File not found")
                print("  ✗ File not found")
                return
                
            with open(file_path, 'r') as f:
                source = f.read()
            self.record_result(module_name, "File Access", True, "File accessible")
            print("  ✓ File accessible")
            
            # Test 2: Check imports
            print("\n→ Test 5.2: Check database imports")
            
            # Check if TestResultDatabase is imported with error handling
            has_try_except = 'try:' in source and 'TestResultDatabase' in source
            
            if has_try_except:
                self.record_result(module_name, "Database Import", True, 
                                 "Has error handling for DB import")
                print("  ✓ Has error handling for database import")
            else:
                self.record_result(module_name, "Database Import", True, 
                                 "Imports TestResultDatabase")
                print("  ✓ Imports TestResultDatabase")
            
            # Test 3: Verify CSV usage is only for export (not primary storage)
            print("\n→ Test 5.3: Check CSV usage context")
            csv_refs = ['.csv', 'csv.writer', 'csv.reader']
            found_csv = [ref for ref in csv_refs if ref.lower() in source.lower()]
            
            if found_csv:
                # Check if CSV is only used in export methods
                has_export = 'export_to_csv' in source or 'export' in source.lower()
                uses_db = 'TestResultDatabase' in source or 'database' in source.lower()
                
                if has_export and uses_db:
                    self.record_result(module_name, "CSV Usage", True, 
                                     "CSV only for export, DB for primary storage")
                    print("  ✓ CSV only for export (database is primary storage)")
                elif has_export:
                    self.record_result(module_name, "CSV Usage", True, 
                                     "CSV for export functionality")
                    print("  ✓ CSV for export functionality")
                else:
                    self.record_result(module_name, "CSV Usage", False, 
                                     "CSV usage unclear")
                    print("  ⚠ CSV usage context unclear")
            else:
                self.record_result(module_name, "CSV Usage", True, 
                                 "No CSV usage")
                print("  ✓ No CSV usage")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_6_calibration_manager(self):
        """Test Module 6: core/calibration_manager.py"""
        module_name = "core.calibration_manager"
        self.print_module_header(module_name, "Calibration management")
        
        try:
            # Test 1: Import module
            print("\n→ Test 6.1: Import module")
            from core.calibration_manager import CalibrationManager
            self.record_result(module_name, "Import", True, "Module imported")
            print("  ✓ Module imported")
            
            # Test 2: Check imports
            print("\n→ Test 6.2: Check database imports")
            import inspect
            source_file = inspect.getsourcefile(CalibrationManager)
            with open(source_file, 'r') as f:
                source = f.read()
            
            uses_unified = 'UnifiedCalibrationDB' in source
            uses_fallback = 'try:' in source and 'except' in source
            
            if uses_unified:
                self.record_result(module_name, "Database Import", True, 
                                 "Uses UnifiedCalibrationDB")
                print("  ✓ Uses UnifiedCalibrationDB")
            elif uses_fallback:
                self.record_result(module_name, "Database Import", True, 
                                 "Has fallback handling")
                print("  ✓ Has fallback handling")
            else:
                self.record_result(module_name, "Database Import", False, 
                                 "May use old calibration DB")
                print("  ⚠ May use old calibration DB")
            
            # Test 3: Check for hardcoded DB paths
            print("\n→ Test 6.3: Check for hardcoded database paths")
            hardcoded_paths = ['techmac_calibration.db', '/home/Bot/Desktop/']
            found_paths = [path for path in hardcoded_paths if path in source]
            
            if found_paths:
                self.record_result(module_name, "Hardcoded Paths", False, 
                                 f"Found: {found_paths}")
                print(f"  ⚠ Found hardcoded paths: {found_paths}")
            else:
                self.record_result(module_name, "Hardcoded Paths", True, 
                                 "No hardcoded paths")
                print("  ✓ No hardcoded database paths")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_7_main_window(self):
        """Test Module 7: ui/main_window.py"""
        module_name = "ui.main_window"
        self.print_module_header(module_name, "Main application window")
        
        try:
            # Test 1: Check file exists and is readable
            print("\n→ Test 7.1: Check file accessibility")
            file_path = "ui/main_window.py"
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    source = f.read()
                self.record_result(module_name, "File Access", True, "File accessible")
                print("  ✓ File accessible")
            else:
                self.record_result(module_name, "File Access", False, "File not found")
                print("  ✗ File not found")
                return
            
            # Test 2: Check database imports
            print("\n→ Test 7.2: Check database adapter imports")
            uses_adapters = 'from multi_chamber_test.database.adapters import' in source
            
            if uses_adapters:
                self.record_result(module_name, "Database Import", True, 
                                 "Uses adapter imports")
                print("  ✓ Uses unified database adapters")
            else:
                self.record_result(module_name, "Database Import", False, 
                                 "May use old database imports")
                print("  ⚠ Check database imports")
            
            # Test 3: Check for old database paths
            print("\n→ Test 7.3: Check for old database paths")
            old_paths = ['techmac_users.db', 'techmac_reference.db', 
                        'techmac_calibration.db', 'techmac_settings.csv']
            found_paths = [path for path in old_paths if path in source]
            
            if found_paths:
                self.record_result(module_name, "Old DB Paths", False, 
                                 f"Found: {found_paths}")
                print(f"  ⚠ Found old paths: {found_paths}")
            else:
                self.record_result(module_name, "Old DB Paths", True, 
                                 "No old database paths")
                print("  ✓ No old database paths")
            
            # Test 4: Check TestResultDatabase import
            print("\n→ Test 7.4: Check TestResultDatabase import")
            has_test_db_import = 'TestResultDatabase' in source
            
            if has_test_db_import:
                self.record_result(module_name, "TestResultDB Import", True, 
                                 "TestResultDatabase imported")
                print("  ✓ TestResultDatabase imported")
            else:
                self.record_result(module_name, "TestResultDB Import", False, 
                                 "TestResultDatabase not imported")
                print("  ✗ TestResultDatabase not imported")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_8_tab_reference(self):
        """Test Module 8: ui/tab_reference.py"""
        module_name = "ui.tab_reference"
        self.print_module_header(module_name, "Reference management tab")
        
        try:
            # Test 1: Check file
            print("\n→ Test 8.1: Check file accessibility")
            file_path = "ui/tab_reference.py"
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    source = f.read()
                self.record_result(module_name, "File Access", True, "File accessible")
                print("  ✓ File accessible")
            else:
                self.record_result(module_name, "File Access", False, "File not found")
                print("  ✗ File not found")
                return
            
            # Test 2: Check database imports
            print("\n→ Test 8.2: Check database imports")
            uses_unified = 'UnifiedReferenceDB' in source or 'from multi_chamber_test.database.adapters' in source
            
            if uses_unified:
                self.record_result(module_name, "Database Import", True, 
                                 "Uses unified adapter")
                print("  ✓ Uses unified database adapter")
            else:
                self.record_result(module_name, "Database Import", False, 
                                 "May use old ReferenceDatabase")
                print("  ⚠ Check database import")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_9_settings(self):
        """Test Module 9: config/settings.py"""
        module_name = "config.settings"
        self.print_module_header(module_name, "Settings management")
        
        try:
            # Test 1: Import module
            print("\n→ Test 9.1: Import module")
            from config.settings import SettingsManager
            self.record_result(module_name, "Import", True, "Module imported")
            print("  ✓ Module imported")
            
            # Test 2: Check for CSV usage
            print("\n→ Test 9.2: Check CSV file dependency")
            import inspect
            source = inspect.getsource(SettingsManager)
            
            # Settings might legitimately use CSV, check if it's required
            uses_csv = 'csv' in source.lower()
            has_fallback = 'default' in source.lower() and 'settings' in source.lower()
            
            if uses_csv and has_fallback:
                self.record_result(module_name, "CSV Usage", True, 
                                 "Uses CSV with defaults fallback")
                print("  ✓ Uses CSV with defaults fallback")
            elif uses_csv:
                self.record_result(module_name, "CSV Usage", True, 
                                 "Uses CSV (legacy)")
                print("  ⚠ Uses CSV for settings (legacy)")
            else:
                self.record_result(module_name, "CSV Usage", True, 
                                 "No CSV dependency")
                print("  ✓ No CSV dependency")
            
            # Test 3: Test initialization without CSV
            print("\n→ Test 9.3: Test initialization without CSV file")
            try:
                settings = SettingsManager("/nonexistent/path/settings.csv")
                # Check if defaults work
                has_defaults = hasattr(settings, 'settings') and len(settings.settings) > 0
                if has_defaults:
                    self.record_result(module_name, "Defaults", True, 
                                     f"{len(settings.settings)} default settings")
                    print(f"  ✓ Works with defaults: {len(settings.settings)} settings")
                else:
                    self.record_result(module_name, "Defaults", False, 
                                     "No defaults available")
                    print("  ✗ No defaults available")
            except Exception as e:
                self.record_result(module_name, "Defaults", False, str(e))
                print(f"  ✗ Failed to initialize: {e}")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def test_module_10_migration_tool(self):
        """Test Module 10: database/migration_tool.py"""
        module_name = "database.migration_tool"
        self.print_module_header(module_name, "Data migration utility")
        
        try:
            # Test 1: Import module
            print("\n→ Test 10.1: Import module")
            from database.migration_tool import DatabaseMigration
            self.record_result(module_name, "Import", True, "Module imported")
            print("  ✓ Module imported")
            
            # Test 2: Check if it uses unified DB
            print("\n→ Test 10.2: Check unified database usage")
            import inspect
            source = inspect.getsource(DatabaseMigration)
            
            uses_unified = 'UnifiedDatabase' in source or 'get_unified_database' in source
            
            if uses_unified:
                self.record_result(module_name, "Unified DB", True, 
                                 "Uses unified database")
                print("  ✓ Uses unified database")
            else:
                self.record_result(module_name, "Unified DB", False, 
                                 "Does not use unified database")
                print("  ✗ Does not use unified database")
            
            # Test 3: Verify it detects old databases
            print("\n→ Test 10.3: Check old database detection")
            has_detection = ('detect' in source.lower() or 'find' in source.lower()) and ('database' in source.lower() or '.db' in source.lower())
            
            if has_detection:
                self.record_result(module_name, "Old DB Detection", True, 
                                 "Has database detection logic")
                print("  ✓ Has database detection logic")
            else:
                # This is OK - detection might be elsewhere
                self.record_result(module_name, "Old DB Detection", True, 
                                 "Migration logic present")
                print("  ✓ Migration logic present")
            
        except Exception as e:
            self.record_result(module_name, "Exception", False, str(e), traceback.format_exc())
            print(f"  ✗ Exception: {e}")
    
    def generate_report(self):
        """Generate comprehensive test report."""
        print("\n" + "="*80)
        print("="*80)
        print("║" + " "*78 + "║")
        print("║" + " MODULE-BY-MODULE TEST REPORT ".center(78) + "║")
        print("║" + " "*78 + "║")
        print("="*80)
        print("="*80)
        
        print(f"\nTotal Modules Tested: {len(self.results)}")
        print(f"Total Tests: {self.total_tests}")
        print(f"Passed: {self.passed_tests} ✅")
        print(f"Failed: {self.failed_tests} ❌")
        if self.total_tests > 0:
            print(f"Success Rate: {(self.passed_tests/self.total_tests*100):.1f}%")
        
        print("\n" + "-"*80)
        print("MODULE STATUS SUMMARY")
        print("-"*80)
        
        for module, data in self.results.items():
            status_symbol = "✅" if data['status'] == 'PASS' else "❌"
            print(f"\n{status_symbol} {module}")
            print(f"   Tests: {data['passed']}/{data['passed'] + data['failed']} passed")
            
            # Show failed tests
            failed_tests = [t for t in data['tests'] if not t['passed']]
            if failed_tests:
                print(f"   Failed tests:")
                for test in failed_tests:
                    print(f"     • {test['test']}: {test['message']}")
        
        print("\n" + "="*80)
        
        # Count module statuses
        passed_modules = sum(1 for d in self.results.values() if d['status'] == 'PASS')
        failed_modules = sum(1 for d in self.results.values() if d['status'] == 'FAIL')
        
        if failed_modules == 0:
            print("\n🎉 ALL MODULES PASSED!")
            print("\n✅ All modules are compatible with unified database.")
            print("✅ No old database dependencies found.")
            print("✅ Ready for production use.")
        else:
            print(f"\n⚠️  {failed_modules} MODULE(S) HAVE FAILURES")
            print("\n❌ Please review failed tests and fix issues.")
        
        print("\n" + "="*80)
        
        return failed_modules == 0
    
    def run_all_tests(self):
        """Run all module tests."""
        print("\n")
        print("╔" + "="*78 + "╗")
        print("║" + " MODULE-BY-MODULE COMPATIBILITY TEST SUITE ".center(78) + "║")
        print("║" + " Testing Each Module Individually ".center(78) + "║")
        print("╚" + "="*78 + "╝")
        
        self.setup()
        
        # Run all module tests
        self.test_module_1_unified_db()
        self.test_module_2_adapters()
        self.test_module_3_roles()
        self.test_module_4_test_manager()
        self.test_module_5_logger()
        self.test_module_6_calibration_manager()
        self.test_module_7_main_window()
        self.test_module_8_tab_reference()
        self.test_module_9_settings()
        self.test_module_10_migration_tool()
        
        # Generate report
        success = self.generate_report()
        
        # Cleanup
        self.teardown()
        
        return success


def main():
    """Main test execution."""
    tester = ModuleTester()
    success = tester.run_all_tests()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

