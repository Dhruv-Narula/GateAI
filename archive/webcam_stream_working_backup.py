from flask import Flask, Response, jsonify
import cv2
import threading
import time
from fast_alpr import ALPR

app = Flask(__name__)

# FastALPR models
alpr = ALPR(
    detector_model="yolo-v9-t-384-license-plate-end2end",
    ocr_model="cct-xs-v2-global-model",
)

camera = cv2.VideoCapture(0)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
camera.set(cv2.CAP_PROP_FPS, 15)

if not camera.isOpened():
    raise RuntimeError("Could not open webcam")

latest_frame = None
latest_results = []
frame_lock = threading.Lock()


def camera_loop():
    global latest_frame, latest_results

    frame_number = 0

    while True:
        success, frame = camera.read()

        if not success:
            time.sleep(0.1)
            continue

        frame_number += 1

        # The Pi 3 may struggle if ALPR runs on every frame.
        # Process one out of every 5 frames.
        if frame_number % 5 == 0:
            try:
                drawn = alpr.draw_predictions(frame)

                annotated_frame = drawn.image
                results = drawn.results

                with frame_lock:
                    latest_frame = annotated_frame
                    latest_results = [str(result) for result in results]

            except Exception as error:
                print(f"ALPR error: {error}")

                with frame_lock:
                    latest_frame = frame
        else:
            with frame_lock:
                if latest_frame is None:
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
            body {
                margin: 0;
                background: #111;
                color: white;
                font-family: Arial, sans-serif;
                text-align: center;
            }

            h1 {
                margin: 16px;
            }

            img {
                width: min(95vw, 1280px);
                height: auto;
                border-radius: 10px;
            }

            #results {
                margin: 16px auto;
                padding: 12px;
                width: min(90vw, 900px);
                background: #222;
                border-radius: 10px;
                text-align: left;
                white-space: pre-wrap;
            }
        </style>
    </head>

    <body>
        <h1>GateAI Live Camera</h1>

        <img src="/video_feed">

        <div id="results">Waiting for plate detections...</div>

        <script>
            async function updateResults() {
                try {
                    const response = await fetch("/detections");
                    const data = await response.json();

                    document.getElementById("results").textContent =
                        data.results.length
                            ? data.results.join("\\n")
                            : "No plates currently detected.";
                } catch (error) {
                    document.getElementById("results").textContent =
                        "Unable to read detection results.";
                }
            }

            setInterval(updateResults, 1000);
            updateResults();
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


@app.route("/detections")
def detections():
    with frame_lock:
        results = list(latest_results)

    return jsonify({"results": results})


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
