const byId = (id) => document.getElementById(id);

function setService(dotId, textId, online, onlineText, offlineText) {
    const dot = byId(dotId);
    const text = byId(textId);

    if (!dot || !text) {
        return;
    }

    dot.className = `service-dot ${online ? "online" : "offline"}`;
    text.textContent = online ? onlineText : offlineText;
}

function setProgress(id, value) {
    const element = byId(id);

    if (!element) {
        return;
    }

    const safeValue = Math.min(
        Math.max(Number(value) || 0, 0),
        100,
    );

    element.style.width = `${safeValue}%`;
}

function updateClock() {
    const clock = byId("current-time");

    if (!clock) {
        return;
    }

    clock.textContent = new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
    });
}

function showToast(title, message) {
    const toast = byId("toast");

    if (!toast) {
        return;
    }

    byId("toast-title").textContent = title;
    byId("toast-message").textContent = message;

    toast.classList.add("visible");

    window.clearTimeout(window.toastTimer);

    window.toastTimer = window.setTimeout(() => {
        toast.classList.remove("visible");
    }, 3500);
}

function updateAuthorization(authorized) {
    const element = byId("authorization");

    if (!element) {
        return;
    }

    if (authorized === true) {
        element.textContent = "Authorized";
        element.className = "status-authorized";
    } else if (authorized === false) {
        element.textContent = "Unauthorized";
        element.className = "status-unauthorized";
    } else {
        element.textContent = "Waiting";
        element.className = "status-neutral";
    }
}

function updateTemperature(value) {
    const element = byId("cpu-temperature");

    if (!element) {
        return;
    }

    if (value == null) {
        element.textContent = "--°C";
        return;
    }

    const temperature = Number(value);
    element.textContent = `${temperature.toFixed(1)}°C`;

    element.dataset.health =
        temperature >= 80
            ? "critical"
            : temperature >= 70
                ? "hot"
                : temperature >= 60
                    ? "warm"
                    : "healthy";
}

function setBackendOnline(online) {
    const indicator = document.querySelector(".system-online");

    if (!indicator) {
        return;
    }

    indicator.classList.toggle("offline", !online);

    const label = indicator.lastChild;

    if (label && label.nodeType === Node.TEXT_NODE) {
        label.textContent = online
            ? " System Online"
            : " System Offline";
    }
}

window.GateAIUI = {
    byId,
    setService,
    setProgress,
    updateClock,
    showToast,
    updateAuthorization,
    updateTemperature,
    setBackendOnline,
};
