from flask import session

from werkzeug.security import generate_password_hash
from urllib.parse import urljoin, urlparse
from flask import request

from extensions import limiter

from flask import (
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from flask_login import (
    current_user,
    login_user,
    logout_user,
)

from . import auth_bp

def is_safe_url(target):
    ref_url = urlparse(request.host_url)

    test_url = urlparse(
        urljoin(request.host_url, target)
    )

    return (
        test_url.scheme in ("http", "https")
        and ref_url.netloc == test_url.netloc
    )

@auth_bp.route(
    "/login",
    methods=["GET", "POST"],
)

@limiter.limit(
    "5 per minute",
    methods=["POST"],
)
def login():
    error = None

    if request.method == "POST":
        username = request.form.get(
            "username",
            "",
        )

        password = request.form.get(
            "password",
            "",
        )

        user_store = (
            current_app.extensions[
                "user_store"
            ]
        )

        user = (
            user_store.verify_password(
                username,
                password,
            )
        )

        if user is None:
            error = (
                "Invalid username or password."
            )
        else:
            login_user(
                user,
                remember=True,
            )

            next_page = request.args.get("next")

            if next_page and is_safe_url(next_page):
                return redirect(next_page)

            return redirect(url_for("dashboard.dashboard"))

    return render_template(
        "login.html",
        error=error,
    )

@auth_bp.route(
    "/forgot-password",
    methods=["GET", "POST"],
)

@limiter.limit(
    "5 per minute",
    methods=["POST"],
)
def forgot_password():
    message = None
    error = None

    if request.method == "POST":
        email = request.form.get(
            "email",
            "",
        ).strip().lower()

        user_store = (
            current_app.extensions[
                "user_store"
            ]
        )

        reset_store = (
            current_app.extensions[
                "password_reset_store"
            ]
        )

        email_service = (
            current_app.extensions[
                "email_service"
            ]
        )

        user = user_store.get_user_by_email(
            email
        )

        message = (
            "If an account exists for that email, "
            "a reset code has been sent."
        )

        if user is not None:
            code = reset_store.create_code(
                username=user.username,
                email=email,
                expires_minutes=10,
            )

            try:
                email_service.send_password_reset_code(
                    email=email,
                    code=code,
                    expires_minutes=10,
                )

                session[
                    "password_reset_email"
                ] = email

                return redirect(
                    url_for(
                        "auth.verify_reset_code"
                    )
                )

            except Exception:
                current_app.logger.exception(
                    "Password reset email failed"
                )

                error = (
                    "Unable to send reset email "
                    "right now."
                )

    return render_template(
        "forgot_password.html",
        message=message,
        error=error,
    )

@auth_bp.route(
    "/verify-reset-code",
    methods=["GET", "POST"],
)

@limiter.limit(
    "10 per minute",
    methods=["POST"],
)
def verify_reset_code():
    error = None

    email = session.get(
        "password_reset_email"
    )

    if not email:
        return redirect(
            url_for(
                "auth.forgot_password"
            )
        )

    if request.method == "POST":
        code = request.form.get(
            "code",
            "",
        ).strip()

        reset_store = (
            current_app.extensions[
                "password_reset_store"
            ]
        )

        username = reset_store.verify_code(
            email=email,
            code=code,
        )

        if username is None:
            error = (
                "Invalid or expired reset code."
            )
        else:
            session[
                "password_reset_username"
            ] = username

            session[
                "password_reset_verified"
            ] = True

            return redirect(
                url_for(
                    "auth.reset_password"
                )
            )

    return render_template(
        "verify_reset_code.html",
        email=email,
        error=error,
    )

@auth_bp.route(
    "/reset-password",
    methods=["GET", "POST"],
)

@auth_bp.post(
    "/resend-reset-code"
)
@limiter.limit(
    "3 per minute",
    methods=["POST"],
)
def resend_reset_code():
    email = session.get(
        "password_reset_email"
    )

    if not email:
        return redirect(
            url_for(
                "auth.forgot_password"
            )
        )

    user_store = (
        current_app.extensions[
            "user_store"
        ]
    )

    reset_store = (
        current_app.extensions[
            "password_reset_store"
        ]
    )

    email_service = (
        current_app.extensions[
            "email_service"
        ]
    )

    user = user_store.get_user_by_email(
        email
    )

    if user is not None:
        code = reset_store.create_code(
            username=user.username,
            email=email,
            expires_minutes=10,
        )

        try:
            email_service.send_password_reset_code(
                email=email,
                code=code,
                expires_minutes=10,
            )

        except Exception:
            current_app.logger.exception(
                "Password reset resend failed"
            )

    return redirect(
        url_for(
            "auth.verify_reset_code"
        )
    )

@limiter.limit(
    "5 per minute",
    methods=["POST"],
)
def reset_password():
    error = None

    email = session.get(
        "password_reset_email"
    )

    username = session.get(
        "password_reset_username"
    )

    verified = session.get(
        "password_reset_verified",
        False,
    )

    if (
        not email
        or not username
        or not verified
    ):
        return redirect(
            url_for(
                "auth.forgot_password"
            )
        )

    if request.method == "POST":
        password = request.form.get(
            "password",
            "",
        )

        confirm_password = request.form.get(
            "confirm_password",
            "",
        )

        if len(password) < 8:
            error = (
                "Password must be at least "
                "8 characters."
            )

        elif password != confirm_password:
            error = (
                "Passwords do not match."
            )

        else:
            user_store = (
                current_app.extensions[
                    "user_store"
                ]
            )

            reset_store = (
                current_app.extensions[
                    "password_reset_store"
                ]
            )

            user_store.update_password(
                username,
                password,
            )

            reset_store.invalidate(
                email
            )

            session.pop(
                "password_reset_email",
                None,
            )

            session.pop(
                "password_reset_username",
                None,
            )

            session.pop(
                "password_reset_verified",
                None,
            )

            return redirect(
                url_for(
                    "auth.login"
                )
            )

    return render_template(
        "reset_password.html",
        error=error,
    )

@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def register():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        user_store = current_app.extensions["user_store"]

        if not username:
            error = "Username is required."
        elif not email:
            error = "Email is required."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != confirm_password:
            error = "Passwords do not match."
        elif user_store.get_user(username) is not None:
            error = "Username is already taken."
        elif user_store.get_user_by_email(email) is not None:
            error = "An account already exists with that email."
        else:
            user_store.create_user(
                username=username,
                password=password,
                role="user",
                email=email,
                family_id=None,
            )

            return redirect(url_for("auth.login"))

    return render_template(
        "register.html",
        error=error,
    )

@auth_bp.route(
    "/delete-account",
    methods=["GET", "POST"],
)
@limiter.limit(
    "5 per minute",
    methods=["POST"],
)
def delete_account():
    error = None

    if not current_user.is_authenticated:
        return redirect(
            url_for("auth.login")
        )

    if request.method == "POST":
        password = request.form.get(
            "password",
            "",
        )

        confirmation = request.form.get(
            "confirmation",
            "",
        ).strip()

        user_store = current_app.extensions[
            "user_store"
        ]

        if confirmation != "DELETE":
            error = 'Type "DELETE" to confirm.'

        elif not user_store.verify_password(
            current_user.username,
            password,
        ):
            error = "Incorrect password."

        else:
            username = current_user.username

            try:
                user_store.delete_user(
                    username
                )

            except ValueError as exc:
                error = str(exc)

            else:
                logout_user()
                session.clear()

                return redirect(
                    url_for("auth.login")
                )

    return render_template(
        "delete_account.html",
        error=error,
    )

@auth_bp.get("/no-family")
def no_family():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    if current_user.family_id is not None:
        return redirect(url_for("dashboard.dashboard"))

    return render_template("no_family.html")

@auth_bp.route(
    "/join-family",
    methods=["GET", "POST"],
)
def join_family():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    return render_template("join_family.html")

@auth_bp.route(
    "/logout",
    methods=["POST"],
)
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
