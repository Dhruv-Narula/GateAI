import re

import cv2
from fast_plate_ocr import LicensePlateRecognizer


class PlateRecognizer:
    def __init__(self):
        print("Loading license plate OCR model...")

        self.recognizer = LicensePlateRecognizer(
            "cct-xs-v2-global-model",
            device="cpu",
        )

        print("License plate OCR model loaded.")

    @staticmethod
    def clean_plate(text: str) -> str:
        return re.sub(
            r"[^A-Z0-9]",
            "",
            text.upper(),
        )

    @staticmethod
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

    @staticmethod
    def looks_like_plate_closeup(image) -> bool:
        height, width = image.shape[:2]

        if height == 0:
            return False

        aspect_ratio = width / height

        return 1.4 <= aspect_ratio <= 3.8

    @staticmethod
    def find_plate_candidates(image):
        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY,
        )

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

        image_area = (
            image.shape[0]
            * image.shape[1]
        )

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

            x, y, w, h = cv2.boundingRect(
                approximation
            )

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
                candidates.append(
                    (x, y, w, h)
                )

        return candidates

    @staticmethod
    def crop_detected_candidate(
        image,
        candidate,
    ):
        x, y, w, h = candidate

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
            x + w + padding_right,
        )

        y2 = min(
            image.shape[0],
            y + h + padding_bottom,
        )

        full_crop = image[
            y1:y2,
            x1:x2,
        ]

        if full_crop.size == 0:
            return None, None

        crop_height, crop_width = (
            full_crop.shape[:2]
        )

        text_crop = full_crop[
            int(crop_height * 0.32):
            int(crop_height * 0.80),

            int(crop_width * 0.04):
            int(crop_width * 0.99),
        ]

        if text_crop.size == 0:
            return full_crop, None

        return full_crop, text_crop

    @staticmethod
    def crop_closeup_plate(image):
        height, width = image.shape[:2]

        text_crop = image[
            int(height * 0.28):
            int(height * 0.86),

            int(width * 0.05):
            int(width * 0.95),
        ]

        if text_crop.size == 0:
            return image.copy(), None

        return image.copy(), text_crop

    def recognize(self, image):
        if image is None:
            return None

        original_height, original_width = (
            image.shape[:2]
        )

        if original_width > 1280:
            scale = 1280 / original_width

            image = cv2.resize(
                image,
                None,
                fx=scale,
                fy=scale,
                interpolation=cv2.INTER_AREA,
            )

        candidates = self.find_plate_candidates(
            image
        )

        if (
            not candidates
            and self.looks_like_plate_closeup(
                image
            )
        ):
            full_crop, text_crop = (
                self.crop_closeup_plate(
                    image
                )
            )

            candidate_crops = [
                (
                    full_crop,
                    text_crop,
                )
            ]

        else:
            candidate_crops = []

            for candidate in candidates:
                full_crop, text_crop = (
                    self.crop_detected_candidate(
                        image,
                        candidate,
                    )
                )

                candidate_crops.append(
                    (
                        full_crop,
                        text_crop,
                    )
                )

        best_result = None

        for full_crop, text_crop in candidate_crops:
            if (
                full_crop is None
                or text_crop is None
            ):
                continue

            try:
                prediction = (
                    self.recognizer.run_one(
                        text_crop,
                        return_confidence=True,
                    )
                )

            except Exception as error:
                print(
                    "Plate OCR error:",
                    error,
                )
                continue

            plate = self.clean_plate(
                prediction.plate
            )

            confidence = (
                self.average_confidence(
                    prediction.char_probs
                )
            )

            if not plate:
                continue

            result = {
                "plate": plate,
                "confidence": confidence,
                "plate_crop": full_crop,
                "text_crop": text_crop,
            }

            if best_result is None:
                best_result = result
                continue

            current_is_normal_length = (
                len(plate) == 7
            )

            best_is_normal_length = (
                len(best_result["plate"]) == 7
            )

            if (
                current_is_normal_length
                and not best_is_normal_length
            ):
                best_result = result

            elif (
                current_is_normal_length
                == best_is_normal_length
                and confidence
                > best_result["confidence"]
            ):
                best_result = result

        return best_result
