from flask_wtf.csrf import CSRFProtect
from extensions import limiter

from gate.controller import GateController
from gate.routes import (
    create_gate_blueprint,
)
from reolink.vehicle_monitor import ReolinkVehicleMonitor
from recording.manager import RecordingManager

import os
from dotenv import load_dotenv

from pathlib import Path

from flask import (
    Flask,
    redirect,
    request,
    url_for,
    render_template,
)

from flask_socketio import SocketIO

from flask_login import (
    LoginManager,
    current_user,
)

from dashboard.api.camera import create_camera_api_blueprint

from auth.invite_store import InviteStore

from auth.reset_store import PasswordResetStore
from auth.email_service import EmailService

from auth import auth_bp
from auth.store import UserStore

from camera.manager import CameraManager

from schedules.api import create_schedule_blueprint
from schedules.service import ScheduleService
from schedules.store import ScheduleStore
from schedules.worker import ScheduleWorker

from settings.api import create_settings_blueprint
from settings.service import SettingsService
from settings.store import SettingsStore

from detection.api import create_detection_blueprint
from detection.pipeline import DetectionPipeline
from detection.recognizer import PlateRecognizer
from detection.service import DetectionService
from detection.simulator import DetectionSimulator
from detection.worker import DetectionWorker

from history.api import create_history_blueprint
from history.service import HistoryService
from history.store import HistoryStore

from vehicles.api import create_vehicle_blueprint
from vehicles.service import VehicleService
from vehicles.store import VehicleStore

from dashboard.api.status import create_status_blueprint
from dashboard.models.system_state import SystemState
from dashboard.routes.dashboard import dashboard_bp
from dashboard.routes.video import create_video_blueprint

from services.socket_events import (
    register_socket_events,
    start_status_broadcaster,
)

from dashboard.routes.recordings import (
    create_recordings_blueprint,
)

import logging

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s "
        "%(levelname)s "
        "%(name)s: "
        "%(message)s"
    ),
)

