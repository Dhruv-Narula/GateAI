from flask import Blueprint, Response

from camera.manager import CameraManager


def create_video_blueprint(camera: CameraManager) -> Blueprint:
    video_bp = Blueprint("video", __name__)

    @video_bp.get("/video_feed")
    def video_feed():
        return Response(
            camera.stream(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    return video_bp
