from schedules.store import ScheduleStore


VALID_DAYS = {
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}

VALID_ACTIONS = {
    "open",
    "close",
}


class ScheduleService:
    def __init__(
        self,
        store: ScheduleStore,
    ):
        self.store = store

    def get_all(self):
        return self.store.get_all()

    def add(self, data: dict):
        day = str(
            data.get("day", "")
        ).lower()

        action = str(
            data.get("action", "")
        ).lower()

        time_value = str(
            data.get("time", "")
        )

        if day not in VALID_DAYS:
            raise ValueError(
                "Invalid day."
            )

        if action not in VALID_ACTIONS:
            raise ValueError(
                "Action must be open or close."
            )

        if (
            len(time_value) != 5
            or time_value[2] != ":"
        ):
            raise ValueError(
                "Invalid time."
            )

        return self.store.add(data)

    def delete(
        self,
        schedule_id: str,
    ):
        return self.store.delete(
            schedule_id
        )

    def set_enabled(
        self,
        schedule_id: str,
        enabled: bool,
    ):
        return self.store.set_enabled(
            schedule_id,
            enabled,
        )
