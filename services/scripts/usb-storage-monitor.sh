#!/bin/bash
# USB Storage Monitor Service Script
# Monitors FAT32 USB storage devices and manages automatic mounting

set -e

# Configuration
FLAG_DIR="${FLAG_DIR:-/tmp}"
MOUNT_BASE="${MOUNT_BASE:-/media/usb}"
SUPPORTED_FS="${SUPPORTED_FS:-vfat}"
CHECK_INTERVAL="${CHECK_INTERVAL:-5}"

# Flag files
FLAG_CONNECTED="${FLAG_DIR}/usb_storage_connected"
FLAG_DEVICE="${FLAG_DIR}/usb_storage_device"
FLAG_PATH="${FLAG_DIR}/usb_storage_path"
FLAG_FILESYSTEM="${FLAG_DIR}/usb_storage_filesystem"
FLAG_INFO="${FLAG_DIR}/usb_storage_info.json"

# Logging function
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [usb-storage-monitor] $*"
}

log_error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [usb-storage-monitor] ERROR: $*" >&2
}

# Create mount base directory
mkdir -p "$MOUNT_BASE"

# Get FAT32 USB storage devices
get_usb_devices() {
    local devices=()
    
    # Use lsblk to get USB storage devices with FAT32
    while IFS= read -r line; do
        devices+=("$line")
    done < <(lsblk -J -o NAME,TRAN,TYPE,MOUNTPOINT,FSTYPE 2>/dev/null | \
             jq -r '.blockdevices[] | 
                    select(.tran == "usb" and .type == "disk") | 
                    .children[]? | 
                    select(.fstype == "vfat") | 
                    "/dev/" + .name' 2>/dev/null || true)
    
    echo "${devices[@]}"
}

# Get mount point for a device
get_mount_point() {
    local device="$1"
    findmnt -n -o TARGET "$device" 2>/dev/null || echo ""
}

# Check if path is accessible
is_accessible() {
    local path="$1"
    
    if [[ ! -d "$path" ]]; then
        return 1
    fi
    
    # Try to create a test file
    if touch "$path/.test_write" 2>/dev/null; then
        rm -f "$path/.test_write"
        return 0
    fi
    
    return 1
}

# Mount device
mount_device() {
    local device="$1"
    local device_name
    local mount_point
    
    device_name=$(basename "$device")
    mount_point="${MOUNT_BASE}/${device_name}"
    
    # Create mount point
    mkdir -p "$mount_point"
    
    # Mount with appropriate options
    if mount -t vfat -o rw,utf8,flush,uid=$(id -u),gid=$(id -g) "$device" "$mount_point" 2>/dev/null; then
        log "Mounted $device at $mount_point"
        echo "$mount_point"
        return 0
    else
        log_error "Failed to mount $device"
        rmdir "$mount_point" 2>/dev/null || true
        return 1
    fi
}

# Unmount device
unmount_device() {
    local mount_point="$1"
    
    if [[ -z "$mount_point" ]]; then
        return 0
    fi
    
    # Sync first
    sync
    
    # Unmount
    if umount "$mount_point" 2>/dev/null; then
        log "Unmounted $mount_point"
        rmdir "$mount_point" 2>/dev/null || true
        return 0
    else
        log_error "Failed to unmount $mount_point"
        return 1
    fi
}

# Get device info
get_device_info() {
    local device="$1"
    local mount_point="$2"
    
    if [[ -z "$mount_point" ]] || [[ ! -d "$mount_point" ]]; then
        echo "{}"
        return
    fi
    
    # Get filesystem info
    local total_space
    local free_space
    local used_space
    
    total_space=$(df -k "$mount_point" | tail -1 | awk '{print $2}')
    free_space=$(df -k "$mount_point" | tail -1 | awk '{print $4}')
    used_space=$(df -k "$mount_point" | tail -1 | awk '{print $3}')
    
    # Total space in bytes
    total_space=$((total_space * 1024))
    free_space=$((free_space * 1024))
    used_space=$((used_space * 1024))
    
    # Create JSON
    cat <<EOF
{
    "connected": true,
    "device": "$device",
    "path": "$mount_point",
    "filesystem": "FAT32",
    "total_space": $total_space,
    "free_space": $free_space,
    "used_space": $used_space
}
EOF
}

# Update flag files
update_flags() {
    local device="$1"
    local mount_point="$2"
    local connected="$3"
    
    if [[ "$connected" == "true" ]]; then
        touch "$FLAG_CONNECTED"
        echo "$device" > "$FLAG_DEVICE"
        echo "$mount_point" > "$FLAG_PATH"
        echo "vfat" > "$FLAG_FILESYSTEM"
        get_device_info "$device" "$mount_point" > "$FLAG_INFO"
        log "USB storage available at: $mount_point"
    else
        rm -f "$FLAG_CONNECTED" "$FLAG_DEVICE" "$FLAG_PATH" "$FLAG_FILESYSTEM" "$FLAG_INFO"
        log "USB storage unavailable"
    fi
}

# Cleanup on exit
cleanup() {
    log "Service stopping, cleaning up..."
    
    # Unmount all mounted USB devices
    local mounted_devices
    mounted_devices=$(findmnt -t vfat -o TARGET -n | grep "^${MOUNT_BASE}/" || true)
    
    for mount_point in $mounted_devices; do
        log "Unmounting $mount_point"
        unmount_device "$mount_point"
    done
    
    # Remove flag files
    rm -f "$FLAG_CONNECTED" "$FLAG_DEVICE" "$FLAG_PATH" "$FLAG_FILESYSTEM" "$FLAG_INFO"
}

# Trap signals for cleanup
trap cleanup EXIT INT TERM

# Main monitoring loop
log "USB storage monitor service starting..."
log "Mount base: $MOUNT_BASE"
log "Supported filesystem: $SUPPORTED_FS"
log "Flag directory: $FLAG_DIR"

last_device=""
last_mount_point=""

while true; do
    # Get current USB devices
    devices=$(get_usb_devices)
    
    if [[ -n "$devices" ]]; then
        # Get first device
        device=$(echo "$devices" | head -1)
        
        # Check if already mounted
        mount_point=$(get_mount_point "$device")
        
        # Mount if not mounted
        if [[ -z "$mount_point" ]]; then
            mount_point=$(mount_device "$device") || mount_point=""
        fi
        
        # Check if accessible
        if [[ -n "$mount_point" ]] && is_accessible "$mount_point"; then
            # Update flags if state changed
            if [[ "$device" != "$last_device" ]] || [[ "$mount_point" != "$last_mount_point" ]]; then
                update_flags "$device" "$mount_point" "true"
                last_device="$device"
                last_mount_point="$mount_point"
            fi
        else
            # Not accessible, clean up
            if [[ -n "$last_device" ]]; then
                update_flags "" "" "false"
                last_device=""
                last_mount_point=""
            fi
        fi
    else
        # No USB devices
        if [[ -n "$last_device" ]]; then
            # Unmount previous device if still mounted
            if [[ -n "$last_mount_point" ]]; then
                unmount_device "$last_mount_point"
            fi
            
            update_flags "" "" "false"
            last_device=""
            last_mount_point=""
        fi
    fi
    
    sleep "$CHECK_INTERVAL"
done

