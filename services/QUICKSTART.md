# Quick Start Guide - Printer & USB Services

This guide provides the fastest path to getting the printer and USB monitoring services up and running.

## Prerequisites Check

```bash
# 1. Check if you have jq installed (required)
which jq || sudo apt-get install -y jq

# 2. Check if printer is connected
lsusb | grep -i zebra

# 3. Check if USB storage is connected
lsblk -f | grep vfat

# 4. Add your user to required groups
sudo usermod -a -G lp $USER
sudo usermod -a -G plugdev $USER
# IMPORTANT: Log out and back in for group changes to take effect!
```

## Installation (3 Minutes)

```bash
# Navigate to services directory
cd /home/bot/multi_chamber_test/services/scripts

# Run installation script (requires sudo)
sudo ./install-services.sh
```

Expected output:
```
=== Multi-Chamber Services Installation ===
...
=== Service Status ===
Printer Monitor:    RUNNING
USB Storage Monitor: RUNNING
=== Installation Complete ===
```

## Verify Installation (30 Seconds)

```bash
# Check services are running
sudo systemctl status printer-monitor.service
sudo systemctl status usb-storage-monitor.service

# Check flag files
ls -l /tmp/printer_*
ls -l /tmp/usb_storage_*

# Run health check
/home/bot/multi_chamber_test/services/scripts/health-check.sh
```

## Test Integration (1 Minute)

```bash
# Run integration tests
python3 /home/bot/multi_chamber_test/services/scripts/test-service-integration.py
```

Expected output:
```
=== Service Integration Test Suite ===
✓ Printer available flag exists
✓ Printer device path: /dev/usb/lp0
✓ USB storage connected flag exists
...
SUCCESS: All tests passed!
```

## Quick Commands

### View Logs
```bash
# Printer logs (live)
sudo journalctl -u printer-monitor.service -f

# USB logs (live)
sudo journalctl -u usb-storage-monitor.service -f

# Last 50 lines
sudo journalctl -u printer-monitor.service -n 50
```

### Service Control
```bash
# Restart services
sudo systemctl restart printer-monitor.service
sudo systemctl restart usb-storage-monitor.service

# Stop services
sudo systemctl stop printer-monitor.service
sudo systemctl stop usb-storage-monitor.service

# Start services
sudo systemctl start printer-monitor.service
sudo systemctl start usb-storage-monitor.service
```

### Check Status
```bash
# Get printer device path
cat /tmp/printer_device_path

# Get USB mount path
cat /tmp/usb_storage_path

# Get USB info (JSON)
cat /tmp/usb_storage_info.json | jq .
```

## Usage in Python Application

### Printer Integration
```python
import os

# Check if printer is available
if os.path.exists("/tmp/printer_available"):
    # Get printer device path
    with open("/tmp/printer_device_path", 'r') as f:
        printer_path = f.read().strip()
    
    # Use printer (ZPL commands)
    with open(printer_path, 'wb') as printer:
        zpl = b"^XA^FO50,50^A0N,50,50^FDTest^FS^XZ"
        printer.write(zpl)
else:
    print("Printer not available")
```

### USB Storage Integration
```python
import os
import json

# Check if USB is connected
if os.path.exists("/tmp/usb_storage_connected"):
    # Get USB mount path
    with open("/tmp/usb_storage_path", 'r') as f:
        usb_path = f.read().strip()
    
    # Get USB info
    with open("/tmp/usb_storage_info.json", 'r') as f:
        info = json.load(f)
    
    print(f"USB mounted at: {usb_path}")
    print(f"Free space: {info['free_space'] / (1024**3):.1f} GB")
    
    # Export file
    export_file = os.path.join(usb_path, "export.csv")
    with open(export_file, 'w') as f:
        f.write("data,data,data\n")
else:
    print("USB not connected")
```

## Troubleshooting

### Problem: Printer not detected

**Solution 1 - Check connection:**
```bash
lsusb | grep -i zebra
```

**Solution 2 - Check permissions:**
```bash
ls -l /dev/usb/lp0
sudo chmod 666 /dev/usb/lp0  # Temporary fix
```

**Solution 3 - Restart service:**
```bash
sudo systemctl restart printer-monitor.service
```

**Solution 4 - Check logs:**
```bash
sudo journalctl -u printer-monitor.service -n 50
```

### Problem: USB not mounting

**Solution 1 - Check filesystem:**
```bash
lsblk -f
# Must be FAT32 (vfat)
```

**Solution 2 - Manual mount test:**
```bash
sudo mount -t vfat /dev/sda1 /media/usb/test
ls /media/usb/test
sudo umount /media/usb/test
```

**Solution 3 - Restart service:**
```bash
sudo systemctl restart usb-storage-monitor.service
```

**Solution 4 - Check logs:**
```bash
sudo journalctl -u usb-storage-monitor.service -n 50
```

### Problem: Permission denied

**Solution 1 - Add user to groups:**
```bash
sudo usermod -a -G lp $USER
sudo usermod -a -G plugdev $USER
# Log out and back in!
```

**Solution 2 - Check current groups:**
```bash
groups
# Should include: lp, plugdev
```

## Uninstallation

If you need to remove the services:

```bash
cd /home/bot/multi_chamber_test/services/scripts
sudo ./uninstall-services.sh
```

## Next Steps

1. **Read Full Documentation:**
   - `services/README.md` - Complete documentation
   - `services/TESTING_GUIDE.md` - Comprehensive testing procedures
   - `PRINTER_USB_SERVICES_ANALYSIS.md` - Deep technical analysis

2. **Monitor Services:**
   - Set up monitoring/alerting
   - Add health checks to cron
   - Review logs regularly

3. **Update Application:**
   - Modify `hardware/printer.py` to use flag files
   - Modify `utils/file_exporter.py` to use pre-mounted paths
   - Remove redundant polling threads

## Performance Benefits

**Before Services:**
- Continuous polling every 2-3 seconds
- High CPU usage from multiple threads
- Redundant device checks

**After Services:**
- Event-driven (no polling)
- ~95% reduction in overhead
- Single system service per device

## Security Notes

- Services run as root (required for device access)
- Flag files in `/tmp` (consider moving to `/run/multi-chamber/`)
- Polkit rules available in `polkit/` directory
- Add users to groups instead of using sudo

## Support

- GitHub Issues: [Project URL]
- Documentation: `/home/bot/multi_chamber_test/services/`
- Logs: `journalctl -u printer-monitor.service`

## Quick Reference

| Flag File | Purpose |
|-----------|---------|
| `/tmp/printer_connected` | Printer detected |
| `/tmp/printer_available` | Printer ready to use |
| `/tmp/printer_device_path` | Device path (e.g., `/dev/usb/lp0`) |
| `/tmp/usb_storage_connected` | USB detected |
| `/tmp/usb_storage_path` | Mount path (e.g., `/media/usb/sda1`) |
| `/tmp/usb_storage_info.json` | Detailed USB info (JSON) |

## Version

- **Version**: 1.0.0
- **Last Updated**: 2025-10-31
- **Platform**: Raspberry Pi OS / Ubuntu Linux

