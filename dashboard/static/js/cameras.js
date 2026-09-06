async function loadDebugControls() {
    const debugPanel =
        document.getElementById(
            "camera-debug-panel"
        );

    try {
        const response = await fetch(
            "/api/settings"
        );

        if (!response.ok) {
            throw new Error(
                "Settings request failed"
            );
        }

        const data =
            await response.json();

        debugPanel.style.display =
            data.settings.debug_mode
                ? ""
                : "none";

    } catch (error) {
        debugPanel.style.display =
            "none";
    }
}

async function simulateVehicle() {
    const button =
        document.getElementById(
            "simulate-vehicle"
        );

    const status =
        document.getElementById(
            "simulation-status"
        );

    if (!button || !status) {
        return;
    }

    button.disabled = true;
    button.textContent =
        "Simulating...";

    status.textContent =
        "Sending fake vehicle trigger...";

    try {
        const response =
            await fetch(
                "/api/test/vehicle",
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
                "Simulation failed"
            );
        }

        const now =
            new Date();

        status.textContent =
            `Last simulated: ${now.toLocaleTimeString()}`;

        button.textContent =
            "Vehicle Triggered";

    } catch (error) {
        console.error(
            "Unable to simulate vehicle:",
            error
        );

        status.textContent =
            `Simulation failed: ${error.message}`;

        button.textContent =
            "Simulation Failed";
    }

    setTimeout(() => {
        button.disabled = false;
        button.textContent =
            "Simulate Vehicle";
    }, 1500);
}

async function updateCameraStatus() {
    const statusText =
        document.getElementById(
            "camera-status-text"
        );

    const connection =
        document.getElementById(
            "camera-connection"
        );

    const alprStatus =
        document.getElementById(
            "camera-alpr-status"
        );

    const feed =
        document.getElementById(
            "camera-feed"
        );

    const offline =
        document.getElementById(
            "camera-offline"
        );

    try {
        const response = await fetch(
            "/api/status"
        );

        if (!response.ok) {
            throw new Error(
                "Status request failed"
            );
        }

        const data =
            await response.json();

        const cameraOnline =
            data.camera_online === true;

        const alprRunning =
            data.alpr_running === true;

        if (cameraOnline) {
            statusText.textContent =
                "Live";

            connection.textContent =
                "Online";

            feed.style.display =
                "block";

            offline.style.display =
                "none";
        } else {
            statusText.textContent =
                "Offline";

            connection.textContent =
                "Offline";

            feed.style.display =
                "none";

            offline.style.display =
                "flex";
        }

        alprStatus.textContent =
            alprRunning
                ? "Ready"
                : "Stopped";

    } catch (error) {
        statusText.textContent =
            "Offline";

        connection.textContent =
            "Unavailable";

        alprStatus.textContent =
            "Unavailable";

        feed.style.display =
            "none";

        offline.style.display =
            "flex";
    }
}


/*
 * RECORDINGS
 */

const recordingsGrid =
    document.getElementById(
        "recordings-grid"
    );

const refreshRecordingsButton =
    document.getElementById(
        "refresh-recordings"
    );


function formatBytes(bytes) {
    if (!bytes) {
        return "0 KB";
    }

    const mb =
        bytes / (1024 * 1024);

    if (mb >= 1) {
        return `${mb.toFixed(1)} MB`;
    }

    return `${Math.round(
        bytes / 1024
    )} KB`;
}


function formatRecordingDate(timestamp) {
    const date =
        new Date(timestamp * 1000);

    return date.toLocaleString(
        undefined,
        {
            dateStyle: "medium",
            timeStyle: "short",
        }
    );
}


function parseRecordingName(filename) {
    const withoutExtension =
        filename.replace(
            /\.[^/.]+$/,
            ""
        );

    /*
     * Expected:
     *
     * 14-32-18_8HRX739_Authorized
     * 14-32-18_8HRX739_Unauthorized
     * 14-32-18_Unknown
     * 14-32-18_Pending
     */

    const parts =
        withoutExtension.split("_");

    const result = {
        plate: "Unknown Vehicle",
        status: "Unknown",
    };

    if (parts.length >= 2) {
        const plate =
            parts[1];

        if (
            plate !== "Unknown"
            && plate !== "Pending"
        ) {
            result.plate =
                plate;
        }
    }

    if (parts.length >= 3) {
        result.status =
            parts[2];
    } else if (
        parts[1] === "Pending"
    ) {
        result.status =
            "Pending";
    }

    return result;
}


