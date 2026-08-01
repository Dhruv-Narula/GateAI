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
        const data = await response.json();

        renderVehicles(data.vehicles || []);
    } catch (error) {
        console.error(error);
        vehicleGrid.innerHTML = `
            <div class="empty-state">
                <h3>Unable to load vehicles</h3>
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
                    ${vehicle.authorized ? "Authorized" : "Blocked"}
                </span>
            </div>

            <div class="vehicle-plate">
                ${escapeHtml(vehicle.plate)}
            </div>

            <div class="vehicle-actions">
                <button
                    class="primary-button"
                    onclick="simulateVehicle('${encodeURIComponent(vehicle.plate)}')"
                >
                    Simulate
                </button>

                <button
                    class="danger-button"
                    onclick="deleteVehicle('${encodeURIComponent(vehicle.plate)}')"
                >
                    Delete
                </button>
            </div>
        </article>
    `).join("");
}

async function simulateVehicle(encodedPlate) {
    const plate = decodeURIComponent(encodedPlate);

    const response = await fetch(
        `/api/simulator/${encodeURIComponent(plate)}`,
        { method: "POST" },
    );

    if (!response.ok) {
        GateAIUI.showToast(
            "Simulation failed",
            "The detection could not be created.",
        );
        return;
    }

    GateAIUI.showToast(
        "Detection simulated",
        `${plate} was sent to the dashboard.`,
    );
}

async function deleteVehicle(encodedPlate) {
    const plate = decodeURIComponent(encodedPlate);

    if (!window.confirm(`Delete ${plate}?`)) {
        return;
    }

    const response = await fetch(
        `/api/vehicles/${encodeURIComponent(plate)}`,
        { method: "DELETE" },
    );

    if (!response.ok) {
        GateAIUI.showToast(
            "Delete failed",
            "The vehicle could not be removed.",
        );
        return;
    }

    await loadVehicles();
}

vehicleForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const payload = {
        plate: GateAIUI.byId("vehicle-plate").value,
        owner: GateAIUI.byId("vehicle-owner").value,
        vehicle: GateAIUI.byId("vehicle-name").value,
        authorized: GateAIUI.byId("vehicle-authorized").checked,
    };

    const response = await fetch("/api/vehicles", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
        GateAIUI.showToast(
            "Vehicle not added",
            data.error || "Something went wrong.",
        );
        return;
    }

    vehicleForm.reset();
    vehicleForm.classList.add("hidden");

    GateAIUI.showToast(
        "Vehicle added",
        `${data.vehicle.plate} is now in GateAI.`,
    );

    await loadVehicles();
});

GateAIUI.byId("show-add-vehicle").addEventListener("click", () => {
    vehicleForm.classList.remove("hidden");
    GateAIUI.byId("vehicle-plate").focus();
});

GateAIUI.byId("cancel-add-vehicle").addEventListener("click", () => {
    vehicleForm.classList.add("hidden");
});

GateAIUI.byId("simulate-unknown").addEventListener("click", async () => {
    const input = GateAIUI.byId("unknown-plate");
    const plate = input.value.trim() || "UNKNOWN";

    const response = await fetch("/api/simulator/unknown", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ plate }),
    });

    if (response.ok) {
        GateAIUI.showToast(
            "Unknown vehicle simulated",
            `${plate.toUpperCase()} was marked unauthorized.`,
        );

        input.value = "";
    }
});

GateAIUI.updateClock();
window.setInterval(GateAIUI.updateClock, 1000);

loadVehicles();
