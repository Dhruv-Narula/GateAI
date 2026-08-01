from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.system_info import get_system_metrics


def build_status(
    system_state: SystemState,
    camera: CameraManager,
) -> dict:
    metrics = get_system_metrics()

    system_state.update(
        {
            "camera_online": camera.online,
            "tailscale_online": bool(metrics.get("tailscale_ip")),
            "cpu": metrics["cpu_percent"],
            "ram": metrics["memory_percent"],
            "disk": metrics["disk_percent"],
            "temperature": metrics["cpu_temperature"],
        }
    )

    return {
        **system_state.to_dict(),
        **metrics,
        "camera_fps": camera.fps,
    }