async function deleteRecording(
    recording
) {
    const confirmed =
        window.confirm(
            `Delete ${recording.name}?`
        );

    if (!confirmed) {
        return;
    }

    try {
        const response =
            await fetch(
                "/api/recordings",
                {
                    method: "DELETE",

                    headers: {
                        "Content-Type":
                            "application/json",
                        "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                    },

                    body: JSON.stringify(
                        {
                            path:
                                recording.path,
                        }
                    ),
                }
            );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.error ||
                "Delete failed"
            );
        }

        await loadRecordings();

    } catch (error) {
        console.error(
            "Unable to delete recording:",
            error
        );

        window.alert(
            "Unable to delete recording."
        );
    }
}


function createRecordingCard(
    recording
) {
    const parsed =
        parseRecordingName(
            recording.name
        );

    const card =
        document.createElement(
            "article"
        );

    card.className =
        "recording-card";


    /*
     * Video
     */

    const video =
        document.createElement(
            "video"
        );

    video.className =
        "recording-video";

    video.controls = true;

    video.preload =
        "metadata";

    video.src =
        recording.url;


    /*
     * Information
     */

    const info =
        document.createElement(
            "div"
        );

    info.className =
        "recording-info";


    const header =
        document.createElement(
            "div"
        );

    header.className =
        "recording-header";


    const plate =
        document.createElement(
            "strong"
        );

    plate.className =
        "recording-plate";

    plate.textContent =
        parsed.plate;


    const status =
        document.createElement(
            "span"
        );

    status.className =
        "recording-status";


    if (
        parsed.status ===
        "Authorized"
    ) {
        status.classList.add(
            "authorized"
        );

        status.textContent =
            "Authorized";

    } else if (
        parsed.status ===
        "Unauthorized"
    ) {
        status.classList.add(
            "unauthorized"
        );

        status.textContent =
            "Unauthorized";

    } else {
        status.classList.add(
            "unknown"
        );

        status.textContent =
            parsed.status;
    }


    header.appendChild(
        plate
    );

    header.appendChild(
        status
    );


    const details =
        document.createElement(
            "span"
        );

    details.className =
        "recording-details";

    details.textContent =
        `${formatRecordingDate(
            recording.modified
        )} · ${formatBytes(
            recording.size
        )}`;


    /*
     * Actions
     */

    const actions =
        document.createElement(
            "div"
        );

    actions.className =
        "recording-actions";


    const openButton =
        document.createElement(
            "a"
        );

    openButton.className =
        "secondary-button";

    openButton.href =
        recording.url;

    openButton.target =
        "_blank";

    openButton.rel =
        "noopener";

    openButton.textContent =
        "Open";


    const deleteButton =
        document.createElement(
            "button"
        );

    deleteButton.type =
        "button";

    deleteButton.className =
        "recording-delete-button";

    deleteButton.textContent =
        "Delete";

    deleteButton.addEventListener(
        "click",
        () => {
            deleteRecording(
                recording
            );
        }
    );


    actions.appendChild(
        openButton
    );

    actions.appendChild(
        deleteButton
    );


    info.appendChild(
        header
    );

    info.appendChild(
        details
    );

    info.appendChild(
        actions
    );


    card.appendChild(
        video
    );

    card.appendChild(
        info
    );


    return card;
}


async function loadRecordings() {
    if (!recordingsGrid) {
        return;
    }

    recordingsGrid.innerHTML =
        `
        <div class="recordings-empty">
            Loading recordings...
        </div>
        `;

    try {
        const response =
            await fetch(
                "/api/recordings"
            );

        if (!response.ok) {
            throw new Error(
                "Recording request failed"
            );
        }

        const data =
            await response.json();

        recordingsGrid.innerHTML =
            "";

        if (
            !data.recordings ||
            data.recordings.length === 0
        ) {
            recordingsGrid.innerHTML =
                `
                <div class="recordings-empty">
                    No vehicle recordings yet.
                </div>
                `;

            return;
        }

        data.recordings.forEach(
            recording => {
                const card =
                    createRecordingCard(
                        recording
                    );

                recordingsGrid.appendChild(
                    card
                );
            }
        );

    } catch (error) {
        console.error(
            "Unable to load recordings:",
            error
        );

        recordingsGrid.innerHTML =
            `
            <div class="recordings-empty">
                Unable to load recordings.
            </div>
            `;
    }
}


if (refreshRecordingsButton) {
    refreshRecordingsButton
        .addEventListener(
            "click",
            loadRecordings
        );
}


const simulateVehicleButton =
    document.getElementById(
        "simulate-vehicle"
    );

if (simulateVehicleButton) {
    simulateVehicleButton
        .addEventListener(
            "click",
            simulateVehicle
        );
}


loadDebugControls();
updateCameraStatus();
loadRecordings();


setInterval(
    updateCameraStatus,
    3000
);
