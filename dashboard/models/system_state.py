from dataclasses import asdict, dataclass
from threading import Lock
from typing import Any


@dataclass
class SystemState:
    gate_status: str = "Closed"

    last_plate: str = "--"
    owner: str = "--"
    confidence: float = 0.0
    authorized: bool = False

    camera_online: bool = False
    alpr_running: bool = False
    relay_online: bool = False
    tailscale_online: bool = False

    cpu: float = 0.0
    ram: float = 0.0
    disk: float = 0.0
    temperature: float | None = None

    def __post_init__(self) -> None:
        self._lock = Lock()

    def update(self, values: dict[str, Any]) -> None:
        with self._lock:
            for key, value in values.items():
                if hasattr(self, key) and key != "_lock":
                    setattr(self, key, value)

    def to_dict(self) -> dict[str, Any]:
        with self._lock:
            return {
                key: value
                for key, value in asdict(self).items()
                if key != "_lock"
            }
