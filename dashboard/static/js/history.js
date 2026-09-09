const historyBody =
    GateAIUI.byId("history-body");

const searchInput =
    GateAIUI.byId("history-search");

const filterInput =
    GateAIUI.byId("history-filter");

const selectAllHistory =
    GateAIUI.byId("select-all-history");

const deleteSelectedHistory =
    GateAIUI.byId(
        "delete-selected-history"
    );

const clearHistoryButton =
    GateAIUI.byId("clear-history");


function escapeHtml(value) {
    const element =
        document.createElement("div");

    element.textContent =
        String(value ?? "");

    return element.innerHTML;
}


function formatTimestamp(timestamp) {
    const date =
        new Date(timestamp);

    if (
        Number.isNaN(
            date.getTime()
        )
    ) {
        return timestamp;
    }

    return date.toLocaleString(
        [],
        {
            year: "numeric",
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
        }
    );
}


function getSelectedHistoryIds() {
    return Array.from(
        document.querySelectorAll(
            ".history-select:checked"
        )
    ).map(
        (checkbox) =>
            Number(
                checkbox.dataset.id
            )
    );
}


function updateSelectionState() {
    const checkboxes =
        Array.from(
            document.querySelectorAll(
                ".history-select"
            )
        );

    const selected =
        checkboxes.filter(
            (checkbox) =>
                checkbox.checked
        );

    if (deleteSelectedHistory) {
        deleteSelectedHistory.disabled =
            selected.length === 0;

        deleteSelectedHistory.textContent =
            selected.length > 0
                ? `Delete Selected (${selected.length})`
                : "Delete Selected";
    }

    if (selectAllHistory) {
        selectAllHistory.checked =
            checkboxes.length > 0
            && selected.length
                === checkboxes.length;

        selectAllHistory.indeterminate =
            selected.length > 0
            && selected.length
                < checkboxes.length;
    }
}


function renderHistory(records) {
    const canSelect =
        Boolean(
            selectAllHistory
        );

    const columnCount =
        canSelect
            ? 9
            : 8;

    if (!records.length) {
        historyBody.innerHTML = `
            <tr>
                <td colspan="${columnCount}">
                    No matching detections.
                </td>
            </tr>
        `;

        if (selectAllHistory) {
            selectAllHistory.checked =
                false;

            selectAllHistory.indeterminate =
                false;
        }

        updateSelectionState();

        return;
    }

    historyBody.innerHTML =
        records
            .map(
                (record) => {
                    const isSchedule =
                        record.event_type
                            === "schedule";

                    const isManualGate =
                        record.event_type
                            === "manual_gate";

                    const isGateEvent =
                        isSchedule
                        || isManualGate;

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
                            : escapeHtml(
                                record.plate
                            );

                    const ownerCell =
                        isManualGate
                            ? "Manual"
                            : escapeHtml(
                                record.owner
                            );

                    const vehicleCell =
                        isSchedule
                            ? "Scheduled gate action"
                            : isManualGate
                                ? "Manual gate action"
                                : escapeHtml(
                                    record.vehicle
                                );

                    const confidenceCell =
                        isGateEvent
                            ? "—"
                            : `${Number(
                                record.confidence
                                || 0
                            ).toFixed(1)}%`;

                    const renderedStatusClass =
                        isGateEvent
                            ? "status-neutral"
                            : statusClass;

                    const selectCell =
                        canSelect
                            ? `
                                <td>
                                    <input
                                        class="history-select"
                                        type="checkbox"
                                        data-id="${Number(
                                            record.id
                                        )}"
                                        aria-label="Select history record"
                                    >
                                </td>
                            `
                            : "";

                    return `
                        <tr>
                            ${selectCell}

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
                                    ${escapeHtml(
                                        statusText
                                    )}
                                </strong>
                            </td>

                            <td>
                                ${escapeHtml(
                                    record.gate_action
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    record.source
                                )}
                            </td>
                        </tr>
                    `;
                }
            )
            .join("");

    document
        .querySelectorAll(
            ".history-select"
        )
        .forEach(
            (checkbox) => {
                checkbox.addEventListener(
                    "change",
                    updateSelectionState
                );
            }
        );

    if (selectAllHistory) {
        selectAllHistory.checked =
            false;

        selectAllHistory.indeterminate =
            false;
    }

    updateSelectionState();
}


async function loadHistory() {
    const parameters =
        new URLSearchParams(
            {
                authorization:
                    filterInput.value,

                plate:
                    searchInput.value.trim(),

                limit: "200",
            }
        );

    try {
        const response =
            await fetch(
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
            error
        );

        const columnCount =
            selectAllHistory
                ? 9
                : 8;

        historyBody.innerHTML = `
            <tr>
                <td colspan="${columnCount}">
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
                300
            );
    }
);


filterInput.addEventListener(
    "change",
    loadHistory
);


GateAIUI.byId(
    "refresh-history"
).addEventListener(
    "click",
    loadHistory
);


if (selectAllHistory) {
    selectAllHistory.addEventListener(
        "change",
        () => {
            document
                .querySelectorAll(
                    ".history-select"
                )
                .forEach(
                    (checkbox) => {
                        checkbox.checked =
                            selectAllHistory.checked;
                    }
                );

            updateSelectionState();
        }
    );
}


if (deleteSelectedHistory) {
    deleteSelectedHistory.addEventListener(
        "click",
        async () => {
            const ids =
                getSelectedHistoryIds();

            if (!ids.length) {
                return;
            }

            const confirmed =
                window.confirm(
                    `Delete ${ids.length} selected history record${
                        ids.length === 1
                            ? ""
                            : "s"
                    }?`
                );

            if (!confirmed) {
                return;
            }

            try {
                const response =
                    await fetch(
                        "/api/history/selected",
                        {
                            method:
                                "DELETE",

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
                                    {
                                        ids,
                                    }
                                ),
                        }
                    );

                const data =
                    await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.error
                        || "Delete failed."
                    );
                }

                GateAIUI.showToast(
                    "History deleted",
                    `${data.deleted} record${
                        data.deleted === 1
                            ? ""
                            : "s"
                    } deleted.`
                );

                await loadHistory();

            } catch (error) {
                console.error(
                    "History bulk delete failed:",
                    error
                );

                GateAIUI.showToast(
                    "Delete failed",
                    error.message
                    || "Unable to delete selected history."
                );
            }
        }
    );
}


if (clearHistoryButton) {
    clearHistoryButton.addEventListener(
        "click",
        async () => {
            const confirmed =
                window.confirm(
                    "Delete all detection history?"
                );

            if (!confirmed) {
                return;
            }

            try {
                const response =
                    await fetch(
                        "/api/history",
                        {
                            method:
                                "DELETE",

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
                        data.error
                        || "Delete failed."
                    );
                }

                GateAIUI.showToast(
                    "History cleared",
                    `${data.deleted} record${
                        data.deleted === 1
                            ? ""
                            : "s"
                    } deleted.`
                );

                await loadHistory();

            } catch (error) {
                console.error(
                    "History clear failed:",
                    error
                );

                GateAIUI.showToast(
                    "Clear failed",
                    error.message
                    || "Unable to clear history."
                );
            }
        }
    );
}


loadHistory();
