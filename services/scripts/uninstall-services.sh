#!/bin/bash
# Service Uninstallation Script
# Removes printer and USB storage monitoring services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}Error: This script must be run as root (use sudo)${NC}"
   exit 1
fi

echo -e "${YELLOW}=== Multi-Chamber Services Uninstallation ===${NC}"
echo ""

# Step 1: Stop services
echo -e "${YELLOW}[1/4] Stopping services...${NC}"
systemctl stop printer-monitor.service 2>/dev/null || echo "  - Printer monitor already stopped"
systemctl stop usb-storage-monitor.service 2>/dev/null || echo "  - USB storage monitor already stopped"
echo "  ✓ Services stopped"

# Step 2: Disable services
echo -e "${YELLOW}[2/4] Disabling services...${NC}"
systemctl disable printer-monitor.service 2>/dev/null || echo "  - Printer monitor already disabled"
systemctl disable usb-storage-monitor.service 2>/dev/null || echo "  - USB storage monitor already disabled"
echo "  ✓ Services disabled"

# Step 3: Remove service files
echo -e "${YELLOW}[3/4] Removing service files...${NC}"
rm -f /etc/systemd/system/printer-monitor.service
rm -f /etc/systemd/system/usb-storage-monitor.service
rm -f /etc/systemd/system/multi-chamber-hw.target
echo "  ✓ Service files removed"

# Step 4: Remove udev rules
echo -e "${YELLOW}[4/4] Removing udev rules...${NC}"
rm -f /etc/udev/rules.d/99-multi-chamber-devices.rules
echo "  ✓ UDEV rules removed"

# Reload udev rules
udevadm control --reload-rules
udevadm trigger
echo "  ✓ UDEV rules reloaded"

# Reload systemd
systemctl daemon-reload
echo "  ✓ Systemd reloaded"

# Clean up flag files
rm -f /tmp/printer_*
rm -f /tmp/usb_storage_*
echo "  ✓ Flag files cleaned"

echo ""
echo -e "${GREEN}=== Uninstallation Complete ===${NC}"
echo ""

