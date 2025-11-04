# RTC Time Management - Quick Start Guide

## Overview

This guide provides step-by-step instructions for setting up and using the RTC (Real-Time Clock) time management feature in your Multi-Chamber Test application.

## What Was Created

### 1. Core Components

#### `utils/time_manager.py`
- Main TimeManager class for system time and RTC management
- Automatic method detection and fallback
- Support for: timedatectl, date+hwclock, hwclock direct
- Comprehensive error handling and logging

#### Updated `ui/settings/general_section.py`
- Integrated with TimeManager
- Enhanced feedback showing RTC sync status
- User-friendly error messages

### 2. System Configuration

#### `services/sudoers/multi-chamber-time`
- Sudoers configuration for passwordless time setting
- Grants necessary permissions to bot user
- Secure, minimal permission set

#### `services/scripts/install-time-permissions.sh`
- Automated installation script
- Validates and installs sudoers configuration
- Creates log directory
- Tests permissions

#### `services/scripts/test-time-management.sh`
- Comprehensive test script
- Verifies all components working
- Displays current time status

### 3. Documentation

#### `RTC_TIME_MANAGEMENT_ANALYSIS.md`
- Detailed technical analysis (26 pages)
- Architecture and implementation details
- Troubleshooting guide
- Testing procedures

## Installation Steps

### Step 1: Install System Permissions

Run the installation script as root:

```bash
cd /home/bot/multi_chamber_test/services/scripts
sudo ./install-time-permissions.sh
```

**Expected Output:**
```
╔════════════════════════════════════════════════════════════╗
║  Multi-Chamber Test - Time Management Setup               ║
╚════════════════════════════════════════════════════════════╝

✓ Sudoers syntax is valid
✓ Sudoers file installed
✓ File permissions and ownership correct
✓ timedatectl: accessible
✓ hwclock: accessible
✓ Time management permissions installed successfully
```

### Step 2: Verify Installation

Test the configuration:

```bash
cd /home/bot/multi_chamber_test/services/scripts
./test-time-management.sh
```

**Expected Output:**
```
╔════════════════════════════════════════════════════════════╗
║  Multi-Chamber Test - Time Management Test                ║
╚════════════════════════════════════════════════════════════╝

✓ Sudoers file exists
✓ timedatectl: accessible without password
✓ hwclock: accessible without password
✓ RTC device found: /dev/rtc0
✓ All tests passed! Time management is configured correctly.
```

### Step 3: Test from Application

1. Launch your Multi-Chamber Test application
2. Go to **Settings** tab
3. Navigate to **General Settings** section
4. Click **Set Date & Time** button
5. Adjust the time using the dialog
6. Click **Set Time**

**Expected Result:**
```
✅ System time updated successfully
✅ RTC synchronized
✅ Time will persist after reboot
```

## Usage

### From Application UI

1. **Open Settings:**
   - Click on the Settings tab in main application

2. **Navigate to General Settings:**
   - Select "General Settings" from the left sidebar

3. **Current Time Display:**
   - View current system time at the top of the section
   - Format: `YYYY-MM-DD HH:MM`

4. **Set New Time:**
   - Click "Set Date & Time" button
   - Use ▲/▼ buttons to adjust values
   - Click "Set Time" to apply

5. **Verify RTC Sync:**
   - Success message will indicate if RTC was synchronized
   - If RTC sync failed, time will be lost on reboot

### Command Line Verification

Check time status:
```bash
timedatectl status
```

Check RTC time:
```bash
sudo hwclock --show
```

View time change log:
```bash
tail -f /var/log/multi-chamber/time-changes.log
```

## Understanding the Output

### Success Messages

**Full Success:**
```
✅ System time updated successfully
✅ RTC synchronized
✅ Time will persist after reboot
```
- Both system clock and RTC updated
- Time will survive reboots and power loss

**Partial Success:**
```
✅ System time updated successfully
⚠️ RTC status unknown
```
- System time updated but RTC sync uncertain
- May lose time on reboot

### Error Messages

