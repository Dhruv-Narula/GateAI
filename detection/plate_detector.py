from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import logging

logger = logging.getLogger(__name__)

class PlateDetector:
    def __init__(
        self,
        model_path: str | Path,
        input_size: int = 640,
        confidence_threshold: float = 0.25,
        nms_threshold: float = 0.45,
    ):
        self.model_path = Path(model_path)
        self.input_size = input_size
        self.confidence_threshold = confidence_threshold
        self.nms_threshold = nms_threshold

        logger.info("Loading YOLO license plate detector...")

        self.session = ort.InferenceSession(
            str(self.model_path),
            providers=[
                "CPUExecutionProvider",
            ],
        )

        self.input_name = (
            self.session.get_inputs()[0].name
        )

        logger.info("YOLO license plate detector loaded.")

    def _prepare_image(self, image):
        original_height, original_width = (
            image.shape[:2]
        )

        scale = min(
            self.input_size / original_width,
            self.input_size / original_height,
        )

        new_width = int(
            original_width * scale
        )

        new_height = int(
            original_height * scale
        )

        resized = cv2.resize(
            image,
            (new_width, new_height),
            interpolation=cv2.INTER_LINEAR,
        )

        canvas = np.full(
            (
                self.input_size,
                self.input_size,
                3,
            ),
            114,
            dtype=np.uint8,
        )

        x_offset = (
            self.input_size - new_width
        ) // 2

        y_offset = (
            self.input_size - new_height
        ) // 2

        canvas[
            y_offset:y_offset + new_height,
            x_offset:x_offset + new_width,
        ] = resized

        rgb = cv2.cvtColor(
            canvas,
            cv2.COLOR_BGR2RGB,
        )

        blob = (
            rgb.astype(np.float32)
            / 255.0
        )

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

    def detect(self, image):
        if image is None:
            return None

        (
            blob,
            scale,
            x_offset,
            y_offset,
        ) = self._prepare_image(image)

        outputs = self.session.run(
            None,
            {
                self.input_name: blob,
            },
        )

        prediction = outputs[0]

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

            confidence = float(
                np.max(row[4:])
            )

            if (
                confidence
                < self.confidence_threshold
            ):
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

            x1 = max(
                0,
                int(x1),
            )

            y1 = max(
                0,
                int(y1),
            )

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

            scores.append(
                confidence
            )

        if not boxes:
            return None

        indices = cv2.dnn.NMSBoxes(
            boxes,
            scores,
            self.confidence_threshold,
            self.nms_threshold,
        )

        if len(indices) == 0:
            return None

        # We proved this approach works:
        # keep the highest-confidence plate.
        best_index = max(
            [
                int(index)
                for index in indices
            ],
            key=lambda index: scores[index],
        )

        x, y, width, height = (
            boxes[best_index]
        )

        confidence = (
            scores[best_index]
        )

        crop = image[
            y:y + height,
            x:x + width,
        ]

        if crop.size == 0:
            return None

        return {
            "crop": crop,
            "confidence": confidence,
            "box": (
                x,
                y,
                x + width,
                y + height,
            ),
        }

