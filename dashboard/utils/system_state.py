# dashboard/models/system_state.py

from dataclasses import dataclass

@dataclass
class SystemState:
    gate_status: str = "Closed"

    last_plate: str = "--"
    owner: str = "--"

    confidence: float = 0.0
    authorized: bool = False

    camera_online: bool = False
    relay_online: bool = False
    tailscale_online: bool = False

    cpu: float = 0.0
    ram: float = 0.0
    disk: float = 0.0

    temperature: float = 0.0
