#!/usr/bin/env bash

set -euo pipefail

BASE_DIR="/home/dhruvrnarula/GateAI"
BACKUP_ROOT="$BASE_DIR/backups"

TIMESTAMP="$(date '+%Y-%m-%d_%H-%M-%S')"
RUN_DIR="$BACKUP_ROOT/$TIMESTAMP"

TAR_FILE="$RUN_DIR/gateai_backup.tar.gz"
ZIP_FILE="$RUN_DIR/gateai_backup.zip"
CSV_FILE="$RUN_DIR/gateai_history.csv"
MANIFEST_FILE="$RUN_DIR/manifest.txt"

mkdir -p "$RUN_DIR"

cd "$BASE_DIR"

FILES=(
    "data/gateai_history.db"
    "data/invites.json"
    "data/password_resets.json"
    "data/schedules.json"
    "data/settings.json"
    "data/users.json"
    "data/vehicles.json"
    "approved_vehicles.json"
)

tar -czf "$TAR_FILE" \
    "${FILES[@]}"

zip -q "$ZIP_FILE" \
    "${FILES[@]}"

python3 - <<PY
import csv
import sqlite3

database = "$BASE_DIR/data/gateai_history.db"
output = "$CSV_FILE"

connection = sqlite3.connect(database)

cursor = connection.execute(
    """
    SELECT
        id,
        timestamp,
        plate,
        owner,
        vehicle,
        confidence,
        authorized,
        source,
        gate_action,
        event_type,
        snapshot_path
    FROM detections
    ORDER BY timestamp DESC
    """
)

columns = [
    description[0]
    for description
    in cursor.description
]

with open(
    output,
    "w",
    newline="",
    encoding="utf-8",
) as file:
    writer = csv.writer(file)
    writer.writerow(columns)
    writer.writerows(cursor)

connection.close()
PY

cat > "$MANIFEST_FILE" <<MANIFEST
GateAI Backup
=============

Created:
$(date)

Hostname:
$(hostname)

Backup Folder:
$RUN_DIR

Files:
gateai_backup.tar.gz
gateai_backup.zip
gateai_history.csv
manifest.txt

Included GateAI Data:
data/gateai_history.db
data/invites.json
data/password_resets.json
data/schedules.json
data/settings.json
data/users.json
data/vehicles.json
approved_vehicles.json

Recordings:
Not included
MANIFEST

echo "GateAI backup created:"
echo "$RUN_DIR"

mapfile -t backup_dirs < <(
    find "$BACKUP_ROOT" \
        -mindepth 1 \
        -maxdepth 1 \
        -type d \
        -printf '%T@ %p\n' \
        | sort -nr \
        | cut -d' ' -f2-
)

echo
echo "Verifying backup..."

"$BASE_DIR/verify_backup.sh" "$RUN_DIR"

echo "Backup verified successfully."

if (( ${#backup_dirs[@]} > 14 )); then
    for backup_dir in "${backup_dirs[@]:14}"; do
        rm -rf "$backup_dir"

        echo "Removed old backup:"
        echo "$backup_dir"
    done
fi
