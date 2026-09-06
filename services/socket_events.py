from flask_socketio import SocketIO, emit

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status


def register_socket_events(
    socketio: SocketIO,
    system_state: SystemState,
    camera: CameraManager,
    gate_controller,
) -> None:
    @socketio.on("connect")
    def handle_connect():
        emit(
            "status_update",
            build_status(system_state, camera, gate_controller),
        )
        pass

    @socketio.on("disconnect")
    def handle_disconnect():
        pass

    @socketio.on("request_status")
    def handle_status_request():
        emit(
            "status_update",
            build_status(system_state, camera, gate_controller),
        )
        pass


def start_status_broadcaster(
    socketio: SocketIO,
    system_state: SystemState,
    camera: CameraManager,
    gate_controller,
) -> None:
    def broadcast_loop():
        while True:
            socketio.emit(
                "status_update",
                build_status(system_state, camera, gate_controller),
            )
            socketio.sleep(2)

    socketio.start_background_task(broadcast_loop)
