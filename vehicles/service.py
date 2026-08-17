from typing import Any

from vehicles.store import VehicleStore


class VehicleService:
    def __init__(self, store: VehicleStore):
        self.store = store

    def get_all(self) -> list[dict[str, Any]]:
        return self.store.get_all()

    def add(self, data: dict[str, Any]) -> dict[str, Any]:
        return self.store.add(data)

    def delete(self, plate: str) -> bool:
        return self.store.delete(plate)

    def find(self, plate: str) -> dict[str, Any] | None:
        return self.store.find(plate)

    def authorize(self, plate: str) -> dict[str, Any]:
        vehicle = self.store.find(plate)

        if vehicle is None:
            return {
                "plate": VehicleStore.normalize_plate(plate),
                "owner": "Unknown",
                "vehicle": "Unknown vehicle",
                "authorized": False,
            }

        return {
            "plate": vehicle["plate"],
            "owner": vehicle["owner"],
            "vehicle": vehicle["vehicle"],
            "authorized": bool(vehicle["authorized"]),
        }
