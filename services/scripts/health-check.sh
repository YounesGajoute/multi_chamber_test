#!/bin/bash
# Health Check Script for Multi-Chamber Hardware Services
# Can be run manually or via cron for monitoring

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
FLAG_DIR="/tmp"
VERBOSE=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        *)
            shift
            ;;
    esac
done

# Logging functions
log_ok() {
    echo -e "${GREEN}✓${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

log_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check counter
checks_passed=0
checks_failed=0
checks_warning=0

# Check service status
check_service() {
    local service_name="$1"
    
    if systemctl is-active --quiet "$service_name"; then
        log_ok "Service $service_name is running"
        ((checks_passed++))
        return 0
    else
        log_error "Service $service_name is NOT running"
        ((checks_failed++))
        
        if [ "$VERBOSE" = true ]; then
            systemctl status "$service_name" --no-pager
        fi
        return 1
    fi
}

# Check printer status
check_printer() {
    if systemctl is-active --quiet printer-monitor.service; then
        if [ -f "${FLAG_DIR}/printer_available" ]; then
            local device_path
            device_path=$(cat "${FLAG_DIR}/printer_device_path" 2>/dev/null || echo "unknown")
            log_ok "Printer available at: $device_path"
            ((checks_passed++))
        elif [ -f "${FLAG_DIR}/printer_connected" ]; then
            log_warning "Printer connected but not available"
            ((checks_warning++))
        else
            log_warning "Printer not detected"
            ((checks_warning++))
        fi
    else
        log_error "Printer monitor service not running"
        ((checks_failed++))
    fi
}

# Check USB storage status
check_usb() {
    if systemctl is-active --quiet usb-storage-monitor.service; then
        if [ -f "${FLAG_DIR}/usb_storage_connected" ]; then
            local usb_path
            usb_path=$(cat "${FLAG_DIR}/usb_storage_path" 2>/dev/null || echo "unknown")
            
            if [ -d "$usb_path" ]; then
                local free_space
                free_space=$(df -h "$usb_path" 2>/dev/null | tail -1 | awk '{print $4}')
                log_ok "USB storage available at: $usb_path ($free_space free)"
                ((checks_passed++))
            else
                log_error "USB storage path invalid: $usb_path"
                ((checks_failed++))
            fi
        else
            log_warning "USB storage not detected"
            ((checks_warning++))
        fi
    else
        log_error "USB storage monitor service not running"
        ((checks_failed++))
    fi
}

# Check flag file consistency
check_flags() {
    # Printer flags
    if [ -f "${FLAG_DIR}/printer_available" ] && [ ! -f "${FLAG_DIR}/printer_connected" ]; then
        log_error "Inconsistent printer flags (available but not connected)"
        ((checks_failed++))
    fi
    
    # USB flags
    if [ -f "${FLAG_DIR}/usb_storage_path" ]; then
        local path
        path=$(cat "${FLAG_DIR}/usb_storage_path")
        if [ ! -d "$path" ]; then
            log_error "USB storage path in flag file doesn't exist: $path"
            ((checks_failed++))
        else
            ((checks_passed++))
        fi
    fi
}

# Main health check
echo "================================"
echo "Multi-Chamber Hardware Health Check"
echo "================================"
echo ""

echo "Service Status:"
check_service "printer-monitor.service"
check_service "usb-storage-monitor.service"
echo ""

echo "Hardware Status:"
check_printer
check_usb
echo ""

echo "Flag File Consistency:"
check_flags
echo ""

# Summary
echo "================================"
echo "Health Check Summary"
echo "================================"
echo -e "Passed:   ${GREEN}$checks_passed${NC}"
echo -e "Warnings: ${YELLOW}$checks_warning${NC}"
echo -e "Failed:   ${RED}$checks_failed${NC}"
echo ""

# Exit code
if [ $checks_failed -gt 0 ]; then
    echo -e "${RED}CRITICAL: Health check failed${NC}"
    exit 2
elif [ $checks_warning -gt 0 ]; then
    echo -e "${YELLOW}WARNING: Health check completed with warnings${NC}"
    exit 1
else
    echo -e "${GREEN}OK: All health checks passed${NC}"
    exit 0
fi

