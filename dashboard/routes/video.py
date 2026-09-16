import subprocess

from flask import (
    Blueprint,
    Response,
    jsonify,
)
from flask_login import current_user

from camera.manager import CameraManager
from recording.manager import RecordingManager


def create_video_blueprint(
    camera: CameraManager,
    recording_manager: RecordingManager,
) -> Blueprint:
    video_bp = Blueprint(
        "video",
        __name__,
    )

    @video_bp.get("/video_feed")
    def video_feed():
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

        return Response(
            camera.stream(),
            mimetype=(
                "multipart/x-mixed-replace; "
                "boundary=frame"
            ),
        )

    return video_bp
