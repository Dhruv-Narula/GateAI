import cv2
from flask import Flask, Response

app = Flask(__name__)

camera = cv2.VideoCapture(0)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
camera.set(cv2.CAP_PROP_FPS, 15)


def generate_frames():
    while True:
        success, frame = camera.read()

        if not success:
            print("Failed to read webcam frame.")
            break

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
    <!doctype html>
    <html>
      <head>
        <title>GateAI Webcam</title>
        <style>
          body {
            margin: 0;
            background: #111;
            color: white;
            font-family: Arial, sans-serif;
            text-align: center;
          }

          img {
            width: min(95vw, 1280px);
            margin-top: 20px;
            border-radius: 12px;
          }
        </style>
      </head>
      <body>
        <h1>GateAI Live Camera</h1>
        <img src="/video_feed">
      </body>
    </html>
    """


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


if __name__ == "__main__":
    try:
        app.run(host="0.0.0.0", port=5000, threaded=True)
    finally:
        camera.release()
