const historyBody =
    GateAIUI.byId("history-body");

const searchInput =
    GateAIUI.byId("history-search");

const filterInput =
    GateAIUI.byId("history-filter");


function escapeHtml(value) {
    const element =
        document.createElement("div");

    element.textContent = String(value ?? "");

    return element.innerHTML;
}


function formatTimestamp(timestamp) {
    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return timestamp;
    }

    return date.toLocaleString([], {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
    });
}


function renderHistory(records) {
    if (!records.length) {
        historyBody.innerHTML = `
            <tr>
                <td colspan="8">
                    No matching detections.
                </td>
            </tr>
        `;

        return;
    }

    historyBody.innerHTML = records
        .map((record) => {
            const isSchedule =
                record.event_type === "schedule";

            const isManualGate =
                record.event_type === "manual_gate";

            const isGateEvent =
                isSchedule || isManualGate;


            const statusClass =
                record.authorized
                    ? "status-authorized"
                    : "status-unauthorized";


            const statusText =
                isGateEvent
                    ? record.gate_action
                    : (
                        record.authorized
                            ? "Authorized"
                            : "Unauthorized"
                    );


            const plateCell =
                isGateEvent
                    ? "—"
                    : escapeHtml(record.plate);


            const ownerCell =
                isManualGate
                    ? "Manual"
                    : escapeHtml(record.owner);


            const vehicleCell =
                isSchedule
                    ? "Scheduled gate action"
                    : isManualGate
                        ? "Manual gate action"
                        : escapeHtml(record.vehicle);


            const confidenceCell =
                isGateEvent
                    ? "—"
                    : `${Number(
                        record.confidence || 0
                    ).toFixed(1)}%`;


            const renderedStatusClass =
                isGateEvent
                    ? "status-neutral"
                    : statusClass;

            return `
                <tr>
                    <td>
                        ${escapeHtml(
                            formatTimestamp(
                                record.timestamp
                            )
                        )}
                    </td>

                    <td>
                        <strong>
                            ${plateCell}
                        </strong>
                    </td>

                    <td>
                        ${ownerCell}
                    </td>

                    <td>
                        ${vehicleCell}
                    </td>

                    <td>
                        ${confidenceCell}
                    </td>

                    <td>
                        <strong class="${renderedStatusClass}">
                            ${escapeHtml(statusText)}
                        </strong>
                    </td>

                    <td>
                        ${escapeHtml(
                            record.gate_action
                        )}
                    </td>

                    <td>
                        ${escapeHtml(record.source)}
                    </td>
                </tr>
            `;
        })
        .join("");
}


async function loadHistory() {
    const parameters =
        new URLSearchParams({
            authorization:
                filterInput.value,

            plate:
                searchInput.value.trim(),

            limit: "200",
        });

    try {
        const response = await fetch(
            `/api/history?${parameters}`
        );

        if (!response.ok) {
            throw new Error(
                `HTTP ${response.status}`
            );
        }

        const data =
            await response.json();

        renderHistory(
            data.detections || []
        );

    } catch (error) {
        console.error(
            "History loading failed:",
            error,
        );

        historyBody.innerHTML = `
            <tr>
                <td colspan="8">
                    Unable to load history.
                </td>
            </tr>
        `;
    }
}


let searchTimer = null;

searchInput.addEventListener(
    "input",
    () => {
        window.clearTimeout(
            searchTimer
        );

        searchTimer =
            window.setTimeout(
                loadHistory,
                300,
            );
    },
);


filterInput.addEventListener(
    "change",
    loadHistory,
);


GateAIUI.byId(
    "refresh-history"
).addEventListener(
    "click",
    loadHistory,
);


GateAIUI.byId(
    "clear-history"
).addEventListener(
    "click",
    async () => {
        const confirmed =
            window.confirm(
                "Delete all detection history?"
            );

        if (!confirmed) {
            return;
        }

        const response =
            await fetch(
                "/api/history",
                {
                    method: "DELETE",
                    headers: {
                        "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                    },
                },
            );

        if (response.ok) {
            GateAIUI.showToast(
                "History cleared",
                "All history records were deleted.",
            );

            await loadHistory();
        }
    },
);


if (
    typeof GateAISocket !==
    "undefined"
) {
    GateAISocket.socket.on(
        "history_update",
        () => {
            loadHistory();
        },
    );
}


GateAIUI.updateClock();

window.setInterval(
    GateAIUI.updateClock,
    1000,
);

loadHistory();
