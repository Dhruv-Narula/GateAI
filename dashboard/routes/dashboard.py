import time

from flask import current_app
from flask_login import current_user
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

@dashboard_bp.get("/family")
def family():
    family_members = []
    pending_invites = []

    if (
        current_user.is_authenticated
        and current_user.family_id is not None
    ):
        user_store = current_app.extensions[
            "user_store"
        ]

        invite_store = current_app.extensions[
            "invite_store"
        ]

        family_members = (
            user_store.get_family_members(
                current_user.family_id
            )
        )

        pending_invites = (
            invite_store.get_pending_invites(
                current_user.family_id
            )
        )

        now = time.time()

        for invite in pending_invites:
            seconds_left = max(
                0,
                int(invite["expires_at"] - now),
            )

            hours = seconds_left // 3600
            minutes = (
                seconds_left % 3600
            ) // 60

            invite["expires_in"] = (
                f"{hours}h {minutes}m"
            )

    return render_template(
        "family.html",
        active_page="family",
        family_members=family_members,
        pending_invites=pending_invites,
    )

@dashboard_bp.get("/settings")
def settings():
    return render_template(
        "settings.html",
        active_page="settings",
    )
