let lastKnownPlate = null;

function updateServices(data) {
    GateAIUI.setService(
        "camera-service-dot",
        "camera-service-text",
        data.camera_online === true,
        "Online",
        "Offline",
    );

    GateAIUI.setService(
        "alpr-service-dot",
        "alpr-service-text",
        data.alpr_running === true,
        "Running",
        "Not running",
    );

    const relayMode =
        data.relay_mode || "simulation";

    const relayStatus =
        data.relay_status || "unknown";

    if (relayMode === "simulation") {
        GateAIUI.setService(
            "relay-service-dot",
            "relay-service-text",
            false,
            "Connected",
            "Simulation",
        );

    } else if (relayStatus === "ready") {
        GateAIUI.setService(
            "relay-service-dot",
            "relay-service-text",
            true,
            "Ready",
            "Offline",
        );

    } else if (
        relayStatus === "not_initialized"
    ) {
        GateAIUI.setService(
            "relay-service-dot",
            "relay-service-text",
            false,
            "Ready",
            "Not initialized",
        );

    } else {
        GateAIUI.setService(
            "relay-service-dot",
            "relay-service-text",
            false,
            "Ready",
            "Unavailable",
        );
    }
}

function updateCamera(data) {
    const fps =
        Number(data.camera_fps || 0);

    const feed =
        document.getElementById(
            "home-camera-feed"
        );

    const offline =
        document.getElementById(
            "home-camera-offline"
        );

    const fpsText =
        document.getElementById(
            "camera-fps"
        );

    const liveText =
        document.getElementById(
            "camera-live-text"
        );

    const cameraOnline =
        data.camera_online === true;

    if (fpsText) {
        fpsText.textContent =
            `${fps.toFixed(1)} FPS`;
    }

    if (cameraOnline) {
        if (feed) {
            feed.style.display = "block";

            if (
                feed.dataset.connected
                !== "true"
            ) {
                feed.src =
                    "/video_feed?t="
                    + Date.now();

                feed.dataset.connected =
                    "true";
            }
        }

        if (offline) {
            offline.style.display = "none";
        }

        if (liveText) {
            liveText.textContent = "Live";
        }

    } else {
        if (feed) {
            feed.style.display = "none";
            feed.dataset.connected = "false";
        }

        if (offline) {
            offline.style.display = "flex";
        }

        if (liveText) {
            liveText.textContent = "Offline";
        }
    }
}

function updateGate(data) {
    GateAIUI.byId("gate-status").textContent =
        data.gate_status || "Unknown";

    const gateIcon = GateAIUI.byId("gate-icon");

    if (gateIcon) {
        const state = String(
            data.gate_status || "unknown",
        ).toLowerCase();

        gateIcon.className = `gate-icon ${state}`;
    }
}

function updateDetection(data) {
    GateAIUI.byId("last-plate").textContent =
        data.last_plate || "No plate detected";

    GateAIUI.byId("owner").textContent =
        data.owner || "Unknown";

    GateAIUI.byId("confidence").textContent =
        `${Number(data.confidence || 0).toFixed(1)}%`;

    GateAIUI.updateAuthorization(data.authorized);
}

function updateMetrics(data) {
    const cpu = Number(
        data.cpu_percent ?? data.cpu ?? 0,
    );

    const memory = Number(
        data.memory_percent ?? data.ram ?? 0,
    );

    const disk = Number(
        data.disk_percent ?? data.disk ?? 0,
    );

    const temperature =
        data.cpu_temperature ?? data.temperature;

    GateAIUI.byId("cpu-percent").textContent =
        `${cpu.toFixed(1)}%`;

    GateAIUI.byId("memory-percent").textContent =
        `${memory.toFixed(1)}%`;

    GateAIUI.byId("disk-percent").textContent =
        `${disk.toFixed(1)}%`;

    GateAIUI.setProgress("cpu-bar", cpu);
    GateAIUI.setProgress("memory-bar", memory);
    GateAIUI.setProgress("disk-bar", disk);

    GateAIUI.updateTemperature(temperature);
}

function updateDashboard(data) {
    GateAISocket.markStatusReceived();

    updateServices(data);
    updateCamera(data);
    updateGate(data);
    updateDetection(data);
    updateMetrics(data);
}

GateAISocket.socket.on("status_update", (data) => {
    updateDashboard(data);
});

GateAISocket.socket.on("detection", (data) => {
    console.log("Detection payload:", data);

    updateDashboard(data);
    GateAIActivity.addDetectionActivity(data);

    const plate = data.last_plate || "Unknown plate";
    const owner = data.owner || "Unknown";
    const confidence =
        Number(data.confidence || 0).toFixed(1);

    const isAuthorized =
        data.authorized === true ||
        data.authorized === 1 ||
        data.authorized === "true";

    if (plate === lastKnownPlate) {
        return;
    }

    lastKnownPlate = plate;

    if (isAuthorized) {
        GateAIUI.showToast(
            `${owner} arrived`,
            `${plate} • ${confidence}% confidence • Authorized`,
        );
    } else {
        GateAIUI.showToast(
            "Unauthorized vehicle detected",
            `${plate} • ${confidence}% confidence • Gate remains closed`,
        );
    }
});


GateAIUI.updateClock();
window.setInterval(GateAIUI.updateClock, 1000);

GateAIActivity.renderActivity();

const openGateButton =
    document.getElementById(
        "open-gate-button"
    );

if (openGateButton) {
    openGateButton.addEventListener(
        "click",
        async () => {
            const originalText =
                openGateButton.textContent;

            openGateButton.disabled = true;
            openGateButton.textContent =
                "Opening...";

            try {
                const response =
                    await fetch(
                        "/api/gate/open",
                        {
                            method: "POST",
                            headers: {
                                "X-CSRFToken":
                                    document
                                        .querySelector(
                                            'meta[name="csrf-token"]'
                                        )
                                        .content,
                            },
                        }
                    );

                const data =
                    await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message ||
                        data.error ||
                        "Gate command failed."
                    );
                }

                openGateButton.textContent =
                    "Command Sent";

                GateAIUI.showToast(
                    "Gate command sent",
                    data.message ||
                        "GateAI sent the open command successfully."
                );

            } catch (error) {
                console.error(
                    "Gate open error:",
                    error
                );

                openGateButton.textContent =
                    "Failed";

                GateAIUI.showToast(
                    "Gate command failed",
                    error.message ||
                        "Unable to send the gate command."
                );

            } finally {
                setTimeout(
                    () => {
                        openGateButton.textContent =
                            originalText;

                        openGateButton.disabled =
                            false;
                    },
                    1500
                );
            }
        }
    );
}
