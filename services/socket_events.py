from flask_socketio import SocketIO, emit

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status


def register_socket_events(
    socketio: SocketIO,
    system_state: SystemState,
    camera: CameraManager,
) -> None:
    @socketio.on("connect")
    def handle_connect():
        print("Dashboard client connected")
        emit(
            "status_update",
            build_status(system_state, camera),
        )

    @socketio.on("disconnect")
    def handle_disconnect():
        print("Dashboard client disconnected")

    @socketio.on("request_status")
    def handle_status_request():
        emit(
            "status_update",
            build_status(system_state, camera),
        )


def start_status_broadcaster(
    socketio: SocketIO,
    system_state: SystemState,
    camera: CameraManager,
) -> None:
    def broadcast_loop():
        while True:
            socketio.emit(
                "status_update",
                build_status(system_state, camera),
            )
            socketio.sleep(2)

    socketio.start_background_task(broadcast_loop)
