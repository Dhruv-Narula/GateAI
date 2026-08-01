from flask import Blueprint, jsonify
from flask_socketio import SocketIO

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status


def create_testing_blueprint(
    system_state: SystemState,
    camera: CameraManager,
    socketio: SocketIO,
) -> Blueprint:
    testing_bp = Blueprint("testing_api", __name__)

    def publish_detection(detection: dict):
        system_state.update(detection)

        socketio.emit("detection", detection)
        socketio.emit(
            "status_update",
            build_status(system_state, camera),
        )

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    @testing_bp.post("/api/test/authorized")
    def test_authorized():
        return publish_detection(
            {
                "last_plate": "8HRX739",
                "owner": "Dad",
                "confidence": 97.4,
                "authorized": True,
            }
        )

    @testing_bp.post("/api/test/unauthorized")
    def test_unauthorized():
        return publish_detection(
            {
                "last_plate": "ABC1234",
                "owner": "Unknown",
                "confidence": 91.8,
                "authorized": False,
            }
        )

    return testing_bp
