import sys
from pathlib import Path

import cv2

from app import (
    camera,
    socketio,
    system_state,
)
from detection.pipeline import DetectionPipeline
from detection.recognizer import PlateRecognizer
from detection.service import DetectionService
from history.service import HistoryService
from history.store import HistoryStore
from vehicles.service import VehicleService
from vehicles.store import VehicleStore


BASE_DIR = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: python -m detection.test_pipeline <image>"
        )
        return

    supplied = Path(sys.argv[1])

    if supplied.exists():
        image_path = supplied
    else:
        image_path = (
            BASE_DIR
            / "images"
            / "test"
            / supplied
        )

    image = cv2.imread(str(image_path))

    if image is None:
        print("Could not read:", image_path)
        return

    vehicle_store = VehicleStore(
        BASE_DIR / "data" / "vehicles.json"
    )

    history_store = HistoryStore(
        BASE_DIR / "data" / "gateai_history.db"
    )

    vehicle_service = VehicleService(vehicle_store)
    history_service = HistoryService(history_store)

    detection_service = DetectionService(
        vehicle_service,
        history_service,
        system_state,
        camera,
        socketio,
    )

    recognizer = PlateRecognizer()

    pipeline = DetectionPipeline(
        recognizer,
        detection_service,
    )

    result = pipeline.process_image(
        image,
        source="test-image",
    )

    if result is None:
        print("No readable plate detected.")
        return

    recognition = result["recognition"]
    detection = result["detection"]

    print()
    print("Plate:", recognition["plate"])
    print(
        "Confidence:",
        f"{recognition['confidence']:.3f}",
    )
    print(
        "Authorized:",
        detection["authorized"],
    )
    print(
        "Owner:",
        detection["owner"],
    )
    print(
        "Vehicle:",
        detection["vehicle"],
    )


if __name__ == "__main__":
    main()
