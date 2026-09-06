const scheduleList =
    GateAIUI.byId("schedule-list");

const scheduleForm =
    GateAIUI.byId("schedule-form");

function escapeHtml(value) {
    const element =
        document.createElement("div");

    element.textContent =
        String(value ?? "");

    return element.innerHTML;
}

function formatDay(day) {
    return day.charAt(0).toUpperCase()
        + day.slice(1);
}

function formatAction(action) {
    return action === "open"
        ? "Open Gate"
        : "Close Gate";
}

async function loadSchedules() {
    try {
        const response =
            await fetch("/api/schedules");

        const data =
            await response.json();

        renderSchedules(
            data.schedules || []
        );

    } catch (error) {
        console.error(
            "Schedule loading failed:",
            error,
        );
    }
}

function renderSchedules(schedules) {
    if (!schedules.length) {
        scheduleList.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">◷</div>
                <h3>No schedules configured</h3>
                <p>
                    Add your first gate schedule.
                </p>
            </div>
        `;

        return;
    }

    scheduleList.innerHTML =
        schedules.map(
            (schedule) => `
                <div class="schedule-row">
                    <div>
                        <strong>
                            ${escapeHtml(
                                schedule.name
                            )}
                        </strong>

                        <div class="muted">
                            ${formatDay(
                                schedule.day
                            )}
                            at
                            ${escapeHtml(
                                schedule.time
                            )}
                        </div>
                    </div>

                    <div>
                        ${formatAction(
                            schedule.action
                        )}
                    </div>

                    <label class="schedule-toggle">
                        <input
                            type="checkbox"
                            ${
                                schedule.enabled
                                    ? "checked"
                                    : ""
                            }
                            onchange="
                                toggleSchedule(
                                    '${schedule.id}',
                                    this.checked
                                )
                            "
                        >
                        Enabled
                    </label>

                    <button
                        class="danger-button"
                        onclick="
                            deleteSchedule(
                                '${schedule.id}'
                            )
                        "
                    >
                        Delete
                    </button>
                </div>
            `
        ).join("");
}

async function toggleSchedule(
    scheduleId,
    enabled,
) {
    await fetch(
        `/api/schedules/${scheduleId}/enabled`,
        {
            method: "PATCH",
            headers: {
                "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                "Content-Type":
                    "application/json",
            },
            body: JSON.stringify({
                enabled,
            }),
        },
    );
}

async function deleteSchedule(
    scheduleId,
) {
    if (
        !window.confirm(
            "Delete this schedule?"
        )
    ) {
        return;
    }

    await fetch(
        `/api/schedules/${scheduleId}`,
        {
            method: "DELETE",
            headers: {
                "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
            },
        },
    );

    GateAIUI.showToast(
        "Schedule deleted",
        "The automation rule was removed.",
    );

    await loadSchedules();
}

scheduleForm.addEventListener(
    "submit",
    async (event) => {
        event.preventDefault();

        const payload = {
            name:
                GateAIUI.byId(
                    "schedule-name"
                ).value,

            day:
                GateAIUI.byId(
                    "schedule-day"
                ).value,

            time:
                GateAIUI.byId(
                    "schedule-time"
                ).value,

            action:
                GateAIUI.byId(
                    "schedule-action"
                ).value,

            enabled: true,
        };

        const response = await fetch(
            "/api/schedules",
            {
                method: "POST",
                headers: {
                    "X-CSRFToken": document.querySelector('meta[name="csrf-token"]').content,
                    "Content-Type":
                        "application/json",
                },
                body:
                    JSON.stringify(payload),
            },
        );

        const data =
            await response.json();

        if (!response.ok) {
            GateAIUI.showToast(
                "Schedule not added",
                data.error ||
                    "Unable to save schedule.",
            );

            return;
        }

        scheduleForm.reset();
        scheduleForm.classList.add(
            "hidden"
        );

        GateAIUI.showToast(
            "Schedule added",
            `${data.schedule.name} was saved.`,
        );

        await loadSchedules();
    },
);

GateAIUI.byId(
    "show-schedule-form"
).addEventListener(
    "click",
    () => {
        scheduleForm.classList.remove(
            "hidden"
        );
    },
);

GateAIUI.byId(
    "cancel-schedule"
).addEventListener(
    "click",
    () => {
        scheduleForm.classList.add(
            "hidden"
        );
    },
);

GateAIUI.updateClock();

window.setInterval(
    GateAIUI.updateClock,
    1000,
);

loadSchedules();
