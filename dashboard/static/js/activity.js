const MAX_ACTIVITY_ITEMS = 12;
const activityItems = [];

function formatActivityTime(timestamp) {
    return new Date(timestamp).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
    });
}

function renderActivity() {
    const container = GateAIUI.byId("activity-content");

    if (!container) {
        return;
    }

    if (activityItems.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">◎</div>
                <div>No recent activity</div>
            </div>
        `;
        return;
    }

    container.innerHTML = activityItems
        .map((item) => {
            const statusClass = item.authorized
                ? "status-authorized"
                : "status-unauthorized";

            const statusText = item.authorized
                ? "Authorized"
                : "Unauthorized";

            const actionText = item.authorized
                ? "Gate access approved"
                : "Gate remained closed";

            return `
                <div class="activity-row">
                    <div class="activity-time">
                        ${formatActivityTime(item.timestamp)}
                    </div>

                    <div class="activity-main">
                        <strong>${item.plate}</strong>
                        <span>${item.owner}</span>
                    </div>

                    <div class="activity-result">
                        <strong class="${statusClass}">
                            ${statusText}
                        </strong>
                        <span>${actionText}</span>
                    </div>
                </div>
            `;
        })
        .join("");
}

function addDetectionActivity(data) {
    const plate = data.last_plate || "Unknown plate";

    const duplicate = activityItems.some(
        (item) =>
            item.plate === plate &&
            Date.now() - item.timestamp < 3000,
    );

    if (duplicate) {
        return;
    }

    activityItems.unshift({
        plate,
        owner: data.owner || "Unknown",
        confidence: Number(data.confidence || 0),
        authorized: data.authorized === true,
        timestamp: Date.now(),
    });

    if (activityItems.length > MAX_ACTIVITY_ITEMS) {
        activityItems.pop();
    }

    renderActivity();
}

window.GateAIActivity = {
    addDetectionActivity,
    renderActivity,
};
