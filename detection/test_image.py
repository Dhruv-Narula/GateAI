import sys
from pathlib import Path

import cv2

from detection.recognizer import PlateRecognizer


BASE_DIR = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: python -m detection.test_image <image>"
        )
        return

    supplied = Path(sys.argv[1])

    if supplied.exists():
        image_path = supplied
    else:
        image_path = (
            BASE_DIR
            / "images"
            / "test"
            / supplied
        )

    image = cv2.imread(
        str(image_path)
    )

    if image is None:
        print(
            "Could not read:",
            image_path,
        )
        return

    recognizer = PlateRecognizer()

    result = recognizer.recognize(
        image
    )

    if result is None:
        print("No plate detected.")
        return

    print()
    print(
        "Plate:",
        result["plate"],
    )

    print(
        "Confidence:",
        f"{result['confidence']:.3f}",
    )


if __name__ == "__main__":
    main()
