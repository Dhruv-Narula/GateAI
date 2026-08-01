import cv2
import time
from pathlib import Path

cap = cv2.VideoCapture(0, cv2.CAP_V4L2)

# Use the C920's MJPEG mode for 1080p
cap.set(
    cv2.CAP_PROP_FOURCC,
    cv2.VideoWriter_fourcc(*"MJPG")
)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
cap.set(cv2.CAP_PROP_FPS, 30)

if not cap.isOpened():
    raise RuntimeError("Could not open webcam")

print("Allowing auto exposure to adjust...")

# Discard early frames while exposure and white balance settle
start = time.time()
frame = None

while time.time() - start < 3:
    success, frame = cap.read()

    if not success:
        cap.release()
        raise RuntimeError("Could not read webcam frame")

success, frame = cap.read()
cap.release()

if not success:
    raise RuntimeError("Could not capture final frame")

output = Path("webcam_frame.jpg")

if not cv2.imwrite(str(output), frame):
    raise RuntimeError("Could not save webcam image")

print(f"Saved: {output.resolve()}")
print(f"Resolution: {frame.shape[1]}x{frame.shape[0]}")
