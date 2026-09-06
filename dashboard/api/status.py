from flask import Blueprint, jsonify

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status


def create_status_blueprint(
    system_state: SystemState,
    camera: CameraManager,
    gate_controller,
) -> Blueprint:
    status_bp = Blueprint("status_api", __name__)

    @status_bp.get("/api/status")
    def api_status():
        return jsonify(
            build_status(
                system_state,
                camera,
                gate_controller,
            )
        )

    return status_bp
