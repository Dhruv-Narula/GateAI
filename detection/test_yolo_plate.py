from pathlib import Path

import cv2
from ultralytics import YOLO


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "license_plate_yolov8n.pt"
)

IMAGE_PATH = (
    BASE_DIR
    / "images"
    / "debug_live_frame.jpg"
)

OUTPUT_PATH = (
    BASE_DIR
    / "images"
    / "debug_yolo_result.jpg"
)


print("Loading license plate detector...")

model = YOLO(str(MODEL_PATH))

print("Model loaded.")
print("Reading:", IMAGE_PATH)

image = cv2.imread(str(IMAGE_PATH))

if image is None:
    raise RuntimeError(
        f"Could not read {IMAGE_PATH}"
    )


print("Running YOLO...")

results = model.predict(
    source=image,
    imgsz=640,
    conf=0.25,
    device="cpu",
    verbose=False,
)


result = results[0]

print(
    "Detections:",
    len(result.boxes),
)


for index, box in enumerate(result.boxes):
    confidence = float(box.conf[0])

    x1, y1, x2, y2 = (
        box.xyxy[0]
        .cpu()
        .numpy()
        .astype(int)
    )

    print(
        f"Plate {index + 1}: "
        f"confidence={confidence:.3f} "
        f"box=({x1}, {y1}, {x2}, {y2})"
    )

    cv2.rectangle(
        image,
        (x1, y1),
        (x2, y2),
        (0, 255, 0),
        3,
    )

    crop = image[
        y1:y2,
        x1:x2,
    ]

    if crop.size != 0:
        crop_path = (
            BASE_DIR
            / "images"
            / f"debug_yolo_plate_{index + 1}.jpg"
        )

        cv2.imwrite(
            str(crop_path),
            crop,
        )

        print(
            "Saved plate crop:",
            crop_path,
        )


cv2.imwrite(
    str(OUTPUT_PATH),
    image,
)

print(
    "Saved detection image:",
    OUTPUT_PATH,
)
