# Service Testing Guide

This guide provides comprehensive testing procedures for the printer and USB storage monitoring services.

## Pre-Installation Testing

### 1. Test Hardware Detection

Before installing services, verify hardware is detected by the system:

#### Printer Detection
```bash
# Check if Zebra printer is connected
lsusb | grep -i zebra
# Expected output: Bus XXX Device XXX: ID 0a5f:XXXX Zebra Technologies Corp

# Check printer device nodes
ls -l /dev/usb/lp*
# Expected: crw-rw---- 1 root lp ... /dev/usb/lp0

# Check kernel logs
dmesg | grep -i usb | grep -i printer
```

#### USB Storage Detection
```bash
# Check connected USB storage devices
lsblk -f
# Look for USB devices with FSTYPE=vfat

# Detailed device information
sudo blkid | grep vfat

# Check if device is already mounted
mount | grep /media
```

### 2. Test Manual Operations

#### Manual Printer Test
```bash
# Test writing to printer
echo "^XA^FO50,50^A0N,50,50^FDTest Print^FS^XZ" > /dev/usb/lp0

# If permission denied:
sudo chmod 666 /dev/usb/lp0
```

#### Manual USB Mount Test
```bash
# Create test mount point
sudo mkdir -p /media/usb/test

# Mount FAT32 USB device
sudo mount -t vfat /dev/sda1 /media/usb/test

# Test write access
touch /media/usb/test/testfile.txt
ls -l /media/usb/test/

# Unmount
sudo umount /media/usb/test
sudo rmdir /media/usb/test
```

## Installation Testing

### 1. Install Services

```bash
cd /home/bot/multi_chamber_test/services/scripts
sudo ./install-services.sh
```

**Expected Output**:
```
=== Multi-Chamber Services Installation ===

[1/5] Installing service scripts...
  ✓ Scripts made executable
[2/5] Installing systemd services...
  ✓ Service files copied to /etc/systemd/system/
[3/5] Installing udev rules...
  ✓ UDEV rules copied to /etc/udev/rules.d/
  ✓ UDEV rules reloaded
[4/5] Reloading systemd...
  ✓ Systemd reloaded
[5/5] Enabling and starting services...
  ✓ Services enabled
  ✓ Printer monitor service started
  ✓ USB storage monitor service started

=== Service Status ===

Printer Monitor:    RUNNING
USB Storage Monitor: RUNNING

=== Installation Complete ===
```

### 2. Verify Service Status

```bash
# Check service status
sudo systemctl status printer-monitor.service
sudo systemctl status usb-storage-monitor.service

# Both should show:
# Active: active (running) since ...
```

### 3. Verify Flag Files

#### Printer Flag Files
```bash
# List printer flag files
ls -l /tmp/printer_*

# Expected files (if printer connected):
# /tmp/printer_available
# /tmp/printer_connected
# /tmp/printer_device_path

# Check printer device path
cat /tmp/printer_device_path
# Expected: /dev/usb/lp0 or /dev/zebra_printer
```

#### USB Storage Flag Files
```bash
# List USB flag files
ls -l /tmp/usb_storage_*

# Expected files (if USB connected):
# /tmp/usb_storage_connected
# /tmp/usb_storage_device
# /tmp/usb_storage_filesystem
# /tmp/usb_storage_info.json
# /tmp/usb_storage_path

# Check USB mount path
cat /tmp/usb_storage_path
# Expected: /media/usb/sda1 (or similar)

# Check USB device info
cat /tmp/usb_storage_info.json | jq .
```

## Functional Testing

### Test 1: Printer Hot-Plug Detection

**Objective**: Verify service detects printer connection/disconnection

**Procedure**:
1. Start monitoring service logs:
   ```bash
   sudo journalctl -u printer-monitor.service -f
   ```

2. Disconnect printer USB cable

3. **Expected**: 
   - Log shows: "Printer unavailable"
   - Flag files removed: `rm /tmp/printer_available /tmp/printer_connected`
   - Flag created: `/tmp/printer_unavailable`

4. Reconnect printer USB cable

