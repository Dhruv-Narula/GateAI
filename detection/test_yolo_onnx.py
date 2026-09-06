from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "license_plate_yolov8.onnx"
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

INPUT_SIZE = 640
CONFIDENCE_THRESHOLD = 0.25
NMS_THRESHOLD = 0.45


def prepare_image(image):
    original_height, original_width = image.shape[:2]

    scale = min(
        INPUT_SIZE / original_width,
        INPUT_SIZE / original_height,
    )

    new_width = int(original_width * scale)
    new_height = int(original_height * scale)

    resized = cv2.resize(
        image,
        (new_width, new_height),
        interpolation=cv2.INTER_LINEAR,
    )

    canvas = np.full(
        (INPUT_SIZE, INPUT_SIZE, 3),
        114,
        dtype=np.uint8,
    )

    x_offset = (INPUT_SIZE - new_width) // 2
    y_offset = (INPUT_SIZE - new_height) // 2

    canvas[
        y_offset:y_offset + new_height,
        x_offset:x_offset + new_width,
    ] = resized

    rgb = cv2.cvtColor(
        canvas,
        cv2.COLOR_BGR2RGB,
    )

    blob = rgb.astype(np.float32) / 255.0

    blob = np.transpose(
        blob,
        (2, 0, 1),
    )

    blob = np.expand_dims(
        blob,
        axis=0,
    )

    return (
        blob,
        scale,
        x_offset,
        y_offset,
    )


def main():
    print("Loading ONNX license plate detector...")

    session = ort.InferenceSession(
        str(MODEL_PATH),
        providers=[
            "CPUExecutionProvider",
        ],
    )

    input_name = (
        session.get_inputs()[0].name
    )

    print("Model loaded.")
    print("Input:", input_name)

    image = cv2.imread(
        str(IMAGE_PATH)
    )

    if image is None:
        raise RuntimeError(
            f"Could not read {IMAGE_PATH}"
        )

    print(
        "Image size:",
        image.shape,
    )

    (
        blob,
        scale,
        x_offset,
        y_offset,
    ) = prepare_image(image)

    print("Running ONNX inference...")

    outputs = session.run(
        None,
        {
            input_name: blob,
        },
    )

    prediction = outputs[0]

    print(
        "Raw output shape:",
        prediction.shape,
    )

    # Typical YOLOv8 output:
    # (1, 5, 8400)
    if prediction.ndim == 3:
        prediction = prediction[0]

    if (
        prediction.shape[0]
        < prediction.shape[1]
    ):
        prediction = prediction.T

    boxes = []
    scores = []

    for row in prediction:
        if len(row) < 5:
            continue

        x_center = float(row[0])
        y_center = float(row[1])
        width = float(row[2])
        height = float(row[3])

        class_scores = row[4:]

        confidence = float(
            np.max(class_scores)
        )

        if confidence < CONFIDENCE_THRESHOLD:
            continue

        x1 = (
            x_center
            - width / 2
            - x_offset
        ) / scale

        y1 = (
            y_center
            - height / 2
            - y_offset
        ) / scale

        x2 = (
            x_center
            + width / 2
            - x_offset
        ) / scale

        y2 = (
            y_center
            + height / 2
            - y_offset
        ) / scale

        x1 = max(0, int(x1))
        y1 = max(0, int(y1))

        x2 = min(
            image.shape[1],
            int(x2),
        )

        y2 = min(
            image.shape[0],
            int(y2),
        )

        box_width = x2 - x1
        box_height = y2 - y1

        if (
            box_width <= 0
            or box_height <= 0
        ):
            continue

        boxes.append(
            [
                x1,
                y1,
                box_width,
                box_height,
            ]
        )

        scores.append(confidence)

    print(
        "Candidates before NMS:",
        len(boxes),
    )

    indices = cv2.dnn.NMSBoxes(
        boxes,
        scores,
        CONFIDENCE_THRESHOLD,
        NMS_THRESHOLD,
    )

    if len(indices) == 0:
        print("No license plates detected.")
        return

    print(
        "Detections:",
        len(indices),
    )

    best_index = max(
        [int(index) for index in indices],
        key=lambda index: scores[index],
    )

    x, y, width, height = boxes[best_index]
    confidence = scores[best_index]

    print(
        f"Best plate: "
        f"confidence={confidence:.3f} "
        f"box=({x}, {y}, "
        f"{x + width}, {y + height})"
    )

    crop = image[
        y:y + height,
        x:x + width,
    ]

    crop_path = (
        BASE_DIR
        / "images"
        / "debug_yolo_plate_1.jpg"
    )

    if crop.size != 0:
        cv2.imwrite(
            str(crop_path),
            crop,
        )

        print(
            "Saved best crop:",
            crop_path,
        )

    cv2.rectangle(
        image,
        (x, y),
        (
            x + width,
            y + height,
        ),
        (0, 255, 0),
        3,
    )

    cv2.putText(
        image,
        f"plate {confidence:.2f}",
        (
            x,
            max(25, y - 10),
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 0),
        2,
    )

    cv2.imwrite(
        str(OUTPUT_PATH),
        image,
    )

    print(
        "Saved result:",
        OUTPUT_PATH,
    )


if __name__ == "__main__":
    main()
