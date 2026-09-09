const settingsForm =
    document.getElementById(
        "settings-form"
    );

const saveButton =
    document.getElementById(
        "save-settings"
    );

const statusText =
    document.getElementById(
        "settings-status"
    );


function setSaving(saving) {
    saveButton.disabled = saving;

    saveButton.textContent =
        saving
            ? "Saving..."
            : "Save Changes";
}


async function loadSettings() {
    statusText.textContent =
        "Loading configuration...";

    try {
        const response =
            await fetch(
                "/api/settings"
            );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.error ||
                "Unable to load settings."
            );
        }

        const settings =
            data.settings;

        document.getElementById(
            "debug-mode"
        ).checked =
            settings.debug_mode;

        document.getElementById(
            "detection-attempts"
        ).value =
            settings.detection_attempts;

        document.getElementById(
            "retry-delay"
        ).value =
            settings.retry_delay;

        document.getElementById(
            "minimum-confidence"
        ).value =
            settings.minimum_confidence;

        document.getElementById(
            "success-confidence"
        ).value =
            settings.success_confidence;

        document.getElementById(
            "duplicate-cooldown"
        ).value =
            settings.duplicate_cooldown;

        document.getElementById(
            "relay-mode"
        ).value =
            settings.relay_mode;

        document.getElementById(
            "gpio-pin"
        ).value =
            settings.gpio_pin;

        document.getElementById(
            "relay-active-high"
        ).checked =
            settings.relay_active_high;

        document.getElementById(
            "relay-pulse-seconds"
        ).value =
            settings.relay_pulse_seconds;

        document.getElementById(
            "recording-enabled"
        ).checked =
            settings.recording_enabled;

        document.getElementById(
            "recording-duration"
        ).value =
            settings.recording_duration;

        document.getElementById(
            "recording-max-storage-gb"
        ).value =
            settings.recording_max_storage_gb;

        document.getElementById(
            "vehicle-trigger-enabled"
        ).checked =
            settings.vehicle_trigger_enabled;

        document.getElementById(
            "reolink-poll-interval"
        ).value =
            settings.reolink_poll_interval;

        statusText.textContent =
            "Configuration loaded.";

    } catch (error) {
        console.error(
            "Settings load failed:",
            error
        );

        statusText.textContent =
            "Unable to load configuration.";

        GateAIUI.showToast(
            "Settings unavailable",
            "GateAI could not load its configuration."
        );
    }
}


settingsForm.addEventListener(
    "submit",
    async (event) => {
        event.preventDefault();

        const payload = {
            debug_mode:
                document.getElementById(
                    "debug-mode"
                ).checked,

            detection_attempts:
                Number(
                    document.getElementById(
                        "detection-attempts"
                    ).value
                ),

            retry_delay:
                Number(
                    document.getElementById(
                        "retry-delay"
                    ).value
                ),

            minimum_confidence:
                Number(
                    document.getElementById(
                        "minimum-confidence"
                    ).value
                ),

            success_confidence:
                Number(
                    document.getElementById(
                        "success-confidence"
                    ).value
                ),

            duplicate_cooldown:
                Number(
                    document.getElementById(
                        "duplicate-cooldown"
                    ).value
                ),

            relay_mode:
                document.getElementById(
                    "relay-mode"
                ).value,

            gpio_pin:
                Number(
                    document.getElementById(
                        "gpio-pin"
                    ).value
                ),

            relay_active_high:
                document.getElementById(
                    "relay-active-high"
                ).checked,

            relay_pulse_seconds:
                Number(
                    document.getElementById(
                        "relay-pulse-seconds"
                    ).value
                ),

            recording_enabled:
                document.getElementById(
                    "recording-enabled"
                ).checked,

            recording_duration:
                Number(
                    document.getElementById(
                        "recording-duration"
                    ).value
                ),

            recording_max_storage_gb:
                Number(
                    document.getElementById(
                        "recording-max-storage-gb"
                    ).value
                ),

            vehicle_trigger_enabled:
                document.getElementById(
                    "vehicle-trigger-enabled"
                ).checked,

            reolink_poll_interval:
                Number(
                    document.getElementById(
                        "reolink-poll-interval"
                    ).value
                ),
        };

        setSaving(true);

        statusText.textContent =
            "Saving configuration...";

        try {
            const response =
                await fetch(
                    "/api/settings",
                    {
                        method: "PUT",

                        headers: {
                            "Content-Type":
                                "application/json",

                            "X-CSRFToken":
                                document
                                    .querySelector(
                                        'meta[name="csrf-token"]'
                                    )
                                    .content,
                        },

                        body:
                            JSON.stringify(
                                payload
                            ),
                    }
                );

            const data =
                await response.json();

            if (!response.ok) {
                GateAIUI.showToast(
                    "Settings not saved",
                    data.error ||
                    "Invalid configuration."
                );

                statusText.textContent =
                    "Configuration not saved.";

                return;
            }

            GateAIUI.showToast(
                "Settings saved",
                "GateAI configuration updated immediately."
            );

            statusText.textContent =
                "Changes applied.";

        } catch (error) {
            console.error(
                "Settings save failed:",
                error
            );

            GateAIUI.showToast(
                "Settings not saved",
                "GateAI could not update the configuration."
            );

            statusText.textContent =
                "Configuration not saved.";

        } finally {
            setSaving(false);
        }
    }
);


loadSettings();
