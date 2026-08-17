from flask import Blueprint, jsonify, request

from detection.simulator import DetectionSimulator


def create_detection_blueprint(
    simulator: DetectionSimulator,
) -> Blueprint:
    detection_bp = Blueprint(
        "detection_api",
        __name__,
    )

    @detection_bp.post("/api/simulator/<plate>")
    def simulate_vehicle(plate: str):
        try:
            detection = simulator.simulate_vehicle(
                plate
            )
        except ValueError as error:
            return jsonify(
                {
                    "success": False,
                    "error": str(error),
                }
            ), 404

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    @detection_bp.post("/api/simulator/unknown")
    def simulate_unknown():
        data = request.get_json(
            silent=True
        ) or {}

        detection = simulator.simulate_unknown(
            data.get("plate", "UNKNOWN")
        )

        return jsonify(
            {
                "success": True,
                "detection": detection,
            }
        )

    return detection_bp
