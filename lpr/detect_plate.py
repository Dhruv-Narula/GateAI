from pathlib import Path
import re

import cv2
import pytesseract


IMAGE_NAME = "tesla.jpg"

BASE_DIR = Path.home() / "GateAI"
IMAGE_PATH = BASE_DIR / "images" / "test" / IMAGE_NAME
OUTPUT_DIR = BASE_DIR / "images" / "test" / "results"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_plate_text(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


image = cv2.imread(str(IMAGE_PATH))

if image is None:
    raise FileNotFoundError(f"Could not open image: {IMAGE_PATH}")

# Resize large images for faster processing on the Pi 3.
height, width = image.shape[:2]

if width > 1280:
    scale = 1280 / width
    image = cv2.resize(
        image,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_AREA,
    )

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

    if 1.2 <= aspect_ratio <= 5.0 and area > 1000:
        candidates.append((x, y, w, h))

print(f"Found {len(candidates)} possible plate regions.")

best_text = ""
best_crop = None

for index, (x, y, w, h) in enumerate(candidates):
    # Extra horizontal padding prevents the final plate characters
    # from being cut off.
    padding_left = 40
    padding_right = 240
    padding_top = 15
    padding_bottom = 15

    x1 = max(0, x - padding_left)
    y1 = max(0, y - padding_top)
    x2 = min(image.shape[1], x + w + padding_right)
    y2 = min(image.shape[0], y + h + padding_bottom)

    crop = image[y1:y2, x1:x2]

    if crop.size == 0:
        continue

    cv2.imwrite(
        str(OUTPUT_DIR / f"candidate_{index}_full.jpg"),
        crop,
    )

    crop_h, crop_w = crop.shape[:2]

    # Keep only the center band where the large plate number appears.
    text_y1 = int(crop_h * 0.32)
    text_y2 = int(crop_h * 0.82)
    text_x1 = int(crop_w * 0.03)
    text_x2 = int(crop_w * 0.97)

    plate_text = crop[
        text_y1:text_y2,
        text_x1:text_x2,
    ]

    if plate_text.size == 0:
        continue

    cv2.imwrite(
        str(OUTPUT_DIR / f"candidate_{index}_text.jpg"),
        plate_text,
    )

    crop_gray = cv2.cvtColor(
        plate_text,
        cv2.COLOR_BGR2GRAY,
    )

    crop_gray = cv2.resize(
        crop_gray,
        None,
        fx=4,
        fy=4,
        interpolation=cv2.INTER_CUBIC,
    )

    crop_gray = cv2.GaussianBlur(
        crop_gray,
        (3, 3),
        0,
    )

    _, threshold = cv2.threshold(
        crop_gray,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )

    cv2.imwrite(
        str(OUTPUT_DIR / f"candidate_{index}_threshold.jpg"),
        threshold,
    )

    config = (
        "--psm 7 "
        "-c tessedit_char_whitelist="
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    )

    raw_text = pytesseract.image_to_string(
        threshold,
        config=config,
    )

    cleaned_text = clean_plate_text(raw_text)

    print(
        f"Candidate {index}: "
        f"{cleaned_text or 'nothing detected'}"
    )

    # California passenger plates normally have 7 characters,
    # but allow nearby lengths while testing.
    if 4 <= len(cleaned_text) <= 10:
        if len(cleaned_text) > len(best_text):
            best_text = cleaned_text
            best_crop = crop

if best_crop is not None:
    cv2.imwrite(
        str(OUTPUT_DIR / "best_plate.jpg"),
        best_crop,
    )

print()
print(
    "Best detected plate:",
    best_text or "No reliable plate found",
)

print(
    "Candidate images saved in:",
    OUTPUT_DIR,
)
