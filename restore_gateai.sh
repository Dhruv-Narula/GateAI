#!/usr/bin/env bash

set -euo pipefail

BASE_DIR="/home/dhruvrnarula/GateAI"
BACKUP_ROOT="$BASE_DIR/backups"

if [[ $# -ne 1 ]]; then
    echo "Usage:"
    echo "$0 /home/dhruvrnarula/GateAI/backups/YYYY-MM-DD_HH-MM-SS"
    exit 1
fi

RUN_DIR="$(realpath "$1")"

if [[ "$RUN_DIR" != "$BACKUP_ROOT/"* ]]; then
    echo "Error: backup must be inside:"
    echo "$BACKUP_ROOT"
    exit 1
fi

ARCHIVE="$RUN_DIR/gateai_backup.tar.gz"

if [[ ! -f "$ARCHIVE" ]]; then
    echo "Error: backup archive not found:"
    echo "$ARCHIVE"
    exit 1
fi

echo "Backup selected:"
echo "$RUN_DIR"
echo

echo "This will replace the current GateAI data."
read -r -p "Continue? Type RESTORE: " confirmation

if [[ "$confirmation" != "RESTORE" ]]; then
    echo "Restore cancelled."
    exit 0
fi

SAFETY_TIMESTAMP="$(date '+%Y-%m-%d_%H-%M-%S')"
SAFETY_DIR="$BACKUP_ROOT/pre_restore_$SAFETY_TIMESTAMP"

mkdir -p "$SAFETY_DIR"

echo
echo "Creating safety backup of current data..."

cd "$BASE_DIR"

tar -czf \
    "$SAFETY_DIR/gateai_backup.tar.gz" \
    data/gateai_history.db \
    data/invites.json \
    data/password_resets.json \
    data/schedules.json \
    data/settings.json \
    data/users.json \
    data/vehicles.json \
    approved_vehicles.json

cat > "$SAFETY_DIR/manifest.txt" <<MANIFEST
GateAI Pre-Restore Safety Backup
================================

Created:
$(date)

Purpose:
Automatic safety backup created immediately
before restoring:

$RUN_DIR
MANIFEST

echo "Safety backup:"
echo "$SAFETY_DIR"

echo
echo "Stopping GateAI..."

sudo systemctl stop gateai

echo
echo "Restoring backup..."

tar -xzf \
    "$ARCHIVE" \
    -C "$BASE_DIR"

echo
echo "Fixing file ownership..."

chown -R \
    dhruvrnarula:dhruvrnarula \
    "$BASE_DIR/data"

chown \
    dhruvrnarula:dhruvrnarula \
    "$BASE_DIR/approved_vehicles.json"

echo
echo "Starting GateAI..."

sudo systemctl start gateai

echo
echo "Checking service..."

if sudo systemctl is-active \
    --quiet gateai
then
    echo "Restore complete."
    echo "GateAI is running."
else
    echo "Restore finished, but GateAI did not start correctly."
    echo
    echo "Check:"
    echo "sudo journalctl -u gateai -n 50 --no-pager"
    exit 1
fi
