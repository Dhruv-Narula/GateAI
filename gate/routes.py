from flask import Blueprint
from flask_login import current_user


def create_gate_blueprint(
    gate_controller,
    history_service,
):
    gate_bp = Blueprint(
        "gate",
        __name__,
    )

    @gate_bp.post("/api/gate/open")
    def open_gate():
        triggered = (
            gate_controller.trigger_open(
                source="dashboard"
            )
        )

        if not triggered:
            return {
                "success": False,
                "message":
                    "Gate trigger already active.",
            }, 409

        username = getattr(
            current_user,
            "username",
            "Unknown",
        )

        history_service.record_detection(
            {
                "last_plate": "",
                "owner": username,
                "vehicle":
                    "Manual gate control",
                "confidence": 100.0,
                "authorized": True,
                "source": "dashboard",
                "gate_action":
                    "Open command",
                "event_type":
                    "manual_gate",
            }
        )

        return {
            "success": True,
            "message":
                "Gate open command sent.",
        }

    return gate_bp
