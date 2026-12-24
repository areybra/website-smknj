(function ($) {
    "use strict";

    var teksPilihMapel = "Pilih mata pelajaran terlebih dahulu";
    var teksGuruKosong = "Belum ada guru untuk mata pelajaran ini";

    function ambilBaris(element) {
        return element.closest("tr.form-row") || element.closest(".form-row");
    }

    function simpanOpsiGuru(guru) {
        if (guru._opsiLengkap) {
            return;
        }
        guru._opsiLengkap = Array.prototype.map.call(guru.options, function (option) {
            return {
                value: option.value,
                text: option.textContent,
                mapelIds: (option.dataset.mapelIds || "").split(/\s+/).filter(Boolean),
            };
        });
    }

    function isiGuru(row, pertahankanPilihan) {
        if (!row) {
            return;
        }
        var mapel = row.querySelector('select[name$="-mata_pelajaran"]');
        var guru = row.querySelector('select[name$="-guru"]');
        if (!mapel || !guru) {
            return;
        }

        simpanOpsiGuru(guru);
        var pilihanSekarang = pertahankanPilihan ? String(guru.value || "") : "";
        var mapelId = String(mapel.value || "");
        var semuaOpsi = guru._opsiLengkap || [];
        var opsiKosong = semuaOpsi.find(function (item) {
            return item.value === "";
        });
        var guruTerkait = semuaOpsi.filter(function (item) {
            return item.value && mapelId && item.mapelIds.indexOf(mapelId) !== -1;
        });

        guru.innerHTML = "";
        var placeholder = document.createElement("option");
        placeholder.value = "";
        if (!mapelId) {
            placeholder.textContent = teksPilihMapel;
        } else if (!guruTerkait.length) {
            placeholder.textContent = teksGuruKosong;
        } else {
            placeholder.textContent = opsiKosong ? opsiKosong.text : "---------";
        }
        guru.appendChild(placeholder);

        guruTerkait.forEach(function (item) {
            var option = document.createElement("option");
            option.value = item.value;
            option.textContent = item.text;
            option.dataset.mapelIds = item.mapelIds.join(" ");
            if (item.value === pilihanSekarang) {
                option.selected = true;
            }
            guru.appendChild(option);
        });

        var adaPilihan = Boolean(mapelId && guruTerkait.length);
        guru.disabled = !adaPilihan;
        if (!adaPilihan) {
            placeholder.selected = true;
        }
    }

    function siapkanBaris(row) {
        if (!row || row.classList.contains("empty-form") || row._jadwalGuruSiap) {
            return;
        }
        row._jadwalGuruSiap = true;
        var mapel = row.querySelector('select[name$="-mata_pelajaran"]');
        if (mapel) {
            row._mapelTerakhir = String(mapel.value || "");
        }
        isiGuru(row, true);
    }

    $(function () {
        $("tr.form-row")
            .not(".empty-form")
            .each(function () {
                siapkanBaris(this);
            });

        $(document).on("change", 'select[name$="-mata_pelajaran"]', function () {
            var row = ambilBaris(this);
            if (!row || row.classList.contains("empty-form")) {
                return;
            }
            siapkanBaris(row);
            var mapelId = String(this.value || "");
            if (row._mapelTerakhir === mapelId) {
                return;
            }
            row._mapelTerakhir = mapelId;
            isiGuru(row, false);
        });

        $(document).on("formset:added", function (event) {
            var element = event.target;
            if (element && element.matches && element.matches("tr.form-row")) {
                siapkanBaris(element);
            }
        });
    });
})(window.django && window.django.jQuery ? window.django.jQuery : window.jQuery);
