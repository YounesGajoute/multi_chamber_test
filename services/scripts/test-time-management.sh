#!/bin/bash
# Test script for Multi-Chamber Test Time Management
#
# This script tests the time management capabilities to verify
# that the sudoers configuration is working correctly.
#
# Usage:
#   ./test-time-management.sh
#
# Note: Run as the application user (bot), NOT as root

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Multi-Chamber Test - Time Management Test                ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if running as root (should NOT be)
if [ "$EUID" -eq 0 ]; then
    echo -e "${YELLOW}Warning: Running as root. This test should be run as the application user.${NC}"
    echo ""
fi

CURRENT_USER=$(whoami)
echo -e "Running as user: ${BLUE}$CURRENT_USER${NC}"
echo ""

# Test 1: Check if sudoers file exists
echo -e "${YELLOW}Test 1: Checking sudoers configuration...${NC}"
if [ -f "/etc/sudoers.d/multi-chamber-time" ]; then
    echo -e "${GREEN}✓ Sudoers file exists${NC}"
    PERMS=$(stat -c "%a" /etc/sudoers.d/multi-chamber-time 2>/dev/null || echo "unknown")
    echo -e "  Permissions: $PERMS (should be 440)"
else
    echo -e "${RED}✗ Sudoers file not found${NC}"
    echo -e "  Run: ${BLUE}sudo ./install-time-permissions.sh${NC}"
    exit 1
fi
echo ""

# Test 2: Check timedatectl access
echo -e "${YELLOW}Test 2: Testing timedatectl access...${NC}"
if sudo -n timedatectl status &>/dev/null; then
    echo -e "${GREEN}✓ timedatectl: accessible without password${NC}"
    TIMEDATECTL_OK=1
else
    echo -e "${RED}✗ timedatectl: requires password or not accessible${NC}"
    TIMEDATECTL_OK=0
fi
echo ""

# Test 3: Check hwclock access
echo -e "${YELLOW}Test 3: Testing hwclock access...${NC}"
if sudo -n hwclock --show &>/dev/null; then
    echo -e "${GREEN}✓ hwclock: accessible without password${NC}"
    HWCLOCK_OK=1
else
    echo -e "${RED}✗ hwclock: requires password or not accessible${NC}"
    HWCLOCK_OK=0
fi
echo ""

# Test 4: Display current time status
echo -e "${YELLOW}Test 4: Current time status...${NC}"
if [ $TIMEDATECTL_OK -eq 1 ]; then
    echo -e "${BLUE}timedatectl status:${NC}"
    timedatectl status | sed 's/^/  /'
else
    echo -e "${YELLOW}⚠ timedatectl not accessible${NC}"
fi
echo ""

# Test 5: Display RTC time
echo -e "${YELLOW}Test 5: RTC (Hardware Clock) status...${NC}"
if [ $HWCLOCK_OK -eq 1 ]; then
    RTC_TIME=$(sudo -n hwclock --show 2>/dev/null || echo "Unable to read")
    echo -e "  RTC Time: ${BLUE}$RTC_TIME${NC}"
    
    # Check for RTC device
    if [ -e /dev/rtc0 ]; then
        echo -e "${GREEN}✓ RTC device found: /dev/rtc0${NC}"
    elif [ -e /dev/rtc ]; then
        echo -e "${GREEN}✓ RTC device found: /dev/rtc${NC}"
    else
        echo -e "${YELLOW}⚠ No RTC device found${NC}"
        echo -e "  Note: Some Raspberry Pi models require an RTC HAT"
    fi
else
    echo -e "${YELLOW}⚠ hwclock not accessible${NC}"
fi
echo ""

# Test 6: Check available time-setting methods
echo -e "${YELLOW}Test 6: Available time-setting methods...${NC}"

# Check for timedatectl
if command -v timedatectl &>/dev/null; then
    echo -e "${GREEN}✓ timedatectl: available${NC}"
    METHOD_TIMEDATECTL=1
else
    echo -e "${RED}✗ timedatectl: not found${NC}"
    METHOD_TIMEDATECTL=0
fi

# Check for date
if command -v date &>/dev/null; then
    echo -e "${GREEN}✓ date: available${NC}"
    METHOD_DATE=1
else
    echo -e "${RED}✗ date: not found${NC}"
    METHOD_DATE=0
fi

# Check for hwclock
if command -v hwclock &>/dev/null; then
    echo -e "${GREEN}✓ hwclock: available${NC}"
    METHOD_HWCLOCK=1
else
    echo -e "${RED}✗ hwclock: not found${NC}"
    METHOD_HWCLOCK=0
fi
echo ""

# Test 7: Check system capabilities
echo -e "${YELLOW}Test 7: System information...${NC}"
echo -e "  Platform: ${BLUE}$(uname -s)${NC}"
echo -e "  Kernel: ${BLUE}$(uname -r)${NC}"
echo -e "  Architecture: ${BLUE}$(uname -m)${NC}"

# Check if systemd is present
if [ -d /run/systemd/system ]; then
    echo -e "${GREEN}✓ systemd: active${NC}"
else
    echo -e "${YELLOW}⚠ systemd: not detected${NC}"
fi
echo ""

# Test 8: Check log directory
echo -e "${YELLOW}Test 8: Log directory...${NC}"
LOG_DIR="/var/log/multi-chamber"
if [ -d "$LOG_DIR" ]; then
    echo -e "${GREEN}✓ Log directory exists: $LOG_DIR${NC}"
    if [ -w "$LOG_DIR" ]; then
        echo -e "${GREEN}✓ Log directory is writable${NC}"
    else
        echo -e "${YELLOW}⚠ Log directory is not writable${NC}"
    fi
else
    echo -e "${YELLOW}⚠ Log directory does not exist: $LOG_DIR${NC}"
    echo -e "  Will be created automatically or run installation script"
fi
echo ""

# Summary
echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Test Summary                                              ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

TESTS_PASSED=0
TESTS_FAILED=0

if [ -f "/etc/sudoers.d/multi-chamber-time" ]; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if [ $TIMEDATECTL_OK -eq 1 ]; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if [ $HWCLOCK_OK -eq 1 ]; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if [ $METHOD_TIMEDATECTL -eq 1 ] || [ $METHOD_DATE -eq 1 ]; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed! Time management is configured correctly.${NC}"
    echo ""
    echo -e "${YELLOW}You can now:${NC}"
    echo "  • Set time from the application settings"
    echo "  • Changes will persist across reboots (RTC synchronized)"
    echo ""
    exit 0
else
    echo -e "${RED}✗ Some tests failed. Please review the issues above.${NC}"
    echo ""
    echo -e "${YELLOW}Common solutions:${NC}"
    echo "  1. Install sudoers configuration:"
    echo -e "     ${BLUE}sudo ./install-time-permissions.sh${NC}"
    echo ""
    echo "  2. Log out and back in (to refresh sudo permissions)"
    echo ""
    echo "  3. Check sudo configuration:"
    echo -e "     ${BLUE}sudo visudo -c${NC}"
    echo ""
    exit 1
fi

