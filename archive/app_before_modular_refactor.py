from dashboard.models.system_state import SystemState
from flask import Flask, Response, jsonify, render_template
from flask_socketio import SocketIO, emit
import cv2
import threading
import time
import psutil
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "dashboard" / "templates"),
    static_folder=str(BASE_DIR / "dashboard" / "static"),
)

socketio = SocketIO(
    app,
    async_mode="threading",
    cors_allowed_origins="*",
)

class CameraManager:
    def __init__(self, device_index: int = 0):
        self.camera = cv2.VideoCapture(device_index)
        self.lock = threading.Lock()
        self.latest_frame = None
        self.running = False
        self.frame_count = 0
        self.fps = 0.0
        self.last_fps_time = time.time()

        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.camera.set(cv2.CAP_PROP_FPS, 15)

    @property
    def online(self) -> bool:
        return self.camera.isOpened()

    def start(self) -> None:
        if not self.online:
            print("Warning: camera could not be opened.")
            return

        self.running = True
        thread = threading.Thread(target=self._capture_loop, daemon=True)
        thread.start()

    def _capture_loop(self) -> None:
        while self.running:
            success, frame = self.camera.read()

            if not success:
                time.sleep(0.1)
                continue

            with self.lock:
                self.latest_frame = frame

            self.frame_count += 1
            now = time.time()
            elapsed = now - self.last_fps_time

            if elapsed >= 1:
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


camera = CameraManager()
camera.start()


system_state = SystemState()
system_state.cpu = cpu_percent
system_state.temperature = temp
system_state.last_plate = plate


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(
        camera.stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )

def get_cpu_temperature():
    try:
        temperatures = psutil.sensors_temperatures()
        entries = temperatures.get("cpu_thermal", [])

        if entries:
            return round(entries[0].current, 1)
    except Exception:
        pass

    return None


def build_status():
    return {
        **system_state,
        "camera_online": camera.online,
        "camera_fps": camera.fps,
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "cpu_temperature": get_cpu_temperature(),
        "server_time": time.time(),
    }

@app.route("/api/status")
def api_status():
    return jsonify(build_status())

@socketio.on("connect")
def handle_connect():
    print("Dashboard client connected")
    emit("status_update", build_status())


@socketio.on("disconnect")
def handle_disconnect():
    print("Dashboard client disconnected")


@socketio.on("request_status")
def handle_status_request():
    emit("status_update", build_status())

def status_broadcast_loop():
    while True:
        socketio.emit("status_update", build_status())
        socketio.sleep(2)


socketio.start_background_task(status_broadcast_loop)

@app.route("/api/test/authorized", methods=["POST"])
def test_authorized():
    detection = {
        "last_plate": "8HRX739",
        "owner": "Dad",
        "confidence": 97.4,
        "authorized": True,
    }

    system_state.update(detection)

    socketio.emit("detection", detection)
    socketio.emit("status_update", build_status())

    return jsonify({"success": True})


@app.route("/api/test/unauthorized", methods=["POST"])
def test_unauthorized():
    detection = {
        "last_plate": "ABC1234",
        "owner": "Unknown",
        "confidence": 91.8,
        "authorized": False,
    }

    system_state.update(detection)

    socketio.emit("detection", detection)
    socketio.emit("status_update", build_status())

    return jsonify({"success": True})

if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        allow_unsafe_werkzeug=True,
    )
