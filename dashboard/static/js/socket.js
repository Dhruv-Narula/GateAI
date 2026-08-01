const socket = io({
    transports: ["polling"],
    upgrade: false,
    reconnection: true,
    reconnectionAttempts: Infinity,
    reconnectionDelay: 1000,
});

let lastStatusReceivedAt = 0;
let disconnectToastShown = false;

function markStatusReceived() {
    lastStatusReceivedAt = Date.now();
    disconnectToastShown = false;
    GateAIUI.setBackendOnline(true);
}

function checkHeartbeat() {
    if (!lastStatusReceivedAt) {
        return;
    }

    const age = Date.now() - lastStatusReceivedAt;
    const backendOnline = age < 7000;

    GateAIUI.setBackendOnline(backendOnline);

    if (!backendOnline && !disconnectToastShown) {
        disconnectToastShown = true;

        GateAIUI.showToast(
            "GateAI heartbeat lost",
            "The dashboard has stopped receiving live updates.",
        );
    }
}

socket.on("connect", () => {
    console.log("Connected to GateAI Socket.IO server");

    GateAIUI.setBackendOnline(true);

    socket.emit("request_status");
});

socket.on("disconnect", (reason) => {
    console.warn("Socket.IO disconnected:", reason);

    GateAIUI.setBackendOnline(false);

    GateAIUI.showToast(
        "GateAI disconnected",
        "Attempting to reconnect to the Raspberry Pi.",
    );
});

socket.on("connect_error", (error) => {
    console.error(
        "Socket.IO connection error:",
        error.message,
    );
});

window.setInterval(checkHeartbeat, 2000);

window.GateAISocket = {
    socket,
    markStatusReceived,
};
