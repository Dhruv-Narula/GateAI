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


function reconnectCameraFeed() {
    const feed =
        document.getElementById(
            "home-camera-feed"
        );

    if (!feed) {
        return;
    }

    feed.dataset.connected =
        "false";

    feed.src =
        "/video_feed?t="
        + Date.now();

    feed.dataset.connected =
        "true";
}


const homeCameraFeed =
    document.getElementById(
        "home-camera-feed"
    );

if (homeCameraFeed) {
    homeCameraFeed.addEventListener(
        "error",
        () => {
            homeCameraFeed.dataset.connected =
                "false";

            setTimeout(
                reconnectCameraFeed,
                2000
            );
        }
    );
}


document.addEventListener(
    "visibilitychange",
    () => {
        if (
            document.visibilityState
            === "visible"
        ) {
            reconnectCameraFeed();
        }
    }
);


window.addEventListener(
    "focus",
    () => {
        reconnectCameraFeed();
    }
);


// MJPEG watchdog.
// If the browser silently drops the stream,
// reconnect it automatically.
setInterval(
    () => {
        const feed =
            document.getElementById(
                "home-camera-feed"
            );

        if (
            feed
            && feed.dataset.connected
                === "true"
            && feed.naturalWidth === 0
        ) {
            reconnectCameraFeed();
        }
    },
    10000
);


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


// --------------------------------------------------
// Security Mode
// --------------------------------------------------

const securityModeStatus =
    document.getElementById(
        "security-mode-status"
    );

const securityModeButtons = {
    home: document.getElementById(
        "security-mode-home"
    ),
    away: document.getElementById(
        "security-mode-away"
    ),
    night: document.getElementById(
        "security-mode-night"
    ),
};


function updateSecurityModeUI(mode) {
    const normalizedMode =
        String(mode || "home").toLowerCase();

    if (securityModeStatus) {
        securityModeStatus.textContent =
            normalizedMode.charAt(0).toUpperCase()
            + normalizedMode.slice(1);
    }

    for (
        const [buttonMode, button]
        of Object.entries(
            securityModeButtons
        )
    ) {
        if (!button) {
            continue;
        }

        if (buttonMode === normalizedMode) {
            button.classList.remove(
                "secondary-button"
            );

            button.classList.add(
                "primary-button"
            );

        } else {
            button.classList.remove(
                "primary-button"
            );

            button.classList.add(
                "secondary-button"
            );
        }
    }
}


async function loadSecurityMode() {
    try {
        const response =
            await fetch(
                "/api/settings"
            );

        const data =
            await response.json();

        if (
            !response.ok
            || !data.success
        ) {
            throw new Error(
                data.error
                || "Unable to load security mode."
            );
        }

        updateSecurityModeUI(
            data.settings.security_mode
        );

    } catch (error) {
        console.error(
            "Security mode load error:",
            error
        );
    }
}


async function setSecurityMode(mode) {
    const button =
        securityModeButtons[mode];

    if (!button) {
        return;
    }

    const originalText =
        button.textContent;

    button.disabled = true;
    button.textContent = "Changing...";

    try {
        const csrfToken =
            document.querySelector(
                'meta[name="csrf-token"]'
            );

        const response =
            await fetch(
                "/api/security-mode",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json",

                        "X-CSRFToken":
                            csrfToken
                                ? csrfToken.content
                                : "",
                    },

                    body: JSON.stringify(
                        {
                            mode: mode,
                        }
                    ),
                }
            );

        const data =
            await response.json();

        if (
            !response.ok
            || !data.success
        ) {
            throw new Error(
                data.error
                || "Unable to change security mode."
            );
        }

        updateSecurityModeUI(
            data.security_mode
        );

        GateAIUI.showToast(
            "Security mode changed",
            `GateAI is now in ${
                data.security_mode
                    .charAt(0)
                    .toUpperCase()
                + data.security_mode.slice(1)
            } mode.`
        );

    } catch (error) {
        console.error(
            "Security mode change error:",
            error
        );

        GateAIUI.showToast(
            "Mode change failed",
            error.message
                || "Unable to change security mode."
        );

    } finally {
        button.disabled = false;
        button.textContent =
            originalText;
    }
}


for (
    const [mode, button]
    of Object.entries(
        securityModeButtons
    )
) {
    if (!button) {
        continue;
    }

    button.addEventListener(
        "click",
        () => {
            setSecurityMode(
                mode
            );
        }
    );
}


loadSecurityMode();

const cameraAudio =
    document.getElementById(
        "camera-audio"
    );

