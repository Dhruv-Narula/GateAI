from flask import (
    Blueprint,
    jsonify,
    request,
)

from schedules.service import ScheduleService


def create_schedule_blueprint(
    schedule_service: ScheduleService,
) -> Blueprint:
    schedule_bp = Blueprint(
        "schedule_api",
        __name__,
    )

    @schedule_bp.get("/api/schedules")
    def get_schedules():
        return jsonify(
            {
                "schedules":
                    schedule_service.get_all(),
            }
        )

    @schedule_bp.post("/api/schedules")
    def add_schedule():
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
