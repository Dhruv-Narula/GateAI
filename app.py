from pathlib import Path

from flask import Flask
from flask_socketio import SocketIO

from camera.manager import CameraManager

from detection.api import create_detection_blueprint
from detection.pipeline import DetectionPipeline
from detection.recognizer import PlateRecognizer
from detection.service import DetectionService
from detection.simulator import DetectionSimulator
from detection.worker import DetectionWorker

from history.api import create_history_blueprint
from history.service import HistoryService
from history.store import HistoryStore

from vehicles.api import create_vehicle_blueprint
from vehicles.service import VehicleService
from vehicles.store import VehicleStore

from dashboard.api.status import create_status_blueprint
from dashboard.models.system_state import SystemState
from dashboard.routes.dashboard import dashboard_bp
from dashboard.routes.video import create_video_blueprint

from services.socket_events import (
    register_socket_events,
    start_status_broadcaster,
)

BASE_DIR = Path(__file__).resolve().parent


def create_app():
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "dashboard" / "templates"),
        static_folder=str(BASE_DIR / "dashboard" / "static"),
    )

    socketio = SocketIO(
        app,
        async_mode="threading",
        cors_allowed_origins="*",
        allow_upgrades = False,
    )

    system_state = SystemState()
    camera = CameraManager(
        device_index=0,
        width=1280,
        height=720,
        target_fps=15,
    )
    vehicle_store = VehicleStore(BASE_DIR / "data" / "vehicles.json")
    history_store = HistoryStore(
        BASE_DIR
        / "data"
        / "gateai_history.db"
    )

    vehicle_service = VehicleService(
        vehicle_store
    )

    history_service = HistoryService(
        history_store
    )

    detection_service = DetectionService(
        vehicle_service,
        history_service,
        system_state,
        camera,
        socketio,
    )

    detection_simulator = DetectionSimulator(
        vehicle_service,
        detection_service,
    )

    recognizer = PlateRecognizer()

    detection_pipeline = DetectionPipeline(
        recognizer,
        detection_service,
    )

    detection_worker = DetectionWorker(
        camera,
        detection_pipeline,
        system_state,
        scan_interval=2.0,
        minimum_confidence=80.0,
        duplicate_cooldown=15.0,
    )

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(create_video_blueprint(camera))
    app.register_blueprint(
        create_status_blueprint(system_state, camera)
    )
    app.register_blueprint(
        create_vehicle_blueprint(
            vehicle_service
        )
    )

    app.register_blueprint(
        create_detection_blueprint(
            detection_simulator
        )
    )

    app.register_blueprint(
        create_history_blueprint(
            history_service
        )
    )


    register_socket_events(
        socketio,
        system_state,
        camera,
    )

    return (app,
            socketio,
            system_state,
            camera,
            detection_worker,
            )


(
    app,
    socketio,
    system_state,
    camera,
    detection_worker,
)  = create_app()


if __name__ == "__main__":
    camera.start()
    detection_worker.start()

    start_status_broadcaster(
        socketio,
        system_state,
        camera,
    )

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        allow_unsafe_werkzeug=True,
    )
