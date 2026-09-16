import logging
import threading
import time

import requests
import urllib3


urllib3.disable_warnings(
    urllib3.exceptions.InsecureRequestWarning
)

logger = logging.getLogger(__name__)

class ReolinkVehicleMonitor:
    def __init__(
        self,
        ip: str,
        username: str,
        password: str,
        detection_worker,
        recording_manager,
        poll_interval: float = 1.0,
    ):
        self.ip = ip
        self.username = username
        self.password = password
        self.detection_worker = detection_worker
        self.recording_manager = recording_manager
        self.poll_interval = poll_interval

        self.base_url = (
            f"https://{self.ip}/cgi-bin/api.cgi"
        )

        self.token = None
        self.running = False
        self.thread = None

        # Previous Reolink vehicle state.
        self.vehicle_active = False

    def _login(self) -> bool:
        body = [
            {
                "cmd": "Login",
                "action": 0,
                "param": {
                    "User": {
                        "userName": self.username,
                        "password": self.password,
                    }
                },
            }
        ]

        try:
            response = requests.post(
                self.base_url,
                params={
                    "cmd": "Login",
                    "token": "null",
                },
                json=body,
                timeout=5,
                verify=False,
            )

            response.raise_for_status()

            data = response.json()

            if (
                not data
                or data[0].get("code") != 0
            ):
                logger.error(
                    "Reolink login failed: %s",
                    data,
                )
                return False

            self.token = (
                data[0]
                ["value"]
                ["Token"]
                ["name"]
            )

            logger.info("Reolink API login successful.")

            return True

        except Exception as error:
            logger.exception(
                "Reolink login error: %s",
                error,
            )

            self.token = None

            return False

    def _get_vehicle_state(self):
        if self.token is None:
            if not self._login():
                return None

        body = [
            {
                "cmd": "GetAiState",
                "action": 0,
                "param": {
                    "channel": 0,
                },
            }
        ]

        try:
            response = requests.post(
                self.base_url,
                params={
                    "cmd": "GetAiState",
                    "token": self.token,
                },
                json=body,
                timeout=5,
                verify=False,
            )

            response.raise_for_status()

            data = response.json()

            if not data:
                return None

            result = data[0]

            # Token may have expired.
            if result.get("code") != 0:
                logger.warning(
                    "Reolink API session expired "
                    "or request failed. "
                    "Logging in again."
                )

                self.token = None
                return None

            value = result.get(
                "value",
                {},
            )

            vehicle = value.get(
                "vehicle",
                {},
            )

            alarm_state = vehicle.get(
                "alarm_state",
                0,
            )

            return bool(alarm_state)

        except Exception as error:
            logger.exception(
                "Reolink AI state error: %s",
                error,
            )

            self.token = None

            return None

    def simulate_vehicle_detection(
        self,
    ) -> None:
        logger.debug(
            "REOLINK TEST: Simulating "
            "vehicle detection."
        )

        self.recording_manager.start_vehicle_recording()
        self.detection_worker.trigger()

    def set_siren(
        self,
        enabled: bool,
    ) -> bool:
        if self.token is None:
            if not self._login():
                return False

        body = [
            {
                "cmd": "AudioAlarmPlay",
                "action": 0,
                "param": {
                    "channel": 0,
                    "alarm_mode": "manul",
                    "manual_switch":
                        1 if enabled else 0,
                },
            }
        ]

        try:
            response = requests.post(
                self.base_url,
                params={
                    "cmd": "AudioAlarmPlay",
                    "token": self.token,
                },
                json=body,
                timeout=5,
                verify=False,
            )

            response.raise_for_status()

            data = response.json()

            if (
                not data
                or data[0].get("code") != 0
            ):
                logger.error(
                    "Reolink siren request failed: %s",
                    data,
                )

                return False

            logger.info(
                "Reolink siren %s.",
                "started"
                if enabled
                else "stopped",
            )

            return True

        except Exception as error:
            logger.exception(
                "Reolink siren error: %s",
                error,
            )

            self.token = None

            return False

    def start_siren(self) -> bool:
        return self.set_siren(True)

    def stop_siren(self) -> bool:
        return self.set_siren(False)

    def _run(self) -> None:
        logger.info(
            "Reolink vehicle monitor running."
        )

        while self.running:
            vehicle_detected = (
                self._get_vehicle_state()
            )

            if vehicle_detected is None:
                time.sleep(
                    self.poll_interval
                )
                continue

            # Vehicle just appeared.
            if (
                vehicle_detected
                and not self.vehicle_active
            ):
                logger.info(
                    "REOLINK: Vehicle detected."
                )

                self.vehicle_active = True

                self.recording_manager.start_vehicle_recording()
                self.detection_worker.trigger()

            # Vehicle disappeared.
            elif (
                not vehicle_detected
                and self.vehicle_active
            ):
                logger.info(
                    "REOLINK: Vehicle cleared."
                )

                self.vehicle_active = False

            time.sleep(
                self.poll_interval
            )

    def start(self) -> None:
        if self.running:
            return

        self.running = True

        self.thread = threading.Thread(
            target=self._run,
            daemon=True,
            name="reolink-vehicle-monitor",
        )

        self.thread.start()

        logger.info(
            "Reolink vehicle monitor started."
        )

    def stop(self) -> None:
        self.running = False

        logger.info(
            "Reolink vehicle monitor stopped."
        )
