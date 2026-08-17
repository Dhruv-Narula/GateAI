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

    const relayOnline =
        data.relay_connected === true ||
        data.relay_online === true;

    GateAIUI.setService(
        "relay-service-dot",
        "relay-service-text",
        relayOnline,
        "Connected",
        "Simulation",
    );
}

function updateCamera(data) {
    const fps = Number(data.camera_fps || 0);

    GateAIUI.byId("camera-fps").textContent =
        `${fps.toFixed(1)} FPS`;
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
