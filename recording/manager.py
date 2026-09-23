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
        max_storage_gb: float = 10.0,
        settings_service=None,
    ):
        self.base_dir = Path(
            base_dir
        )

        self.ip = ip
        self.username = username
        self.password = password

        self.duration = duration
        self.max_storage_gb = float(
            max_storage_gb
        )

        self.settings_service = (
            settings_service
        )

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

        self.allowed_extensions = {
            ".mp4",
            ".mkv",
            ".webm",
        }

        self.lock = threading.Lock()

        self.recording = False

        self.current_event_time = None
        self.current_recording_path = None

        self.current_plate = None
        self.current_authorized = None

    def _get_recording_duration(self) -> int:
        mode = "home"

        if self.settings_service is not None:
            try:
                settings = (
                    self.settings_service
                    .get_all()
                )

                mode = str(
                    settings.get(
                        "security_mode",
                        "home",
                    )
                ).lower()

            except Exception as error:
                logger.warning(
                    "Unable to read recording "
                    "security mode: %s",
                    error,
                )

        base_duration = int(
            self.duration
        )

        if mode == "away":
            return max(
                base_duration,
                45,
            )

        if mode == "night":
            return max(
                base_duration,
                60,
            )

        return base_duration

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
            f"h264Preview_01_sub"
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

            self.current_recording_path = (
                None
            )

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
            "plate=%s, authorized=%s",
            plate,
            authorized,
        )

    def _build_final_path(
        self,
        original_path: Path,
    ) -> Path:
        with self.lock:
            event_time = (
                self.current_event_time
            )

            plate = self.current_plate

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

    def enforce_storage_limit(
        self,
    ) -> int:
        try:
            max_bytes = int(
                self.max_storage_gb
                * 1024
                * 1024
                * 1024
            )

            files = []

            for path in (
                self.recordings_dir.rglob(
                    "*"
                )
            ):
                if not path.is_file():
                    continue

                if (
                    path.suffix.lower()
                    not in self.allowed_extensions
                ):
                    continue

                try:
                    stat = path.stat()

                except OSError:
                    continue

                files.append(
                    {
                        "path": path,
                        "size": stat.st_size,
                        "modified":
                            stat.st_mtime,
                    }
                )

            total_size = sum(
                item["size"]
                for item in files
            )

            if total_size <= max_bytes:
                return 0

            files.sort(
                key=lambda item:
                    item["modified"]
            )

            deleted = 0

            for item in files:
                if total_size <= max_bytes:
                    break

                path = item["path"]

                try:
                    path.unlink()

                    total_size -= (
                        item["size"]
                    )

                    deleted += 1

                    logger.info(
                        "Storage limit cleanup "
                        "deleted recording: %s",
                        path,
                    )

                except OSError:
                    logger.exception(
                        "Unable to remove old "
                        "recording: %s",
                        path,
                    )

            self._remove_empty_directories()

            if deleted:
                logger.info(
                    "Recording storage cleanup "
                    "removed %s file(s).",
                    deleted,
                )

            return deleted

        except Exception:
            logger.exception(
                "Recording storage cleanup "
                "failed."
            )

            return 0

    def _remove_empty_directories(
        self,
    ) -> None:
        directories = sorted(
            (
                path
                for path
                in self.recordings_dir.rglob(
                    "*"
                )
                if path.is_dir()
            ),
            key=lambda path:
                len(path.parts),
            reverse=True,
        )

        for directory in directories:
            try:
                if not any(
                    directory.iterdir()
                ):
                    directory.rmdir()

            except OSError:
                continue

    def _record_vehicle(
        self,
    ) -> None:
        output_path = None
        recording_saved = False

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

            recording_duration = (
                self._get_recording_duration()
            )

            logger.info(
                "Recording duration: %s seconds.",
                recording_duration,
            )

            command = [
                "ffmpeg",
                "-y",
                "-rtsp_transport",
                "tcp",
                "-probesize",
                "5M",
                "-analyzeduration",
                "5000000",
                "-i",
                rtsp_url,
                "-t",
                str(recording_duration),
                "-map",
                "0:v:0",
                "-map",
                "0:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "64k",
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

            if final_path != output_path:
                try:
                    output_path.rename(
                        final_path
                    )

                    output_path = (
                        final_path
                    )

                except OSError as error:
                    logger.exception(
                        "Recording rename error: %s",
                        error,
                    )

            recording_saved = True

            logger.info(
                "Vehicle recording saved: %s",
                output_path,
            )

        except Exception as error:
            logger.exception(
                "Recording error: %s",
                error,
            )

        finally:
            with self.lock:
                self.recording = False

                self.current_recording_path = (
                    None
                )

                self.current_event_time = (
                    None
                )

                self.current_plate = None
                self.current_authorized = (
                    None
                )

            if recording_saved:
                self.enforce_storage_limit()
