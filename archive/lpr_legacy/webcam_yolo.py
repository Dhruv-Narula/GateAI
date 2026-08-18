from pathlib import Path
import re
import sys
import time

import cv2
from fast_alpr import ALPR


PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from approved_vehicles import (
    get_approved_vehicle,
    load_approved_vehicles,
)

REQUIRED_MATCHES = 2
plate_match_counts = {}
# ---------------------------------------------------------
# Paths
# ---------------------------------------------------------

BASE_DIR = Path.home() / "GateAI"
OUTPUT_DIR = BASE_DIR / "images" / "webcam_results"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Camera settings
# ---------------------------------------------------------

CAMERA_INDEX = 0
CAMERA_WIDTH = 1920
CAMERA_HEIGHT = 1080
CAMERA_FPS = 30

CAMERA_WARMUP_SECONDS = 3

# A Pi 3 should not run detection on every frame.
PROCESS_INTERVAL_SECONDS = 2.0

PLATE_COOLDOWN_SECONDS = 10

MINIMUM_OCR_CONFIDENCE = 0.0


# ---------------------------------------------------------
# Model settings
# ---------------------------------------------------------

# 256 is the fastest available detector model.
# Later, try the 384 model if the Pi can handle it.
DETECTOR_MODEL = (
    "yolo-v9-t-256-license-plate-end2end"
)

OCR_MODEL = "cct-xs-v2-global-model"


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def clean_plate(text: str) -> str:
    """Keep only uppercase letters and numbers."""
    return re.sub(
        r"[^A-Z0-9]",
        "",
        text.upper(),
    )


def get_value(item, name, default=None):
    """
    Read a value from either an object or dictionary.

    FastALPR result objects may differ slightly between
    package versions, so this keeps the code defensive.
    """
    if isinstance(item, dict):
        return item.get(name, default)

    return getattr(item, name, default)


def extract_plate_data(result):
    """
    Extract plate text, OCR confidence, detection confidence,
    and bounding box from one FastALPR result.
    """
    ocr_result = get_value(result, "ocr")

    if ocr_result is None:
        ocr_result = get_value(result, "ocr_result")

    plate_text = ""

    if ocr_result is not None:
        plate_text = (
            get_value(ocr_result, "text", "")
            or get_value(ocr_result, "plate", "")
        )

    if not plate_text:
        plate_text = (
            get_value(result, "text", "")
            or get_value(result, "plate", "")
        )

    ocr_confidence = 0.0

    if ocr_result is not None:
        ocr_confidence = get_value(
            ocr_result,
            "confidence",
            0.0,
        )

    if not ocr_confidence:
        ocr_confidence = get_value(
            result,
            "ocr_confidence",
            0.0,
        )

    detection_confidence = (
        get_value(result, "confidence", 0.0)
        or get_value(
            result,
            "detection_confidence",
            0.0,
        )
    )

    box = (
        get_value(result, "bounding_box")
        or get_value(result, "box")
        or get_value(result, "bbox")
    )

    plate = clean_plate(str(plate_text))

    try:
        ocr_confidence = float(ocr_confidence)
    except (TypeError, ValueError):
        ocr_confidence = 0.0

    try:
        detection_confidence = float(
            detection_confidence
        )
    except (TypeError, ValueError):
        detection_confidence = 0.0

    return (
        plate,
        ocr_confidence,
        detection_confidence,
        box,
    )


def normalize_box(box, frame):
    """
    Convert a returned bounding box into x1, y1, x2, y2.

    Returns None if the result format is unknown.
    """
    if box is None:
        return None

    if isinstance(box, dict):
        x1 = box.get("x1")
        y1 = box.get("y1")
        x2 = box.get("x2")
        y2 = box.get("y2")

        if None not in (x1, y1, x2, y2):
            values = (x1, y1, x2, y2)
        else:
            x = box.get("x")
            y = box.get("y")
            width = box.get("width")
            height = box.get("height")

            if None in (x, y, width, height):
                return None

            values = (
                x,
                y,
                x + width,
                y + height,
            )

    elif hasattr(box, "x1"):
        values = (
            box.x1,
            box.y1,
            box.x2,
            box.y2,
        )

    elif isinstance(box, (list, tuple)):
        if len(box) != 4:
            return None

        values = tuple(box)

    else:
        return None

    try:
        x1, y1, x2, y2 = [
            int(float(value))
            for value in values
        ]
    except (TypeError, ValueError):
        return None

    frame_height, frame_width = frame.shape[:2]

    x1 = max(0, min(x1, frame_width))
    x2 = max(0, min(x2, frame_width))
    y1 = max(0, min(y1, frame_height))
    y2 = max(0, min(y2, frame_height))

    if x2 <= x1 or y2 <= y1:
        return None

    return x1, y1, x2, y2


