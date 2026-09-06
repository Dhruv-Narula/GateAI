from gate.controller import GateController
from camera.manager import CameraManager
from dashboard.models.system_state import SystemState
from dashboard.utils.system_info import get_system_metrics


def build_status(
    system_state: SystemState,
    camera: CameraManager,
    gate_controller: GateController,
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

        "relay_mode": gate_controller.mode,
        "relay_connected": (
            gate_controller.mode == "gpio"
            and gate_controller.gpio is not None
        ),
        "relay_status": (
            "simulation"
            if gate_controller.mode == "simulation"
            else (
                "ready"
                if gate_controller.gpio is not None
                else "not_initialized"
            )
        ),
        "gpio_pin": gate_controller.gpio_pin,
        "relay_active_high":
            gate_controller.relay_active_high,
        "relay_pulse_seconds":
            gate_controller.pulse_seconds,
    }
