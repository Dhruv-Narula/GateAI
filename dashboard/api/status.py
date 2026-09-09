from flask import Blueprint, jsonify
from flask_login import current_user

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status


def create_status_blueprint(
    system_state: SystemState,
    camera: CameraManager,
    gate_controller,
) -> Blueprint:
    status_bp = Blueprint(
        "status_api",
        __name__,
    )

    @status_bp.get("/api/status")
    def api_status():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "GateAI system access required.",
                }
            ), 403

        return jsonify(
            build_status(
                system_state,
                camera,
                gate_controller,
            )
        )

    return status_bp
