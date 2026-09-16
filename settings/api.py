from flask_login import current_user
from flask import (
    Blueprint,
    jsonify,
    request,
)

from settings.service import SettingsService


def create_settings_blueprint(
    settings_service: SettingsService,
    detection_worker,
    recording_manager,
    reolink_vehicle_monitor,
    gate_controller,
) -> Blueprint:
    settings_bp = Blueprint(
        "settings_api",
        __name__,
    )

    @settings_bp.get(
        "/api/settings"
    )
    def get_settings():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error": "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error": "GateAI system access required.",
                }
            ), 403
        return jsonify(
            {
                "success": True,
                "settings":
                    settings_service.get_all(),
            }
        )

    @settings_bp.put(
        "/api/settings"
    )
    def update_settings():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error": "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error": "GateAI system access required.",
                }
            ), 403

        if current_user.role not in {
            "admin",
            "owner",
        }:
            return jsonify(
                {
                    "success": False,
                    "error": "Administrator access required.",
                }
            ), 403
        data = request.get_json(
            silent=True
        ) or {}

        try:
            settings = (
                settings_service.update(
                    data
                )
            )

        except ValueError as error:
            return jsonify(
                {
                    "success": False,
                    "error": str(error),
                }
            ), 400

        detection_worker.max_attempts = (
            settings[
                "detection_attempts"
            ]
        )

        detection_worker.retry_delay = (
            settings[
                "retry_delay"
            ]
        )

        detection_worker.minimum_confidence = (
            settings[
                "minimum_confidence"
            ]
        )

        detection_worker.success_confidence = (
            settings[
                "success_confidence"
            ]
        )

        detection_worker.duplicate_cooldown = (
            settings[
                "duplicate_cooldown"
            ]
        )

        recording_manager.duration = (
            settings[
                "recording_duration"
            ]
        )

        recording_manager.enabled = (
            settings[
                "recording_enabled"
            ]
        )

        recording_manager.max_storage_gb = (
            settings[
                "recording_max_storage_gb"
            ]
        )

        recording_manager.enforce_storage_limit()

        gate_controller.reconfigure(
            mode=settings["relay_mode"],
            gpio_pin=settings["gpio_pin"],
            relay_active_high=settings[
                "relay_active_high"
            ],
            pulse_seconds=settings[
                "relay_pulse_seconds"
            ],
        )

        reolink_vehicle_monitor.poll_interval = (
            settings[
                "reolink_poll_interval"
            ]
        )

        reolink_vehicle_monitor.trigger_enabled = (
            settings[
                "vehicle_trigger_enabled"
            ]
        )

        return jsonify(
            {
                "success": True,
                "settings": settings,
            }
        )

    @settings_bp.post(
        "/api/security-mode"
    )
    def update_security_mode():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error": "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error": "GateAI system access required.",
                }
            ), 403

        data = request.get_json(
            silent=True
        ) or {}

        mode = data.get(
            "mode"
        )

        try:
            settings = (
                settings_service
                .set_security_mode(
                    mode
                )
            )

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
                "security_mode":
                    settings[
                        "security_mode"
                    ],
            }
        )

    return settings_bp
