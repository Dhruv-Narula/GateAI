from flask import Blueprint, jsonify, request

from detection.service import DetectionService
from vehicles.service import VehicleService


def create_detection_blueprint(
    vehicle_service: VehicleService,
    detection_service: DetectionService,
) -> Blueprint:
    detection_bp = Blueprint(
        "detection_api",
        __name__,
    )

    @detection_bp.post("/api/simulator/<plate>")
    def simulate_vehicle(plate: str):
        vehicle = vehicle_service.find(plate)

        if vehicle is None:
            return jsonify(
                {
                    "success": False,
                    "error": "Vehicle not found.",
                }
            ), 404

        detection = detection_service.process_plate(
            plate=vehicle["plate"],
            confidence=97.4,
            source="simulator",
        )

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    @detection_bp.post("/api/simulator/unknown")
    def simulate_unknown():
        data = request.get_json(silent=True) or {}

        plate = str(
            data.get("plate", "UNKNOWN")
        )

        detection = detection_service.process_plate(
            plate=plate,
            confidence=91.2,
            source="simulator",
        )

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    return detection_bp
