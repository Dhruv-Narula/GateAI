
from pathlib import Path
import argparse
import re
import sys

import cv2
from fast_plate_ocr import LicensePlateRecognizer

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(PROJECT_DIR))

from approved_vehicles import (
    load_approved_vehicles,
    get_approved_vehicle,
    normalize_plate,
)

BASE_DIR = Path.home() / "GateAI"
DEFAULT_IMAGE_DIR = BASE_DIR / "images" / "test"
OUTPUT_DIR = DEFAULT_IMAGE_DIR / "results"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_plate(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def resolve_image_path(image_argument: str) -> Path:
    supplied_path = Path(image_argument).expanduser()

    if supplied_path.is_file():
        return supplied_path.resolve()

    test_path = DEFAULT_IMAGE_DIR / image_argument

    if test_path.is_file():
        return test_path.resolve()

    raise FileNotFoundError(
        f"Could not find:\n"
        f"  {supplied_path}\n"
        f"or:\n"
        f"  {test_path}"
    )


def looks_like_plate_closeup(image) -> bool:
    height, width = image.shape[:2]

    if height == 0:
        return False

    aspect_ratio = width / height

    # Close-up plate images are generally wide and not extremely tall.
    return 1.4 <= aspect_ratio <= 3.8


def find_plate_candidates(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 11, 17, 17)
    edges = cv2.Canny(gray, 30, 200)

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

    image_area = image.shape[0] * image.shape[1]

    for contour in contours:
        perimeter = cv2.arcLength(contour, True)

        approximation = cv2.approxPolyDP(
            contour,
            0.02 * perimeter,
            True,
        )

        if len(approximation) != 4:
            continue

        x, y, w, h = cv2.boundingRect(approximation)

        if h == 0:
            continue

        aspect_ratio = w / h
        area = w * h
        area_fraction = area / image_area

        if (
            1.2 <= aspect_ratio <= 5.0
            and area > 1000
            and area_fraction < 0.90
        ):
            candidates.append((x, y, w, h))

    return candidates


def crop_detected_candidate(image, candidate):
    x, y, w, h = candidate

    padding_left = 40
    padding_right = 240
    padding_top = 15
    padding_bottom = 15

    x1 = max(0, x - padding_left)
    y1 = max(0, y - padding_top)
    x2 = min(image.shape[1], x + w + padding_right)
    y2 = min(image.shape[0], y + h + padding_bottom)

    full_crop = image[y1:y2, x1:x2]

    if full_crop.size == 0:
        return None, None

    crop_height, crop_width = full_crop.shape[:2]

    text_crop = full_crop[
        int(crop_height * 0.32):int(crop_height * 0.80),
        int(crop_width * 0.04):int(crop_width * 0.99),
    ]

    if text_crop.size == 0:
        return full_crop, None

    return full_crop, text_crop


def crop_closeup_plate(image):
    height, width = image.shape[:2]

    # Remove the top state name and outer plate borders.
    text_crop = image[
        int(height * 0.28):int(height * 0.86),
        int(width * 0.05):int(width * 0.95),
    ]

    if text_crop.size == 0:
        return image, None

    return image.copy(), text_crop


def average_confidence(char_probs) -> float:
    if char_probs is None:
        return 0.0

    probabilities = [
        float(value)
        for value in char_probs
    ]

    if not probabilities:
        return 0.0

    return sum(probabilities) / len(probabilities)

approved_vehicles = load_approved_vehicles()

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Detect and read a license plate."
    )

    parser.add_argument(
        "image",
        help=(
            "Filename inside ~/GateAI/images/test "
            "or a complete image path."
        ),
    )

    args = parser.parse_args()

    try:
        image_path = resolve_image_path(args.image)
    except FileNotFoundError as error:
        print(error)
        return 1

    image = cv2.imread(str(image_path))

    if image is None:
        print(f"OpenCV could not read: {image_path}")
        return 1

    original_height, original_width = image.shape[:2]

    print("Image:", image_path.name)
    print(
        "Original size:",
        f"{original_width}x{original_height}",
    )

    # Reduce processing load on the Raspberry Pi.
    if original_width > 1280:
        scale = 1280 / original_width

        image = cv2.resize(
            image,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_AREA,
        )

    print("Loading OCR model...")

    recognizer = LicensePlateRecognizer(
        "cct-xs-v2-global-model",
        device="cpu",
    )

    candidates = find_plate_candidates(image)

    closeup_mode = (
        not candidates
        and looks_like_plate_closeup(image)
    )

    if closeup_mode:
        print(
            "No separate plate rectangle found, "
            "but the image looks like a plate close-up."
        )

        full_crop, text_crop = crop_closeup_plate(image)

        candidate_crops = [
            (full_crop, text_crop, "closeup")
        ]
    else:
        print(
            f"Found {len(candidates)} possible plate regions."
        )

        if not candidates:
            print("No plate-like region found.")
            return 2

        candidate_crops = []

        for index, candidate in enumerate(candidates):
            full_crop, text_crop = crop_detected_candidate(
                image,
                candidate,
            )

            candidate_crops.append(
                (full_crop, text_crop, str(index))
            )

    image_stem = image_path.stem

    best_plate = ""
    best_confidence = 0.0
    best_full_crop = None
    best_text_crop = None

    for full_crop, text_crop, label in candidate_crops:
        if full_crop is None or text_crop is None:
            continue

        full_output = (
            OUTPUT_DIR
            / f"{image_stem}_{label}_full.jpg"
        )

        text_output = (
            OUTPUT_DIR
            / f"{image_stem}_{label}_text.jpg"
        )

        cv2.imwrite(str(full_output), full_crop)
        cv2.imwrite(str(text_output), text_crop)

        try:
            prediction = recognizer.run_one(
                text_crop,
                return_confidence=True,
            )
        except Exception as error:
            print(
                f"Candidate {label}: OCR error: {error}"
            )
            continue

        plate = clean_plate(prediction.plate)

        vehicle = get_approved_vehicle(plate, approved_vehicles)
        if vehicle:
            print (f"✅ APPROVED: {vehicle['name']} ({vehicle['plate']})")
	    # open-gate()
        else:
            print (f"⛔  UNAUTHORIZED:{plate}")

        confidence = average_confidence(
            prediction.char_probs
        )

        if plate:
            print(
                f"Candidate {label}: "
                f"{plate} "
                f"(confidence {confidence:.3f})"
            )
        else:
            print(
                f"Candidate {label}: nothing detected"
            )

        is_better = confidence > best_confidence

        # Prefer a normal seven-character result.
        if len(plate) == 7 and len(best_plate) != 7:
            is_better = True
        elif len(plate) != 7 and len(best_plate) == 7:
            is_better = False

        if plate and is_better:
            best_plate = plate
            best_confidence = confidence
            best_full_crop = full_crop
            best_text_crop = text_crop

    print()

    if not best_plate:
        print("No readable license plate found.")
        return 3

    cv2.imwrite(
        str(
            OUTPUT_DIR
            / f"{image_stem}_best_plate.jpg"
        ),
        best_full_crop,
    )

    cv2.imwrite(
        str(
            OUTPUT_DIR
            / f"{image_stem}_best_text.jpg"
        ),
        best_text_crop,
    )

    print("Detected plate:", best_plate)
    print(
        "Average confidence:",
        f"{best_confidence:.3f}",
    )
    print("Results saved in:", OUTPUT_DIR)

    return 0


if __name__ == "__main__":
    sys.exit(main())
