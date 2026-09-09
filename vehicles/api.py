from flask import Blueprint, jsonify, request
from flask_login import current_user

from vehicles.service import VehicleService


def create_vehicle_blueprint(
    vehicle_service: VehicleService,
) -> Blueprint:
    vehicle_bp = Blueprint(
        "vehicle_api",
        __name__,
    )

    @vehicle_bp.get("/api/vehicles")
    def get_vehicles():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error": "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error": "GateAI system access required.",
                }
            ), 403

        return jsonify(
            {
                "vehicles": vehicle_service.get_all(),
            }
        )

    @vehicle_bp.post("/api/vehicles")
    def add_vehicle():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error": "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error": "GateAI system access required.",
                }
            ), 403

        if current_user.role not in {
            "admin",
            "owner",
        }:
            return jsonify(
                {
                    "success": False,
                    "error": "Administrator access required.",
                }
            ), 403

        data = request.get_json(
            silent=True
        ) or {}

        try:
            vehicle = vehicle_service.add(
                data
            )

        except ValueError as error:
            return jsonify(
                {
                    "success": False,
                    "error": str(error),
                }
            ), 400

        return jsonify(
            {
                "success": True,
                "vehicle": vehicle,
            }
        ), 201

    @vehicle_bp.delete(
        "/api/vehicles/<plate>"
    )
    def delete_vehicle(
        plate: str,
    ):
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error": "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error": "GateAI system access required.",
                }
            ), 403

        if current_user.role not in {
            "admin",
            "owner",
        }:
            return jsonify(
                {
                    "success": False,
                    "error": "Administrator access required.",
                }
            ), 403

        deleted = vehicle_service.delete(
            plate
        )

        if not deleted:
            return jsonify(
                {
                    "success": False,
                    "error": "Vehicle not found.",
                }
            ), 404

        return jsonify(
            {
                "success": True,
            }
        )

    return vehicle_bp
