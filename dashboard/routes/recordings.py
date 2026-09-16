import os
import logging

from pathlib import Path

from flask import (
    Blueprint,
    jsonify,
    request,
    send_from_directory,
)
from flask_login import current_user


logger = logging.getLogger(__name__)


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

    recordings_dir = recordings_dir.resolve()

    recordings_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    allowed_extensions = {
        ".mp4",
        ".mkv",
        ".webm",
    }

    def require_family_access():
        if not current_user.is_authenticated:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Authentication required.",
                }
            ), 401

        if current_user.family_id is None:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "GateAI system access required.",
                }
            ), 403

        return None

    def require_admin_access():
        error = require_family_access()

        if error is not None:
            return error

        if current_user.role not in {
            "admin",
            "owner",
        }:
            return jsonify(
                {
                    "success": False,
                    "error":
                        "Administrator access required.",
                }
            ), 403

        return None

    def resolve_recording_target(
        relative_path,
    ):
        try:
            root = recordings_dir.resolve()

            target = (
                recordings_dir
                / relative_path
            ).resolve()

            target.relative_to(root)

        except (
            ValueError,
            OSError,
        ):
            return None

        return target

    @recordings_bp.get(
        "/api/recordings"
    )
    def list_recordings():
        error = require_family_access()

        if error is not None:
            return error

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
        error = require_family_access()

        if error is not None:
            return error

        return send_from_directory(
            recordings_dir,
            filename,
            conditional=True,
        )

    @recordings_bp.delete(
        "/api/recordings"
    )
    def delete_recording():
        error = require_admin_access()

        if error is not None:
            return error

        data = request.get_json(
            silent=True
        ) or {}

        paths = data.get("paths")
        bulk_delete = (
            paths is not None
        )

        if paths is None:
            single_path = data.get("path")

            if not single_path:
                return jsonify(
                    {
                        "error":
                            "Recording path required."
                    }
                ), 400

            paths = [
                single_path
            ]

        if not isinstance(
            paths,
            list,
        ):
            return jsonify(
                {
                    "error":
                        "Recording paths must be a list."
                }
            ), 400

        if not paths:
            return jsonify(
                {
                    "error":
                        "No recordings selected."
                }
            ), 400

        if len(paths) > 2000:
            return jsonify(
                {
                    "error":
                        "Too many recordings selected."
                }
            ), 400

        unique_paths = list(
            dict.fromkeys(
                str(path)
                for path in paths
            )
        )

        targets = []
        skipped_missing = 0

        for relative_path in unique_paths:
            target = resolve_recording_target(
                relative_path
            )

            if target is None:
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
                if bulk_delete:
                    skipped_missing += 1
                    continue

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

            targets.append(target)

        deleted = 0

        try:
            root = recordings_dir.resolve()

            for target in targets:
                target.unlink()
                deleted += 1

            parents = {
                target.parent
                for target in targets
            }

            for parent in sorted(
                parents,
                key=lambda item:
                    len(item.parts),
                reverse=True,
            ):
                if (
                    parent != root
                    and parent.exists()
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
                "deleted": deleted,
                "skipped_missing":
                    skipped_missing,
            }
        )

    return recordings_bp
