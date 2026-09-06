import os
import re
import subprocess
import logging
import threading
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

logger = logging.getLogger(__name__)

class RecordingManager:
    def __init__(
        self,
        base_dir: Path,
        ip: str,
        username: str,
        password: str,
        duration: int = 30,
    ):
        self.base_dir = Path(base_dir)

        self.ip = ip
        self.username = username
        self.password = password

        self.duration = duration
        self.enabled = True

        recordings_path = os.getenv(
            "GATEAI_RECORDINGS_DIR"
        )

        if recordings_path:
            self.recordings_dir = Path(
                recordings_path
            ).expanduser()
        else:
            self.recordings_dir = (
                self.base_dir
                / "recordings"
            )

        self.recordings_dir = (
            self.recordings_dir.resolve()
        )

        logger.info(
            "Recording storage: %s",
            self.recordings_dir,
        )

        self.recordings_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.lock = threading.Lock()

        self.recording = False

        self.current_event_time = None
        self.current_recording_path = None

        self.current_plate = None
        self.current_authorized = None

    def _build_rtsp_url(self) -> str:
        username = quote(
            self.username,
            safe="",
        )

        password = quote(
            self.password,
            safe="",
        )

        return (
            f"rtsp://{username}:{password}"
            f"@{self.ip}:554/"
            f"h264Preview_01_main"
        )

    @staticmethod
    def _sanitize_name(
        value: str,
    ) -> str:
        value = str(value).strip()

        value = re.sub(
            r"[^A-Za-z0-9_-]",
            "",
            value,
        )

        return value or "Unknown"

    def start_vehicle_recording(
        self,
    ) -> bool:
        if not self.enabled:
            logger.debug(
                "Vehicle recording disabled."
            )
            return False

        with self.lock:
            if self.recording:
                logger.debug(
                    "Recording already active. "
                    "Ignoring duplicate trigger."
                )
                return False

            self.recording = True

            self.current_event_time = (
                datetime.now()
            )

            self.current_recording_path = None

            self.current_plate = None
            self.current_authorized = None

        thread = threading.Thread(
            target=self._record_vehicle,
            daemon=True,
            name="vehicle-recorder",
        )

        thread.start()

        return True

    def set_vehicle_result(
        self,
        plate: str,
        authorized: bool,
    ) -> None:
        """
        Save the ALPR result for the recording
        that is currently in progress.

        The file is renamed after FFmpeg finishes.
        """

        plate = self._sanitize_name(
            plate
        ).upper()

        with self.lock:
            if not self.recording:
                logger.warning(
                    "No active recording "
                    "to attach vehicle result to."
                )
                return

            self.current_plate = plate

            self.current_authorized = bool(
                authorized
            )

        logger.info(
            "Recording vehicle result: "
            f"plate={plate}, "
            f"authorized={authorized}"
        )

    def _build_final_path(
        self,
        original_path: Path,
    ) -> Path:
        with self.lock:
            event_time = (
                self.current_event_time
            )

            plate = (
                self.current_plate
            )

            authorized = (
                self.current_authorized
            )

        if event_time is None:
            event_time = datetime.now()

        time_text = event_time.strftime(
            "%H-%M-%S"
        )

        if plate is None:
            return (
                original_path.parent
                / f"{time_text}_Unknown.mp4"
            )

        status = (
            "Authorized"
            if authorized
            else "Unauthorized"
        )

        filename = (
            f"{time_text}_"
            f"{plate}_"
            f"{status}.mp4"
        )

        return (
            original_path.parent
            / filename
        )

    def _record_vehicle(
        self,
    ) -> None:
        output_path = None

        try:
            with self.lock:
                now = (
                    self.current_event_time
                )

            if now is None:
                now = datetime.now()

            date_dir = (
                self.recordings_dir
                / now.strftime(
                    "%Y-%m-%d"
                )
            )

            date_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            filename = (
                now.strftime(
                    "%H-%M-%S"
                )
                + "_Pending.mp4"
            )

            output_path = (
                date_dir
                / filename
            )

            with self.lock:
                self.current_recording_path = (
                    output_path
                )

            rtsp_url = (
                self._build_rtsp_url()
            )

            logger.info(
                "Vehicle recording started: %s",
                output_path,
            )

            command = [
                "ffmpeg",

                "-y",

                "-rtsp_transport",
                "tcp",

                "-i",
                rtsp_url,

                "-t",
                str(self.duration),

                "-map",
                "0:v:0",

                "-map",
                "0:a?",

                "-c",
                "copy",

                "-movflags",
                "+faststart",

                str(output_path),
            ]

            result = subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            if (
                result.returncode != 0
                or not output_path.exists()
            ):
                logger.error(
                    "Vehicle recording failed."
                )
                return

            final_path = (
                self._build_final_path(
                    output_path
                )
            )

            if (
                final_path
                != output_path
            ):
                try:
                    output_path.rename(
                        final_path
                    )

                    output_path = (
                        final_path
                    )

                except OSError as error:
                    logger.exception(
                        "Recording rename error:",
                        error,
                    )

            logger.info(
                "Vehicle recording saved: %s",
                output_path,
            )

        except Exception as error:
            logger.exception(
                "Recording error:",
                error,
            )

        finally:
            with self.lock:
                self.recording = False

                self.current_recording_path = (
                    None
                )

                self.current_event_time = None
                self.current_plate = None
                self.current_authorized = None
