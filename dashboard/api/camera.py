from flask import (
    Blueprint,
    jsonify,
    request,
)
from flask_login import current_user


def create_camera_api_blueprint(
    reolink_vehicle_monitor,
) -> Blueprint:
    camera_api_bp = Blueprint(
        "camera_api",
        __name__,
    )

    @camera_api_bp.get(
        "/api/camera/webrtc-auth"
    )
    def webrtc_auth():
        if not current_user.is_authenticated:
            return "", 401

        if current_user.family_id is None:
            return "", 403

        return "", 204

    @camera_api_bp.post(
        "/api/camera/siren"
    )
    def set_siren():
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

        data = request.get_json(
            silent=True
        ) or {}

        enabled = data.get(
            "enabled"
        )

        if not isinstance(
            enabled,
            bool,
        ):
            return jsonify(
                {
                    "success": False,
                    "error":
                        "enabled must be true or false.",
                }
            ), 400

        success = (
            reolink_vehicle_monitor
            .set_siren(
                enabled
            )
        )

        if not success:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Unable to control camera siren.",
                }
            ), 502

        return jsonify(
            {
                "success": True,
                "siren":
                    "on"
                    if enabled
                    else "off",
            }
        )

    return camera_api_bp