**Permission Denied:**
```
Failed to update system time.
Reason: timedatectl error: authentication failed

Please check:
• System permissions (sudo configuration)
```
**Solution:** Run the installation script again

**All Methods Failed:**
```
Failed to update system time.
Reason: All time-setting methods failed

Attempted methods: timedatectl, date+hwclock
```
**Solution:** Check system logs and verify hardware

## Troubleshooting

### Issue 1: "Permission denied" or "password required"

**Symptoms:**
- Application shows permission error
- Test script reports timedatectl not accessible

**Solution:**
```bash
# Re-run installation
cd /home/bot/multi_chamber_test/services/scripts
sudo ./install-time-permissions.sh

# Log out and back in
logout

# Test again
./test-time-management.sh
```

### Issue 2: "RTC sync failed"

**Symptoms:**
- System time updates but RTC doesn't
- After reboot, old time restored

**Solution 1 - Manual Sync:**
```bash
# Set system time first (if not done)
sudo timedatectl set-time "2025-10-31 10:30:00"

# Manually sync to RTC
sudo hwclock --systohc

# Verify
sudo hwclock --show
```

**Solution 2 - Check RTC Hardware:**
```bash
# Check if RTC device exists
ls -l /dev/rtc*

# If not found, may need RTC HAT
# Some Raspberry Pi models don't have built-in RTC
```

### Issue 3: Time resets to 1970 after power loss

**Symptoms:**
- Time correct until power cycle
- Time resets to Thu Jan 1 00:00:00 UTC 1970

**Cause:**
- RTC battery dead or no RTC hardware

**Solution:**
```bash
# Check for RTC device
ls -l /dev/rtc*

# If exists, replace CR2032 battery in RTC HAT
# If not exists, consider adding RTC HAT
```

### Issue 4: "No RTC device found"

**Symptoms:**
- Test script shows "⚠ No RTC device found"
- `ls /dev/rtc*` returns "No such file"

**Information:**
- Base Raspberry Pi models don't have RTC
- Need to add RTC HAT/module
- Time will still be set, but won't persist without power

**Options:**
1. Add RTC HAT (DS3231, DS1307, etc.)
2. Use NTP synchronization (requires network)
3. Accept manual time setting on each boot

## Verifying RTC Persistence

### Test 1: Reboot Test

```bash
# 1. Set time via application
# 2. Check time
timedatectl status

# 3. Reboot
sudo reboot

# 4. After boot, check time again
timedatectl status

# Time should be preserved
```

### Test 2: Power Cycle Test

```bash
# 1. Set time via application
# 2. Power off completely
sudo poweroff

# 3. Disconnect power for 30 seconds
# 4. Reconnect and boot
# 5. Check time
timedatectl status

# Time should be preserved (if RTC battery healthy)
```

## Advanced Configuration

### Enable NTP (Network Time)

If your system has network connectivity:

```bash
# Enable NTP synchronization
sudo timedatectl set-ntp true

# Verify
timedatectl status | grep NTP
```

When NTP is enabled:
- System automatically syncs time from internet
- RTC updated periodically
- Manual time setting still available

### Set Timezone

Change timezone from application or command line:

```bash
# List available timezones
timedatectl list-timezones

# Set timezone
sudo timedatectl set-timezone Africa/Casablanca

# Verify
timedatectl status
```

### View Time Change History

All time changes are logged:

```bash
# View all time changes
cat /var/log/multi-chamber/time-changes.log

# Pretty print with jq
cat /var/log/multi-chamber/time-changes.log | jq .

# Monitor real-time
tail -f /var/log/multi-chamber/time-changes.log
```

Example log entry:
```json
{
  "timestamp": "2025-10-31T10:30:00",
  "old_time": "2025-10-31 05:57:23",
  "new_time": "2025-10-31 10:30:00",
  "method": "timedatectl",
  "success": true,
  "user": "bot",
  "platform": "linux"
}
```

## System Requirements

### Minimum Requirements

- **OS:** Linux with systemd (Raspberry Pi OS recommended)
- **Python:** 3.7 or later
- **Privileges:** sudo access for bot user
- **Commands:** timedatectl OR date+hwclock

