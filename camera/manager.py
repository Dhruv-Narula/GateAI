import threading
import time

import cv2


class CameraManager:
    def __init__(
        self,
        device_index: int = 0,
        width: int = 1280,
        height: int = 720,
        target_fps: int = 15,
    ):
        self.device_index = device_index
        self.width = width
        self.height = height
        self.target_fps = target_fps

        self.camera = None
        self.lock = threading.Lock()
        self.latest_frame = None
        self.running = False

        self.frame_count = 0
        self.fps = 0.0
        self.last_fps_time = time.time()

    @property
    def online(self) -> bool:
        return self.camera is not None and self.camera.isOpened()

    def start(self) -> None:
        if self.running:
            return

        self.camera = cv2.VideoCapture(self.device_index)

        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.camera.set(cv2.CAP_PROP_FPS, self.target_fps)

        if not self.online:
            print("Warning: camera could not be opened.")
            return

        self.running = True

        capture_thread = threading.Thread(
            target=self._capture_loop,
            daemon=True,
            name="camera-capture",
        )
        capture_thread.start()

        print("Camera started.")

    def stop(self) -> None:
        self.running = False

        if self.camera is not None:
            self.camera.release()

        self.camera = None
        self.latest_frame = None
        self.fps = 0.0

    def _capture_loop(self) -> None:
        while self.running:
            if not self.online:
                time.sleep(0.5)
                continue

            success, frame = self.camera.read()

            if not success:
                time.sleep(0.1)
                continue

            with self.lock:
                self.latest_frame = frame

            self.frame_count += 1

            now = time.time()
            elapsed = now - self.last_fps_time

            if elapsed >= 1.0:
                self.fps = round(self.frame_count / elapsed, 1)
                self.frame_count = 0
                self.last_fps_time = now

    def get_frame(self):
        with self.lock:
            if self.latest_frame is None:
                return None

            return self.latest_frame.copy()

    def stream(self):
        while True:
            frame = self.get_frame()

            if frame is None:
                time.sleep(0.1)
                continue

            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 75],
            )

            if not success:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + encoded.tobytes()
                + b"\r\n"
            )
