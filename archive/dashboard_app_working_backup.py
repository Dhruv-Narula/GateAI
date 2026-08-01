from flask import Flask, Response, jsonify
import cv2
import threading
import time
from datetime import datetime

app = Flask(__name__)

camera = cv2.VideoCapture(0)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
camera.set(cv2.CAP_PROP_FPS, 15)

if not camera.isOpened():
    raise RuntimeError("Could not open webcam")

latest_frame = None
frame_lock = threading.Lock()

system_state = {
    "gate_status": "Closed",
    "last_plate": "No plate detected",
    "confidence": 0,
    "authorized": None,
}

detection_history = []


def camera_loop():
    global latest_frame

    while True:
        success, frame = camera.read()

        if not success:
            time.sleep(0.1)
            continue

        with frame_lock:
            latest_frame = frame


def generate_frames():
    while True:
        with frame_lock:
            frame = None if latest_frame is None else latest_frame.copy()

        if frame is None:
            time.sleep(0.05)
            continue

        success, buffer = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, 75],
        )

        if not success:
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )


@app.route("/")
def index():
    return """
<!DOCTYPE html>
<html>
<head>
    <title>GateAI Dashboard</title>

    <style>
        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            background: #0d1117;
            color: white;
            font-family: Arial, sans-serif;
        }

        header {
            padding: 20px 30px;
            background: #161b22;
            border-bottom: 1px solid #30363d;
        }

        header h1 {
            margin: 0;
        }

        main {
            padding: 24px;
            max-width: 1400px;
            margin: auto;
        }

        .grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 20px;
        }

        .panel {
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 12px;
            padding: 18px;
        }

        .camera img {
            width: 100%;
            border-radius: 10px;
            display: block;
        }

        .status-grid {
            display: grid;
            gap: 14px;
        }

        .status-card {
            background: #0d1117;
            border: 1px solid #30363d;
            border-radius: 10px;
            padding: 16px;
        }

        .label {
            color: #8b949e;
            font-size: 14px;
            margin-bottom: 8px;
        }

        .value {
            font-size: 28px;
            font-weight: bold;
        }

        .authorized {
            color: #3fb950;
        }

        .unauthorized {
            color: #f85149;
        }

        .neutral {
            color: #d2a8ff;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 12px;
        }

        th,
        td {
            text-align: left;
            padding: 12px;
            border-bottom: 1px solid #30363d;
        }

        th {
            color: #8b949e;
        }

        @media (max-width: 900px) {
            .grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>

<body>
    <header>
        <h1>GateAI Dashboard</h1>
    </header>

    <main>
        <div class="grid">
            <section class="panel camera">
                <h2>Live Camera</h2>
                <img src="/video_feed">
            </section>

            <section class="panel">
                <h2>System Status</h2>

                <div class="status-grid">
                    <div class="status-card">
                        <div class="label">Gate Status</div>
                        <div class="value neutral" id="gate-status">Loading...</div>
                    </div>

                    <div class="status-card">
                        <div class="label">Last Plate</div>
                        <div class="value" id="last-plate">Loading...</div>
                    </div>

                    <div class="status-card">
                        <div class="label">Confidence</div>
                        <div class="value" id="confidence">0%</div>
                    </div>

                    <div class="status-card">
                        <div class="label">Authorization</div>
                        <div class="value neutral" id="authorization">Waiting</div>
                    </div>
                </div>
            </section>
        </div>

        <section class="panel" style="margin-top: 20px;">
            <h2>Recent Activity</h2>

            <table>
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Plate</th>
                        <th>Confidence</th>
                        <th>Status</th>
                    </tr>
                </thead>

                <tbody id="history">
                    <tr>
                        <td colspan="4">No detections yet.</td>
                    </tr>
                </tbody>
            </table>
        </section>
    </main>

    <script>
        async function updateDashboard() {
            const response = await fetch("/status");
            const data = await response.json();

            document.getElementById("gate-status").textContent =
                data.gate_status;

            document.getElementById("last-plate").textContent =
                data.last_plate;

            document.getElementById("confidence").textContent =
                data.confidence + "%";

            const authElement =
                document.getElementById("authorization");

            if (data.authorized === true) {
                authElement.textContent = "Authorized";
                authElement.className = "value authorized";
            } else if (data.authorized === false) {
                authElement.textContent = "Unauthorized";
                authElement.className = "value unauthorized";
            } else {
                authElement.textContent = "Waiting";
                authElement.className = "value neutral";
            }

            const historyBody = document.getElementById("history");

            if (data.history.length === 0) {
                historyBody.innerHTML =
                    '<tr><td colspan="4">No detections yet.</td></tr>';
                return;
            }

            historyBody.innerHTML = data.history.map(item => `
                <tr>
                    <td>${item.time}</td>
                    <td>${item.plate}</td>
                    <td>${item.confidence}%</td>
                    <td>${item.authorized ? "Authorized" : "Unauthorized"}</td>
                </tr>
            `).join("");
        }

        setInterval(updateDashboard, 1000);
        updateDashboard();
    </script>
</body>
</html>
"""


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/status")
def status():
    return jsonify({
        **system_state,
        "history": detection_history[-10:][::-1],
    })


@app.route("/test/authorized")
def test_authorized():
    system_state["last_plate"] = "8HRX739"
    system_state["confidence"] = 97.4
    system_state["authorized"] = True

    detection_history.append({
        "time": datetime.now().strftime("%H:%M:%S"),
        "plate": "8HRX739",
        "confidence": 97.4,
        "authorized": True,
    })

    return jsonify({"success": True})


@app.route("/test/unauthorized")
def test_unauthorized():
    system_state["last_plate"] = "ABC1234"
    system_state["confidence"] = 91.8
    system_state["authorized"] = False

    detection_history.append({
        "time": datetime.now().strftime("%H:%M:%S"),
        "plate": "ABC1234",
        "confidence": 91.8,
        "authorized": False,
    })

    return jsonify({"success": True})


if __name__ == "__main__":
    camera_thread = threading.Thread(
        target=camera_loop,
        daemon=True,
    )
    camera_thread.start()

    app.run(
        host="0.0.0.0",
        port=5000,
        threaded=True,
        debug=False,
    )
