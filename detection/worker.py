import logging
import threading
import time

from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from detection.pipeline import DetectionPipeline

logger = logging.getLogger(__name__)

class DetectionWorker:
    def __init__(
        self,
        camera: CameraManager,
        pipeline: DetectionPipeline,
        system_state: SystemState,
        minimum_confidence: float = 80.0,
        duplicate_cooldown: float = 15.0,
        max_attempts: int = 3,
        retry_delay: float = 1.0,
        success_confidence: float = 90.0,
        recording_manager=None,
        gate_controller=None,
        settings_service=None,
    ):
        self.camera = camera
        self.pipeline = pipeline
        self.system_state = system_state

        self.minimum_confidence = (
            minimum_confidence
        )

        self.duplicate_cooldown = (
            duplicate_cooldown
        )

        self.max_attempts = max_attempts
        self.retry_delay = retry_delay

        self.success_confidence = (
            success_confidence
        )

        self.running = False
        self.thread = None

        self.last_seen = {}

        self.processing_lock = (
            threading.Lock()
        )

        self.recording_manager = (
            recording_manager
        )

        self.gate_controller = (
            gate_controller
        )

        self.settings_service = (
            settings_service
        )

    def _get_mode_profile(self) -> dict:
        mode = "home"

        if self.settings_service is not None:
            try:
                settings = (
                    self.settings_service
                    .get_all()
                )

                mode = str(
                    settings.get(
                        "security_mode",
                        "home",
                    )
                ).lower()

            except Exception as error:
                logger.warning(
                    "Unable to read security "
                    "mode: %s",
                    error,
                )

        if mode == "away":
            return {
                "mode": "away",
                "attempts": max(
                    self.max_attempts,
                    5,
                ),
                "retry_delay": max(
                    self.retry_delay,
                    1.0,
                ),
            }

        if mode == "night":
            return {
                "mode": "night",
                "attempts": max(
                    self.max_attempts,
                    7,
                ),
                "retry_delay": max(
                    self.retry_delay,
                    1.25,
                ),
            }

        return {
            "mode": "home",
            "attempts":
                self.max_attempts,
            "retry_delay":
                self.retry_delay,
        }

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

        logger.info(
            "ALPR detection worker started."
        )

    def stop(self) -> None:
        self.running = False

        self.system_state.update(
            {
                "alpr_running": False,
            }
        )

        logger.info(
            "ALPR detection worker stopped."
        )

    def _run(self) -> None:
        while self.running:
            time.sleep(1.0)

    def trigger(self) -> None:
        if not self.running:
            logger.debug(
                "ALPR trigger ignored: "
                "worker is not running."
            )
            return

        if not self.processing_lock.acquire(
            blocking=False
        ):
            logger.debug(
                "ALPR trigger ignored: "
                "detection already in progress."
            )
            return

        thread = threading.Thread(
            target=self._trigger_detection,
            daemon=True,
            name="alpr-trigger",
        )

        thread.start()

    def _trigger_detection(
        self,
    ) -> None:
        try:
            profile = (
                self._get_mode_profile()
            )

            attempt_count = int(
                profile["attempts"]
            )

            retry_delay = float(
                profile["retry_delay"]
            )

            logger.info(
                "ALPR triggered by vehicle "
                "event. Security mode: %s. "
                "Attempts: %s.",
                profile["mode"],
                attempt_count,
            )

            for attempt in range(
                1,
                attempt_count + 1,
            ):
                logger.info(
                    f"ALPR attempt "
                    f"{attempt}/"
                    f"{attempt_count}"
                )

                result = (
                    self._process_frame()
                )

                if result is not None:
                    confidence = float(
                        result.get(
                            "confidence",
                            0.0,
                        )
                    )

                    if (
                        confidence
                        >= self.success_confidence
                    ):
                        logger.info(
                            "ALPR high-confidence "
                            "plate confirmed."
                        )

                        return

                if (
                    attempt
                    < attempt_count
                ):
                    time.sleep(
                        retry_delay
                    )

            logger.info(
                "ALPR event finished "
                "without a high-confidence "
                "plate."
            )

        except Exception as error:
            logger.exception(
                "ALPR trigger error: %s",
                error,
            )

        finally:
            self.processing_lock.release()

    def _process_frame(self):
        if not self.camera.online:
            logger.warning(
                "ALPR: camera is offline."
            )
            return None

        frame = self.camera.get_frame()

        if frame is None:
            logger.warning(
                "ALPR: no camera frame "
                "available."
            )
            return None

        recognition = (
            self.pipeline.recognize_image(
                frame
            )
        )

        if recognition is None:
            logger.info(
                "ALPR: no plate detected."
            )
            return None

        plate = recognition["plate"]

        confidence = float(
            recognition["confidence"]
        )

        if (
            confidence
            < self.minimum_confidence
        ):
            logger.info(
                f"ALPR ignored {plate}: "
                f"{confidence:.1f}% confidence"
            )

            return {
                "plate": plate,
                "confidence": confidence,
            }

        if self._is_duplicate(
            plate
        ):
            logger.debug(
                "ALPR duplicate ignored: "
                f"{plate}"
            )

            return {
                "plate": plate,
                "confidence": confidence,
            }

        logger.info(
            f"ALPR detected: "
            f"{plate} "
            f"({confidence:.1f}%)"
        )
        result = (
            self.pipeline.process_recognition(
                recognition,
                source="camera",
            )
        )

        saved_detection = result["detection"]

        authorized = bool(
            saved_detection["authorized"]
        )

        if self.recording_manager is not None:
            self.recording_manager.set_vehicle_result(
                plate=plate,
                authorized=authorized,
            )

        if (
            authorized
            and self.gate_controller is not None
        ):
            self.gate_controller.trigger_open(
                source=f"plate:{plate}"
            )

        self.last_seen[plate] = (
            time.time()
        )

        return {
            "plate": plate,
            "confidence": confidence,
        }

    def _is_duplicate(
        self,
        plate: str,
    ) -> bool:
        previous_time = (
            self.last_seen.get(
                plate
            )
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
