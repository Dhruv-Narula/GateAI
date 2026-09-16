const browser =
    document.getElementById(
        "recordings-browser"
    );

const refreshButton =
    document.getElementById(
        "refresh-recordings"
    );

const selectAllRecordings =
    document.getElementById(
        "select-all-recordings"
    );

const deleteSelectedRecordings =
    document.getElementById(
        "delete-selected-recordings"
    );

const canDelete =
    browser.dataset.canDelete === "true";

let activePlayer = null;
let activePlayerRow = null;


function formatBytes(bytes) {
    const mb =
        bytes / (1024 * 1024);

    if (mb >= 1) {
        return `${mb.toFixed(1)} MB`;
    }

    return `${Math.round(
        bytes / 1024
    )} KB`;
}


function parseRecordingName(filename) {
    const baseName =
        filename.replace(
            /\.[^/.]+$/,
            ""
        );

    const parts =
        baseName.split("_");

    let time = parts[0] || "";
    let plate = "Unknown";
    let status = "Unknown";

    if (parts.length >= 2) {
        plate = parts[1];
    }

    if (parts.length >= 3) {
        status = parts[2];
    }

    return {
        time,
        plate,
        status,
    };
}


function formatRecordingTime(
    timeString
) {
    const match =
        timeString.match(
            /^(\d{2})-(\d{2})-(\d{2})$/
        );

    if (!match) {
        return timeString;
    }

    const hour =
        Number(match[1]);

    const minute =
        match[2];

    const suffix =
        hour >= 12
            ? "PM"
            : "AM";

    const displayHour =
        hour % 12 || 12;

    return (
        `${displayHour}:${minute} ${suffix}`
    );
}


function groupByFolder(recordings) {
    const groups = {};

    recordings.forEach(
        recording => {
            const folder =
                recording.folder ||
                "Unsorted";

            if (!groups[folder]) {
                groups[folder] = [];
            }

            groups[folder].push(
                recording
            );
        }
    );

    return groups;
}


function getSelectedPaths() {
    return Array.from(
        document.querySelectorAll(
            ".recording-select:checked"
        )
    ).map(
        checkbox =>
            checkbox.dataset.path
    );
}