logging.getLogger("werkzeug").setLevel(
    logging.WARNING
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

def create_app():
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "dashboard" / "templates"),
        static_folder=str(BASE_DIR / "dashboard" / "static"),
    )

    limiter.init_app(app)

    app.config["SECRET_KEY"] = os.environ["GATEAI_SECRET_KEY"]

    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    csrf = CSRFProtect()
    csrf.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"

    user_store = UserStore(
        BASE_DIR / "data" / "users.json"
    )

    app.extensions["user_store"] = (
        user_store
    )

    password_reset_store = (
        PasswordResetStore(
            BASE_DIR
            / "data"
            / "password_resets.json",
            app.config["SECRET_KEY"],
        )
    )

    email_service = EmailService(
        email_address=os.environ[
            "GATEAI_SMTP_EMAIL"
        ],
        app_password=os.environ[
            "GATEAI_SMTP_APP_PASSWORD"
        ],
    )

    app.extensions[
        "email_service"
    ] = email_service

    app.extensions[
        "password_reset_store"
    ] = password_reset_store

    invite_store = InviteStore(
        BASE_DIR / "data" / "invites.json"
    )

    app.extensions["invite_store"] = invite_store

    @app.errorhandler(429)
    def ratelimit_handler(error):
        return render_template("429.html"), 429

    @app.errorhandler(405)
    def method_not_allowed_handler(error):
        return render_template("405.html"), 405

    @app.errorhandler(404)
    def page_not_found_handler(error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_server_error_handler(error):
        return render_template("500.html"), 500

    @login_manager.user_loader
    def load_user(username):
        return user_store.get_user(
            username
        )

    @app.before_request
    def require_login():
        allowed_endpoints = {
            "auth.login",
            "auth.register",
            "auth.no_family",
            "auth.join_family",
            "auth.accept_invite",
            "auth.confirm_invite",
            "auth.forgot_password",
            "auth.verify_reset_code",
            "auth.resend_reset_code",
            "auth.reset_password",
            "camera_api.webrtc_auth",
            "static",
        }

        if request.endpoint in allowed_endpoints:
            return None

        if current_user.is_authenticated:
            no_family_allowed = {
                "auth.logout",
                "auth.delete_account",
                "auth.join_family",
                "auth.accept_invite",
                "camera_api.webrtc_auth",
                "static",
            }

            if (
                current_user.family_id is None
                and request.endpoint not in no_family_allowed
            ):
                return redirect(
                    url_for("auth.no_family")
                )

            return None

        return redirect(
            url_for(
                "auth.login",
                next=request.url,
            )
        )

    socketio = SocketIO(
        app,
        async_mode="threading",
        cors_allowed_origins="*",
        allow_upgrades = False,
    )

    system_state = SystemState()

    settings_store = SettingsStore(
        BASE_DIR / "data" / "settings.json"
    )

    settings_service = SettingsService(
        settings_store
    )

    gateai_settings = settings_service.get_all()

    reolink_username = os.getenv("REOLINK_USERNAME")
    reolink_password = os.getenv("REOLINK_PASSWORD")
    reolink_ip = os.getenv("REOLINK_IP")

    reolink_rtsp_url = (
        f"rtsp://{reolink_username}:"
        f"{reolink_password}@"
        f"{reolink_ip}:554/"
        f"h264Preview_01_sub"
    )

    camera = CameraManager(
        source=reolink_rtsp_url,
        width=1280,
        height=720,
        target_fps=10,
    )
    vehicle_store = VehicleStore(BASE_DIR / "data" / "vehicles.json")
    history_store = HistoryStore(
        BASE_DIR
        / "data"
        / "gateai_history.db"
    )

    vehicle_service = VehicleService(
        vehicle_store
    )

    history_service = HistoryService(
        history_store
    )

    gate_controller = GateController(
        pulse_seconds=gateai_settings[
            "relay_pulse_seconds"
        ],
        mode=gateai_settings[
            "relay_mode"
        ],
        gpio_pin=gateai_settings[
            "gpio_pin"
        ],
        relay_active_high=gateai_settings[
            "relay_active_high"
        ],
    )

    detection_service = DetectionService(
        vehicle_service,
        history_service,
        system_state,
        camera,
        socketio,
        gate_controller,
    )

    detection_simulator = DetectionSimulator(
        vehicle_service,
        detection_service,
    )

    schedule_store = ScheduleStore(
        BASE_DIR / "data" / "schedules.json"
    )

    schedule_service = ScheduleService(
        schedule_store
    )

    schedule_worker = ScheduleWorker(
        schedule_service,
        history_service,
        system_state,
        check_interval=1.0,
    )

    recognizer = PlateRecognizer()

    detection_pipeline = DetectionPipeline(
        recognizer,
        detection_service,
    )

    recording_manager = RecordingManager(
        base_dir=BASE_DIR,
        ip=reolink_ip,
        username=reolink_username,
        password=reolink_password,
        duration=30,
        max_storage_gb=gateai_settings[
            "recording_max_storage_gb"
        ],
        settings_service=settings_service,
    )

    recording_manager.enabled = (
        gateai_settings[
            "recording_enabled"
        ]
    )

    recording_manager.duration = (
        gateai_settings[
            "recording_duration"
        ]
    )

    detection_worker = DetectionWorker(
        camera,
        detection_pipeline,
        system_state,

        minimum_confidence=(
            gateai_settings[
                "minimum_confidence"
            ]
        ),

        duplicate_cooldown=(
            gateai_settings[
                "duplicate_cooldown"
            ]
        ),

        max_attempts=(
            gateai_settings[
                "detection_attempts"
            ]
        ),

        retry_delay=(
            gateai_settings[
                "retry_delay"
            ]
        ),

        success_confidence=(
            gateai_settings[
                "success_confidence"
            ]
        ),

    recording_manager=recording_manager,
    gate_controller=gate_controller,
    settings_service=settings_service,
    )


    reolink_vehicle_monitor = ReolinkVehicleMonitor(
        ip=reolink_ip,
        username=reolink_username,
        password=reolink_password,
        detection_worker=detection_worker,
        recording_manager=recording_manager,
        poll_interval=1.0,
    )

    reolink_vehicle_monitor.poll_interval = (
        gateai_settings[
            "reolink_poll_interval"
        ]
    )

    @app.post("/api/test/vehicle")
    def test_vehicle_detection():
        current_settings = (
            settings_service.get_all()
        )

        if not current_settings.get(
            "debug_mode",
            False,
        ):
            return {
                "success": False,
                "message": "Not found.",
            }, 404

        if not current_user.is_authenticated:
            return {
                "success": False,
                "message":
                    "Authentication required.",
            }, 401

        if current_user.family_id is None:
            return {
                "success": False,
                "message":
                    "GateAI system access required.",
            }, 403

        if current_user.role not in {
            "admin",
            "owner",
        }:
            return {
                "success": False,
                "message":
                    "Administrator access required.",
            }, 403

        reolink_vehicle_monitor.simulate_vehicle_detection()

        return {
            "success": True,
            "message":
                "Vehicle detection simulated.",
        }

    reolink_vehicle_monitor.trigger_enabled = (
        gateai_settings[
            "vehicle_trigger_enabled"
        ]
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(
        create_video_blueprint(
            camera,
            recording_manager,
        )
    )

    app.register_blueprint(
        create_camera_api_blueprint(
            reolink_vehicle_monitor
        )
    )

    app.register_blueprint(
        create_gate_blueprint(
            gate_controller,
            history_service,
        )
   )

    app.register_blueprint(
        create_status_blueprint(
            system_state,
            camera,
            gate_controller,
        )
    )

    app.register_blueprint(
        create_vehicle_blueprint(
            vehicle_service
        )
    )

    app.register_blueprint(
        create_detection_blueprint(
            detection_simulator,
            settings_service,
        )
    )

    app.register_blueprint(
        create_history_blueprint(
            history_service
        )
    )

    app.register_blueprint(
        create_schedule_blueprint(
            schedule_service
        )
    )

    app.register_blueprint(
        create_settings_blueprint(
            settings_service,
            detection_worker,
            recording_manager,
            reolink_vehicle_monitor,
            gate_controller,
        )
    )

    register_socket_events(
        socketio,
        system_state,
        camera,
        gate_controller,
    )

    app.register_blueprint(
        create_recordings_blueprint(
            BASE_DIR
        )
    )

    return (app,
            socketio,
            system_state,
            camera,
            detection_worker,
            schedule_worker,
            reolink_vehicle_monitor,
            gate_controller,
            )


(
    app,
    socketio,
    system_state,
    camera,
    detection_worker,
    schedule_worker,
    reolink_vehicle_monitor,
    gate_controller,
)  = create_app()


if __name__ == "__main__":
    camera.start()
    detection_worker.start()
    reolink_vehicle_monitor.start()
    schedule_worker.start()
    start_status_broadcaster(
        socketio,
        system_state,
        camera,
        gate_controller,
    )

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        allow_unsafe_werkzeug=True,
    )
