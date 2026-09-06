import os
import logging

logger = logging.getLogger(__name__)

from pathlib import Path

from flask import (
    Blueprint,
    jsonify,
    request,
    send_from_directory,
)


def create_recordings_blueprint(base_dir):
    recordings_bp = Blueprint(
        "recordings",
        __name__,
    )

    recordings_path = os.getenv(
        "GATEAI_RECORDINGS_DIR"
    )

    if recordings_path:
        recordings_dir = Path(
            recordings_path
        ).expanduser()
    else:
        recordings_dir = (
            Path(base_dir)
            / "recordings"
        )

    recordings_dir = (
        recordings_dir.resolve()
    )

    recordings_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    allowed_extensions = {
        ".mp4",
        ".mkv",
        ".webm",
    }

    @recordings_bp.get(
        "/api/recordings"
    )
    def list_recordings():
        files = []

        for path in recordings_dir.rglob("*"):
            if not path.is_file():
                continue

            if (
                path.suffix.lower()
                not in allowed_extensions
            ):
                continue

            try:
                stat = path.stat()
            except OSError:
                continue

            relative_path = (
                path.relative_to(
                    recordings_dir
                )
            )

            relative_url = (
                relative_path.as_posix()
            )

            folder = (
                relative_path
                .parent
                .as_posix()
            )

            files.append(
                {
                    "name": path.name,
                    "path": relative_url,
                    "folder": folder,
                    "size": stat.st_size,
                    "modified": stat.st_mtime,
                    "url": (
                        "/recordings/"
                        + relative_url
                    ),
                }
            )

        files.sort(
            key=lambda item:
                item["modified"],
            reverse=True,
        )

        return jsonify(
            {
                "recordings": files,
                "count": len(files),
            }
        )

    @recordings_bp.get(
        "/recordings/<path:filename>"
    )
    def serve_recording(filename):
        return send_from_directory(
            recordings_dir,
            filename,
            conditional=True,
        )

    @recordings_bp.delete(
        "/api/recordings"
    )
    def delete_recording():
        data = request.get_json(
            silent=True
        ) or {}

        relative_path = data.get(
            "path"
        )

        if not relative_path:
            return jsonify(
                {
                    "error":
                        "Recording path required."
                }
            ), 400

        try:
            root = (
                recordings_dir
                .resolve()
            )

            target = (
                recordings_dir
                / relative_path
            ).resolve()

            # Prevent paths such as ../../file
            # from escaping recordings/.
            target.relative_to(
                root
            )

        except (
            ValueError,
            OSError,
        ):
            return jsonify(
                {
                    "error":
                        "Invalid recording path."
                }
            ), 400

        if (
            not target.exists()
            or not target.is_file()
        ):
            return jsonify(
                {
                    "error":
                        "Recording not found."
                }
            ), 404

        if (
            target.suffix.lower()
            not in allowed_extensions
        ):
            return jsonify(
                {
                    "error":
                        "Invalid recording file."
                }
            ), 400

        try:
            target.unlink()

            parent = target.parent

            # Remove the date directory
            # if it became empty.
            if (
                parent != root
                and not any(
                    parent.iterdir()
                )
            ):
                parent.rmdir()

        except OSError:
            logger.exception(
                "Recording delete error"
            )

            return jsonify(
                {
                    "error":
                        "Unable to delete recording."
                }
            ), 500

        return jsonify(
            {
                "success": True,
            }
        )

    return recordings_bp
