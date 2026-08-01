import json
import re
import threading
from pathlib import Path
from typing import Any


class VehicleStore:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.lock = threading.Lock()
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.file_path.exists():
            self._write([])

    @staticmethod
    def normalize_plate(plate: str) -> str:
        return re.sub(r"[^A-Z0-9]", "", plate.upper())

    def _read(self) -> list[dict[str, Any]]:
        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _write(self, vehicles: list[dict[str, Any]]) -> None:
        temporary_path = self.file_path.with_suffix(".tmp")

        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(vehicles, file, indent=2)

        temporary_path.replace(self.file_path)

    def get_all(self) -> list[dict[str, Any]]:
        with self.lock:
            return self._read()

    def find(self, plate: str) -> dict[str, Any] | None:
        normalized_plate = self.normalize_plate(plate)

        with self.lock:
            for vehicle in self._read():
                if self.normalize_plate(vehicle.get("plate", "")) == normalized_plate:
                    return vehicle

        return None

    def add(self, vehicle: dict[str, Any]) -> dict[str, Any]:
        plate = self.normalize_plate(str(vehicle.get("plate", "")))

        if not plate:
            raise ValueError("Plate is required.")

        owner = str(vehicle.get("owner", "")).strip() or "Unknown"
        vehicle_name = str(vehicle.get("vehicle", "")).strip() or "Unknown vehicle"
        authorized = bool(vehicle.get("authorized", False))

        new_vehicle = {
            "plate": plate,
            "owner": owner,
            "vehicle": vehicle_name,
            "authorized": authorized,
        }

        with self.lock:
            vehicles = self._read()

            if any(
                self.normalize_plate(item.get("plate", "")) == plate
                for item in vehicles
            ):
                raise ValueError("That plate already exists.")

            vehicles.append(new_vehicle)
            self._write(vehicles)

        return new_vehicle

    def delete(self, plate: str) -> bool:
        normalized_plate = self.normalize_plate(plate)

        with self.lock:
            vehicles = self._read()
            filtered = [
                vehicle
                for vehicle in vehicles
                if self.normalize_plate(vehicle.get("plate", ""))
                != normalized_plate
            ]

            if len(filtered) == len(vehicles):
                return False

            self._write(filtered)
            return True