5. **Expected**:
   - Log shows: "Printer available at: /dev/usb/lp0"
   - Flag files created: `/tmp/printer_available`, `/tmp/printer_connected`
   - Flag removed: `/tmp/printer_unavailable`

**Pass Criteria**: Service detects both disconnection and reconnection within 5 seconds

### Test 2: USB Storage Hot-Plug Detection

**Objective**: Verify service detects and auto-mounts USB storage

**Procedure**:
1. Start monitoring service logs:
   ```bash
   sudo journalctl -u usb-storage-monitor.service -f
   ```

2. Remove USB storage device

3. **Expected**:
   - Log shows: "USB storage unavailable"
   - Previous mount automatically unmounted
   - Flag files removed: `rm /tmp/usb_storage_*`

4. Insert FAT32 USB storage device

5. **Expected**:
   - Log shows: "Mounted /dev/sda1 at /media/usb/sda1"
   - Flag files created with correct information
   - Mount point accessible

6. Verify mount:
   ```bash
   ls -l $(cat /tmp/usb_storage_path)
   df -h $(cat /tmp/usb_storage_path)
   ```

**Pass Criteria**: USB device mounted within 10 seconds of insertion

### Test 3: UDEV Rules Trigger

**Objective**: Verify udev rules properly trigger services

**Procedure**:
1. Stop services:
   ```bash
   sudo systemctl stop printer-monitor.service
   sudo systemctl stop usb-storage-monitor.service
   ```

2. Clear flag files:
   ```bash
   sudo rm -f /tmp/printer_* /tmp/usb_storage_*
   ```

3. Disconnect and reconnect printer

4. Check if udev created flag file:
   ```bash
   cat /tmp/printer_connected
   ```

5. **Expected**: Flag file exists with device path

6. Repeat for USB storage device

**Pass Criteria**: UDEV rules create flag files on device connection

### Test 4: Service Recovery After Crash

**Objective**: Verify service automatically restarts after failure

**Procedure**:
1. Get service PID:
   ```bash
   systemctl status printer-monitor.service | grep PID
   ```

2. Kill the service process:
   ```bash
   sudo kill -9 <PID>
   ```

3. Wait 5 seconds

4. Check service status:
   ```bash
   sudo systemctl status printer-monitor.service
   ```

5. **Expected**: Service automatically restarted with new PID

**Pass Criteria**: Service restarts within 5 seconds

### Test 5: Multiple USB Devices

**Objective**: Verify service handles multiple USB devices correctly

**Procedure**:
1. Connect first FAT32 USB device

2. Verify mount:
   ```bash
   cat /tmp/usb_storage_path
   mount | grep /media/usb
   ```

3. Connect second FAT32 USB device

4. Check service behavior:
   ```bash
   mount | grep /media/usb
   ls /media/usb/
   ```

5. **Expected**: Service manages first device, second device may mount separately

**Note**: Current implementation focuses on first device; multiple device support can be added

### Test 6: Filesystem Type Filtering

**Objective**: Verify service only works with FAT32 (not NTFS, ext4, etc.)

**Procedure**:
1. Connect USB device with NTFS or ext4 filesystem

2. Check service logs:
   ```bash
   sudo journalctl -u usb-storage-monitor.service -n 20
   ```

3. **Expected**: 
   - Log shows: "Skipping USB device ... with unsupported filesystem: ntfs"
   - No mount created
   - No flag files created

**Pass Criteria**: Non-FAT32 devices are ignored

### Test 7: Permission Handling

**Objective**: Verify mounted USB devices have correct permissions

**Procedure**:
1. Connect FAT32 USB device

2. Check mount point permissions:
   ```bash
   ls -ld $(cat /tmp/usb_storage_path)
   ```

3. Test write access (as regular user):
   ```bash
   touch $(cat /tmp/usb_storage_path)/test_write.txt
   rm $(cat /tmp/usb_storage_path)/test_write.txt
   ```

4. **Expected**: Write succeeds without sudo

**Pass Criteria**: Regular user can read/write to mounted USB

## Performance Testing

### Test 8: Service Resource Usage

**Objective**: Verify services use minimal system resources

