import json
import re
from pathlib import Path
from typing import Optional


BASE_DIR = Path(__file__).resolve().parent
AUTHORIZED_PLATES_FILE = BASE_DIR / "authorized_plates.json"


def normalize_plate(plate: str) -> str:
    """
    Convert an OCR plate result into a consistent format.

    Example:
        "8 hrx-739" -> "8HRX739"
    """
    return re.sub(r"[^A-Z0-9]", "", plate.upper())


def load_approved_vehicles() -> dict[str, dict]:
    """
    Load enabled approved vehicles from authorized_plates.json.

    Returns:
        {
            "8HRX739": {
                "plate": "8HRX739",
                "name": "Family Car",
                "enabled": True
            }
        }
    """
    if not AUTHORIZED_PLATES_FILE.exists():
        raise FileNotFoundError(
            f"Approved vehicle file not found: {AUTHORIZED_PLATES_FILE}"
        )

    with AUTHORIZED_PLATES_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    approved: dict[str, dict] = {}

    for vehicle in data.get("vehicles", []):
        plate = normalize_plate(vehicle.get("plate", ""))

        if not plate:
            continue

        if not vehicle.get("enabled", True):
            continue

        approved[plate] = {
            **vehicle,
            "plate": plate
        }

    return approved


def get_approved_vehicle(
    detected_plate: str,
    approved_vehicles: Optional[dict[str, dict]] = None
) -> Optional[dict]:
    """
    Return vehicle information when the detected plate is approved.
    Return None when it is not approved.
    """
    normalized = normalize_plate(detected_plate)

    if approved_vehicles is None:
        approved_vehicles = load_approved_vehicles()

    return approved_vehicles.get(normalized)


def is_plate_approved(
    detected_plate: str,
    approved_vehicles: Optional[dict[str, dict]] = None
) -> bool:
    return get_approved_vehicle(
        detected_plate,
        approved_vehicles
    ) is not None


if __name__ == "__main__":
    vehicles = load_approved_vehicles()

    plate = input("Enter a detected plate: ")

    vehicle = get_approved_vehicle(plate, vehicles)

    if vehicle:
        print(f"APPROVED: {vehicle['name']} ({vehicle['plate']})")
    else:
        print(f"DENIED: {normalize_plate(plate)}")
