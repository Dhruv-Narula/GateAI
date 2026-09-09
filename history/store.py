import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class HistoryStore:
    def __init__(self, database_path: Path):
        self.database_path = database_path
        self.lock = threading.Lock()

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.database_path,
            timeout=10,
        )

        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    plate TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    vehicle TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    authorized INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    gate_action TEXT NOT NULL,
                    event_type TEXT NOT NULL DEFAULT 'vehicle_detection',
                    snapshot_path TEXT
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_detections_timestamp
                ON detections(timestamp DESC)
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_detections_plate
                ON detections(plate)
                """
            )

            connection.commit()

    def add_detection(
        self,
        detection: dict[str, Any],
    ) -> dict[str, Any]:
        timestamp = detection.get("timestamp")

        if not timestamp:
            timestamp = datetime.now(
                timezone.utc
            ).isoformat()

        authorized = bool(
            detection.get("authorized", False)
        )

        record = {
            "timestamp": timestamp,
            "plate": str(
                detection.get(
                    "last_plate",
                    "UNKNOWN",
                )
            ),
            "owner": str(
                detection.get(
                    "owner",
                    "Unknown",
                )
            ),
            "vehicle": str(
                detection.get(
                    "vehicle",
                    "Unknown vehicle",
                )
            ),
            "confidence": float(
                detection.get(
                    "confidence",
                    0.0,
                )
            ),
            "authorized": authorized,
            "source": str(
                detection.get(
                    "source",
                    "simulator",
                )
            ),
            "gate_action": str(
                detection.get(
                    "gate_action",
                    "Approved"
                    if authorized
                    else "Denied",
                )
            ),
            "event_type": str(
                detection.get(
                    "event_type",
                    "vehicle_detection",
                )
            ),
            "snapshot_path":
                detection.get(
                    "snapshot_path"
                ),
        }

        with self.lock:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO detections (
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
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record["timestamp"],
                        record["plate"],
                        record["owner"],
                        record["vehicle"],
                        record["confidence"],
                        int(
                            record["authorized"]
                        ),
                        record["source"],
                        record["gate_action"],
                        record["event_type"],
                        record["snapshot_path"],
                    ),
                )

                connection.commit()

                record["id"] = (
                    cursor.lastrowid
                )

        return record

    def get_recent(
        self,
        limit: int = 100,
        authorization: str | None = None,
        plate_query: str | None = None,
    ) -> list[dict[str, Any]]:
        safe_limit = min(
            max(limit, 1),
            500,
        )

        query = """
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
        """

        conditions = []
        parameters: list[Any] = []

        if authorization == "authorized":
            conditions.append(
                "authorized = 1"
            )

        elif authorization == "unauthorized":
            conditions.append(
                "authorized = 0"
            )

        if plate_query:
            conditions.append(
                "plate LIKE ?"
            )

            parameters.append(
                f"%{plate_query.upper()}%"
            )

        if conditions:
            query += (
                " WHERE "
                + " AND ".join(
                    conditions
                )
            )

        query += (
            " ORDER BY timestamp DESC LIMIT ?"
        )

        parameters.append(
            safe_limit
        )

        with self.lock:
            with self._connect() as connection:
                rows = connection.execute(
                    query,
                    parameters,
                ).fetchall()

        return [
            {
                **dict(row),
                "authorized": bool(
                    row["authorized"]
                ),
            }
            for row in rows
        ]

    def delete_selected(
        self,
        record_ids: list[int],
    ) -> int:
        ids = list(
            dict.fromkeys(
                int(record_id)
                for record_id in record_ids
                if int(record_id) > 0
            )
        )

        if not ids:
            return 0

        placeholders = ",".join(
            "?"
            for _ in ids
        )

        with self.lock:
            with self._connect() as connection:
                cursor = connection.execute(
                    f"""
                    DELETE FROM detections
                    WHERE id IN ({placeholders})
                    """,
                    ids,
                )

                connection.commit()

                return cursor.rowcount

    def delete_all(self) -> int:
        with self.lock:
            with self._connect() as connection:
                cursor = connection.execute(
                    "DELETE FROM detections"
                )

                connection.commit()

                return cursor.rowcount
