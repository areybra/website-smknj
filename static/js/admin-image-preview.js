(function () {
    "use strict";

    document.querySelectorAll("[data-admin-image-widget]").forEach(function (widget) {
        var input = widget.querySelector('input[type="file"]');
        var preview = widget.querySelector("[data-admin-image-preview]");
        if (!input || !preview) {
            return;
        }

        var clearCheckbox = widget.querySelector('input[type="checkbox"][name$="-clear"]');

        input.addEventListener("change", function () {
            var file = input.files && input.files[0];
            if (!file || !file.type || file.type.indexOf("image/") !== 0) {
                return;
            }

            if (preview.dataset.objectUrl) {
                URL.revokeObjectURL(preview.dataset.objectUrl);
            }
            var objectUrl = URL.createObjectURL(file);
            preview.dataset.objectUrl = objectUrl;

            var image = preview.querySelector("img");
            if (!image) {
                image = document.createElement("img");
                preview.appendChild(image);
            }
            image.src = objectUrl;
            image.alt = "Pratinjau gambar baru";
            preview.href = objectUrl;
            preview.target = "_blank";
            preview.rel = "noopener noreferrer";
            preview.title = "Buka gambar di tab baru";
            preview.hidden = false;
            preview.classList.remove("is-cleared");

            if (clearCheckbox) {
                clearCheckbox.checked = false;
            }
        });

        if (clearCheckbox) {
            clearCheckbox.addEventListener("change", function () {
                preview.classList.toggle("is-cleared", clearCheckbox.checked);
            });
        }
    });
})();
