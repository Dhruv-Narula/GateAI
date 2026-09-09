from flask import (
    Blueprint,
    jsonify,
    request,
)
from flask_login import current_user

from history.service import HistoryService


def create_history_blueprint(
    history_service: HistoryService,
) -> Blueprint:
    history_bp = Blueprint(
        "history_api",
        __name__,
    )

    def require_family_access():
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
                    "error":
                        "Administrator access required.",
                }
            ), 403

        return None

    @history_bp.get(
        "/api/history"
    )
    def get_history():
        error = require_family_access()

        if error is not None:
            return error

        authorization = (
            request.args.get(
                "authorization",
                "all",
            )
        )

        plate_query = (
            request.args.get(
                "plate",
                "",
            ).strip()
        )

        try:
            limit = int(
                request.args.get(
                    "limit",
                    100,
                )
            )

        except ValueError:
            limit = 100

        records = (
            history_service.get_recent(
                limit=limit,
                authorization=
                    authorization,
                plate_query=
                    plate_query or None,
            )
        )

        return jsonify(
            {
                "success": True,
                "detections": records,
            }
        )

    @history_bp.delete(
        "/api/history/selected"
    )
    def delete_selected_history():
        error = require_admin_access()

        if error is not None:
            return error

        data = request.get_json(
            silent=True
        ) or {}

        record_ids = data.get(
            "ids",
            [],
        )

        if not isinstance(
            record_ids,
            list,
        ):
            return jsonify(
                {
                    "success": False,
                    "error":
                        "History IDs must be a list.",
                }
            ), 400

        if not record_ids:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "No history records selected.",
                }
            ), 400

        if len(record_ids) > 500:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Too many records selected.",
                }
            ), 400

        try:
            record_ids = [
                int(record_id)
                for record_id
                in record_ids
            ]

        except (
            TypeError,
            ValueError,
        ):
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Invalid history record ID.",
                }
            ), 400

        deleted_count = (
            history_service.delete_selected(
                record_ids
            )
        )

        return jsonify(
            {
                "success": True,
                "deleted":
                    deleted_count,
            }
        )

    @history_bp.delete(
        "/api/history"
    )
    def clear_history():
        error = require_admin_access()

        if error is not None:
            return error

        deleted_count = (
            history_service.clear()
        )

        return jsonify(
            {
                "success": True,
                "deleted":
                    deleted_count,
            }
        )

    return history_bp
