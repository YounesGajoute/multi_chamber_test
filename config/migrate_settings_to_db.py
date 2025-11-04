#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Settings Migration Tool - CSV to Unified Database

This tool migrates settings from the old CSV file (techmac_settings.csv)
to the new unified database. It preserves all existing settings and provides
a complete backup before migration.
"""

import csv
import os
import logging
import shutil
from datetime import datetime
from typing import Dict, Any, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('SettingsMigration')


def migrate_csv_to_database(csv_path: str, db_path: Optional[str] = None, backup: bool = True) -> bool:
    """
    Migrate settings from CSV file to unified database.
    
    Args:
        csv_path: Path to the CSV settings file
        db_path: Path to the unified database (None for default)
        backup: Whether to create backup of CSV file
        
    Returns:
        bool: True if migration successful, False otherwise
    """
    logger.info("=" * 80)
    logger.info("SETTINGS MIGRATION: CSV → Unified Database")
    logger.info("=" * 80)
    
    # Check if CSV file exists
    if not os.path.exists(csv_path):
        logger.warning(f"CSV file not found: {csv_path}")
        logger.info("No migration needed - will use database defaults")
        return True
    
    # Create backup if requested
    if backup:
        backup_path = f"{csv_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            shutil.copy2(csv_path, backup_path)
            logger.info(f"✓ Backup created: {backup_path}")
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            return False
    
    # Load settings from CSV
    settings = {}
    try:
        with open(csv_path, 'r', newline='') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                setting = row.get('setting', '').strip()
                value = row.get('value', '').strip()
                if setting and value:
                    settings[setting] = value
        
        logger.info(f"✓ Loaded {len(settings)} settings from CSV")
        
    except Exception as e:
        logger.error(f"Failed to load CSV: {e}")
        return False
    
    # Initialize unified settings manager
    try:
        try:
            from multi_chamber_test.config.unified_settings import UnifiedSettingsManager
        except ImportError:
            from config.unified_settings import UnifiedSettingsManager
        settings_manager = UnifiedSettingsManager(db_path)
        logger.info("✓ Unified database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Migrate settings to database
    migrated_count = 0
    error_count = 0
    
    logger.info("\nMigrating settings...")
    
    for setting_key, setting_value in settings.items():
        try:
            # Convert value to appropriate type
            converted_value = _convert_setting_value(setting_key, setting_value)
            
            # Save to database
            settings_manager.set_setting(setting_key, converted_value, notify=False)
            
            migrated_count += 1
            logger.debug(f"  ✓ {setting_key} = {converted_value}")
            
        except Exception as e:
            error_count += 1
            logger.warning(f"  ✗ Failed to migrate {setting_key}: {e}")
    
    logger.info(f"\n✓ Migration complete:")
    logger.info(f"  • Migrated: {migrated_count} settings")
    if error_count > 0:
        logger.warning(f"  • Errors: {error_count} settings")
    
    # Verify migration
    logger.info("\nVerifying migration...")
    verification_passed = _verify_migration(settings, settings_manager)
    
    if verification_passed:
        logger.info("✓ Migration verification passed")
        logger.info("\n" + "=" * 80)
        logger.info("MIGRATION SUCCESSFUL")
        logger.info("=" * 80)
        logger.info(f"\nThe application will now use the unified database for settings.")
        logger.info(f"Old CSV file backed up to: {backup_path if backup else 'N/A'}")
        logger.info(f"You can safely delete the CSV file: {csv_path}")
        return True
    else:
        logger.error("\n✗ Migration verification failed")
        logger.error("Please review the errors and try again")
        return False


def _convert_setting_value(setting: str, value: str) -> Any:
    """
    Convert setting value to appropriate type.
    
    Args:
        setting: Setting name
        value: String value from CSV
        
    Returns:
        Converted value of appropriate type
    """
    # Handle boolean settings
    if setting in ['require_login']:
        lower_value = value.lower().strip()
        if lower_value in ('true', '1', 'yes', 'on', 'enabled'):
            return True
        elif lower_value in ('false', '0', 'no', 'off', 'disabled'):
            return False
        else:
            try:
                return bool(int(float(value)))
            except (ValueError, TypeError):
                return False
    
    # Handle chamber enabled settings
    elif 'enabled' in setting:
        return bool(int(float(value)))
    
    # Handle integer settings
    elif setting in ['session_timeout', 'test_duration'] or any(keyword in setting for keyword in ['target', 'threshold', 'tolerance']):
        return int(float(value))
    
    # Handle float settings
    elif 'offset' in setting:
        return float(value)
    
    # Handle string settings
    else:
        return str(value)


def _verify_migration(csv_settings: Dict[str, str], settings_manager) -> bool:
    """
    Verify that all CSV settings were migrated correctly.
    
    Args:
        csv_settings: Original settings from CSV
        settings_manager: UnifiedSettingsManager instance
        
    Returns:
        bool: True if verification passed
    """
    verification_passed = True
    
    for setting_key, csv_value in csv_settings.items():
        try:
            # Get value from database
            db_value = settings_manager.get_setting(setting_key)
            
            # Convert CSV value for comparison
            expected_value = _convert_setting_value(setting_key, csv_value)
            
            # Compare values
            if isinstance(expected_value, float):
                # Use approximate comparison for floats
                if abs(db_value - expected_value) > 0.01:
                    logger.warning(f"  ✗ Mismatch: {setting_key} (CSV: {expected_value}, DB: {db_value})")
                    verification_passed = False
            elif db_value != expected_value:
                logger.warning(f"  ✗ Mismatch: {setting_key} (CSV: {expected_value}, DB: {db_value})")
                verification_passed = False
            else:
                logger.debug(f"  ✓ {setting_key} verified")
                
        except Exception as e:
            logger.warning(f"  ✗ Failed to verify {setting_key}: {e}")
            verification_passed = False
    
    return verification_passed


def main():
    """Main function for standalone execution."""
    import sys
    import os
    
    # Add parent directory to path for imports
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # Default paths
    try:
        from multi_chamber_test.config.constants import SETTINGS_FILE
    except ImportError:
        from config.constants import SETTINGS_FILE
    csv_path = SETTINGS_FILE
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    
    db_path = None
    if len(sys.argv) > 2:
        db_path = sys.argv[2]
    
    # Run migration
    success = migrate_csv_to_database(csv_path, db_path, backup=True)
    
    if success:
        print("\n" + "=" * 80)
        print("✓ Settings migration completed successfully!")
        print("=" * 80)
        sys.exit(0)
    else:
        print("\n" + "=" * 80)
        print("✗ Settings migration failed!")
        print("=" * 80)
        sys.exit(1)


if __name__ == '__main__':
    main()

