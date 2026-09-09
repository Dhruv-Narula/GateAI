from flask import Blueprint, jsonify, request
from flask_login import current_user

from detection.simulator import DetectionSimulator


def create_detection_blueprint(
    simulator: DetectionSimulator,
    settings_service,
) -> Blueprint:
    detection_bp = Blueprint(
        "detection_api",
        __name__,
    )

    def require_debug_admin():
        current_settings = (
            settings_service.get_all()
        )

        if not current_settings.get(
            "debug_mode",
            False,
        ):
            return jsonify(
                {
                    "success": False,
                    "error": "Not found.",
                }
            ), 404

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

        if current_user.role not in {
            "admin",
            "owner",
        }:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Administrator access required.",
                }
            ), 403

        return None

    @detection_bp.post(
        "/api/simulator/<plate>"
    )
    def simulate_vehicle(
        plate: str,
    ):
        error = require_debug_admin()

        if error is not None:
            return error

        try:
            detection = (
                simulator.simulate_vehicle(
                    plate
                )
            )

        except ValueError as error:
            return jsonify(
                {
                    "success": False,
                    "error": str(error),
                }
            ), 404

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    @detection_bp.post(
        "/api/simulator/unknown"
    )
    def simulate_unknown():
        error = require_debug_admin()

        if error is not None:
            return error

        data = request.get_json(
            silent=True
        ) or {}

        detection = (
            simulator.simulate_unknown(
                data.get(
                    "plate",
                    "UNKNOWN",
                )
            )
        )

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    return detection_bp
