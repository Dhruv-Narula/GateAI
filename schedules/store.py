import json
import threading
import uuid
from pathlib import Path


class ScheduleStore:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.lock = threading.Lock()

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not self.file_path.exists():
            self._write([])

    def _read(self) -> list[dict]:
        try:
            with self.file_path.open(
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            return data if isinstance(data, list) else []

        except (
            OSError,
            json.JSONDecodeError,
        ):
            return []

    def _write(
        self,
        schedules: list[dict],
    ) -> None:
        temp_path = self.file_path.with_suffix(
            ".tmp"
        )

        with temp_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                schedules,
                file,
                indent=2,
            )

        temp_path.replace(self.file_path)

    def get_all(self) -> list[dict]:
        with self.lock:
            return self._read()

    def add(
        self,
        schedule: dict,
    ) -> dict:
        new_schedule = {
            "id": str(uuid.uuid4()),
            "name": str(
                schedule.get(
                    "name",
                    "Gate Schedule",
                )
            ).strip(),
            "day": str(
                schedule.get(
                    "day",
                    "monday",
                )
            ).lower(),
            "time": str(
                schedule.get(
                    "time",
                    "08:00",
                )
            ),
            "action": str(
                schedule.get(
                    "action",
                    "open",
                )
            ).lower(),
            "enabled": bool(
                schedule.get(
                    "enabled",
                    True,
                )
            ),
        }

        with self.lock:
            schedules = self._read()
            schedules.append(new_schedule)
            self._write(schedules)

        return new_schedule

    def delete(
        self,
        schedule_id: str,
    ) -> bool:
        with self.lock:
            schedules = self._read()

            filtered = [
                schedule
                for schedule in schedules
                if schedule.get("id")
                != schedule_id
            ]

            if len(filtered) == len(schedules):
                return False

            self._write(filtered)
            return True

    def set_enabled(
        self,
        schedule_id: str,
        enabled: bool,
    ) -> dict | None:
        with self.lock:
            schedules = self._read()

            updated = None

            for schedule in schedules:
                if schedule.get("id") == schedule_id:
                    schedule["enabled"] = enabled
                    updated = schedule
                    break

            if updated is None:
                return None

            self._write(schedules)
            return updated
