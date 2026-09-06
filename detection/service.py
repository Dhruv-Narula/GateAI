from flask_socketio import SocketIO

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.status_builder import build_status
from history.service import HistoryService
from vehicles.service import VehicleService


class DetectionService:
    def __init__(
        self,
        vehicle_service: VehicleService,
        history_service: HistoryService,
        system_state: SystemState,
        camera: CameraManager,
        socketio: SocketIO,
        gate_controller,
    ):
        self.vehicle_service = vehicle_service
        self.history_service = history_service
        self.system_state = system_state
        self.camera = camera
        self.socketio = socketio
        self.gate_controller = gate_controller

    def process_plate(
        self,
        plate: str,
        confidence: float,
        source: str,
    ) -> dict:
        vehicle = self.vehicle_service.authorize(plate)

        detection = {
            "last_plate": vehicle["plate"],
            "owner": vehicle["owner"],
            "vehicle": vehicle["vehicle"],
            "confidence": float(confidence),
            "authorized": vehicle["authorized"],
            "source": source,
            "gate_action": (
                "Approved"
                if vehicle["authorized"]
                else "Denied"
            ),
        }

        saved_detection = (
            self.history_service.record_detection(
                detection
            )
        )

        dashboard_detection = {
            **detection,
            "history_id": saved_detection["id"],
            "timestamp": saved_detection["timestamp"],
        }

        self.system_state.update(
            dashboard_detection
        )

        self.socketio.emit(
            "detection",
            dashboard_detection,
        )

        self.socketio.emit(
            "history_update",
            saved_detection,
        )

        self.socketio.emit(
            "status_update",
            build_status(
                self.system_state,
                self.camera,
                self.gate_controller,
            ),
        )

        return saved_detection