### Optional Components

- **RTC Hardware:** For time persistence across power cycles
- **RTC Battery:** CR2032 (3V) in RTC HAT
- **Network:** For NTP synchronization

### Tested Platforms

✅ Raspberry Pi OS (Debian-based)
✅ Raspberry Pi 4 Model B
✅ Python 3.9+

## Security Notes

### Granted Permissions

The sudoers configuration grants the bot user permission to:
- Set system time (timedatectl, date)
- Sync RTC (hwclock)
- Read time status

### Security Best Practices

1. **Minimal Permissions:** Only time-related commands allowed
2. **Specific Commands:** No wildcards in command paths
3. **Audit Trail:** All changes logged to file
4. **File Permissions:** Sudoers file properly secured (0440)

### Audit and Monitoring

Monitor time changes:
```bash
# Watch for time changes
tail -f /var/log/multi-chamber/time-changes.log

# Check who changed time
grep "success.*true" /var/log/multi-chamber/time-changes.log
```

## Technical Details

### Time Setting Methods (Priority Order)

1. **timedatectl** (Preferred)
   - Modern systemd method
   - Atomic operation (system + RTC)
   - Automatic RTC sync
   - Best error handling

2. **date + hwclock** (Fallback)
   - Legacy method
   - Two-step process
   - Compatible with older systems

3. **hwclock direct** (Emergency)
   - Sets RTC first, then system
   - Last resort method

### Method Selection Logic

```python
# TimeManager automatically selects best available method
manager = TimeManager()
# Detects: timedatectl, date, hwclock
# Uses priority order with automatic fallback
```

## FAQ

### Q: Do I need an RTC HAT?

**A:** Not required for basic operation, but highly recommended for production use. Without RTC:
- Time setting works
- Time lost on power cycle
- Manual setting needed after power loss

### Q: Why does it need sudo?

**A:** Setting system time requires root privileges. The sudoers configuration allows specific commands without password prompt.

### Q: What if timedatectl is not available?

**A:** TimeManager automatically falls back to date+hwclock or hwclock methods.

### Q: Can I use NTP instead?

**A:** Yes! NTP is recommended when network is available:
```bash
sudo timedatectl set-ntp true
```
Manual setting still available as fallback.

### Q: How do I know if RTC was synchronized?

**A:** Check the success message:
- "✅ RTC synchronized" = Success
- "⚠️ RTC status unknown" = Uncertain
- Error message = Failed

### Q: Is my time zone handled correctly?

**A:** Yes. The system maintains:
- RTC in UTC (standard)
- System time in local timezone
- Application displays local time

## Support

### Log Files

- **Time changes:** `/var/log/multi-chamber/time-changes.log`
- **Application logs:** Check application logs for TimeManager messages
- **System logs:** `journalctl -xe | grep -i time`

### Diagnostic Commands

```bash
# Full time status
timedatectl status

# RTC status
sudo hwclock --show

# Test permissions
sudo -n timedatectl status

# Check sudoers
sudo visudo -cf /etc/sudoers.d/multi-chamber-time
```

### Getting Help

1. Run test script: `./test-time-management.sh`
2. Check logs: `cat /var/log/multi-chamber/time-changes.log`
3. Review analysis document: `RTC_TIME_MANAGEMENT_ANALYSIS.md`
4. Check system logs: `journalctl -xe`

## Summary

✅ **What You Can Do:**
- Set time from application UI
- Time persists across reboots (with RTC)
- Automatic RTC synchronization
- Comprehensive error feedback

✅ **What Was Improved:**
- Current implementation only set system time (not RTC)
- New implementation properly syncs both clocks
- Multiple fallback methods for reliability
- Better user feedback and error messages

✅ **Installation:**
1. Run `sudo ./install-time-permissions.sh`
2. Test with `./test-time-management.sh`
3. Use from application settings

---

**Version:** 1.0  
**Last Updated:** 2025-10-31  
**Tested On:** Raspberry Pi OS, Python 3.9+

