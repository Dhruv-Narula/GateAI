from flask import Blueprint, jsonify, request
from flask_socketio import SocketIO

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status
from services.history_store import HistoryStore
from services.vehicle_store import VehicleStore


def create_vehicle_blueprint(
    vehicle_store: VehicleStore,
    history_store: HistoryStore,
    system_state: SystemState,
    camera: CameraManager,
    socketio: SocketIO,
) -> Blueprint:
    vehicle_bp = Blueprint("vehicle_api", __name__)

    @vehicle_bp.get("/api/vehicles")
    def get_vehicles():
        return jsonify(
            {
                "vehicles": vehicle_store.get_all(),
            }
        )

    @vehicle_bp.post("/api/vehicles")
    def add_vehicle():
        data = request.get_json(silent=True) or {}

        try:
            vehicle = vehicle_store.add(data)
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
        deleted = vehicle_store.delete(plate)

        if not deleted:
            return jsonify(
                {
                    "success": False,
                    "error": "Vehicle not found.",
                }
            ), 404

        return jsonify({"success": True})

    def publish_detection(detection: dict):
        saved_detection = history_store.add_detection(
            detection
        )

        dashboard_detection = {
            **detection,
            "history_id": saved_detection["id"],
            "timestamp": saved_detection["timestamp"],
            "source": saved_detection["source"],
            "gate_action": saved_detection["gate_action"],
        }

        system_state.update(dashboard_detection)

        socketio.emit(
            "detection",
            dashboard_detection,
        )

        socketio.emit(
            "history_update",
            saved_detection,
        )

        socketio.emit(
            "status_update",
            build_status(
                system_state,
                camera,
            ),
        )

        return jsonify(
            {
                "success": True,
                "detection": saved_detection,
            }
        )

    @vehicle_bp.post("/api/simulator/<plate>")
    def simulate_vehicle(plate: str):
        vehicle = vehicle_store.find(plate)

        if vehicle is None:
            return jsonify(
                {
                    "success": False,
                    "error": "Vehicle not found.",
                }
            ), 404

        return publish_detection(
            {
                "last_plate": vehicle["plate"],
                "owner": vehicle["owner"],
                "confidence": 97.4,
                "authorized": vehicle["authorized"],
                "vehicle": vehicle["vehicle"],
                "source": "simulator",
                "gate_action": (
                    "Approved"
                    if vehicle["authorized"]
                    else "Denied"
                ),
            }
        )

    @vehicle_bp.post("/api/simulator/unknown")
    def simulate_unknown():
        data = request.get_json(silent=True) or {}

        plate = VehicleStore.normalize_plate(
            str(data.get("plate", "UNKNOWN"))
        )

        return publish_detection(
            {
                "last_plate": plate or "UNKNOWN",
                "owner": "Unknown",
                "confidence": 91.2,
                "authorized": False,
                "vehicle": "Unknown vehicle",
                "source": "simulator",
                "gate_action": "Denied",
            }
        )

    return vehicle_bp
