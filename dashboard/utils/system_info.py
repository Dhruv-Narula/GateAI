import shutil
import socket
import subprocess
import time

import psutil


START_TIME = time.time()


def get_cpu_temperature() -> float | None:
    try:
        temperatures = psutil.sensors_temperatures()

        for sensor_name in ("cpu_thermal", "coretemp"):
            entries = temperatures.get(sensor_name, [])

            if entries:
                return round(entries[0].current, 1)
    except Exception:
        pass

    try:
        with open(
            "/sys/class/thermal/thermal_zone0/temp",
            "r",
            encoding="utf-8",
        ) as temperature_file:
            raw_value = float(temperature_file.read().strip())
            return round(raw_value / 1000.0, 1)
    except (OSError, ValueError):
        return None


def get_local_ip() -> str | None:
    connection = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        connection.connect(("8.8.8.8", 80))
        return connection.getsockname()[0]
    except OSError:
        return None
    finally:
        connection.close()


def get_tailscale_ip() -> str | None:
    try:
        result = subprocess.run(
            ["tailscale", "ip", "-4"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )

        address = result.stdout.strip()
        return address or None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def get_system_metrics() -> dict:
    disk = shutil.disk_usage("/")

    return {
        "cpu_percent": round(psutil.cpu_percent(interval=None), 1),
        "memory_percent": round(psutil.virtual_memory().percent, 1),
        "disk_percent": round((disk.used / disk.total) * 100, 1),
        "cpu_temperature": get_cpu_temperature(),
        "system_uptime_seconds": int(time.time() - psutil.boot_time()),
        "gateai_uptime_seconds": int(time.time() - START_TIME),
        "hostname": socket.gethostname(),
        "local_ip": get_local_ip(),
        "tailscale_ip": get_tailscale_ip(),
        "server_time": time.time(),
    }
