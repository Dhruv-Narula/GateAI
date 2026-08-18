from detection.recognizer import PlateRecognizer
from detection.service import DetectionService


class DetectionPipeline:
    def __init__(
        self,
        recognizer: PlateRecognizer,
        detection_service: DetectionService,
    ):
        self.recognizer = recognizer
        self.detection_service = detection_service

    def recognize_image(self, image) -> dict | None:
        result = self.recognizer.recognize(image)

        if result is None:
            return None

        return {
            **result,
            "confidence": float(result["confidence"]) * 100,
        }

    def process_recognition(
        self,
        recognition: dict,
        source: str = "image",
    ) -> dict:
        saved_detection = (
            self.detection_service.process_plate(
                plate=recognition["plate"],
                confidence=recognition["confidence"],
                source=source,
            )
        )

        return {
            "recognition": recognition,
            "detection": saved_detection,
            "plate_crop": recognition.get("plate_crop"),
            "text_crop": recognition.get("text_crop"),
        }

    def process_image(
        self,
        image,
        source: str = "image",
    ) -> dict | None:
        recognition = self.recognize_image(image)

        if recognition is None:
            return None

        return self.process_recognition(
            recognition,
            source=source,
        )
