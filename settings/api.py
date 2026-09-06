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

    return settings_bp
