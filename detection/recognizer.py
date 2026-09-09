from pathlib import Path
import logging
import re

import cv2
import numpy as np

from fast_plate_ocr import LicensePlateRecognizer

from detection.plate_detector import PlateDetector


logger = logging.getLogger(__name__)


class PlateRecognizer:
    def __init__(self):
        logger.info(
            "Loading license plate OCR model..."
        )

        self.recognizer = LicensePlateRecognizer(
            "cct-xs-v2-global-model",
            device="cpu",
        )

        logger.info(
            "License plate OCR model loaded."
        )

        base_dir = (
            Path(__file__)
            .resolve()
            .parent
            .parent
        )

        model_path = (
            base_dir
            / "models"
            / "license_plate_yolov8.onnx"
        )

        self.plate_detector = PlateDetector(
            model_path=model_path,
        )

    @staticmethod
    def clean_plate(
        text: str,
    ) -> str:
        return re.sub(
            r"[^A-Z0-9]",
            "",
            text.upper(),
        )

    @staticmethod
    def average_confidence(
        char_probs,
    ) -> float:
        if char_probs is None:
            return 0.0

        probabilities = [
            float(value)
            for value in char_probs
        ]

        if not probabilities:
            return 0.0

        return (
            sum(probabilities)
            / len(probabilities)
        )

    @staticmethod
    def _is_dark_image(
        image,
    ) -> bool:
        if (
            image is None
            or image.size == 0
        ):
            return False

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY,
        )

        brightness = float(
            np.mean(gray)
        )

        return brightness < 110.0

    @staticmethod
    def _plate_brightness(
        image,
    ) -> float:
        if (
            image is None
            or image.size == 0
        ):
            return 0.0

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY,
        )

        return float(
            np.mean(gray)
        )

    @staticmethod
    def _build_ocr_variants(
        plate_crop,
        night_mode: bool,
    ):
        variants = [
            (
                "original",
                plate_crop,
            )
        ]

        gray = cv2.cvtColor(
            plate_crop,
            cv2.COLOR_BGR2GRAY,
        )

        gray_bgr = cv2.cvtColor(
            gray,
            cv2.COLOR_GRAY2BGR,
        )

        variants.append(
            (
                "grayscale",
                gray_bgr,
            )
        )

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8),
        )

        enhanced_gray = clahe.apply(
            gray
        )

        enhanced = cv2.cvtColor(
            enhanced_gray,
            cv2.COLOR_GRAY2BGR,
        )

        variants.append(
            (
                "clahe",
                enhanced,
            )
        )

        _, threshold = cv2.threshold(
            enhanced_gray,
            0,
            255,
            cv2.THRESH_BINARY
            + cv2.THRESH_OTSU,
        )

        threshold_bgr = cv2.cvtColor(
            threshold,
            cv2.COLOR_GRAY2BGR,
        )

        variants.append(
            (
                "otsu-threshold",
                threshold_bgr,
            )
        )

        inverted = cv2.bitwise_not(
            threshold
        )

        inverted_bgr = cv2.cvtColor(
            inverted,
            cv2.COLOR_GRAY2BGR,
        )

        variants.append(
            (
                "otsu-inverted",
                inverted_bgr,
            )
        )

        adaptive = cv2.adaptiveThreshold(
            enhanced_gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            7,
        )

        adaptive_bgr = cv2.cvtColor(
            adaptive,
            cv2.COLOR_GRAY2BGR,
        )

        variants.append(
            (
                "adaptive-threshold",
                adaptive_bgr,
            )
        )

        brightness = float(
            np.mean(gray)
        )

        if brightness > 180:
            darker = cv2.convertScaleAbs(
                plate_crop,
                alpha=0.55,
                beta=-25,
            )

            variants.append(
                (
                    "overexposure-darkened",
                    darker,
                )
            )

            extra_dark = cv2.convertScaleAbs(
                plate_crop,
                alpha=0.40,
                beta=-35,
            )

            variants.append(
                (
                    "overexposure-extra-dark",
                    extra_dark,
                )
            )

        elif brightness < 70:
            brighter = cv2.convertScaleAbs(
                plate_crop,
                alpha=1.35,
                beta=20,
            )

            variants.append(
                (
                    "low-light-brightened",
                    brighter,
                )
            )

        if night_mode:
            darker = cv2.convertScaleAbs(
                plate_crop,
                alpha=0.70,
                beta=-15,
            )

            variants.append(
                (
                    "night-darkened",
                    darker,
                )
            )

            normalized = cv2.normalize(
                gray,
                None,
                0,
                255,
                cv2.NORM_MINMAX,
            )

            normalized = cv2.cvtColor(
                normalized,
                cv2.COLOR_GRAY2BGR,
            )

            variants.append(
                (
                    "night-normalized",
                    normalized,
                )
            )

        return variants

    def _run_ocr(
        self,
        image,
        variant_name: str,
    ):
        try:
            prediction = (
                self.recognizer.run_one(
                    image,
                    return_confidence=True,
                )
            )

        except Exception:
            logger.exception(
                "Plate OCR error (%s)",
                variant_name,
            )

            return None

        plate = self.clean_plate(
            prediction.plate
        )

        confidence = (
            self.average_confidence(
                prediction.char_probs
            )
        )

        if not plate:
            return None

        logger.debug(
            "OCR variant %s: %s %.3f",
            variant_name,
            plate,
            confidence,
        )

        return {
            "plate": plate,
            "confidence": confidence,
            "variant": variant_name,
        }

    def recognize(
        self,
        image,
    ):
        if image is None:
            return None

        detection = (
            self.plate_detector.detect(
                image
            )
        )

        if detection is None:
            logger.debug(
                "YOLO: no license plate detected."
            )

            return None

        plate_crop = detection["crop"]

        if (
            plate_crop is None
            or plate_crop.size == 0
        ):
            return None

        night_mode = (
            self._is_dark_image(
                image
            )
        )

        variants = (
            self._build_ocr_variants(
                plate_crop,
                night_mode,
            )
        )

        best_result = None

        for (
            variant_name,
            variant_image,
        ) in variants:
            result = self._run_ocr(
                variant_image,
                variant_name,
            )

            if result is None:
                continue

            if best_result is None:
                best_result = result
                continue

            current_normal_length = (
                len(result["plate"])
                == 7
            )

            best_normal_length = (
                len(
                    best_result["plate"]
                )
                == 7
            )

            if (
                current_normal_length
                and not best_normal_length
            ):
                best_result = result

            elif (
                current_normal_length
                == best_normal_length
                and result["confidence"]
                > best_result["confidence"]
            ):
                best_result = result

        if best_result is None:
            logger.debug(
                "Plate detected, but OCR "
                "returned no usable result."
            )

            return None

        plate = best_result["plate"]

        confidence = (
            best_result["confidence"]
        )

        logger.info(
            "YOLO plate: %s "
            "(OCR %.3f, variant %s, "
            "detector %.3f, night=%s)",
            plate,
            confidence,
            best_result["variant"],
            detection["confidence"],
            night_mode,
        )

        return {
            "plate": plate,
            "confidence": confidence,
            "plate_crop": plate_crop,
            "text_crop": plate_crop,
            "box": detection["box"],
            "detector_confidence":
                detection["confidence"],
            "ocr_variant":
                best_result["variant"],
            "night_mode":
                night_mode,
        }
