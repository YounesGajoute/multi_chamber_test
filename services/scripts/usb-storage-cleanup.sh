#!/bin/bash
# USB Storage Cleanup Script
# Called when usb-storage-monitor service stops

set -e

# Configuration
FLAG_DIR="${FLAG_DIR:-/tmp}"
MOUNT_BASE="${MOUNT_BASE:-/media/usb}"

# Logging function
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [usb-storage-cleanup] $*"
}

log "Cleaning up USB storage mounts..."

# Unmount all USB devices under MOUNT_BASE
if [[ -d "$MOUNT_BASE" ]]; then
    for mount_point in "$MOUNT_BASE"/*; do
        if [[ -d "$mount_point" ]] && mountpoint -q "$mount_point" 2>/dev/null; then
            log "Unmounting $mount_point"
            sync
            umount "$mount_point" 2>/dev/null || log "Failed to unmount $mount_point"
            rmdir "$mount_point" 2>/dev/null || true
        fi
    done
fi

# Remove flag files
rm -f "${FLAG_DIR}/usb_storage_connected"
rm -f "${FLAG_DIR}/usb_storage_device"
rm -f "${FLAG_DIR}/usb_storage_path"
rm -f "${FLAG_DIR}/usb_storage_filesystem"
rm -f "${FLAG_DIR}/usb_storage_info.json"

log "Cleanup complete"

