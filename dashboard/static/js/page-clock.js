const clock = document.getElementById("current-time");

function updatePageClock() {
    if (!clock) {
        return;
    }

    clock.textContent = new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
    });
}

updatePageClock();
window.setInterval(updatePageClock, 1000);
