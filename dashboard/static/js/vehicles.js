const vehicleGrid = GateAIUI.byId("vehicle-grid");
const vehicleForm = GateAIUI.byId("vehicle-form");

function escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = String(value ?? "");
    return element.innerHTML;
}

async function loadVehicles() {
    try {
        const response = await fetch("/api/vehicles");

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        renderVehicles(data.vehicles || []);
    } catch (error) {
        console.error("Unable to load vehicles:", error);

        vehicleGrid.innerHTML = `
            <div class="empty-state">
                <h3>Unable to load vehicles</h3>
                <p>GateAI could not retrieve the vehicle database.</p>
            </div>
        `;
    }
}

function renderVehicles(vehicles) {
    if (vehicles.length === 0) {
        vehicleGrid.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">◆</div>
                <h3>No vehicles added</h3>
                <p>Add your first vehicle above.</p>
            </div>
        `;

        return;
    }

    vehicleGrid.innerHTML = vehicles.map((vehicle) => `
        <article class="vehicle-card">
            <div class="vehicle-card-header">
                <div>
                    <h3>${escapeHtml(vehicle.owner)}</h3>
                    <p>${escapeHtml(vehicle.vehicle)}</p>
                </div>

                <span class="${
                    vehicle.authorized
                        ? "vehicle-badge authorized"
                        : "vehicle-badge blocked"
                }">
                    ${
                        vehicle.authorized
                            ? "Authorized"
                            : "Blocked"
                    }
                </span>
            </div>

            <div class="vehicle-plate">
                ${escapeHtml(vehicle.plate)}
            </div>

            <div class="vehicle-actions">
                <button
                    class="primary-button"
                    onclick="simulateVehicle(
                        '${encodeURIComponent(vehicle.plate)}'
                    )"
                >
                    Simulate
                </button>

                <button
                    class="danger-button"
                    onclick="deleteVehicle(
                        '${encodeURIComponent(vehicle.plate)}'
                    )"
                >
                    Delete
                </button>
            </div>
        </article>
    `).join("");
}

async function simulateVehicle(encodedPlate) {
    const plate = decodeURIComponent(encodedPlate);

    try {
        const response = await fetch(
            `/api/simulator/${encodeURIComponent(plate)}`,
            {
                method: "POST",
                headers: {
                    "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                },
            },
        );

        const data = await response.json();

        if (!response.ok) {
            GateAIUI.showToast(
                "Simulation failed",
                data.error ||
                    "The detection could not be created.",
            );

            return;
        }

        const detection = data.detection || {};

        const authorized =
            detection.authorized === true ||
            detection.authorized === 1 ||
            detection.authorized === "true";

        const detectedPlate =
            detection.plate ||
            detection.last_plate ||
            plate;

        const owner =
            detection.owner ||
            "Unknown";

        const confidence =
            Number(
                detection.confidence || 0
            ).toFixed(1);

        if (authorized) {
            GateAIUI.showToast(
                `${owner} authorized`,
                `${detectedPlate} • ${confidence}% confidence`,
            );
        } else {
            GateAIUI.showToast(
                "Unauthorized vehicle",
                `${detectedPlate} • Access denied`,
            );
        }
    } catch (error) {
        console.error(
            "Vehicle simulation failed:",
            error,
        );

        GateAIUI.showToast(
            "Simulation failed",
            "GateAI could not process the detection.",
        );
    }
}

async function deleteVehicle(encodedPlate) {
    const plate = decodeURIComponent(encodedPlate);

    const confirmed = window.confirm(
        `Delete ${plate}?`
    );

    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(
            `/api/vehicles/${encodeURIComponent(plate)}`,
            {
                method: "DELETE",
                headers: {
                "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                },
            },
        );

        const data = await response.json();

        if (!response.ok) {
            GateAIUI.showToast(
                "Delete failed",
                data.error ||
                    "The vehicle could not be removed.",
            );

            return;
        }

        GateAIUI.showToast(
            "Vehicle deleted",
            `${plate} was removed from GateAI.`,
        );

        await loadVehicles();
    } catch (error) {
        console.error(
            "Vehicle delete failed:",
            error,
        );

        GateAIUI.showToast(
            "Delete failed",
            "GateAI could not remove the vehicle.",
        );
    }
}

vehicleForm.addEventListener(
    "submit",
    async (event) => {
        event.preventDefault();

        const payload = {
            plate:
                GateAIUI.byId(
                    "vehicle-plate"
                ).value,

            owner:
                GateAIUI.byId(
                    "vehicle-owner"
                ).value,

            vehicle:
                GateAIUI.byId(
                    "vehicle-name"
                ).value,

            authorized:
                GateAIUI.byId(
                    "vehicle-authorized"
                ).checked,
        };

        try {
            const response = await fetch(
                "/api/vehicles",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                    },

                    body:
                        JSON.stringify(payload),
                },
            );

            const data =
                await response.json();

            if (!response.ok) {
                GateAIUI.showToast(
                    "Vehicle not added",
                    data.error ||
                        "Something went wrong.",
                );

                return;
            }

            vehicleForm.reset();

            GateAIUI.byId(
                "vehicle-authorized"
            ).checked = true;

            vehicleForm.classList.add(
                "hidden"
            );

            GateAIUI.showToast(
                "Vehicle added",
                `${data.vehicle.plate} is now in GateAI.`,
            );

            await loadVehicles();
        } catch (error) {
            console.error(
                "Vehicle add failed:",
                error,
            );

            GateAIUI.showToast(
                "Vehicle not added",
                "GateAI could not save the vehicle.",
            );
        }
    },
);

GateAIUI.byId(
    "show-add-vehicle"
).addEventListener(
    "click",
    () => {
        vehicleForm.classList.remove(
            "hidden"
        );

        GateAIUI.byId(
            "vehicle-plate"
        ).focus();
    },
);

GateAIUI.byId(
    "cancel-add-vehicle"
).addEventListener(
    "click",
    () => {
        vehicleForm.classList.add(
            "hidden"
        );
    },
);

GateAIUI.byId(
    "simulate-unknown"
).addEventListener(
    "click",
    async () => {
        const input =
            GateAIUI.byId(
                "unknown-plate"
            );

        const plate =
            input.value.trim() ||
            "UNKNOWN";

        try {
            const response = await fetch(
                "/api/simulator/unknown",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                    },

                    body: JSON.stringify({
                        plate,
                    }),
                },
            );

            const data =
                await response.json();

            if (!response.ok) {
                GateAIUI.showToast(
                    "Simulation failed",
                    data.error ||
                        "The detection could not be created.",
                );

                return;
            }

            const detection =
                data.detection || {};

            const detectedPlate =
                detection.plate ||
                detection.last_plate ||
                plate.toUpperCase();

            const confidence =
                Number(
                    detection.confidence ||
                    0
                ).toFixed(1);

            GateAIUI.showToast(
                "Unauthorized vehicle",
                `${detectedPlate} • ${confidence}% confidence • Access denied`,
            );

            input.value = "";
        } catch (error) {
            console.error(
                "Unknown simulation failed:",
                error,
            );

            GateAIUI.showToast(
                "Simulation failed",
                "GateAI could not process the detection.",
            );
        }
    },
);

GateAIUI.updateClock();

window.setInterval(
    GateAIUI.updateClock,
    1000,
);

loadVehicles();