def save_detection(
    frame,
    plate,
    bounding_box,
):
    """Save the frame and detected plate crop."""
    timestamp = time.strftime(
        "%Y%m%d_%H%M%S"
    )

    frame_path = (
        OUTPUT_DIR
        / f"{timestamp}_{plate}_frame.jpg"
    )

    cv2.imwrite(
        str(frame_path),
        frame,
    )

    normalized_box = normalize_box(
        bounding_box,
        frame,
    )

    if normalized_box is None:
        return

    x1, y1, x2, y2 = normalized_box

    plate_crop = frame[
        y1:y2,
        x1:x2,
    ]

    if plate_crop.size == 0:
        return

    crop_path = (
        OUTPUT_DIR
        / f"{timestamp}_{plate}_crop.jpg"
    )

    cv2.imwrite(
        str(crop_path),
        plate_crop,
    )


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

def main() -> int:
    print("Opening Logitech C920...")

    camera = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_V4L2,
    )

    if not camera.isOpened():
        print("Could not open webcam.")
        return 1

    camera.set(
        cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*"MJPG"),
    )

    camera.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        CAMERA_WIDTH,
    )

    camera.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        CAMERA_HEIGHT,
    )

    camera.set(
        cv2.CAP_PROP_FPS,
        CAMERA_FPS,
    )

    actual_width = int(
        camera.get(
            cv2.CAP_PROP_FRAME_WIDTH
        )
    )

    actual_height = int(
        camera.get(
            cv2.CAP_PROP_FRAME_HEIGHT
        )
    )

    print(
        "Camera resolution:",
        f"{actual_width}x{actual_height}",
    )

    print(
        f"Warming up for "
        f"{CAMERA_WARMUP_SECONDS} seconds..."
    )

    warmup_start = time.time()

    while (
        time.time() - warmup_start
        < CAMERA_WARMUP_SECONDS
    ):
        success, _ = camera.read()

        if not success:
            camera.release()
            print("Camera warmup failed.")
            return 1

    print("Loading AI plate detector and OCR...")

    alpr = ALPR(
        detector_model=DETECTOR_MODEL,
        ocr_model=OCR_MODEL,
    )

    print("Models loaded.")
    print()
    print("GateAI AI detection is running.")
    print("Hold a license plate anywhere in the frame.")
    print("Press Ctrl+C to stop.")
    print()

    last_process_time = 0.0
    last_seen_times = {}

    try:
        while True:
            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame.")
                time.sleep(0.2)
                continue

            current_time = time.time()

            if (
                current_time - last_process_time
                < PROCESS_INTERVAL_SECONDS
            ):
                continue

            last_process_time = current_time

            try:
                results = alpr.predict(frame)
            except Exception as error:
                print("ALPR error:", error)
                continue

            if not results:
                print("No license plate detected.")
                continue

            for result in results:
                (
                    plate,
                    ocr_confidence,
                    detection_confidence,
                    bounding_box,
                ) = extract_plate_data(result)

                if not plate:
                    print(
                        "Plate detected, but OCR "
                        "could not read it."
                    )
                    continue

                print(
                    f"Candidate: {plate} | "
                    f"OCR {ocr_confidence:.3f} | "
                    f"Detector "
                    f"{detection_confidence:.3f}"
                )

                if not 4 <= len(plate) <= 8:
                    print(
                        "Ignored: unlikely plate length."
                    )
                    continue

                plate_match_counts[plate] = plate_match_counts.get(plate, 0) + 1

                print(
                    f"Match count for {plate}: "
                    f"{plate_match_counts[plate]}/{REQUIRED_MATCHES}"
                )

                if plate_match_counts[plate] < REQUIRED_MATCHES:
                    continue

                previous_time = last_seen_times.get(
                    plate,
                    0.0,
                )

                if (
                    current_time - previous_time
                    < PLATE_COOLDOWN_SECONDS
                ):
                    continue

                last_seen_times[plate] = current_time

                try:
                    approved_vehicles = (
                        load_approved_vehicles()
                    )
                except Exception as error:
                    print(
                        "Could not load approved vehicles:",
                        error,
                    )
                    continue

                vehicle = get_approved_vehicle(
                    plate,
                    approved_vehicles,
                )

                print(
                    "----------------------------------------"
                )

                print(
                    f"Detected plate: {plate}"
                )

                print(
                    "OCR confidence:",
                    f"{ocr_confidence:.3f}",
                )

                print(
                    "Detector confidence:",
                    f"{detection_confidence:.3f}",
                )

                if vehicle:
                    print(
                        "✅ APPROVED:",
                        f"{vehicle['name']} "
                        f"({vehicle['plate']})",
                    )

                    plate_match_counts[plate] = 0

                    # Do not connect the relay yet.
                    #
                    # open_gate()

                else:
                    print(
                        f"⛔ UNAUTHORIZED: {plate}"
                    )

                    plate_match_counts[plate] = 0

                save_detection(
                    frame,
                    plate,
                    bounding_box,
                )

                print(
                    "Saved detection in:",
                    OUTPUT_DIR,
                )

                print(
                    "----------------------------------------"
                )
                print()

    except KeyboardInterrupt:
        print()
        print("Stopping GateAI...")

    finally:
        camera.release()

    print("Webcam released.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