**Procedure**:
1. Monitor service resource usage:
   ```bash
   # CPU and memory usage
   systemctl status printer-monitor.service
   systemctl status usb-storage-monitor.service
   
   # Detailed resource stats
   systemd-cgtop
   ```

2. **Expected**:
   - CPU usage: < 1%
   - Memory usage: < 50MB (printer), < 100MB (USB)

3. Check polling frequency:
   ```bash
   # Watch log update frequency
   sudo journalctl -u printer-monitor.service -f
   ```

**Pass Criteria**: 
- Services use < 1% CPU when idle
- Memory usage within limits
- Log updates only on state changes (not continuous polling)

## Integration Testing

### Test 9: Application Integration

**Objective**: Verify application can use service-provided information

**Procedure**:
1. Create test script:
   ```python
   # test_service_integration.py
   import os
   
   # Test printer
   if os.path.exists("/tmp/printer_device_path"):
       with open("/tmp/printer_device_path", 'r') as f:
           printer_path = f.read().strip()
       print(f"Printer available at: {printer_path}")
       
       # Test write
       with open(printer_path, 'wb') as printer:
           printer.write(b"^XA^FO50,50^A0N,50,50^FDTest^FS^XZ")
       print("✓ Printer write successful")
   else:
       print("✗ Printer not available")
   
   # Test USB storage
   if os.path.exists("/tmp/usb_storage_path"):
       with open("/tmp/usb_storage_path", 'r') as f:
           usb_path = f.read().strip()
       print(f"USB storage at: {usb_path}")
       
       # Test write
       test_file = os.path.join(usb_path, "test.txt")
       with open(test_file, 'w') as f:
           f.write("Service integration test")
       os.remove(test_file)
       print("✓ USB write successful")
   else:
       print("✗ USB storage not available")
   ```

2. Run test:
   ```bash
   python3 test_service_integration.py
   ```

**Pass Criteria**: Application successfully uses service information

### Test 10: Concurrent Access

**Objective**: Verify multiple processes can read flag files simultaneously

**Procedure**:
1. Run multiple processes reading flag files:
   ```bash
   for i in {1..10}; do
       (cat /tmp/printer_device_path; cat /tmp/usb_storage_path) &
   done
   wait
   ```

2. **Expected**: All processes succeed without errors

**Pass Criteria**: No race conditions or file lock issues

## Stress Testing

### Test 11: Rapid Connect/Disconnect

**Objective**: Verify service handles rapid device changes

**Procedure**:
1. Start log monitoring:
   ```bash
   sudo journalctl -u printer-monitor.service -f
   ```

2. Rapidly connect/disconnect printer (5-10 times)

3. **Expected**:
   - Service logs all events
   - No crashes or errors
   - Final state matches actual hardware state

**Pass Criteria**: Service remains stable through rapid changes

### Test 12: Service Restart Under Load

**Objective**: Verify service cleanup during operation

**Procedure**:
1. Connect printer and USB device

2. Restart service:
   ```bash
   sudo systemctl restart printer-monitor.service
   sudo systemctl restart usb-storage-monitor.service
   ```

3. **Expected**:
   - Services restart cleanly
   - Flag files recreated correctly
   - USB device remains mounted or remounted

**Pass Criteria**: Services recover gracefully

## Cleanup and Uninstallation Testing

### Test 13: Service Uninstallation

**Objective**: Verify clean removal of services

**Procedure**:
1. Run uninstallation script:
   ```bash
   cd /home/bot/multi_chamber_test/services/scripts
   sudo ./uninstall-services.sh
   ```

2. Verify removal:
   ```bash
   # Services should be gone
   systemctl status printer-monitor.service  # Should fail
   systemctl status usb-storage-monitor.service  # Should fail
   
   # Files should be removed
   ls /etc/systemd/system/printer-monitor.service  # Should not exist
   ls /etc/udev/rules.d/99-multi-chamber-devices.rules  # Should not exist
   
   # Flag files should be cleaned
   ls /tmp/printer_*  # Should not exist
   ls /tmp/usb_storage_*  # Should not exist
   ```

**Pass Criteria**: All service files and flag files removed

## Test Results Template

