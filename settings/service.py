from settings.store import SettingsStore


class SettingsService:
    def __init__(
        self,
        store: SettingsStore,
    ):
        self.store = store

    def get_all(self) -> dict:
        return self.store.get_all()

    def update(
        self,
        data: dict,
    ) -> dict:
        settings = {}

        settings["debug_mode"] = bool(
            data.get(
                "debug_mode",
                False,
            )
        )

        current_settings = self.store.get_all()

        security_mode = str(
            data.get(
                "security_mode",
                current_settings.get(
                    "security_mode",
                    "home",
                ),
            )
        ).lower()

        if security_mode not in (
            "home",
            "away",
            "night",
        ):
            raise ValueError(
                "Security mode must be "
                "'home', 'away', or 'night'."
            )

        settings["security_mode"] = (
            security_mode
        )

        settings["detection_attempts"] = (
            self._integer(
                data.get(
                    "detection_attempts"
                ),
                1,
                10,
                "Detection attempts",
            )
        )

        settings["retry_delay"] = (
            self._number(
                data.get(
                    "retry_delay"
                ),
                0.1,
                10.0,
                "Retry delay",
            )
        )

        settings["minimum_confidence"] = (
            self._number(
                data.get(
                    "minimum_confidence"
                ),
                0.0,
                100.0,
                "Minimum confidence",
            )
        )

        settings["success_confidence"] = (
            self._number(
                data.get(
                    "success_confidence"
                ),
                0.0,
                100.0,
                "Success confidence",
            )
        )

        settings["duplicate_cooldown"] = (
            self._number(
                data.get(
                    "duplicate_cooldown"
                ),
                0.0,
                300.0,
                "Duplicate cooldown",
            )
        )

        settings["gpio_pin"] = (
            self._integer(
                data.get(
                    "gpio_pin"
                ),
                2,
                27,
                "GPIO pin",
            )
        )

        settings["relay_active_high"] = bool(
            data.get(
                "relay_active_high",
                True,
            )
        )

        settings["relay_pulse_seconds"] = (
            self._number(
                data.get(
                    "relay_pulse_seconds"
                ),
                0.1,
                10.0,
                "Relay pulse seconds",
            )
        )

        settings["recording_enabled"] = bool(
            data.get(
                "recording_enabled",
                True,
            )
        )

        settings["recording_duration"] = (
            self._integer(
                data.get(
                    "recording_duration"
                ),
                5,
                600,
                "Recording duration",
            )
        )

        settings[
            "recording_max_storage_gb"
        ] = self._number(
            data.get(
                "recording_max_storage_gb",
                10.0,
            ),
            0.5,
            1000.0,
            "Maximum recording storage",
        )

        relay_mode = str(
            data.get(
                "relay_mode",
                "simulation",
            )
        ).lower()

        if relay_mode not in (
            "simulation",
            "gpio",
            "usb_hid",
        ):
            raise ValueError(
                "Relay mode must be "
                "'simulation', 'gpio', or 'usb_hid'."
            )

        settings["relay_mode"] = (
            relay_mode
        )

        settings[
            "vehicle_trigger_enabled"
        ] = bool(
            data.get(
                "vehicle_trigger_enabled",
                True,
            )
        )

        settings[
            "reolink_poll_interval"
        ] = self._number(
            data.get(
                "reolink_poll_interval"
            ),
            0.5,
            30.0,
            "Reolink poll interval",
        )

        if (
            settings[
                "success_confidence"
            ]
            < settings[
                "minimum_confidence"
            ]
        ):
            raise ValueError(
                "Success confidence cannot be "
                "lower than minimum confidence."
            )

        return self.store.update(
            settings
        )

    def set_security_mode(
        self,
        mode: str,
    ) -> dict:
        mode = str(mode).lower()

        if mode not in (
            "home",
            "away",
            "night",
        ):
            raise ValueError(
                "Security mode must be "
                "'home', 'away', or 'night'."
            )

        return self.store.update(
            {
                "security_mode": mode,
            }
        )

    @staticmethod
    def _number(
        value,
        minimum: float,
        maximum: float,
        name: str,
    ) -> float:
        try:
            number = float(value)

        except (
            TypeError,
            ValueError,
        ):
            raise ValueError(
                f"{name} must be a number."
            )

        if not minimum <= number <= maximum:
            raise ValueError(
                f"{name} must be between "
                f"{minimum} and {maximum}."
            )

        return number

    @staticmethod
    def _integer(
        value,
        minimum: int,
        maximum: int,
        name: str,
    ) -> int:
        try:
            number = int(value)

        except (
            TypeError,
            ValueError,
        ):
            raise ValueError(
                f"{name} must be an integer."
            )

        if not minimum <= number <= maximum:
            raise ValueError(
                f"{name} must be between "
                f"{minimum} and {maximum}."
            )

        return number
