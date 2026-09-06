from flask import Blueprint, render_template


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/")
def dashboard():
    return render_template("index.html", active_page="dashboard")


@dashboard_bp.get("/cameras")
def cameras():
    return render_template("cameras.html", active_page="cameras")

@dashboard_bp.get("/recordings")
def recordings():
    return render_template(
        "recordings.html",
        active_page="cameras",
    )

@dashboard_bp.get("/vehicles")
def vehicles():
    return render_template("vehicles.html", active_page="vehicles")


@dashboard_bp.get("/history")
def history():
    return render_template("history.html", active_page="history")


@dashboard_bp.get("/schedules")
def schedules():
    return render_template("schedules.html", active_page="schedules")


@dashboard_bp.get("/settings")
def settings():
    return render_template("settings.html", active_page="settings")
