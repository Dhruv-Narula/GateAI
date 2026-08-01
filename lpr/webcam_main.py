from pathlib import Path
import re
import sys
import time

import cv2
from fast_plate_ocr import LicensePlateRecognizer


# ---------------------------------------------------------
# Project paths and imports
# ---------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from approved_vehicles import (
    load_approved_vehicles,
    get_approved_vehicle,
)


BASE_DIR = Path.home() / "GateAI"
OUTPUT_DIR = BASE_DIR / "images" / "webcam_results"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Webcam settings
# ---------------------------------------------------------

CAMERA_INDEX = 0

CAMERA_WIDTH = 1920
CAMERA_HEIGHT = 1080
CAMERA_FPS = 30

# The Raspberry Pi does not need to OCR every frame.
PROCESS_EVERY_N_FRAMES = 10

# Prevent the same plate from printing continuously.
PLATE_COOLDOWN_SECONDS = 10

# Ignore especially uncertain OCR results.
MINIMUM_CONFIDENCE = 0.45

# Give the C920 time to adjust exposure and white balance.
CAMERA_WARMUP_SECONDS = 3


# ---------------------------------------------------------
# Plate-processing helper functions
# ---------------------------------------------------------

def clean_plate(text: str) -> str:
    """Remove spaces and punctuation from an OCR result."""
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def looks_like_plate_closeup(image) -> bool:
    """
    Determine whether the entire image resembles a close-up
    photograph of a license plate.
    """
    height, width = image.shape[:2]

    if height == 0:
        return False

    aspect_ratio = width / height

    return 1.4 <= aspect_ratio <= 3.8


def find_plate_candidates(image):
    """
    Find rectangular regions that could contain license plates.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    gray = cv2.bilateralFilter(
        gray,
        11,
        17,
        17,
    )

    edges = cv2.Canny(
        gray,
        30,
        200,
    )

    contours, _ = cv2.findContours(
        edges,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE,
    )

    contours = sorted(
        contours,
        key=cv2.contourArea,
        reverse=True,
    )[:200]

    candidates = []

    image_height, image_width = image.shape[:2]
    image_area = image_height * image_width

    for contour in contours:
        perimeter = cv2.arcLength(
            contour,
            True,
        )

        approximation = cv2.approxPolyDP(
            contour,
            0.02 * perimeter,
            True,
        )

        if len(approximation) != 4:
            continue

        x, y, width, height = cv2.boundingRect(
            approximation
        )

        if height == 0:
            continue

        aspect_ratio = width / height
        area = width * height
        area_fraction = area / image_area

        if (
            1.2 <= aspect_ratio <= 5.0
            and area > 1000
            and area_fraction < 0.90
        ):
            candidates.append(
                (x, y, width, height)
            )

    return candidates


def crop_detected_candidate(image, candidate):
    """
    Create a full plate-region crop and a tighter OCR crop.
    """
    x, y, width, height = candidate

    padding_left = 40
    padding_right = 240
    padding_top = 15
    padding_bottom = 15

    x1 = max(
        0,
        x - padding_left,
    )

    y1 = max(
        0,
        y - padding_top,
    )

    x2 = min(
        image.shape[1],
        x + width + padding_right,
    )

    y2 = min(
        image.shape[0],
        y + height + padding_bottom,
    )

    full_crop = image[
        y1:y2,
        x1:x2,
    ]

    if full_crop.size == 0:
        return None, None

    crop_height, crop_width = full_crop.shape[:2]

    text_crop = full_crop[
        int(crop_height * 0.32):
        int(crop_height * 0.80),

        int(crop_width * 0.04):
        int(crop_width * 0.99),
    ]

    if text_crop.size == 0:
        return full_crop, None

    return full_crop, text_crop


def crop_closeup_plate(image):
    """
    Crop the text region when the whole image is a plate close-up.
    """
    height, width = image.shape[:2]

    text_crop = image[
        int(height * 0.28):
        int(height * 0.86),

        int(width * 0.05):
        int(width * 0.95),
    ]

    if text_crop.size == 0:
        return image, None

    return image.copy(), text_crop


def average_confidence(char_probs) -> float:
    """Calculate the mean character confidence returned by OCR."""
    if char_probs is None:
        return 0.0

    probabilities = [
        float(value)
        for value in char_probs
    ]

    if not probabilities:
        return 0.0

    return sum(probabilities) / len(probabilities)


def save_detection_images(
    frame,
    full_crop,
    text_crop,
    plate,
):
    """Save the full webcam frame and plate crops."""
    timestamp = time.strftime(
        "%Y%m%d_%H%M%S"
    )

    safe_plate = plate or "unknown"

    frame_path = (
        OUTPUT_DIR
        / f"{timestamp}_{safe_plate}_frame.jpg"
    )

    full_crop_path = (
        OUTPUT_DIR
        / f"{timestamp}_{safe_plate}_plate.jpg"
    )

    text_crop_path = (
        OUTPUT_DIR
        / f"{timestamp}_{safe_plate}_text.jpg"
    )

    cv2.imwrite(
        str(frame_path),
        frame,
    )

    if full_crop is not None:
        cv2.imwrite(
            str(full_crop_path),
            full_crop,
        )

    if text_crop is not None:
        cv2.imwrite(
            str(text_crop_path),
            text_crop,
        )

    print(
        f"Saved detection images in: {OUTPUT_DIR}"
    )


# ---------------------------------------------------------
# Frame recognition
# ---------------------------------------------------------

def recognize_plate_in_frame(
    image,
    recognizer,
):
    """
    Search one webcam frame for plates.

    Returns:
        plate,
        confidence,
        full_crop,
        text_crop
    """
    original_height, original_width = image.shape[:2]

    processing_image = image

    # Reduce CPU load if the webcam frame is larger than 1280 pixels.
    if original_width > 1280:
        scale = 1280 / original_width

        processing_image = cv2.resize(
            image,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_AREA,
        )

    candidates = find_plate_candidates(
        processing_image
    )

    closeup_mode = (
        not candidates
        and looks_like_plate_closeup(
            processing_image
        )
    )

    if closeup_mode:
        full_crop, text_crop = crop_closeup_plate(
            processing_image
        )

        candidate_crops = [
            (
                full_crop,
                text_crop,
                "closeup",
            )
        ]
    else:
        candidate_crops = []

        for index, candidate in enumerate(candidates):
            full_crop, text_crop = (
                crop_detected_candidate(
                    processing_image,
                    candidate,
                )
            )

            candidate_crops.append(
                (
                    full_crop,
                    text_crop,
                    str(index),
                )
            )

    best_plate = ""
    best_confidence = 0.0
    best_full_crop = None
    best_text_crop = None

    for full_crop, text_crop, label in candidate_crops:
        if full_crop is None or text_crop is None:
            continue

        try:
            prediction = recognizer.run_one(
                text_crop,
                return_confidence=True,
            )
        except Exception as error:
            print(
                f"OCR error for candidate "
                f"{label}: {error}"
            )
            continue

        plate = clean_plate(
            prediction.plate
        )

        confidence = average_confidence(
            prediction.char_probs
        )

        if not plate:
            continue

        is_better = (
            confidence > best_confidence
        )

        # Prefer a normal seven-character result.
        if (
            len(plate) == 7
            and len(best_plate) != 7
        ):
            is_better = True

        elif (
            len(plate) != 7
            and len(best_plate) == 7
        ):
            is_better = False

        if is_better:
            best_plate = plate
            best_confidence = confidence
            best_full_crop = full_crop
            best_text_crop = text_crop

    return (
        best_plate,
        best_confidence,
        best_full_crop,
        best_text_crop,
    )


# ---------------------------------------------------------
# Main webcam loop
# ---------------------------------------------------------

def main() -> int:
    print("Opening Logitech C920...")

    camera = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_V4L2,
    )

    if not camera.isOpened():
        print(
            "Could not open the webcam."
        )
        return 1

    # Use MJPEG so the C920 can provide 1080p efficiently.
    camera.set(
        cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(
            *"MJPG"
        ),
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

    actual_fps = camera.get(
        cv2.CAP_PROP_FPS
    )

    print(
        "Camera resolution:",
        f"{actual_width}x{actual_height}",
    )

    print(
        "Camera FPS:",
        actual_fps,
    )

    print(
        f"Waiting {CAMERA_WARMUP_SECONDS} seconds "
        "for exposure to adjust..."
    )

    warmup_start = time.time()

    while (
        time.time() - warmup_start
        < CAMERA_WARMUP_SECONDS
    ):
        success, _ = camera.read()

        if not success:
            camera.release()

            print(
                "Could not read webcam frames "
                "during warmup."
            )

            return 1

    print("Loading OCR model...")

    recognizer = LicensePlateRecognizer(
        "cct-xs-v2-global-model",
        device="cpu",
    )

    print("OCR model loaded.")
    print()
    print("GateAI webcam recognition is running.")
    print("Press Ctrl+C to stop.")
    print()

    frame_number = 0

    # Store the last time each plate was reported.
    last_seen_times = {}

    try:
        while True:
            success, frame = camera.read()

            if not success:
                print(
                    "Failed to read a webcam frame."
                )
                time.sleep(0.2)
                continue

            frame_number += 1

            # Only OCR selected frames to reduce Pi CPU usage.
            if (
                frame_number
                % PROCESS_EVERY_N_FRAMES
                != 0
            ):
                continue

            (
                plate,
                confidence,
                full_crop,
                text_crop,
            ) = recognize_plate_in_frame(
                frame,
                recognizer,
            )

            if not plate:
                continue

            if confidence < MINIMUM_CONFIDENCE:
                continue

            current_time = time.time()

            last_seen = last_seen_times.get(
                plate,
                0,
            )

            if (
                current_time - last_seen
                < PLATE_COOLDOWN_SECONDS
            ):
                continue

            last_seen_times[plate] = current_time

            # Reload the JSON so changes are recognized
            # without restarting the program.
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
                f"Confidence: {confidence:.3f}"
            )

            if vehicle:
                print(
                    "✅ APPROVED:",
                    f"{vehicle['name']} "
                    f"({vehicle['plate']})",
                )

                # Later, relay control can go here:
                #
                # open_gate()

            else:
                print(
                    f"⛔ UNAUTHORIZED: {plate}"
                )

            save_detection_images(
                frame,
                full_crop,
                text_crop,
                plate,
            )

            print(
                "----------------------------------------"
            )
            print()

    except KeyboardInterrupt:
        print()
        print("Stopping GateAI webcam recognition...")

    finally:
        camera.release()

    print("Webcam released.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