const cameraAudioButton =
    document.getElementById(
        "camera-audio-button"
    );

const cameraAudioStatus =
    document.getElementById(
        "camera-audio-status"
    );

const cameraTalkButton =
    document.getElementById(
        "camera-talk-button"
    );

const cameraTalkStatus =
    document.getElementById(
        "camera-talk-status"
    );

let cameraPeer = null;
let cameraSocket = null;
let cameraMicStream = null;
let cameraMicTrack = null;
let cameraAudioSender = null;
let cameraConnected = false;
let cameraConnecting = null;
let cameraListening = false;


function getCameraSocketUrl() {
    const protocol =
        window.location.protocol === "https:"
            ? "wss:"
            : "ws:";

    return (
        protocol
        + "//"
        + window.location.host
        + "/go2rtc/api/ws"
        + "?src=gate_talk"
    );
}


async function ensureCameraWebRTC() {
    if (
        cameraConnected
        && cameraPeer
    ) {
        return;
    }

    if (cameraConnecting) {
        return cameraConnecting;
    }

    cameraConnecting =
        new Promise(
            async (resolve, reject) => {
                try {
                    cameraPeer =
                        new RTCPeerConnection();

                    const transceiver =
                        cameraPeer.addTransceiver(
                            "audio",
                            {
                                direction:
                                    "sendrecv",
                            }
                        );

                    cameraAudioSender =
                        transceiver.sender;

                    cameraPeer.ontrack =
                        async (event) => {
                            if (!cameraAudio) {
                                return;
                            }

                            if (
                                event.streams
                                && event.streams[0]
                            ) {
                                cameraAudio.srcObject =
                                    event.streams[0];
                            } else {
                                cameraAudio.srcObject =
                                    new MediaStream([
                                        event.track,
                                    ]);
                            }

                            if (cameraListening) {
                                try {
                                    await cameraAudio.play();
                                } catch (error) {
                                    console.debug(
                                        "Audio autoplay blocked:",
                                        error
                                    );
                                }
                            }
                        };

                    cameraPeer.onicecandidate =
                        (event) => {
                            if (
                                !event.candidate
                                || !cameraSocket
                                || cameraSocket.readyState
                                    !== WebSocket.OPEN
                            ) {
                                return;
                            }

                            cameraSocket.send(
                                JSON.stringify({
                                    type:
                                        "webrtc/candidate",
                                    value:
                                        event.candidate
                                            .candidate,
                                })
                            );
                        };

                    cameraPeer.onconnectionstatechange =
                        () => {
                            const state =
                                cameraPeer
                                    .connectionState;

                            if (
                                state === "failed"
                                || state
                                    === "disconnected"
                                || state === "closed"
                            ) {
                                cameraConnected =
                                    false;

                                if (
                                    cameraAudioStatus
                                ) {
                                    cameraAudioStatus
                                        .textContent =
                                            "Audio disconnected";
                                }
                            }
                        };

                    cameraSocket =
                        new WebSocket(
                            getCameraSocketUrl()
                        );

                    cameraSocket.onopen =
                        async () => {
                            const offer =
                                await cameraPeer
                                    .createOffer();

                            await cameraPeer
                                .setLocalDescription(
                                    offer
                                );

                            cameraSocket.send(
                                JSON.stringify({
                                    type:
                                        "webrtc/offer",
                                    value:
                                        offer.sdp,
                                })
                            );
                        };

                    cameraSocket.onmessage =
                        async (event) => {
                            const message =
                                JSON.parse(
                                    event.data
                                );

                            if (
                                message.type
                                === "webrtc/answer"
                            ) {
                                await cameraPeer
                                    .setRemoteDescription({
                                        type: "answer",
                                        sdp:
                                            message.value,
                                    });

                                cameraConnected =
                                    true;

                                if (
                                    cameraAudioStatus
                                    && cameraListening
                                ) {
                                    cameraAudioStatus
                                        .textContent =
                                            "Live audio";
                                }

                                if (
                                    cameraTalkStatus
                                ) {
                                    cameraTalkStatus
                                        .textContent =
                                            "Talkback ready";
                                }

                                resolve();
                                return;
                            }

                            if (
                                message.type
                                === "webrtc/candidate"
                                && message.value
                            ) {
                                try {
                                    await cameraPeer
                                        .addIceCandidate({
                                            candidate:
                                                message.value,
                                            sdpMid: "0",
                                            sdpMLineIndex:
                                                0,
                                        });
                                } catch (error) {
                                    console.debug(
                                        "Remote ICE candidate ignored:",
                                        error
                                    );
                                }
                            }
                        };

                    cameraSocket.onerror =
                        (error) => {
                            console.error(
                                "Camera WebRTC error:",
                                error
                            );

                            reject(error);
                        };

                } catch (error) {
                    reject(error);
                }
            }
        );

    try {
        await cameraConnecting;
    } finally {
        cameraConnecting = null;
    }
}


