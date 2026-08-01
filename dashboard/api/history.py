from flask import Blueprint, jsonify, request

from services.history_store import HistoryStore


def create_history_blueprint(
    history_store: HistoryStore,
) -> Blueprint:
    history_bp = Blueprint(
        "history_api",
        __name__,
    )

    @history_bp.get("/api/history")
    def get_history():
        authorization = request.args.get(
            "authorization",
            "all",
        )

        plate_query = request.args.get(
            "plate",
            "",
        ).strip()

        try:
            limit = int(
                request.args.get("limit", 100)
            )
        except ValueError:
            limit = 100

        records = history_store.get_recent(
            limit=limit,
            authorization=authorization,
            plate_query=plate_query or None,
        )

        return jsonify(
            {
                "success": True,
                "detections": records,
            }
        )

    @history_bp.delete("/api/history")
    def clear_history():
        deleted_count = (
            history_store.delete_all()
        )

        return jsonify(
            {
                "success": True,
                "deleted": deleted_count,
            }
        )

    return history_bp
