#!/bin/bash
# Installation script for Multi-Chamber Test Time Management Permissions
#
# This script installs the sudoers configuration that allows the application
# to manage system time and RTC without password prompts.
#
# Usage:
#   sudo ./install-time-permissions.sh
#
# Author: Multi-Chamber Test Team
# Version: 1.0

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script must be run as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Error: This script must be run as root${NC}"
    echo "Usage: sudo $0"
    exit 1
fi

echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Multi-Chamber Test - Time Management Setup               ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SUDOERS_SOURCE="$PROJECT_ROOT/services/sudoers/multi-chamber-time"
SUDOERS_DEST="/etc/sudoers.d/multi-chamber-time"

echo -e "${YELLOW}Configuration:${NC}"
echo "  Project root: $PROJECT_ROOT"
echo "  Sudoers source: $SUDOERS_SOURCE"
echo "  Sudoers destination: $SUDOERS_DEST"
echo ""

# Check if source file exists
if [ ! -f "$SUDOERS_SOURCE" ]; then
    echo -e "${RED}Error: Sudoers file not found at $SUDOERS_SOURCE${NC}"
    exit 1
fi

# Backup existing sudoers file if it exists
if [ -f "$SUDOERS_DEST" ]; then
    BACKUP_FILE="${SUDOERS_DEST}.backup.$(date +%Y%m%d_%H%M%S)"
    echo -e "${YELLOW}Backing up existing sudoers file...${NC}"
    cp "$SUDOERS_DEST" "$BACKUP_FILE"
    echo -e "${GREEN}✓ Backup created: $BACKUP_FILE${NC}"
fi

# Validate sudoers syntax before installing
echo -e "${YELLOW}Validating sudoers syntax...${NC}"
if visudo -cf "$SUDOERS_SOURCE"; then
    echo -e "${GREEN}✓ Sudoers syntax is valid${NC}"
else
    echo -e "${RED}✗ Sudoers syntax validation failed${NC}"
    echo -e "${RED}  Please check the source file: $SUDOERS_SOURCE${NC}"
    exit 1
fi

# Install the sudoers file
echo -e "${YELLOW}Installing sudoers configuration...${NC}"
cp "$SUDOERS_SOURCE" "$SUDOERS_DEST"

# Set correct permissions (CRITICAL for sudoers files)
chmod 0440 "$SUDOERS_DEST"
chown root:root "$SUDOERS_DEST"

echo -e "${GREEN}✓ Sudoers file installed${NC}"

# Verify installation
echo -e "${YELLOW}Verifying installation...${NC}"

# Check file exists
if [ ! -f "$SUDOERS_DEST" ]; then
    echo -e "${RED}✗ Sudoers file not found after installation${NC}"
    exit 1
fi

# Check permissions
PERMS=$(stat -c "%a" "$SUDOERS_DEST")
if [ "$PERMS" != "440" ]; then
    echo -e "${RED}✗ Incorrect permissions: $PERMS (expected: 440)${NC}"
    exit 1
fi

# Check ownership
OWNER=$(stat -c "%U:%G" "$SUDOERS_DEST")
if [ "$OWNER" != "root:root" ]; then
    echo -e "${RED}✗ Incorrect ownership: $OWNER (expected: root:root)${NC}"
    exit 1
fi

echo -e "${GREEN}✓ File permissions and ownership correct${NC}"

# Test sudo configuration
echo -e "${YELLOW}Testing sudo configuration...${NC}"

# Determine the application user (default: bot)
APP_USER="${SUDO_USER:-bot}"

if id "$APP_USER" &>/dev/null; then
    echo -e "  Testing with user: ${BLUE}$APP_USER${NC}"
    
    # Test timedatectl (read-only operation)
    if sudo -u "$APP_USER" sudo -n timedatectl status &>/dev/null; then
        echo -e "${GREEN}✓ timedatectl: accessible${NC}"
    else
        echo -e "${YELLOW}⚠ timedatectl: not accessible (may require reboot)${NC}"
    fi
    
    # Test hwclock read
    if sudo -u "$APP_USER" sudo -n hwclock --show &>/dev/null; then
        echo -e "${GREEN}✓ hwclock: accessible${NC}"
    else
        echo -e "${YELLOW}⚠ hwclock: not accessible${NC}"
    fi
else
    echo -e "${YELLOW}⚠ User '$APP_USER' not found, skipping permission tests${NC}"
fi

# Create log directory if it doesn't exist
LOG_DIR="/var/log/multi-chamber"
if [ ! -d "$LOG_DIR" ]; then
    echo -e "${YELLOW}Creating log directory...${NC}"
    mkdir -p "$LOG_DIR"
    chown "$APP_USER:$APP_USER" "$LOG_DIR" 2>/dev/null || true
    chmod 755 "$LOG_DIR"
    echo -e "${GREEN}✓ Log directory created: $LOG_DIR${NC}"
fi

# Summary
echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Installation Complete                                     ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${GREEN}✓ Time management permissions installed successfully${NC}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "  1. Verify the application user can set time:"
echo -e "     ${BLUE}sudo -u $APP_USER sudo -n timedatectl status${NC}"
echo ""
echo "  2. Test time setting from the application"
echo ""
echo "  3. Check logs:"
echo -e "     ${BLUE}tail -f $LOG_DIR/time-changes.log${NC}"
echo ""
echo -e "${YELLOW}Note:${NC} You may need to log out and back in for changes to take effect"
echo ""

# Optional: Show which commands are now available
echo -e "${YELLOW}Permitted commands for user '$APP_USER':${NC}"
echo "  • timedatectl set-time"
echo "  • timedatectl set-ntp"
echo "  • timedatectl set-timezone"
echo "  • date -s"
echo "  • hwclock (all operations)"
echo ""

exit 0