async function startCameraAudio() {
    if (!cameraAudioButton) {
        return;
    }

    cameraAudioButton.disabled = true;
    cameraAudioButton.textContent =
        "Connecting...";

    if (cameraAudioStatus) {
        cameraAudioStatus.textContent =
            "Connecting";
    }

    try {
        cameraListening = true;

        await ensureCameraWebRTC();

        if (cameraAudio) {
            cameraAudio.muted = false;

            try {
                await cameraAudio.play();
            } catch (error) {
                console.debug(
                    "Audio play waiting for track:",
                    error
                );
            }
        }

        cameraAudioButton.textContent =
            "Mute";

        if (cameraAudioStatus) {
            cameraAudioStatus.textContent =
                "Live audio";
        }

    } catch (error) {
        console.error(
            "Camera audio error:",
            error
        );

        cameraListening = false;

        cameraAudioButton.textContent =
            "Listen";

        if (cameraAudioStatus) {
            cameraAudioStatus.textContent =
                "Audio unavailable";
        }
    }

    cameraAudioButton.disabled = false;
}


function stopCameraAudio() {
    cameraListening = false;

    if (cameraAudio) {
        cameraAudio.pause();
    }

    if (cameraAudioButton) {
        cameraAudioButton.textContent =
            "Listen";
    }

    if (cameraAudioStatus) {
        cameraAudioStatus.textContent =
            "Audio muted";
    }

    // Important:
    // Do NOT close WebRTC here.
    // Keeping it connected removes reconnect latency.
}


async function prepareMicrophone() {
    if (cameraMicTrack) {
        return;
    }

    cameraMicStream =
        await navigator.mediaDevices
            .getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true,
                },
                video: false,
            });

    cameraMicTrack =
        cameraMicStream
            .getAudioTracks()[0];

    cameraMicTrack.enabled =
        false;

    await ensureCameraWebRTC();

    await cameraAudioSender
        .replaceTrack(
            cameraMicTrack
        );
}


async function startCameraTalk() {
    if (
        !cameraTalkButton
        || cameraMicTrack?.enabled
    ) {
        return;
    }

    try {
        cameraTalkStatus.textContent =
            "Preparing...";

        await ensureCameraWebRTC();
        await prepareMicrophone();

        cameraMicTrack.enabled =
            true;

        cameraTalkButton
            .classList
            .add(
                "talking"
            );

        cameraTalkButton.textContent =
            "Talking...";

        cameraTalkStatus.textContent =
            "Live talkback";

    } catch (error) {
        console.error(
            "Talkback error:",
            error
        );

        cameraTalkStatus.textContent =
            "Talkback unavailable";
    }
}


function stopCameraTalk() {
    if (cameraMicTrack) {
        cameraMicTrack.enabled =
            false;
    }

    if (cameraTalkButton) {
        cameraTalkButton
            .classList
            .remove(
                "talking"
            );

        cameraTalkButton.textContent =
            "Hold to Talk";
    }

    if (cameraTalkStatus) {
        cameraTalkStatus.textContent =
            cameraConnected
                ? "Talkback ready"
                : "Talkback disconnected";
    }

    // Keep microphone stream and WebRTC alive.
    // Only mute the track.
}


if (cameraAudioButton) {
    cameraAudioButton.addEventListener(
        "click",
        () => {
            if (cameraListening) {
                stopCameraAudio();
            } else {
                startCameraAudio();
            }
        }
    );
}


if (cameraTalkButton) {
    cameraTalkButton.addEventListener(
        "pointerdown",
        (event) => {
            event.preventDefault();
            startCameraTalk();
        }
    );

    cameraTalkButton.addEventListener(
        "pointerup",
        stopCameraTalk
    );

    cameraTalkButton.addEventListener(
        "pointercancel",
        stopCameraTalk
    );

    cameraTalkButton.addEventListener(
        "pointerleave",
        stopCameraTalk
    );
}


window.addEventListener(
    "beforeunload",
    () => {
        if (cameraMicStream) {
            for (
                const track
                of cameraMicStream
                    .getTracks()
            ) {
                track.stop();
            }
        }

        if (cameraPeer) {
            cameraPeer.close();
        }

        if (cameraSocket) {
            cameraSocket.close();
        }
    }
);

