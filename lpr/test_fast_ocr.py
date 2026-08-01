from pathlib import Path
import re

from fast_plate_ocr import LicensePlateRecognizer


BASE_DIR = Path.home() / "GateAI"

IMAGE_FOLDER = (
    BASE_DIR
    / "images"
    / "test"
    / "results"
)

SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
}


def clean_plate(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def find_newest_image(folder: Path) -> Path:
    images = [
        path
        for path in folder.iterdir()
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
        and "_text" in path.stem
    ]

    if not images:
        raise FileNotFoundError(
            f"No plate crop images found in: {folder}"
        )

    return max(
        images,
        key=lambda path: path.stat().st_mtime,
    )


image_path = find_newest_image(IMAGE_FOLDER)

print("Newest plate image:", image_path.name)
print("Loading license-plate OCR model...")

recognizer = LicensePlateRecognizer(
    "cct-xs-v2-global-model",
    device="cpu",
)

prediction = recognizer.run_one(
    str(image_path),
    return_confidence=True,
)

raw_text = prediction.plate
cleaned_text = clean_plate(raw_text)

print()
print("Raw result:", raw_text)
print("Cleaned result:", cleaned_text)

if prediction.char_probs is not None:
    probabilities = list(prediction.char_probs)

    print("Character confidences:", probabilities)

    if probabilities:
        average_confidence = (
            sum(probabilities) / len(probabilities)
        )

        print(
            "Average confidence:",
            round(float(average_confidence), 3),
        )

if cleaned_text:
    print("Detected plate:", cleaned_text)
else:
    print("No readable plate detected.")
