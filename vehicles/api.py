from flask import Blueprint, jsonify, request

from detection.service import DetectionService
from vehicles.service import VehicleService


def create_vehicle_blueprint(
    vehicle_service: VehicleService,
    detection_service: DetectionService,
) -> Blueprint:
    vehicle_bp = Blueprint("vehicle_api", __name__)

    @vehicle_bp.get("/api/vehicles")
    def get_vehicles():
        return jsonify(
            {
                "vehicles": vehicle_service.get_all(),
            }
        )

    @vehicle_bp.post("/api/vehicles")
    def add_vehicle():
        data = request.get_json(silent=True) or {}

        try:
            vehicle = vehicle_service.add(data)
        except ValueError as error:
            return jsonify(
                {
                    "success": False,
                    "error": str(error),
                }
            ), 400

        return jsonify(
            {
                "success": True,
                "vehicle": vehicle,
            }
        ), 201

    @vehicle_bp.delete("/api/vehicles/<plate>")
    def delete_vehicle(plate: str):
        deleted = vehicle_service.delete(plate)

        if not deleted:
            return jsonify(
                {
                    "success": False,
                    "error": "Vehicle not found.",
                }
            ), 404

        return jsonify({"success": True})

    @vehicle_bp.post("/api/simulator/<plate>")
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

    @vehicle_bp.post("/api/simulator/unknown")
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

    return vehicle_bp
