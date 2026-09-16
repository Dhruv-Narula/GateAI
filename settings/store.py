import json
import threading
from pathlib import Path


DEFAULT_SETTINGS = {
    "debug_mode": False,
    "security_mode": "home",
    "detection_attempts": 3,
    "retry_delay": 1.0,
    "minimum_confidence": 80.0,
    "success_confidence": 90.0,
    "duplicate_cooldown": 15.0,

    "recording_enabled": True,
    "recording_duration": 30,
    "recording_max_storage_gb": 10.0,

    "relay_mode": "simulation",
    "gpio_pin": 17,
    "relay_active_high": True,
    "relay_pulse_seconds": 1.0,

    "vehicle_trigger_enabled": True,
    "reolink_poll_interval": 1.0,
}


class SettingsStore:
    def __init__(
        self,
        file_path: Path,
    ):
        self.file_path = Path(file_path)
        self.lock = threading.Lock()

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not self.file_path.exists():
            self._write(
                DEFAULT_SETTINGS.copy()
            )

    def _read(self) -> dict:
        try:
            with self.file_path.open(
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            return {
                **DEFAULT_SETTINGS,
                **data,
            }

        except (
            OSError,
            json.JSONDecodeError,
        ):
            return DEFAULT_SETTINGS.copy()

    def _write(
        self,
        settings: dict,
    ) -> None:
        temp_path = (
            self.file_path.with_suffix(
                ".tmp"
            )
        )

        with temp_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                settings,
                file,
                indent=2,
            )

        temp_path.replace(
            self.file_path
        )

    def get_all(self) -> dict:
        with self.lock:
            return self._read()

    def update(
        self,
        updates: dict,
    ) -> dict:
        with self.lock:
            settings = self._read()

            settings.update(
                updates
            )

            self._write(settings)

            return settings
