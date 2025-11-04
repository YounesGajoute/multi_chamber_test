#!/bin/bash
# Service Installation Script
# Installs printer and USB storage monitoring services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"
SERVICES_DIR="$PROJECT_ROOT/services"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}Error: This script must be run as root (use sudo)${NC}"
   exit 1
fi

echo -e "${GREEN}=== Multi-Chamber Services Installation ===${NC}"
echo ""
echo "Project root: $PROJECT_ROOT"
echo "Services directory: $SERVICES_DIR"
echo ""

# Step 1: Install scripts
echo -e "${YELLOW}[1/5] Installing service scripts...${NC}"
chmod +x "$SERVICES_DIR/scripts"/*.sh
echo "  ✓ Scripts made executable"

# Step 2: Install systemd services
echo -e "${YELLOW}[2/5] Installing systemd services...${NC}"
cp "$SERVICES_DIR/systemd/printer-monitor.service" /etc/systemd/system/
cp "$SERVICES_DIR/systemd/usb-storage-monitor.service" /etc/systemd/system/
cp "$SERVICES_DIR/systemd/multi-chamber-hw.target" /etc/systemd/system/
echo "  ✓ Service files copied to /etc/systemd/system/"

# Step 3: Install udev rules
echo -e "${YELLOW}[3/5] Installing udev rules...${NC}"
cp "$SERVICES_DIR/udev/99-multi-chamber-devices.rules" /etc/udev/rules.d/
echo "  ✓ UDEV rules copied to /etc/udev/rules.d/"

# Reload udev rules
udevadm control --reload-rules
udevadm trigger
echo "  ✓ UDEV rules reloaded"

# Step 4: Reload systemd
echo -e "${YELLOW}[4/5] Reloading systemd...${NC}"
systemctl daemon-reload
echo "  ✓ Systemd reloaded"

# Step 5: Enable and start services
echo -e "${YELLOW}[5/5] Enabling and starting services...${NC}"

# Enable services
systemctl enable printer-monitor.service
systemctl enable usb-storage-monitor.service
echo "  ✓ Services enabled"

# Start services
systemctl start printer-monitor.service
echo "  ✓ Printer monitor service started"

systemctl start usb-storage-monitor.service
echo "  ✓ USB storage monitor service started"

# Wait a moment for services to initialize
sleep 2

# Check service status
echo ""
echo -e "${GREEN}=== Service Status ===${NC}"
echo ""

if systemctl is-active --quiet printer-monitor.service; then
    echo -e "Printer Monitor:    ${GREEN}RUNNING${NC}"
else
    echo -e "Printer Monitor:    ${RED}FAILED${NC}"
fi

if systemctl is-active --quiet usb-storage-monitor.service; then
    echo -e "USB Storage Monitor: ${GREEN}RUNNING${NC}"
else
    echo -e "USB Storage Monitor: ${RED}FAILED${NC}"
fi

echo ""
echo -e "${GREEN}=== Installation Complete ===${NC}"
echo ""
echo "To view service logs:"
echo "  sudo journalctl -u printer-monitor.service -f"
echo "  sudo journalctl -u usb-storage-monitor.service -f"
echo ""
echo "To check service status:"
echo "  sudo systemctl status printer-monitor.service"
echo "  sudo systemctl status usb-storage-monitor.service"
echo ""
echo "To restart services:"
echo "  sudo systemctl restart printer-monitor.service"
echo "  sudo systemctl restart usb-storage-monitor.service"
echo ""
echo "Flag files location:"
echo "  /tmp/printer_* - Printer status flags"
echo "  /tmp/usb_storage_* - USB storage status flags"
echo ""

