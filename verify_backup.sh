#!/usr/bin/env bash

set -euo pipefail

BASE_DIR="/home/dhruvrnarula/GateAI"
BACKUP_ROOT="$BASE_DIR/backups"

if [[ $# -eq 1 ]]; then
    RUN_DIR="$(realpath "$1")"
else
    RUN_DIR="$(
        find "$BACKUP_ROOT" \
            -mindepth 1 \
            -maxdepth 1 \
            -type d \
            ! -name 'pre_restore_*' \
            -printf '%T@ %p\n' \
            | sort -nr \
            | head -n 1 \
            | cut -d' ' -f2-
    )"
fi

if [[ -z "${RUN_DIR:-}" ]]; then
    echo "No backup folder found."
    exit 1
fi

if [[ "$RUN_DIR" != "$BACKUP_ROOT/"* ]]; then
    echo "Invalid backup folder."
    exit 1
fi

TAR_FILE="$RUN_DIR/gateai_backup.tar.gz"
ZIP_FILE="$RUN_DIR/gateai_backup.zip"
CSV_FILE="$RUN_DIR/gateai_history.csv"
MANIFEST_FILE="$RUN_DIR/manifest.txt"

echo "Verifying:"
echo "$RUN_DIR"
echo

for file in \
    "$TAR_FILE" \
    "$ZIP_FILE" \
    "$CSV_FILE" \
    "$MANIFEST_FILE"
do
    if [[ ! -f "$file" ]]; then
        echo "FAILED: Missing file:"
        echo "$file"
        exit 1
    fi
done

echo "Checking tar.gz..."

tar -tzf "$TAR_FILE" > /dev/null

echo "Checking zip..."

unzip -tq "$ZIP_FILE" > /dev/null

echo "Checking required archive contents..."

REQUIRED_FILES=(
    "data/gateai_history.db"
    "data/invites.json"
    "data/password_resets.json"
    "data/schedules.json"
    "data/settings.json"
    "data/users.json"
    "data/vehicles.json"
    "approved_vehicles.json"
)

ARCHIVE_CONTENTS="$(
    tar -tzf "$TAR_FILE"
)"

for required in "${REQUIRED_FILES[@]}"; do
    if ! grep -Fxq \
        "$required" \
        <<< "$ARCHIVE_CONTENTS"
    then
        echo "FAILED: Missing from archive:"
        echo "$required"
        exit 1
    fi
done

echo "Checking history CSV..."

if [[ ! -s "$CSV_FILE" ]]; then
    echo "FAILED: History CSV is empty."
    exit 1
fi

HEADER="$(
    head -n 1 "$CSV_FILE"
)"

if [[ "$HEADER" != *"timestamp"* ]]; then
    echo "FAILED: History CSV header looks invalid."
    exit 1
fi

echo
echo "Backup verification passed."
