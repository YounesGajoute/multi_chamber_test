#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GPIO Cleanup Script for Multi-Chamber Test Application

This script cleans up GPIO pins to resolve "GPIO busy" and "GPIO not allocated" errors.
"""

import RPi.GPIO as GPIO
import time
import logging

def setup_logging():
    """Set up logging for the cleanup."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def cleanup_gpio():
    """Clean up all GPIO pins."""
    print("🧹 GPIO Cleanup Script")
    print("=" * 40)
    
    try:
        # Set GPIO mode to BCM
        GPIO.setmode(GPIO.BCM)
        print("✅ GPIO mode set to BCM")
        
        # Get all GPIO pins that might be in use
        all_pins = [4, 6, 13, 16, 17, 18, 22, 23, 24, 25, 27]
        
        print(f"🔍 Checking {len(all_pins)} GPIO pins...")
        
        # Check each pin
        for pin in all_pins:
            try:
                # Try to get the function of the pin
                function = GPIO.gpio_function(pin)
                if function == GPIO.OUT:
                    print(f"  Pin {pin}: OUTPUT - will be cleaned")
                elif function == GPIO.IN:
                    print(f"  Pin {pin}: INPUT - will be cleaned")
                else:
                    print(f"  Pin {pin}: UNKNOWN function - will be cleaned")
            except Exception as e:
                print(f"  Pin {pin}: ERROR checking function - {e}")
        
        # Clean up all GPIO
        print("\n🧹 Cleaning up all GPIO pins...")
        GPIO.cleanup()
        print("✅ GPIO cleanup completed")
        
        # Wait a moment
        time.sleep(1)
        
        # Verify cleanup
        print("\n🔍 Verifying cleanup...")
        for pin in all_pins:
            try:
                function = GPIO.gpio_function(pin)
                if function == GPIO.UNKNOWN:
                    print(f"  Pin {pin}: ✅ Cleaned (UNKNOWN)")
                else:
                    print(f"  Pin {pin}: ⚠️  Still has function {function}")
            except Exception as e:
                print(f"  Pin {pin}: ✅ Cleaned (Error checking: {e})")
        
        print("\n🎉 GPIO cleanup completed successfully!")
        print("You can now run the LED test script.")
        
    except Exception as e:
        print(f"❌ Error during GPIO cleanup: {e}")
        return False
    
    return True

def main():
    """Main cleanup function."""
    setup_logging()
    
    print("This script will clean up all GPIO pins to resolve conflicts.")
    print("This may affect other running programs that use GPIO.")
    
    response = input("\nDo you want to continue? (y/N): ")
    if response.lower() != 'y':
        print("Cleanup cancelled.")
        return
    
    success = cleanup_gpio()
    
    if success:
        print("\n✅ GPIO cleanup successful!")
        print("You can now run the LED test script.")
    else:
        print("\n❌ GPIO cleanup failed!")
        print("You may need to restart the system to resolve GPIO conflicts.")

if __name__ == "__main__":
    main() 