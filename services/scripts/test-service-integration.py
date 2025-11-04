#!/usr/bin/env python3
"""
Service Integration Test Script
Tests integration between system services and Python application
"""

import os
import sys
import json
import time
from pathlib import Path

# Colors for output
class Colors:
    GREEN = '\033[0;32m'
    RED = '\033[0;31m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'  # No Color

def log_ok(message):
    print(f"{Colors.GREEN}✓{Colors.NC} {message}")

def log_error(message):
    print(f"{Colors.RED}✗{Colors.NC} {message}")

def log_warning(message):
    print(f"{Colors.YELLOW}⚠{Colors.NC} {message}")

def log_info(message):
    print(f"{Colors.BLUE}ℹ{Colors.NC} {message}")

class ServiceIntegrationTest:
    def __init__(self):
        self.flag_dir = "/tmp"
        self.tests_passed = 0
        self.tests_failed = 0
        self.tests_skipped = 0
    
    def test_printer_flags(self):
        """Test printer flag file integration"""
        print("\n=== Testing Printer Service Integration ===")
        
        device_path_file = os.path.join(self.flag_dir, "printer_device_path")
        available_file = os.path.join(self.flag_dir, "printer_available")
        connected_file = os.path.join(self.flag_dir, "printer_connected")
        
        # Test 1: Check if flag files exist
        if os.path.exists(available_file):
            log_ok("Printer available flag exists")
            self.tests_passed += 1
        else:
            log_warning("Printer not available (hardware not connected?)")
            self.tests_skipped += 1
            return False
        
        # Test 2: Read device path
        if os.path.exists(device_path_file):
            with open(device_path_file, 'r') as f:
                device_path = f.read().strip()
            log_ok(f"Printer device path: {device_path}")
            self.tests_passed += 1
        else:
            log_error("Device path flag file missing")
            self.tests_failed += 1
            return False
        
        # Test 3: Check if device path exists
        if os.path.exists(device_path):
            log_ok(f"Printer device exists: {device_path}")
            self.tests_passed += 1
        else:
            log_error(f"Printer device doesn't exist: {device_path}")
            self.tests_failed += 1
            return False
        
        # Test 4: Test printer accessibility (write test)
        try:
            # Send empty ZPL command (doesn't print anything)
            with open(device_path, 'wb') as printer:
                printer.write(b"")
            log_ok("Printer is accessible for writing")
            self.tests_passed += 1
        except PermissionError:
            log_error(f"Permission denied accessing {device_path}")
            log_info("Try: sudo chmod 666 " + device_path)
            self.tests_failed += 1
            return False
        except Exception as e:
            log_error(f"Error accessing printer: {e}")
            self.tests_failed += 1
            return False
        
        # Test 5: Test actual printing (optional, commented out by default)
        # Uncomment to test actual label printing
        """
        try:
            zpl = b"^XA^FO50,50^A0N,30,30^FDService Test^FS^XZ"
            with open(device_path, 'wb') as printer:
                printer.write(zpl)
            log_ok("Test print command sent successfully")
            self.tests_passed += 1
        except Exception as e:
            log_error(f"Print test failed: {e}")
            self.tests_failed += 1
        """
        
        return True
    
    def test_usb_flags(self):
        """Test USB storage flag file integration"""
        print("\n=== Testing USB Storage Service Integration ===")
        
        path_file = os.path.join(self.flag_dir, "usb_storage_path")
        connected_file = os.path.join(self.flag_dir, "usb_storage_connected")
        info_file = os.path.join(self.flag_dir, "usb_storage_info.json")
        
        # Test 1: Check if USB is connected
        if os.path.exists(connected_file):
            log_ok("USB storage connected flag exists")
            self.tests_passed += 1
        else:
            log_warning("USB storage not connected (hardware not connected?)")
            self.tests_skipped += 1
            return False
        
        # Test 2: Read mount path
        if os.path.exists(path_file):
            with open(path_file, 'r') as f:
                mount_path = f.read().strip()
            log_ok(f"USB mount path: {mount_path}")
            self.tests_passed += 1
        else:
            log_error("USB path flag file missing")
            self.tests_failed += 1
            return False
        
        # Test 3: Check if mount path exists
        if os.path.isdir(mount_path):
            log_ok(f"USB mount point exists: {mount_path}")
            self.tests_passed += 1
        else:
            log_error(f"USB mount point doesn't exist: {mount_path}")
            self.tests_failed += 1
            return False
        
        # Test 4: Test USB accessibility (read test)
        try:
            files = os.listdir(mount_path)
            log_ok(f"USB readable ({len(files)} items)")
            self.tests_passed += 1
        except PermissionError:
            log_error(f"Permission denied reading {mount_path}")
            self.tests_failed += 1
            return False
        except Exception as e:
            log_error(f"Error reading USB: {e}")
            self.tests_failed += 1
            return False
        
        # Test 5: Test USB write access
        test_file = os.path.join(mount_path, ".service_test_write")
        try:
            with open(test_file, 'w') as f:
                f.write("Service integration test")
            os.remove(test_file)
            log_ok("USB is writable")
            self.tests_passed += 1
        except PermissionError:
            log_error(f"Permission denied writing to {mount_path}")
            self.tests_failed += 1
            return False
        except Exception as e:
            log_error(f"Error writing to USB: {e}")
            self.tests_failed += 1
            return False
        
        # Test 6: Read and validate USB info JSON
        if os.path.exists(info_file):
            try:
                with open(info_file, 'r') as f:
                    info = json.load(f)
                
                required_fields = ['connected', 'device', 'path', 'filesystem', 
                                 'total_space', 'free_space']
                
                missing_fields = [f for f in required_fields if f not in info]
                
                if missing_fields:
                    log_error(f"USB info JSON missing fields: {missing_fields}")
                    self.tests_failed += 1
                else:
                    total_gb = info['total_space'] / (1024**3)
                    free_gb = info['free_space'] / (1024**3)
                    log_ok(f"USB info valid: {free_gb:.1f}GB free / {total_gb:.1f}GB total")
                    self.tests_passed += 1
                    
            except json.JSONDecodeError as e:
                log_error(f"Invalid JSON in USB info file: {e}")
                self.tests_failed += 1
            except Exception as e:
                log_error(f"Error reading USB info: {e}")
                self.tests_failed += 1
        else:
            log_warning("USB info JSON file not found")
            self.tests_skipped += 1
        
        return True
    
    def test_application_import(self):
        """Test importing application modules"""
        print("\n=== Testing Application Module Import ===")
        
        project_root = Path(__file__).parent.parent.parent
        sys.path.insert(0, str(project_root))
        
        # Test importing PrinterManager
        try:
            from hardware.printer import PrinterManager
            log_ok("PrinterManager imported successfully")
            self.tests_passed += 1
            
            # Test instantiation
            printer = PrinterManager()
            log_ok("PrinterManager instantiated")
            self.tests_passed += 1
            
            # Test status method
            status = printer.get_printer_status()
            log_ok(f"Printer status: {status}")
            self.tests_passed += 1
            
        except ImportError as e:
            log_error(f"Failed to import PrinterManager: {e}")
            self.tests_failed += 1
        except Exception as e:
            log_error(f"Error testing PrinterManager: {e}")
            self.tests_failed += 1
        
        # Test importing FileExporter
        try:
            from utils.file_exporter import FileExporter
            log_ok("FileExporter imported successfully")
            self.tests_passed += 1
            
            # Test instantiation
            exporter = FileExporter()
            log_ok("FileExporter instantiated")
            self.tests_passed += 1
            
            # Test USB detection
            is_connected = exporter.is_usb_connected()
            log_ok(f"USB connection check: {is_connected}")
            self.tests_passed += 1
            
        except ImportError as e:
            log_error(f"Failed to import FileExporter: {e}")
            self.tests_failed += 1
        except Exception as e:
            log_error(f"Error testing FileExporter: {e}")
            self.tests_failed += 1
    
    def run_all_tests(self):
        """Run all integration tests"""
        print("=" * 60)
        print("Service Integration Test Suite")
        print("=" * 60)
        
        # Test flag file integration
        self.test_printer_flags()
        self.test_usb_flags()
        
        # Test application integration
        self.test_application_import()
        
        # Summary
        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)
        print(f"{Colors.GREEN}Passed:  {self.tests_passed}{Colors.NC}")
        print(f"{Colors.YELLOW}Skipped: {self.tests_skipped}{Colors.NC}")
        print(f"{Colors.RED}Failed:  {self.tests_failed}{Colors.NC}")
        print("=" * 60)
        
        total_tests = self.tests_passed + self.tests_failed
        if total_tests > 0:
            success_rate = (self.tests_passed / total_tests) * 100
            print(f"Success Rate: {success_rate:.1f}%")
        
        # Return exit code
        if self.tests_failed > 0:
            print(f"\n{Colors.RED}FAILED: Some tests failed{Colors.NC}")
            return 1
        elif self.tests_passed == 0:
            print(f"\n{Colors.YELLOW}WARNING: No tests passed (hardware not connected?){Colors.NC}")
            return 2
        else:
            print(f"\n{Colors.GREEN}SUCCESS: All tests passed!{Colors.NC}")
            return 0

if __name__ == "__main__":
    tester = ServiceIntegrationTest()
    exit_code = tester.run_all_tests()
    sys.exit(exit_code)

