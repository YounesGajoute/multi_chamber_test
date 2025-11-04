#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
LED Test Script for Multi-Chamber Test Application

This script tests LED functionality to diagnose issues with the LED system.
It tests both the GPIO Manager and Physical Controls LED systems.
"""

import time
import logging
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import GPIO components
from config.constants import GPIO_PINS
from hardware.gpio_manager import GPIOManager

# Try to import physical controls
try:
    from hardware.physical_controls import PhysicalControls
    PHYSICAL_CONTROLS_AVAILABLE = True
except ImportError as e:
    print(f"Physical controls not available: {e}")
    PHYSICAL_CONTROLS_AVAILABLE = False

def setup_logging():
    """Set up logging for the test."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def test_gpio_manager_leds():
    """Test LED control through GPIO Manager directly."""
    print("\n=== Testing GPIO Manager LEDs ===")
    
    try:
        # Initialize GPIO Manager
        gpio_manager = GPIOManager()
        if not gpio_manager.initialize():
            print("❌ Failed to initialize GPIO Manager")
            return False
        
        print("✅ GPIO Manager initialized successfully")
        
        # Test each LED type
        led_types = ["GREEN", "RED", "YELLOW"]
        
        for led_type in led_types:
            print(f"\n--- Testing {led_type} LED ---")
            
            # Turn on LED
            print(f"Turning ON {led_type} LED...")
            success = gpio_manager.set_status_led(led_type, True)
            if success:
                print(f"✅ {led_type} LED turned ON successfully")
            else:
                print(f"❌ Failed to turn ON {led_type} LED")
            
            # Wait 1 second
            time.sleep(1)
            
            # Turn off LED
            print(f"Turning OFF {led_type} LED...")
            success = gpio_manager.set_status_led(led_type, False)
            if success:
                print(f"✅ {led_type} LED turned OFF successfully")
            else:
                print(f"❌ Failed to turn OFF {led_type} LED")
            
            # Wait 0.5 seconds
            time.sleep(0.5)
        
        # Clean up
        gpio_manager.cleanup()
        print("\n✅ GPIO Manager LED test completed")
        return True
        
    except Exception as e:
        print(f"❌ Error testing GPIO Manager LEDs: {e}")
        return False

def test_physical_controls_leds():
    """Test LED control through Physical Controls."""
    if not PHYSICAL_CONTROLS_AVAILABLE:
        print("\n❌ Physical Controls not available - skipping test")
        return False
    
    print("\n=== Testing Physical Controls LEDs ===")
    
    try:
        # Initialize GPIO Manager
        gpio_manager = GPIOManager()
        if not gpio_manager.initialize():
            print("❌ Failed to initialize GPIO Manager for Physical Controls")
            return False
        
        # Initialize Physical Controls
        physical_controls = PhysicalControls(gpio_manager)
        if not physical_controls.setup():
            print("❌ Failed to set up Physical Controls")
            return False
        
        print("✅ Physical Controls initialized successfully")
        
        # Test status LED modes
        modes = [None, "solid", "blink-slow", "blink-fast"]
        
        for mode in modes:
            mode_name = "OFF" if mode is None else mode
            print(f"\n--- Testing Status LED: {mode_name} ---")
            
            success = physical_controls.set_status_led(mode)
            if success:
                print(f"✅ Status LED set to {mode_name} successfully")
            else:
                print(f"❌ Failed to set Status LED to {mode_name}")
            
            # Wait appropriate time
            if mode == "blink-slow":
                time.sleep(3)  # See a few blinks
            elif mode == "blink-fast":
                time.sleep(2)  # See several blinks
            else:
                time.sleep(1)  # 1 second for solid/off
        
        # Test button LEDs
        print(f"\n--- Testing Button LEDs ---")
        
        # Test start button LED
        print("Testing Start Button LED...")
        success = physical_controls.set_start_button_enabled(True)
        if success:
            print("✅ Start Button LED enabled successfully")
        else:
            print("❌ Failed to enable Start Button LED")
        
        time.sleep(1)
        
        success = physical_controls.set_start_button_enabled(False)
        if success:
            print("✅ Start Button LED disabled successfully")
        else:
            print("❌ Failed to disable Start Button LED")
        
        time.sleep(0.5)
        
        # Test stop button LED
        print("Testing Stop Button LED...")
        success = physical_controls.set_stop_button_enabled(True)
        if success:
            print("✅ Stop Button LED enabled successfully")
        else:
            print("❌ Failed to enable Stop Button LED")
        
        time.sleep(1)
        
        success = physical_controls.set_stop_button_enabled(False)
        if success:
            print("✅ Stop Button LED disabled successfully")
        else:
            print("❌ Failed to disable Stop Button LED")
        
        # Clean up
        physical_controls.cleanup()
        gpio_manager.cleanup()
        print("\n✅ Physical Controls LED test completed")
        return True
        
    except Exception as e:
        print(f"❌ Error testing Physical Controls LEDs: {e}")
        return False

def check_gpio_pins():
    """Check GPIO pin configuration."""
    print("\n=== GPIO Pin Configuration ===")
    
    print("GPIO Pins defined:")
    for key, value in GPIO_PINS.items():
        if "LED" in key:
            print(f"  {key}: {value}")
    
    # Check if LED pins are properly defined
    required_leds = ["STATUS_LED_GREEN", "STATUS_LED_RED", "STATUS_LED_YELLOW"]
    missing_leds = []
    
    for led in required_leds:
        if led not in GPIO_PINS:
            missing_leds.append(led)
        else:
            print(f"✅ {led}: Pin {GPIO_PINS[led]}")
    
    if missing_leds:
        print(f"❌ Missing LED definitions: {missing_leds}")
        return False
    else:
        print("✅ All required LED pins are defined")
        return True

def main():
    """Main test function."""
    print("🔍 LED Test Script for Multi-Chamber Test Application")
    print("=" * 60)
    
    setup_logging()
    
    # Check GPIO pin configuration
    pins_ok = check_gpio_pins()
    
    if not pins_ok:
        print("\n❌ GPIO pin configuration issues detected. Please check constants.py")
        return
    
    # Test GPIO Manager LEDs
    gpio_success = test_gpio_manager_leds()
    
    # Test Physical Controls LEDs
    physical_success = test_physical_controls_leds()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    if gpio_success:
        print("✅ GPIO Manager LED test: PASSED")
    else:
        print("❌ GPIO Manager LED test: FAILED")
    
    if physical_success:
        print("✅ Physical Controls LED test: PASSED")
    else:
        print("❌ Physical Controls LED test: FAILED")
    
    if gpio_success and physical_success:
        print("\n🎉 All LED tests passed! LEDs should be working correctly.")
    else:
        print("\n⚠️  Some LED tests failed. Check the output above for details.")
        
        if not gpio_success:
            print("\n🔧 GPIO Manager Issues:")
            print("  - Check if GPIO library is available")
            print("  - Verify GPIO pin permissions")
            print("  - Check hardware connections")
        
        if not physical_success:
            print("\n🔧 Physical Controls Issues:")
            print("  - Check if Physical Controls module is available")
            print("  - Verify GPIO Manager initialization")
            print("  - Check thread creation permissions")

if __name__ == "__main__":
    main() 