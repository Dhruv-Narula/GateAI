from pathlib import Path

from flask import Flask
from flask_socketio import SocketIO

from dashboard.api.history import create_history_blueprint
from services.history_store import HistoryStore
from dashboard.api.vehicles import create_vehicle_blueprint
from services.vehicle_store import VehicleStore
from camera.manager import CameraManager
from dashboard.api.status import create_status_blueprint
from dashboard.api.testing import create_testing_blueprint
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

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(create_video_blueprint(camera))
    app.register_blueprint(
        create_status_blueprint(system_state, camera)
    )
    app.register_blueprint(
        create_vehicle_blueprint(
            vehicle_store,
            history_store,
            system_state,
            camera,
            socketio,
        )
    )

    app.register_blueprint(
        create_history_blueprint(
            history_store
        )
    )


    register_socket_events(
        socketio,
        system_state,
        camera,
    )

    return app, socketio, system_state, camera


app, socketio, system_state, camera = create_app()


if __name__ == "__main__":
    camera.start()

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
