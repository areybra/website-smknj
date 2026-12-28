(function () {
    "use strict";

    const wrapper = document.querySelector("[data-sortable-reorder]");
    if (!wrapper || wrapper.dataset.sortableEnabled !== "true") {
        return;
    }

    const tbody = document.querySelector("#result_list tbody");
    if (!tbody) {
        return;
    }

    const reorderUrl = wrapper.dataset.reorderUrl;
    const statusElement = wrapper.querySelector(".sortable-admin-status");
    const rows = Array.from(tbody.querySelectorAll("tr")).filter(function (row) {
        return row.querySelector('input[name="_selected_action"]');
    });
    let draggedRow = null;

    function setStatus(message, isError) {
        if (!statusElement) {
            return;
        }
        statusElement.textContent = message;
        statusElement.classList.toggle("sortable-admin-status--error", isError);
    }

    function getCsrfToken() {
        const input = document.querySelector(
            "#changelist-form input[name=csrfmiddlewaretoken]"
        );
        return input ? input.value : "";
    }

    async function saveOrder() {
        const ids = Array.from(
            tbody.querySelectorAll("tr[data-sortable-id]")
        ).map(function (row) {
            return Number(row.dataset.sortableId);
        });

        try {
            const response = await fetch(reorderUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCsrfToken(),
                },
                body: JSON.stringify({ ids: ids }),
            });
            if (!response.ok) {
                throw new Error("Reorder request failed");
            }
            setStatus("Urutan tersimpan.", false);
        } catch (error) {
            setStatus(
                "Gagal menyimpan urutan. Muat ulang halaman lalu coba lagi.",
                true
            );
        }
    }

    rows.forEach(function (row) {
        const checkbox = row.querySelector('input[name="_selected_action"]');
        if (!checkbox) {
            return;
        }
        row.dataset.sortableId = checkbox.value;

        const handle = document.createElement("button");
        handle.type = "button";
        handle.className = "sortable-drag-handle";
        handle.draggable = true;
        handle.setAttribute("aria-label", "Ubah urutan");
        handle.title = "Ubah urutan";
        handle.textContent = "⋮⋮";

        const firstCell = row.querySelector("td, th");
        if (firstCell) {
            firstCell.insertBefore(handle, firstCell.firstChild);
        } else {
            row.appendChild(handle);
        }

        row.addEventListener("dragstart", function (event) {
            draggedRow = row;
            row.classList.add("sortable-row-dragging");
            if (event.dataTransfer) {
                event.dataTransfer.effectAllowed = "move";
                event.dataTransfer.setData("text/plain", row.dataset.sortableId);
            }
        });

        row.addEventListener("dragover", function (event) {
            if (!draggedRow || draggedRow === row) {
                return;
            }
            event.preventDefault();
            if (event.dataTransfer) {
                event.dataTransfer.dropEffect = "move";
            }
            const rect = row.getBoundingClientRect();
            const insertAfter = event.clientY > rect.top + rect.height / 2;
            row.classList.add("sortable-drop-target");
            if (insertAfter) {
                tbody.insertBefore(draggedRow, row.nextSibling);
            } else {
                tbody.insertBefore(draggedRow, row);
            }
        });

        row.addEventListener("dragleave", function () {
            row.classList.remove("sortable-drop-target");
        });

        row.addEventListener("drop", function (event) {
            event.preventDefault();
        });

        row.addEventListener("dragend", function () {
            row.classList.remove("sortable-row-dragging");
            tbody
                .querySelectorAll(".sortable-drop-target")
                .forEach(function (target) {
                    target.classList.remove("sortable-drop-target");
                });
            draggedRow = null;
            saveOrder();
        });
    });
})();
