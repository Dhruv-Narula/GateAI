from flask import jsonify
from pathlib import Path
import json
import re
import os

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

@app.route("/api/latest")
def latest_detection():

    path = "latest_detection.json"

    if not os.path.exists(path):
        return jsonify({
            "status": "waiting"
        })

    with open(path, "r") as f:
        data = json.load(f)

    return jsonify(data)

BASE_DIR = Path(__file__).resolve().parent
VEHICLES_FILE = BASE_DIR / "approved_vehicles.json"

app = Flask(
    __name__,
    template_folder="dashboard/templates",
    static_folder="dashboard/static",
)


def normalize_plate(plate: str) -> str:
    """Convert a plate into uppercase letters and numbers only."""
    return re.sub(r"[^A-Z0-9]", "", plate.upper())


def load_vehicles() -> list[dict]:
    """Load vehicles from approved_vehicles.json."""
    if not VEHICLES_FILE.exists():
        return []

    try:
        with VEHICLES_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        return []

    return data.get("vehicles", [])


def save_vehicles(vehicles: list[dict]) -> None:
    """Save vehicles to approved_vehicles.json."""
    data = {"vehicles": vehicles}

    with VEHICLES_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


@app.route("/")
def dashboard():
    vehicles = load_vehicles()

    enabled_count = sum(
        1 for vehicle in vehicles
        if vehicle.get("enabled", False)
    )

    return render_template(
        "index.html",
        vehicles=vehicles,
        total_vehicles=len(vehicles),
        enabled_vehicles=enabled_count,
    )


@app.route("/vehicles/add", methods=["POST"])
def add_vehicle():
    name = request.form.get("name", "").strip()
    plate = normalize_plate(
        request.form.get("plate", "")
    )

    if not name or not plate:
        return redirect(url_for("dashboard"))

    vehicles = load_vehicles()

    plate_exists = any(
        normalize_plate(vehicle.get("plate", "")) == plate
        for vehicle in vehicles
    )

    if not plate_exists:
        vehicles.append(
            {
                "plate": plate,
                "name": name,
                "enabled": True,
            }
        )

        save_vehicles(vehicles)

    return redirect(url_for("dashboard"))


@app.route("/vehicles/<plate>/toggle", methods=["POST"])
def toggle_vehicle(plate: str):
    normalized_plate = normalize_plate(plate)
    vehicles = load_vehicles()

    for vehicle in vehicles:
        if (
            normalize_plate(vehicle.get("plate", ""))
            == normalized_plate
        ):
            vehicle["enabled"] = not vehicle.get(
                "enabled",
                False,
            )
            break

    save_vehicles(vehicles)

    return redirect(url_for("dashboard"))


@app.route("/vehicles/<plate>/delete", methods=["POST"])
def delete_vehicle(plate: str):
    normalized_plate = normalize_plate(plate)
    vehicles = load_vehicles()

    vehicles = [
        vehicle
        for vehicle in vehicles
        if normalize_plate(
            vehicle.get("plate", "")
        ) != normalized_plate
    ]

    save_vehicles(vehicles)

    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )
