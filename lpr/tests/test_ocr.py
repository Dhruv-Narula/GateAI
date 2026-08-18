from pathlib import Path

import cv2
import pytesseract

IMAGE_NAME = "tesla.jpg"

image_path = Path.home() / "GateAI" / "images" / "test" / IMAGE_NAME

image = cv2.imread(str(image_path))

if image is None:
    raise FileNotFoundError(f"Could not open image: {image_path}")

gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# Improve contrast for plate characters.
gray = cv2.resize(gray, None, fx=2, fy=2)
gray = cv2.GaussianBlur(gray, (3, 3), 0)
_, threshold = cv2.threshold(
    gray,
    0,
    255,
    cv2.THRESH_BINARY + cv2.THRESH_OTSU,
)

config = "--psm 11 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

text = pytesseract.image_to_string(threshold, config=config)

print("Detected text:")
print(text.strip() or "No text detected")

