#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Debug script for Test Mode configuration
Run this to check why Sequential Test is not showing
"""

import sys
import json
from pathlib import Path

print("=" * 60)
print("TEST MODE DEBUG")
print("=" * 60)

# Check 1: Config file exists?
config_path = Path("config/test_mode.json")
print(f"\n1. Config file: {config_path.absolute()}")
print(f"   Exists: {config_path.exists()}")

if config_path.exists():
    print(f"   Size: {config_path.stat().st_size} bytes")
    
    # Check 2: Can read config?
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        print(f"   ✅ Config loaded successfully")
        print(f"\n2. Config contents:")
        print(json.dumps(config, indent=4))
    except Exception as e:
        print(f"   ❌ Error loading config: {e}")
        sys.exit(1)
    
    # Check 3: Sequential mode enabled?
    print(f"\n3. Sequential mode enabled: {config.get('sequential_mode_enabled', 'KEY NOT FOUND')}")
    print(f"   Current mode: {config.get('test_mode', 'KEY NOT FOUND')}")
    
else:
    print("   ❌ Config file does not exist!")
    print("   Creating default config...")
    
    # Create default config
    default_config = {
        "_comment": "Test Mode Configuration - 3 Modes Available",
        "_version": "1.0",
        "_last_modified": "2025-10-31",
        "test_mode": "sequential",
        "default_mode": "sequential",
        "manual_mode_enabled": True,
        "reference_mode_enabled": True,
        "sequential_mode_enabled": True,
        "allow_mode_switching": True,
        "require_admin_to_switch": True,
        "show_mode_warning": True
    }
    
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with open(config_path, 'w') as f:
        json.dump(default_config, f, indent=4)
    
    print(f"   ✅ Default config created at {config_path.absolute()}")

# Check 4: Can import TestModeManager?
print(f"\n4. Testing TestModeManager import...")
try:
    sys.path.insert(0, str(Path(__file__).parent))
    from core.test_mode_manager import TestModeManager, TestMode
    print(f"   ✅ TestModeManager imported successfully")
    
    # Check 5: Can create manager?
    print(f"\n5. Creating TestModeManager instance...")
    manager = TestModeManager()
    print(f"   ✅ Manager created")
    print(f"   Current mode: {manager.get_mode()}")
    
    # Check 6: Check each mode
    print(f"\n6. Mode availability:")
    print(f"   Manual enabled: {manager.is_mode_enabled(TestMode.MANUAL)}")
    print(f"   Reference enabled: {manager.is_mode_enabled(TestMode.REFERENCE)}")
    print(f"   Sequential enabled: {manager.is_mode_enabled(TestMode.SEQUENTIAL)}")
    
    enabled_modes = manager.get_enabled_modes()
    print(f"\n7. Enabled modes list: {[m.value for m in enabled_modes]}")
    
    # Check 7: Mode switching allowed?
    print(f"\n8. Mode switching allowed: {manager.is_mode_switching_allowed()}")
    print(f"   Admin required: {manager.requires_admin_to_switch()}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("DEBUG COMPLETE")
print("=" * 60)

