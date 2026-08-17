from detection.service import DetectionService
from vehicles.service import VehicleService


class DetectionSimulator:
    def __init__(
        self,
        vehicle_service: VehicleService,
        detection_service: DetectionService,
    ):
        self.vehicle_service = vehicle_service
        self.detection_service = detection_service

    def simulate_vehicle(
        self,
        plate: str,
    ) -> dict:
        vehicle = self.vehicle_service.find(plate)

        if vehicle is None:
            raise ValueError("Vehicle not found.")

        return self.detection_service.process_plate(
            plate=vehicle["plate"],
            confidence=97.4,
            source="simulator",
        )

    def simulate_unknown(
        self,
        plate: str,
    ) -> dict:
        plate = str(plate).strip()

        if not plate:
            plate = "UNKNOWN"

        return self.detection_service.process_plate(
            plate=plate,
            confidence=91.2,
            source="simulator",
        )