function updateSelectionState() {
    if (!canDelete) {
        return;
    }

    const checkboxes =
        Array.from(
            document.querySelectorAll(
                ".recording-select"
            )
        );

    const selected =
        checkboxes.filter(
            checkbox =>
                checkbox.checked
        );

    if (deleteSelectedRecordings) {
        deleteSelectedRecordings.disabled =
            selected.length === 0;

        deleteSelectedRecordings.textContent =
            selected.length
                ? `Delete Selected (${selected.length})`
                : "Delete Selected";
    }

    if (selectAllRecordings) {
        selectAllRecordings.checked =
            checkboxes.length > 0
            && selected.length
                === checkboxes.length;

        selectAllRecordings.indeterminate =
            selected.length > 0
            && selected.length
                < checkboxes.length;
    }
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

                        "X-CSRFToken":
                            document
                                .querySelector(
                                    'meta[name="csrf-token"]'
                                )
                                .content,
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


async function deleteSelected() {
    const paths =
        getSelectedPaths();

    if (!paths.length) {
        return;
    }

    const confirmed =
        window.confirm(
            `Delete ${paths.length} selected recording${
                paths.length === 1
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
                "/api/recordings",
                {
                    method: "DELETE",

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

                    body: JSON.stringify(
                        {
                            paths,
                        }
                    ),
                }
            );

        const responseText =
            await response.text();

        let data = {};

        try {
            data = JSON.parse(
                responseText
            );
        } catch (parseError) {
            data = {};
        }

        if (!response.ok) {
            throw new Error(
                data.error ||
                responseText ||
                `Delete failed (${response.status})`
            );
        }

        await loadRecordings();

    } catch (error) {
        console.error(
            "Bulk recording delete failed:",
            error
        );

        window.alert(
            "Unable to delete selected recordings: "
            + error.message
        );
    }
}


function closeActivePlayer() {
    if (activePlayer) {
        activePlayer.pause();

        activePlayer.removeAttribute(
            "src"
        );

        activePlayer.load();
    }

    if (activePlayerRow) {
        activePlayerRow.remove();
    }

    activePlayer = null;
    activePlayerRow = null;
}


function openRecordingPlayer(
    recording,
    recordingRow
) {
    if (
        activePlayerRow
        && activePlayerRow.dataset.path
            === recording.path
    ) {
        closeActivePlayer();
        return;
    }

    closeActivePlayer();

    const playerRow =
        document.createElement(
            "div"
        );

    playerRow.className =
        "recording-player-row";

    playerRow.dataset.path =
        recording.path;

    const video =
        document.createElement(
            "video"
        );

    video.className =
        "recording-inline-video";

    video.controls = true;
    video.autoplay = true;
    video.preload = "metadata";
    video.src = recording.url;

    const closeButton =
        document.createElement(
            "button"
        );

    closeButton.type =
        "button";

    closeButton.className =
        "recording-player-close";

    closeButton.textContent =
        "Close";

    closeButton.addEventListener(
        "click",
        closeActivePlayer
    );

    const playerHeader =
        document.createElement(
            "div"
        );

    playerHeader.className =
        "recording-player-header";

    const title =
        document.createElement(
            "strong"
        );

    title.textContent =
        recording.name;

    playerHeader.appendChild(
        title
    );

    playerHeader.appendChild(
        closeButton
    );

    playerRow.appendChild(
        playerHeader
    );

    playerRow.appendChild(
        video
    );

    recordingRow.insertAdjacentElement(
        "afterend",
        playerRow
    );

    activePlayer =
        video;

    activePlayerRow =
        playerRow;

    video.play().catch(
        () => {}
    );
}


function createRecordingRow(
    recording
) {
    const parsed =
        parseRecordingName(
            recording.name
        );

    const row =
        document.createElement(
            "div"
        );

    row.className =
        "recording-file-row";

    if (canDelete) {
        const checkbox =
            document.createElement(
                "input"
            );

        checkbox.type =
            "checkbox";

        checkbox.className =
            "recording-select";

        checkbox.dataset.path =
            recording.path;

        checkbox.setAttribute(
            "aria-label",
            `Select ${recording.name}`
        );

        checkbox.addEventListener(
            "change",
            updateSelectionState
        );

        row.appendChild(
            checkbox
        );
    }

    const left =
        document.createElement(
            "div"
        );

    left.className =
        "recording-file-main";

    const titleRow =
        document.createElement(
            "div"
        );

    titleRow.className =
        "recording-title-row";

    const plate =
        document.createElement(
            "strong"
        );

    plate.className =
        "recording-plate";

    if (
        parsed.plate === "Unknown"
        || parsed.plate === "Pending"
    ) {
        plate.textContent =
            "Unknown Vehicle";
    } else {
        plate.textContent =
            parsed.plate;
    }

    const badge =
        document.createElement(
            "span"
        );

    badge.className =
        "recording-status-badge";

    if (
        parsed.status.toLowerCase()
        === "authorized"
    ) {
        badge.classList.add(
            "authorized"
        );

        badge.textContent =
            "Authorized";

    } else if (
        parsed.status.toLowerCase()
        === "unauthorized"
    ) {
        badge.classList.add(
            "unauthorized"
        );

        badge.textContent =
            "Unauthorized";

    } else {
        badge.classList.add(
            "unknown"
        );

        badge.textContent =
            "Unknown";
    }

    titleRow.appendChild(
        plate
    );

    titleRow.appendChild(
        badge
    );

    const meta =
        document.createElement(
            "span"
        );

    meta.className =
        "recording-meta";

    meta.textContent =
        `${formatRecordingTime(
            parsed.time
        )} · ${formatBytes(
            recording.size
        )}`;

    left.appendChild(
        titleRow
    );

    left.appendChild(
        meta
    );

    const actions =
        document.createElement(
            "div"
        );

    actions.className =
        "recording-file-actions";

    const playButton =
        document.createElement(
            "button"
        );

    playButton.type =
        "button";

    playButton.className =
        "secondary-button";

    playButton.textContent =
        "Play";

    playButton.addEventListener(
        "click",
        () => {
            openRecordingPlayer(
                recording,
                row
            );
        }
    );

    actions.appendChild(
        playButton
    );

    if (canDelete) {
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
            deleteButton
        );
    }

    row.appendChild(
        left
    );

    row.appendChild(
        actions
    );

    return row;
}


function createFolder(
    folderName,
    recordings
) {
    const folder =
        document.createElement(
            "section"
        );

    folder.className =
        "recording-folder";

    const header =
        document.createElement(
            "button"
        );

    header.type =
        "button";

    header.className =
        "recording-folder-header";

    const title =
        document.createElement(
            "strong"
        );

    title.textContent =
        folderName;

    const count =
        document.createElement(
            "span"
        );

    count.textContent =
        `${recordings.length} recording${
            recordings.length === 1
                ? ""
                : "s"
        }`;

    header.appendChild(
        title
    );

    header.appendChild(
        count
    );

    const contents =
        document.createElement(
            "div"
        );

    contents.className =
        "recording-folder-content";

    recordings.forEach(
        recording => {
            contents.appendChild(
                createRecordingRow(
                    recording
                )
            );
        }
    );

    header.addEventListener(
        "click",
        () => {
            contents.classList.toggle(
                "hidden"
            );
        }
    );

    folder.appendChild(
        header
    );

    folder.appendChild(
        contents
    );

    return folder;
}


async function loadRecordings() {
    closeActivePlayer();

    browser.textContent =
        "Loading recordings...";

    if (selectAllRecordings) {
        selectAllRecordings.checked =
            false;

        selectAllRecordings.indeterminate =
            false;
    }

    try {
        const response =
            await fetch(
                "/api/recordings"
            );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.error ||
                "Unable to load recordings"
            );
        }

        browser.innerHTML =
            "";

        if (
            !data.recordings
            || data.recordings.length === 0
        ) {
            browser.textContent =
                "No recordings yet.";

            updateSelectionState();

            return;
        }

        const groups =
            groupByFolder(
                data.recordings
            );

        Object.keys(groups)
            .sort()
            .reverse()
            .forEach(
                folderName => {
                    browser.appendChild(
                        createFolder(
                            folderName,
                            groups[
                                folderName
                            ]
                        )
                    );
                }
            );

        updateSelectionState();

    } catch (error) {
        console.error(
            error
        );

        browser.textContent =
            "Unable to load recordings.";
    }
}


refreshButton.addEventListener(
    "click",
    loadRecordings
);


if (selectAllRecordings) {
    selectAllRecordings.addEventListener(
        "change",
        () => {
            document
                .querySelectorAll(
                    ".recording-select"
                )
                .forEach(
                    checkbox => {
                        checkbox.checked =
                            selectAllRecordings
                                .checked;
                    }
                );

            updateSelectionState();
        }
    );
}


if (deleteSelectedRecordings) {
    deleteSelectedRecordings.addEventListener(
        "click",
        deleteSelected
    );
}


loadRecordings();
