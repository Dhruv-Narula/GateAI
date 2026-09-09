import time

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    url_for,
)
from flask_login import current_user


dashboard_bp = Blueprint(
    "dashboard",
    __name__,
)


def require_family_page():
    if not current_user.is_authenticated:
        return redirect(
            url_for("auth.login")
        )

    if current_user.family_id is None:
        return redirect(
            url_for("auth.no_family")
        )

    return None


def require_admin_page():
    error = require_family_page()

    if error is not None:
        return error

    if current_user.role not in {
        "admin",
        "owner",
    }:
        return redirect(
            url_for("dashboard.dashboard")
        )

    return None


@dashboard_bp.get("/")
def dashboard():
    return render_template(
        "index.html",
        active_page="dashboard",
    )


@dashboard_bp.get("/cameras")
def cameras():
    return render_template(
        "cameras.html",
        active_page="cameras",
    )


@dashboard_bp.get("/recordings")
def recordings():
    return render_template(
        "recordings.html",
        active_page="cameras",
    )


@dashboard_bp.get("/vehicles")
def vehicles():
    return render_template(
        "vehicles.html",
        active_page="vehicles",
    )


@dashboard_bp.get("/history")
def history():
    return render_template(
        "history.html",
        active_page="history",
    )


@dashboard_bp.get("/schedules")
def schedules():
    return render_template(
        "schedules.html",
        active_page="schedules",
    )


@dashboard_bp.get("/family")
def family():
    error = require_family_page()

    if error is not None:
        return error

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
            int(
                invite["expires_at"]
                - now
            ),
        )

        hours = (
            seconds_left // 3600
        )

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
    error = require_admin_page()

    if error is not None:
        return error

    return render_template(
        "settings.html",
        active_page="settings",
    )
