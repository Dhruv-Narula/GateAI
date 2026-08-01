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
            const statusClass =
                record.authorized
                    ? "status-authorized"
                    : "status-unauthorized";

            const statusText =
                record.authorized
                    ? "Authorized"
                    : "Unauthorized";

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
                            ${escapeHtml(record.plate)}
                        </strong>
                    </td>

                    <td>
                        ${escapeHtml(record.owner)}
                    </td>

                    <td>
                        ${escapeHtml(record.vehicle)}
                    </td>

                    <td>
                        ${Number(
                            record.confidence || 0
                        ).toFixed(1)}%
                    </td>

                    <td>
                        <strong class="${statusClass}">
                            ${statusText}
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
    const parameters = new URLSearchParams({
        authorization: filterInput.value,
        plate: searchInput.value.trim(),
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

        const data = await response.json();
        renderHistory(data.detections || []);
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
        window.clearTimeout(searchTimer);

        searchTimer = window.setTimeout(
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
        const confirmed = window.confirm(
            "Delete all detection history?"
        );

        if (!confirmed) {
            return;
        }

        const response = await fetch(
            "/api/history",
            {
                method: "DELETE",
            },
        );

        if (response.ok) {
            GateAIUI.showToast(
                "History cleared",
                "All detection records were deleted.",
            );

            await loadHistory();
        }
    },
);

GateAISocket.socket.on(
    "history_update",
    () => {
        loadHistory();
    },
);

GateAIUI.updateClock();

window.setInterval(
    GateAIUI.updateClock,
    1000,
);

loadHistory();
