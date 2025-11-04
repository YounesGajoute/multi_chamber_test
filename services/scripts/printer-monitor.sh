#!/bin/bash
# Printer Monitor Service Script
# Monitors Zebra ZD421 printer connection status and manages flag files

set -e

# Configuration
FLAG_DIR="${FLAG_DIR:-/tmp}"
PRINTER_VENDOR_ID="${PRINTER_VENDOR_ID:-0a5f}"
CHECK_INTERVAL=3

# Flag files
FLAG_CONNECTED="${FLAG_DIR}/printer_connected"
FLAG_AVAILABLE="${FLAG_DIR}/printer_available"
FLAG_UNAVAILABLE="${FLAG_DIR}/printer_unavailable"
FLAG_DEVICE_PATH="${FLAG_DIR}/printer_device_path"

# Device paths to check (in order of preference)
DEVICE_PATHS=(
    "/dev/zebra_printer"
    "/dev/usb/lp0"
    "/dev/usb/lp1"
    "/dev/printer"
    "/dev/usb_printer"
    "/dev/zpl_printer"
)

# Logging function
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [printer-monitor] $*"
}

log_error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [printer-monitor] ERROR: $*" >&2
}

# Check if printer device exists and is accessible
check_printer() {
    local device_path=""
    local accessible=false
    
    # Check each device path
    for path in "${DEVICE_PATHS[@]}"; do
        if [[ -e "$path" ]]; then
            # Try to write to device (test accessibility)
            if timeout 1 bash -c "echo -n '' > $path 2>/dev/null"; then
                device_path="$path"
                accessible=true
                break
            else
                log "Device $path exists but not accessible (permission denied)"
            fi
        fi
    done
    
    # Check USB devices using lsusb
    if [[ -z "$device_path" ]]; then
        if lsusb | grep -i "0a5f" > /dev/null 2>&1; then
            log "Zebra printer detected via lsusb but no device node found"
            return 1
        fi
    fi
    
    if [[ "$accessible" == true ]]; then
        echo "$device_path"
        return 0
    else
        return 1
    fi
}

# Update flag files
update_flags() {
    local device_path="$1"
    local available="$2"
    
    if [[ "$available" == "true" ]]; then
        # Printer is available
        touch "$FLAG_CONNECTED"
        touch "$FLAG_AVAILABLE"
        rm -f "$FLAG_UNAVAILABLE"
        echo "$device_path" > "$FLAG_DEVICE_PATH"
        log "Printer available at: $device_path"
    else
        # Printer is unavailable
        rm -f "$FLAG_CONNECTED"
        rm -f "$FLAG_AVAILABLE"
        rm -f "$FLAG_DEVICE_PATH"
        touch "$FLAG_UNAVAILABLE"
        log "Printer unavailable"
    fi
}

# Cleanup on exit
cleanup() {
    log "Service stopping, cleaning up flag files..."
    rm -f "$FLAG_CONNECTED" "$FLAG_AVAILABLE" "$FLAG_DEVICE_PATH"
    touch "$FLAG_UNAVAILABLE"
}

# Trap signals for cleanup
trap cleanup EXIT INT TERM

# Main monitoring loop
log "Printer monitor service starting..."
log "Checking for Zebra printer (Vendor ID: $PRINTER_VENDOR_ID)"
log "Flag directory: $FLAG_DIR"

last_state="unknown"

while true; do
    if device_path=$(check_printer); then
        # Printer is available
        if [[ "$last_state" != "available" ]]; then
            update_flags "$device_path" "true"
            last_state="available"
        fi
    else
        # Printer is not available
        if [[ "$last_state" != "unavailable" ]]; then
            update_flags "" "false"
            last_state="unavailable"
        fi
    fi
    
    sleep "$CHECK_INTERVAL"
done

