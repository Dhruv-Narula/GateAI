import logging
import threading
import time
from datetime import datetime

from dashboard.models.system_state import SystemState
from history.service import HistoryService
from schedules.service import ScheduleService

logger = logging.getLogger(__name__)

class ScheduleWorker:
    def __init__(
        self,
        schedule_service: ScheduleService,
        history_service: HistoryService,
        system_state: SystemState,
        check_interval: float = 1.0,
        gate_controller = None,
    ):
        self.schedule_service = schedule_service
        self.history_service = history_service
        self.system_state = system_state
        self.check_interval = check_interval
        self.gate_controller = gate_controller

        self.running = False
        self.thread = None
        self.last_triggered = set()

    def start(self) -> None:
        if self.running:
            return

        self.running = True

        self.thread = threading.Thread(
            target=self._run,
            daemon=True,
            name="schedule-worker",
        )

        self.thread.start()

        logger.info("Schedule worker started.")

    def stop(self) -> None:
        self.running = False
        logger.info("Schedule worker stopped.")

    def _run(self) -> None:
        while self.running:
            try:
                self._check_schedules()

            except Exception as error:
                logger.exception(
                    "Schedule worker error:",
                    error,
                )

            time.sleep(self.check_interval)

    def _check_schedules(self) -> None:
        now = datetime.now()

        current_day = now.strftime("%A").lower()
        current_time = now.strftime("%H:%M")

        schedules = self.schedule_service.get_all()

        active_keys = set()

        for schedule in schedules:
            if not schedule.get("enabled", False):
                continue

            if schedule.get("day") != current_day:
                continue

            if schedule.get("time") != current_time:
                continue

            schedule_id = schedule.get("id")

            trigger_key = (
                schedule_id,
                now.strftime("%Y-%m-%d %H:%M"),
            )

            active_keys.add(trigger_key)

            if trigger_key in self.last_triggered:
                continue

            self._execute_schedule(schedule)

            self.last_triggered.add(trigger_key)

        self.last_triggered = {
            key
            for key in self.last_triggered
            if key in active_keys
        }

    def _execute_schedule(
        self,
        schedule: dict,
    ) -> None:
        action = schedule.get(
            "action",
            "unknown",
        )

        name = schedule.get(
            "name",
            "Unnamed Schedule",
        )

        logger.info(
            f"Schedule triggered: "
            f"{name} -> {action.upper()}"
        )

        if action == "open":
            gate_action = "Open command"

            if self.gate_controller is not None:
                triggered = (
                    self.gate_controller.trigger_open(
                        source=f"schedule:{name}"
                    )
                )

                if not triggered:
                    logger.info(
                        "Schedule gate trigger "
                        "was already active."
                    )

        elif action == "close":
            # Physical close control is not
            # implemented yet.
            gate_action = "Close command (simulation)"

            logger.warning(
                "Scheduled close requested, "
                "but physical close control "
                "is not implemented yet."
            )

        else:
            return

        self.history_service.record_detection(
            {
                "last_plate": "",
                "owner": name,
                "vehicle": "Scheduled automation",
                "confidence": 100.0,
                "authorized": True,
                "source": "schedule",
                "gate_action": gate_action,
                "event_type": "schedule",
            }
        )
