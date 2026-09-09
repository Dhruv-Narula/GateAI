from flask import (
    Blueprint,
    jsonify,
    request,
)
from flask_login import current_user

from schedules.service import ScheduleService


def create_schedule_blueprint(
    schedule_service: ScheduleService,
) -> Blueprint:
    schedule_bp = Blueprint(
        "schedule_api",
        __name__,
    )

    def require_family_access():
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

        return None

    def require_admin_access():
        error = require_family_access()

        if error is not None:
            return error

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

        return None

    @schedule_bp.get("/api/schedules")
    def get_schedules():
        error = require_family_access()

        if error is not None:
            return error

        return jsonify(
            {
                "schedules":
                    schedule_service.get_all(),
            }
        )

    @schedule_bp.post("/api/schedules")
    def add_schedule():
        error = require_admin_access()

        if error is not None:
            return error

        data = request.get_json(
            silent=True
        ) or {}

        try:
            schedule = schedule_service.add(
                data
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
                "schedule": schedule,
            }
        ), 201

    @schedule_bp.delete(
        "/api/schedules/<schedule_id>"
    )
    def delete_schedule(
        schedule_id: str,
    ):
        error = require_admin_access()

        if error is not None:
            return error

        deleted = schedule_service.delete(
            schedule_id
        )

        if not deleted:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Schedule not found.",
                }
            ), 404

        return jsonify(
            {
                "success": True,
            }
        )

    @schedule_bp.patch(
        "/api/schedules/<schedule_id>/enabled"
    )
    def set_enabled(
        schedule_id: str,
    ):
        error = require_admin_access()

        if error is not None:
            return error

        data = request.get_json(
            silent=True
        ) or {}

        schedule = (
            schedule_service.set_enabled(
                schedule_id,
                bool(
                    data.get(
                        "enabled",
                        False,
                    )
                ),
            )
        )

        if schedule is None:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Schedule not found.",
                }
            ), 404

        return jsonify(
            {
                "success": True,
                "schedule": schedule,
            }
        )

    return schedule_bp
