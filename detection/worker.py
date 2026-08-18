import threading
import time

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from detection.pipeline import DetectionPipeline


class DetectionWorker:
    def __init__(
        self,
        camera: CameraManager,
        pipeline: DetectionPipeline,
        system_state: SystemState,
        scan_interval: float = 2.0,
        minimum_confidence: float = 80.0,
        duplicate_cooldown: float = 15.0,
    ):
        self.camera = camera
        self.pipeline = pipeline
        self.system_state = system_state

        self.scan_interval = scan_interval
        self.minimum_confidence = minimum_confidence
        self.duplicate_cooldown = duplicate_cooldown

        self.running = False
        self.thread = None
        self.last_seen = {}

    def start(self) -> None:
        if self.running:
            return

        self.running = True

        self.system_state.update(
            {
                "alpr_running": True,
            }
        )

        self.thread = threading.Thread(
            target=self._run,
            daemon=True,
            name="alpr-worker",
        )

        self.thread.start()

        print("ALPR detection worker started.")

    def stop(self) -> None:
        self.running = False

        self.system_state.update(
            {
                "alpr_running": False,
            }
        )

        print("ALPR detection worker stopped.")

    def _run(self) -> None:
        while self.running:
            try:
                self._process_frame()

            except Exception as error:
                print(
                    "ALPR worker error:",
                    error,
                )

            time.sleep(self.scan_interval)

    def _process_frame(self) -> None:
        if not self.camera.online:
            return

        frame = self.camera.get_frame()

        if frame is None:
            return

        recognition = (
            self.pipeline.recognize_image(frame)
        )

        if recognition is None:
            return

        plate = recognition["plate"]
        confidence = recognition["confidence"]

        if confidence < self.minimum_confidence:
            print(
                f"ALPR ignored {plate}: "
                f"{confidence:.1f}% confidence"
            )
            return

        if self._is_duplicate(plate):
            return

        print(
            f"ALPR detected: {plate} "
            f"({confidence:.1f}%)"
        )

        self.pipeline.process_recognition(
            recognition,
            source="camera",
        )

        self.last_seen[plate] = time.time()

    def _is_duplicate(
        self,
        plate: str,
    ) -> bool:
        previous_time = self.last_seen.get(
            plate
        )

        if previous_time is None:
            return False

        elapsed = (
            time.time()
            - previous_time
        )

        return (
            elapsed
            < self.duplicate_cooldown
        )
