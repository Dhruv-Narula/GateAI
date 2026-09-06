import logging
import threading
import time
from typing import Union

import cv2


logger = logging.getLogger(__name__)


CameraSource = Union[int, str]


class CameraManager:
    def __init__(
        self,
        source: CameraSource = 0,
        width: int = 1280,
        height: int = 720,
        target_fps: int = 15,
        reconnect_delay: float = 2.0,
    ):
        self.source = source
        self.width = width
        self.height = height
        self.target_fps = target_fps
        self.reconnect_delay = reconnect_delay

        self.camera = None
        self.lock = threading.Lock()
        self.latest_frame = None
        self.running = False

        self.frame_count = 0
        self.fps = 0.0
        self.last_fps_time = time.time()

    @property
    def online(self) -> bool:
        return (
            self.camera is not None
            and self.camera.isOpened()
        )

    @property
    def is_network_camera(self) -> bool:
        return isinstance(self.source, str)

    def _open_camera(self) -> bool:
        if self.camera is not None:
            self.camera.release()

        if self.is_network_camera:
            self.camera = cv2.VideoCapture(
                self.source,
                cv2.CAP_FFMPEG,
            )
        else:
            self.camera = cv2.VideoCapture(
                self.source
            )

        if not self.is_network_camera:
            self.camera.set(
                cv2.CAP_PROP_FRAME_WIDTH,
                self.width,
            )

            self.camera.set(
                cv2.CAP_PROP_FRAME_HEIGHT,
                self.height,
            )

            self.camera.set(
                cv2.CAP_PROP_FPS,
                self.target_fps,
            )

        self.camera.set(
            cv2.CAP_PROP_BUFFERSIZE,
            1,
        )

        return self.online

    def start(self) -> None:
        if self.running:
            return

        if not self._open_camera():
            logger.warning(
                "Warning: camera could not be opened. "
                "The capture thread will keep retrying."
            )

        self.running = True

        capture_thread = threading.Thread(
            target=self._capture_loop,
            daemon=True,
            name="camera-capture",
        )

        capture_thread.start()

        logger.info("Camera manager started.")

    def stop(self) -> None:
        self.running = False

        if self.camera is not None:
            self.camera.release()

        self.camera = None

        with self.lock:
            self.latest_frame = None

        self.fps = 0.0

        logger.info("Camera stopped.")

    def _capture_loop(self) -> None:
        while self.running:
            if not self.online:
                logger.warning(
                    "Camera offline. "
                    "Attempting reconnect..."
                )

                if not self._open_camera():
                    time.sleep(
                        self.reconnect_delay
                    )
                    continue

                logger.info("Camera reconnected.")

            success, frame = self.camera.read()

            if not success or frame is None:
                logger.warning(
                    "Camera frame read failed."
                )

                if self.camera is not None:
                    self.camera.release()

                time.sleep(
                    self.reconnect_delay
                )

                continue

            with self.lock:
                self.latest_frame = frame

            self.frame_count += 1

            now = time.time()
            elapsed = (
                now
                - self.last_fps_time
            )

            if elapsed >= 1.0:
                self.fps = round(
                    self.frame_count
                    / elapsed,
                    1,
                )

                self.frame_count = 0
                self.last_fps_time = now

    def get_frame(self):
        with self.lock:
            if self.latest_frame is None:
                return None

            return self.latest_frame.copy()

    def stream(self):
        preview_fps = 3
        frame_interval = 1.0 / preview_fps

        preview_width = 640
        preview_height = 360

        while True:
            start_time = time.time()

            frame = self.get_frame()

            if frame is None:
                time.sleep(0.1)
                continue

            preview_frame = cv2.resize(
                frame,
                (
                    preview_width,
                    preview_height,
                ),
                interpolation=cv2.INTER_AREA,
            )

            success, encoded = cv2.imencode(
                ".jpg",
                preview_frame,
                [
                    cv2.IMWRITE_JPEG_QUALITY,
                    70,
                ],
            )

            if success:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + encoded.tobytes()
                    + b"\r\n"
                )

            elapsed = (
                time.time()
                - start_time
            )

            remaining = (
                frame_interval
                - elapsed
            )

            if remaining > 0:
                time.sleep(remaining)
