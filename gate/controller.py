import logging
import threading
import time

logger = logging.getLogger(__name__)

class GateController:
    def __init__(
        self,
        pulse_seconds: float = 1.0,
        mode: str = "simulation",
        gpio_pin: int = 17,
        relay_active_high: bool = True,
    ):
        self.pulse_seconds = pulse_seconds
        self.mode = mode
        self.gpio_pin = gpio_pin
        self.relay_active_high = relay_active_high
        self.lock = threading.Lock()
        self.gpio = None

        if self.mode == "gpio":
            self._setup_gpio()

    def _relay_on_value(self):
        return (
            self.gpio.HIGH
            if self.relay_active_high
            else self.gpio.LOW
        )

    def _relay_off_value(self):
        return (
            self.gpio.LOW
            if self.relay_active_high
            else self.gpio.HIGH
        )

    def _setup_gpio(self):
        import RPi.GPIO as GPIO

        self.gpio = GPIO
        GPIO.setmode(GPIO.BCM)

        GPIO.setup(
            self.gpio_pin,
            GPIO.OUT,
            initial=self._relay_off_value(),
        )

    def reconfigure(
        self,
        mode: str,
        gpio_pin: int,
        relay_active_high: bool,
        pulse_seconds: float,
    ):
        old_mode = self.mode
        old_pin = self.gpio_pin

        if (
            old_mode == "gpio"
            and self.gpio is not None
        ):
            self.cleanup()

        self.mode = mode
        self.gpio_pin = gpio_pin
        self.relay_active_high = relay_active_high
        self.pulse_seconds = pulse_seconds

        if self.mode == "gpio":
            self._setup_gpio()

    def trigger_open(
        self,
        source: str = "system",
    ) -> bool:
        if not self.lock.acquire(
            blocking=False
        ):
            logger.warning(
                "Gate trigger already active."
            )
            return False

        thread = threading.Thread(
            target=self._trigger,
            args=(source,),
            daemon=True,
            name="gate-trigger",
        )
        thread.start()

        return True

    def _trigger(
        self,
        source: str,
    ) -> None:
        try:
            logger.info(
                f"Gate open triggered by {source}"
            )

            if self.mode == "simulation":
                logger.info(
                    "Simulation mode: "
                    "relay would activate now."
                )

                time.sleep(
                    self.pulse_seconds
                )

            elif self.mode == "gpio":
                self.gpio.output(
                    self.gpio_pin,
                    self._relay_on_value(),
                )

                time.sleep(
                    self.pulse_seconds
                )

                self.gpio.output(
                    self.gpio_pin,
                    self._relay_off_value(),
                )

            else:
                logger.error(
                    f"Unknown gate mode: {self.mode}"
                )

            logger.info(
                "Gate trigger complete."
            )

        finally:
            if (
                self.mode == "gpio"
                and self.gpio is not None
            ):
                self.gpio.output(
                    self.gpio_pin,
                    self._relay_off_value(),
                )

            self.lock.release()

    def cleanup(self):
        if (
            self.mode == "gpio"
            and self.gpio is not None
        ):
            self.gpio.output(
                self.gpio_pin,
                self.gpio._relay_off_value(),
            )

            self.gpio.cleanup(
                self.gpio_pin
            )