Use this template to record test results:

```
Test Suite: Printer & USB Services
Date: ___________
Tester: ___________
System: Raspberry Pi OS / Ubuntu ______

Hardware:
- Printer: Zebra ZD421 [ ] Connected [ ] Not Connected
- USB Storage: [ ] Connected [ ] Not Connected
- Filesystem: FAT32 / NTFS / ext4

Test Results:
[ ] Test 1: Printer Hot-Plug Detection - Pass/Fail/N/A
[ ] Test 2: USB Storage Hot-Plug Detection - Pass/Fail/N/A
[ ] Test 3: UDEV Rules Trigger - Pass/Fail/N/A
[ ] Test 4: Service Recovery After Crash - Pass/Fail/N/A
[ ] Test 5: Multiple USB Devices - Pass/Fail/N/A
[ ] Test 6: Filesystem Type Filtering - Pass/Fail/N/A
[ ] Test 7: Permission Handling - Pass/Fail/N/A
[ ] Test 8: Service Resource Usage - Pass/Fail/N/A
[ ] Test 9: Application Integration - Pass/Fail/N/A
[ ] Test 10: Concurrent Access - Pass/Fail/N/A
[ ] Test 11: Rapid Connect/Disconnect - Pass/Fail/N/A
[ ] Test 12: Service Restart Under Load - Pass/Fail/N/A
[ ] Test 13: Service Uninstallation - Pass/Fail/N/A

Overall Result: Pass / Fail

Notes:
_______________________________________________________
_______________________________________________________
```

## Troubleshooting Test Failures

### If Printer Tests Fail

1. Check printer power and USB connection
2. Verify vendor ID: `lsusb | grep 0a5f`
3. Check permissions: `ls -l /dev/usb/lp0`
4. Review service logs: `sudo journalctl -u printer-monitor.service -n 50`
5. Try manual print test

### If USB Tests Fail

1. Verify filesystem is FAT32: `sudo blkid /dev/sda1`
2. Check if device is detected: `lsblk -f`
3. Try manual mount test
4. Review service logs: `sudo journalctl -u usb-storage-monitor.service -n 50`
5. Check for mount conflicts: `mount | grep sda`

## Continuous Testing

For ongoing validation, create a cron job to periodically test services:

```bash
# Add to crontab: crontab -e
*/30 * * * * /home/bot/multi_chamber_test/services/scripts/health-check.sh
```

Create health check script:
```bash
#!/bin/bash
# health-check.sh
# Quick health check for services

services_ok=true

# Check printer service
if ! systemctl is-active --quiet printer-monitor.service; then
    echo "WARNING: Printer monitor service not running" >&2
    services_ok=false
fi

# Check USB service
if ! systemctl is-active --quiet usb-storage-monitor.service; then
    echo "WARNING: USB storage monitor service not running" >&2
    services_ok=false
fi

if [ "$services_ok" = true ]; then
    echo "OK: All services running"
    exit 0
else
    echo "CRITICAL: One or more services failed"
    exit 1
fi
```

## Automated Testing

For automated testing in CI/CD:

```bash
#!/bin/bash
# run-all-tests.sh

test_count=0
test_passed=0
test_failed=0

run_test() {
    local test_name="$1"
    local test_command="$2"
    
    ((test_count++))
    echo "Running: $test_name"
    
    if eval "$test_command"; then
        echo "✓ PASS: $test_name"
        ((test_passed++))
    else
        echo "✗ FAIL: $test_name"
        ((test_failed++))
    fi
    echo ""
}

# Run tests
run_test "Services Running" "systemctl is-active printer-monitor.service && systemctl is-active usb-storage-monitor.service"
run_test "Printer Flags Exist" "ls /tmp/printer_* > /dev/null 2>&1"
run_test "USB Flags Exist" "ls /tmp/usb_storage_* > /dev/null 2>&1"

# Summary
echo "================================"
echo "Test Results: $test_passed/$test_count passed"
if [ $test_failed -gt 0 ]; then
    echo "FAILED: $test_failed tests failed"
    exit 1
else
    echo "SUCCESS: All tests passed"
    exit 0
fi
```

