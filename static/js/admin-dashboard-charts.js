(function () {
    "use strict";

    var root = document.getElementById("admin-dashboard-analytics");
    var dataScript = document.getElementById("admin-dashboard-initial-data");
    if (!root || !dataScript) {
        return;
    }

    var statusEl = document.getElementById("admin-dashboard-status");
    var refreshBtn = document.getElementById("admin-dashboard-refresh");
    var refreshMs = parseInt(root.dataset.refreshMs, 10) || 30000;
    var refreshSeconds = Math.round(refreshMs / 1000);
    var apiUrl = root.dataset.dashboardApi;
    var FONT = "Inter, sans-serif";
    var COLORS = {
        primary: "#0047AB",
        primaryDark: "#003380",
        accent: "#00697A",
        tech: "#0086A8",
        warm: "#B45309",
        highlight: "#F2B84B",
        surface: "#FFFDF8",
        sand: "#EDE6D8",
        line: "#DED5C6",
        ink: "#0A192F",
        muted: "#475569"
    };
    var CONTENT_COLORS = {
        "Berita": COLORS.primary,
        "Pengumuman": COLORS.accent,
        "Ekstrakurikuler": COLORS.tech,
        "Galeri Foto": COLORS.warm
    };
    var STAFF_COLORS = {
        "Produktif": COLORS.primary,
        "Umum": COLORS.warm
    };
    var FLOW_TARGET_COLORS = {
        "Guru & Staff": COLORS.primary,
        "Laboratorium": COLORS.accent,
        "Mitra Industri": COLORS.tech,
        "Galeri Foto": COLORS.warm
    };
    var AXIS_LABEL = { color: COLORS.muted, fontFamily: FONT, fontSize: 10 };
    var AXIS_LINE = { lineStyle: { color: COLORS.line } };
    var SPLIT_LINE = { lineStyle: { color: COLORS.sand, type: "dashed" } };
    var TOOLTIP = {
        backgroundColor: COLORS.ink,
        borderColor: COLORS.ink,
        borderWidth: 0,
        textStyle: { color: COLORS.surface, fontFamily: FONT, fontSize: 12 },
        extraCssText: "border-radius: 10px; box-shadow: 0 10px 24px rgba(10, 25, 47, .18);"
    };
    var reduceMotion = Boolean(
        window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
    var charts = {};
    var inFlight = false;
    var lastUpdated = null;

    var initialData;
    try {
        initialData = JSON.parse(dataScript.textContent);
    } catch (error) {
        setStatus("Data awal grafik tidak dapat dibaca. Muat ulang halaman.", true);
        return;
    }

    function numberValue(value) {
        var parsed = Number(value);
        return isFinite(parsed) ? parsed : 0;
    }

    function sumValues(values) {
        return values.reduce(function (total, value) {
            return total + numberValue(value);
        }, 0);
    }

    function escapeHtml(value) {
        return String(value == null ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function formatTime(date) {
        if (!date || isNaN(date.getTime())) {
            return "-";
        }
        try {
            return new Intl.DateTimeFormat("id-ID", {
                hour: "2-digit",
                minute: "2-digit",
                second: "2-digit"
            }).format(date);
        } catch (error) {
            return date.toLocaleTimeString();
        }
    }

    function setStatus(message, isError) {
        if (!statusEl) {
            return;
        }
        statusEl.textContent = message;
        statusEl.classList.toggle("is-error", Boolean(isError));
    }

    function userError(message) {
        var error = new Error(message);
        error.userMessage = message;
        return error;
    }

    if (!window.echarts) {
        setStatus("Grafik tidak dapat dimuat. Muat ulang halaman untuk mencoba lagi.", true);
        document.querySelectorAll(".dashboard-echart").forEach(function (el) {
            el.innerHTML = '<p class="dashboard-echart-fallback">Grafik tidak dapat dimuat. Muat ulang halaman untuk mencoba lagi.</p>';
            el.classList.add("is-fallback");
        });
        if (refreshBtn) {
            refreshBtn.disabled = true;
        }
        return;
    }

    function showEmpty(chart, el, message) {
        el.setAttribute("aria-label", message);
        chart.clear();
        chart.setOption({
            animation: false,
            graphic: {
                type: "text",
                left: "center",
                top: "middle",
                style: {
                    text: message,
                    fill: COLORS.muted,
                    fontFamily: FONT,
                    fontSize: 12,
                    fontWeight: 600,
                    textAlign: "center"
                }
            }
        });
    }

    function applyOption(chart, option, animate) {
        option.animation = Boolean(animate) && !reduceMotion;
        chart.clear();
        chart.setOption(option, true);
    }

    function renderNewsTrend(chart, el, data, animate) {
        var labels = Array.isArray(data.labels) ? data.labels : [];
        var values = Array.isArray(data.values) ? data.values.map(numberValue) : [];
        if (!labels.length || !values.some(function (value) { return value > 0; })) {
            showEmpty(chart, el, "Belum ada berita dalam 12 bulan terakhir.");
            return;
        }
        var total = sumValues(values);
        el.setAttribute(
            "aria-label",
            "Grafik garis tren berita per bulan selama 12 bulan terakhir, total " + total + " berita."
        );
        applyOption(chart, {
            grid: { left: 10, right: 18, top: 24, bottom: 8, containLabel: true },
            tooltip: Object.assign({}, TOOLTIP, {
                trigger: "axis",
                valueFormatter: function (value) {
                    return value + " berita";
                }
            }),
            xAxis: {
                type: "category",
                boundaryGap: false,
                data: labels,
                axisLine: AXIS_LINE,
                axisTick: { show: false },
                axisLabel: Object.assign({}, AXIS_LABEL, { hideOverlap: true })
            },
            yAxis: {
                type: "value",
                minInterval: 1,
                axisLine: { show: false },
                axisTick: { show: false },
                axisLabel: AXIS_LABEL,
                splitLine: SPLIT_LINE
            },
            series: [{
                name: "Berita",
                type: "line",
                smooth: true,
                data: values,
                symbol: "circle",
                symbolSize: 7,
                lineStyle: { width: 3, color: COLORS.primary },
                itemStyle: { color: COLORS.primary, borderColor: COLORS.surface, borderWidth: 2 },
                emphasis: { focus: "series" }
            }]
        }, animate);
    }

    function renderHorizontalBar(chart, el, data, animate, config) {
        var items = Array.isArray(data.items) ? data.items.map(function (item) {
            return {
                name: item.name || "Tanpa Label",
                value: numberValue(item.value),
                kuota: numberValue(item.kuota),
                prestasi: numberValue(item.prestasi),
                type_ektra: item.type_ektra || "",
                question: item.question || item.name || "",
                ask_count: numberValue(item.ask_count),
                hit_count: numberValue(item.hit_count)
            };
        }) : [];
        if (!items.length || !items.some(function (item) { return item.value > 0; })) {
            showEmpty(chart, el, config.emptyMessage);
            return;
        }
        var total = sumValues(items.map(function (item) { return item.value; }));
        el.setAttribute("aria-label", config.ariaLabel(items, total));
        var labelWidth = el.clientWidth >= 460 ? 160 : (el.clientWidth >= 320 ? 128 : 108);
        var gradient = new window.echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: config.gradient[0] },
            { offset: 1, color: config.gradient[1] }
        ]);
        applyOption(chart, {
            grid: { left: 8, right: 42, top: 8, bottom: 8, containLabel: true },
            tooltip: Object.assign({}, TOOLTIP, {
                trigger: "axis",
                axisPointer: { type: "shadow" },
                formatter: function (params) {
                    if (!params || !params.length) {
                        return "";
                    }
                    return config.tooltipFormatter(params[0], total);
                }
            }),
            xAxis: {
                type: "value",
                minInterval: 1,
                axisLine: { show: false },
                axisTick: { show: false },
                axisLabel: AXIS_LABEL,
                splitLine: SPLIT_LINE
            },
            yAxis: {
                type: "category",
                inverse: true,
                data: items.map(function (item) { return item.name; }),
                axisLine: AXIS_LINE,
                axisTick: { show: false },
                axisLabel: Object.assign({}, AXIS_LABEL, {
                    width: labelWidth,
                    overflow: "break",
                    lineHeight: 12
                })
            },
            series: [{
                name: config.seriesName,
                type: "bar",
                barMaxWidth: 22,
                showBackground: true,
                backgroundStyle: {
                    color: "rgba(237, 230, 216, .55)",
                    borderRadius: [0, 5, 5, 0]
                },
                itemStyle: {
                    color: gradient,
                    borderRadius: [0, 5, 5, 0]
                },
                label: {
                    show: true,
                    position: "right",
                    color: COLORS.ink,
                    fontFamily: FONT,
                    fontSize: 10,
                    fontWeight: 700,
                    formatter: function (params) {
                        return numberValue(params.value) > 0 ? params.value : "";
                    }
                },
                emphasis: { focus: "series" },
                data: items
            }]
        }, animate);
    }

    function renderStudentsPerJurusan(chart, el, data, animate) {
        renderHorizontalBar(chart, el, data, animate, {
            emptyMessage: "Belum ada data jumlah siswa per jurusan.",
            seriesName: "Siswa",
            gradient: [COLORS.primary, COLORS.tech],
            ariaLabel: function (items, total) {
                return "Grafik batang jumlah siswa per jurusan: " +
                    items.map(function (item) {
                        return item.name + " " + item.value + " siswa";
                    }).join(", ") + ". Total " + total + " siswa.";
            },
            tooltipFormatter: function (param) {
                var dataItem = param.data || {};
                var lines = [
                    escapeHtml(param.name) + ": " + numberValue(param.value) + " siswa"
                ];
                if (dataItem.kuota > 0) {
                    var percent = Math.round(numberValue(param.value) * 100 / dataItem.kuota);
                    lines.push(
                        "Kuota " + dataItem.kuota + " siswa (" + percent + "% terisi)"
                    );
                }
                return lines.join("<br>");
            }
        });
    }

    function renderTeachersPerJurusan(chart, el, data, animate) {
        renderHorizontalBar(chart, el, data, animate, {
            emptyMessage: "Belum ada data guru per jurusan.",
            seriesName: "Guru",
            gradient: [COLORS.accent, COLORS.tech],
            ariaLabel: function (items, total) {
                return "Grafik batang sebaran guru per jurusan: " +
                    items.map(function (item) {
                        return item.name + " " + item.value + " guru";
                    }).join(", ") + ". Total " + total + " penugasan jurusan.";
            },
            tooltipFormatter: function (param) {
                return escapeHtml(param.name) + ": " + numberValue(param.value) + " guru";
            }
        });
    }

    function renderNewsByCategory(chart, el, data, animate) {
        renderHorizontalBar(chart, el, data, animate, {
            emptyMessage: "Belum ada data berita per kategori.",
            seriesName: "Berita",
            gradient: [COLORS.primary, COLORS.accent],
            ariaLabel: function (items, total) {
                return "Grafik batang jumlah berita per kategori: " +
                    items.map(function (item) {
                        return item.name + " " + item.value + " berita";
                    }).join(", ") + ". Total " + total + " berita.";
            },
            tooltipFormatter: function (param) {
                return escapeHtml(param.name) + ": " + numberValue(param.value) + " berita";
            }
        });
    }

    function renderExtracurricularParticipants(chart, el, data, animate) {
        renderHorizontalBar(chart, el, data, animate, {
            emptyMessage: "Belum ada data peserta ekstrakurikuler.",
            seriesName: "Siswa aktif",
            gradient: [COLORS.warm, COLORS.highlight],
            ariaLabel: function (items) {
                return "Grafik batang peserta ekstrakurikuler: " +
                    items.map(function (item) {
                        return item.name + " " + item.value + " siswa aktif";
                    }).join(", ") + ".";
            },
            tooltipFormatter: function (param) {
                var dataItem = param.data || {};
                var lines = [
                    escapeHtml(param.name) + ": " + numberValue(param.value) + " siswa aktif"
                ];
                if (dataItem.prestasi > 0) {
                    lines.push(dataItem.prestasi + " prestasi");
                }
                if (dataItem.type_ektra) {
                    lines.push("Jenis " + escapeHtml(dataItem.type_ektra));
                }
                return lines.join("<br>");
            }
        });
    }

    function renderCompositionDonut(chart, el, data, animate, config) {
        var items = Array.isArray(data)
            ? data
            : (data && Array.isArray(data.items) ? data.items : []);
        var positiveItems = items.filter(function (item) {
            return numberValue(item.value) > 0;
        });
        if (!positiveItems.length) {
            showEmpty(chart, el, config.emptyMessage);
            return;
        }
        var total = sumValues(positiveItems.map(function (item) { return item.value; }));
        el.setAttribute("aria-label", config.ariaLabel(positiveItems, total));
        var option = {
            tooltip: Object.assign({}, TOOLTIP, {
                trigger: "item",
                formatter: function (params) {
                    return escapeHtml(params.name) + ": " + numberValue(params.value) + " " +
                        config.unit + " (" + numberValue(params.percent) + "%)";
                }
            }),
            legend: {
                bottom: 0,
                icon: "circle",
                itemWidth: 9,
                itemHeight: 9,
                itemGap: 12,
                textStyle: { color: COLORS.muted, fontFamily: FONT, fontSize: 11 }
            },
            series: [{
                name: config.seriesName,
                type: "pie",
                radius: ["46%", "70%"],
                center: ["50%", "44%"],
                avoidLabelOverlap: true,
                label: { show: false },
                labelLine: { show: false },
                emphasis: {
                    label: {
                        show: true,
                        formatter: function (params) {
                            return params.name + "\n" + numberValue(params.value) + " " + config.unit;
                        },
                        color: COLORS.ink,
                        fontFamily: FONT,
                        fontSize: 12,
                        fontWeight: 700,
                        lineHeight: 16
                    }
                },
                data: positiveItems.map(function (item) {
                    var color = config.colors[item.name] || COLORS.muted;
                    return {
                        name: item.name,
                        value: numberValue(item.value),
                        itemStyle: {
                            color: color,
                            borderColor: COLORS.surface,
                            borderWidth: 3,
                            borderRadius: 6
                        }
                    };
                })
            }]
        };
        if (config.centerTitle) {
            option.title = {
                text: String(total),
                subtext: config.centerTitle,
                left: "center",
                top: "29%",
                textAlign: "center",
                textStyle: {
                    color: COLORS.ink,
                    fontFamily: FONT,
                    fontSize: 24,
                    fontWeight: 800,
                    lineHeight: 28
                },
                subtextStyle: {
                    color: COLORS.muted,
                    fontFamily: FONT,
                    fontSize: 10,
                    fontWeight: 600,
                    lineHeight: 16
                },
                itemGap: 2
            };
        }
        applyOption(chart, option, animate);
    }

    function renderContentComposition(chart, el, data, animate) {
        renderCompositionDonut(chart, el, data, animate, {
            emptyMessage: "Belum ada konten yang tercatat.",
            seriesName: "Komposisi Konten",
            unit: "konten",
            colors: CONTENT_COLORS,
            ariaLabel: function (items, total) {
                return "Diagram lingkaran komposisi konten: " +
                    items.map(function (item) {
                        return item.name + " " + numberValue(item.value);
                    }).join(", ") + ". Total " + total + " konten.";
            }
        });
    }

    function renderStaffComposition(chart, el, data, animate) {
        renderCompositionDonut(chart, el, data, animate, {
            emptyMessage: "Belum ada data guru dan staff.",
            seriesName: "Komposisi Guru & Staff",
            unit: "orang",
            colors: STAFF_COLORS,
            centerTitle: "Guru & Staff",
            ariaLabel: function (items, total) {
                return "Diagram donut komposisi guru dan staff: " +
                    items.map(function (item) {
                        return item.name + " " + numberValue(item.value) + " orang";
                    }).join(", ") + ". Total " + total + " orang.";
            }
        });
    }

    function renderContentGrowth(chart, el, data, animate) {
        var labels = Array.isArray(data.labels) ? data.labels : [];
        var values = Array.isArray(data.values) ? data.values.map(numberValue) : [];
        if (!labels.length || !values.some(function (value) { return value > 0; })) {
            showEmpty(chart, el, "Belum ada konten yang tercatat.");
            return;
        }
        var startValue = values[0];
        var endValue = values[values.length - 1];
        el.setAttribute(
            "aria-label",
            "Grafik area pertumbuhan total konten dari " + startValue + " menjadi " + endValue +
                " konten selama 12 bulan terakhir."
        );
        var gradient = new window.echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(0, 105, 122, .28)" },
            { offset: 1, color: "rgba(0, 105, 122, .02)" }
        ]);
        applyOption(chart, {
            grid: { left: 10, right: 18, top: 24, bottom: 8, containLabel: true },
            tooltip: Object.assign({}, TOOLTIP, {
                trigger: "axis",
                valueFormatter: function (value) {
                    return value + " konten";
                }
            }),
            xAxis: {
                type: "category",
                boundaryGap: false,
                data: labels,
                axisLine: AXIS_LINE,
                axisTick: { show: false },
                axisLabel: Object.assign({}, AXIS_LABEL, { hideOverlap: true })
            },
            yAxis: {
                type: "value",
                minInterval: 1,
                axisLine: { show: false },
                axisTick: { show: false },
                axisLabel: AXIS_LABEL,
                splitLine: SPLIT_LINE
            },
            series: [{
                name: "Total konten",
                type: "line",
                smooth: true,
                showSymbol: false,
                symbol: "circle",
                symbolSize: 7,
                data: values,
                lineStyle: { width: 3, color: COLORS.accent },
                itemStyle: { color: COLORS.accent, borderColor: COLORS.surface, borderWidth: 2 },
                areaStyle: { color: gradient },
                emphasis: { focus: "series" }
            }]
        }, animate);
    }

    function renderContentContribution(chart, el, data, animate) {
        var labels = Array.isArray(data.labels) ? data.labels : [];
        var values = Array.isArray(data.values) ? data.values.map(numberValue) : [];
        var total = numberValue(data.total);
        if (!labels.length || !values.some(function (value) { return value > 0; })) {
            showEmpty(chart, el, "Belum ada konten yang tercatat.");
            return;
        }
        var placeholder = [];
        var bars = [];
        var running = 0;
        values.forEach(function (value, index) {
            placeholder.push(running);
            bars.push({
                value: value,
                itemStyle: {
                    color: CONTENT_COLORS[labels[index]] || COLORS.muted,
                    borderRadius: [5, 5, 0, 0]
                }
            });
            running += value;
        });
        placeholder.push(0);
        bars.push({
            value: total,
            itemStyle: {
                color: COLORS.ink,
                borderRadius: [5, 5, 0, 0]
            }
        });
        var allLabels = labels.concat(["Total"]);
        el.setAttribute(
            "aria-label",
            "Bagan air terjun kontribusi jenis konten: " +
                labels.map(function (label, index) {
                    return label + " " + values[index];
                }).join(", ") + ". Total " + total + " konten."
        );
        applyOption(chart, {
            grid: { left: 10, right: 16, top: 28, bottom: 8, containLabel: true },
            tooltip: Object.assign({}, TOOLTIP, {
                trigger: "axis",
                axisPointer: { type: "shadow" },
                formatter: function (params) {
                    for (var i = 0; i < params.length; i++) {
                        if (params[i].seriesName === "Nilai") {
                            return escapeHtml(params[i].name) + ": " + params[i].value + " konten";
                        }
                    }
                    return "";
                }
            }),
            xAxis: {
                type: "category",
                data: allLabels,
                axisLine: AXIS_LINE,
                axisTick: { show: false },
                axisLabel: Object.assign({}, AXIS_LABEL, {
                    interval: 0,
                    width: 78,
                    overflow: "break",
                    lineHeight: 12
                })
            },
            yAxis: {
                type: "value",
                minInterval: 1,
                axisLine: { show: false },
                axisTick: { show: false },
                axisLabel: AXIS_LABEL,
                splitLine: SPLIT_LINE
            },
            series: [
                {
                    name: "Placeholder",
                    type: "bar",
                    stack: "total",
                    silent: true,
                    tooltip: { show: false },
                    itemStyle: {
                        borderColor: "transparent",
                        color: "transparent"
                    },
                    emphasis: {
                        itemStyle: {
                            borderColor: "transparent",
                            color: "transparent"
                        }
                    },
                    data: placeholder
                },
                {
                    name: "Nilai",
                    type: "bar",
                    stack: "total",
                    barMaxWidth: 42,
                    label: {
                        show: true,
                        position: "top",
                        color: COLORS.ink,
                        fontFamily: FONT,
                        fontSize: 10,
                        fontWeight: 700,
                        formatter: function (params) {
                            return numberValue(params.value) > 0 ? params.value : "";
                        }
                    },
                    itemStyle: { borderRadius: [5, 5, 0, 0] },
                    emphasis: { focus: "series" },
                    data: bars
                }
            ]
        }, animate);
    }

    function renderTopRadjaSearches(chart, el, data, animate) {
        renderHorizontalBar(chart, el, data, animate, {
            emptyMessage: "Belum ada pencarian Radja yang tercatat.",
            seriesName: "Pencarian",
            gradient: [COLORS.tech, COLORS.primary],
            ariaLabel: function (items, total) {
                return "Grafik batang 5 pertanyaan paling sering dicari melalui Radja: " +
                    items.map(function (item) {
                        return item.name + " " + item.value + " kali";
                    }).join(", ") + ". Total " + total + " pencarian.";
            },
            tooltipFormatter: function (param) {
                var dataItem = param.data || {};
                var fullQuestion = dataItem.question || param.name;
                var lines = [
                    escapeHtml(fullQuestion),
                    "Total dicari: " + numberValue(param.value) + " kali"
                ];
                if (dataItem.ask_count > 0 || dataItem.hit_count > 0) {
                    lines.push(
                        "Dijawab AI: " + numberValue(dataItem.ask_count) +
                            " · Dari cache: " + numberValue(dataItem.hit_count)
                    );
                }
                return lines.join("<br>");
            }
        });
    }

    function renderJurusanFlow(chart, el, data, animate) {
        var rawNodes = Array.isArray(data.nodes) ? data.nodes : [];
        var rawLinks = Array.isArray(data.links) ? data.links.filter(function (link) {
            return link && numberValue(link.value) > 0;
        }) : [];
        var nodeNames = {};
        rawNodes.forEach(function (node) {
            nodeNames[node.name] = true;
        });
        var links = rawLinks.filter(function (link) {
            return nodeNames[link.source] && nodeNames[link.target];
        });
        if (!links.length) {
            showEmpty(chart, el, "Belum ada relasi jurusan dengan guru, laboratorium, mitra, atau galeri.");
            return;
        }
        var palette = [COLORS.primary, COLORS.accent, COLORS.tech, COLORS.warm];
        var jurusanIndex = 0;
        var connected = {};
        links.forEach(function (link) {
            connected[link.source] = true;
            connected[link.target] = true;
        });
        var nodes = rawNodes.filter(function (node) {
            return connected[node.name];
        }).map(function (node) {
            var color = FLOW_TARGET_COLORS[node.name];
            if (!color) {
                color = palette[jurusanIndex % palette.length];
                jurusanIndex += 1;
            }
            return {
                name: node.name,
                itemStyle: {
                    color: color,
                    borderColor: COLORS.surface,
                    borderWidth: 1
                }
            };
        });
        var jurusanCount = nodes.filter(function (node) {
            return node.name.indexOf("Jurusan: ") === 0;
        }).length;
        el.setAttribute(
            "aria-label",
            "Diagram alur dari " + jurusanCount + " jurusan ke " + links.length +
                " relasi guru, laboratorium, mitra industri, dan galeri foto."
        );
        applyOption(chart, {
            tooltip: Object.assign({}, TOOLTIP, {
                trigger: "item",
                triggerOn: "mousemove",
                formatter: function (params) {
                    if (params.dataType === "edge") {
                        return escapeHtml(params.data.source) + " ke " +
                            escapeHtml(params.data.target) + ": " + params.data.value;
                    }
                    return escapeHtml(params.name);
                }
            }),
            series: [{
                type: "sankey",
                left: 8,
                right: 124,
                top: 12,
                bottom: 12,
                nodeWidth: 14,
                nodeGap: 14,
                layoutIterations: 32,
                data: nodes,
                links: links,
                emphasis: { focus: "adjacency" },
                label: {
                    color: COLORS.ink,
                    fontFamily: FONT,
                    fontSize: 11,
                    fontWeight: 600
                },
                lineStyle: {
                    color: "gradient",
                    curveness: 0.5,
                    opacity: 0.35
                }
            }]
        }, animate);
    }

    var renderers = {
        students_per_jurusan: renderStudentsPerJurusan,
        teachers_per_jurusan: renderTeachersPerJurusan,
        staff_composition: renderStaffComposition,
        news_by_category: renderNewsByCategory,
        extracurricular_participants: renderExtracurricularParticipants,
        news_trend: renderNewsTrend,
        content_composition: renderContentComposition,
        content_growth: renderContentGrowth,
        content_contribution: renderContentContribution,
        top_radja_searches: renderTopRadjaSearches,
        jurusan_flow: renderJurusanFlow
    };
    var chartElements = {
        students_per_jurusan: "chart-students-per-jurusan",
        teachers_per_jurusan: "chart-teachers-per-jurusan",
        staff_composition: "chart-staff-composition",
        news_by_category: "chart-news-by-category",
        extracurricular_participants: "chart-extracurricular-participants",
        news_trend: "chart-news-trend",
        content_composition: "chart-content-composition",
        content_growth: "chart-content-growth",
        content_contribution: "chart-content-contribution",
        top_radja_searches: "chart-top-radja-searches",
        jurusan_flow: "chart-jurusan-flow"
    };

    Object.keys(renderers).forEach(function (key) {
        var el = document.getElementById(chartElements[key]);
        if (!el) {
            return;
        }
        charts[key] = {
            chart: window.echarts.init(el, null, { renderer: "canvas" }),
            el: el,
            hasRendered: false
        };
    });

    function applyData(payload) {
        if (!payload || !payload.charts) {
            throw userError("Format data dari server tidak dikenali.");
        }
        Object.keys(charts).forEach(function (key) {
            var entry = charts[key];
            var renderer = renderers[key];
            var chartData = payload.charts[key] || {};
            renderer(entry.chart, entry.el, chartData, !entry.hasRendered);
            entry.hasRendered = true;
        });
        lastUpdated = payload.generated_at ? new Date(payload.generated_at) : new Date();
        setStatus(
            "Diperbarui " + formatTime(lastUpdated) + ". Segarkan otomatis tiap " +
                refreshSeconds + " detik.",
            false
        );
    }

    function refreshDashboard(manual) {
        if (inFlight || !apiUrl) {
            return;
        }
        inFlight = true;
        root.classList.add("is-refreshing");
        root.setAttribute("aria-busy", "true");
        if (refreshBtn) {
            refreshBtn.disabled = true;
            var icon = refreshBtn.querySelector("i");
            if (icon) {
                icon.classList.add("fa-spin");
            }
        }
        if (manual) {
            setStatus("Memperbarui data...", false);
        }

        fetch(apiUrl, {
            method: "GET",
            credentials: "same-origin",
            cache: "no-store",
            headers: {
                "Accept": "application/json",
                "X-Requested-With": "XMLHttpRequest"
            }
        }).then(function (response) {
            if (response.status === 403) {
                throw userError("Sesi admin berakhir. Muat ulang halaman untuk masuk kembali.");
            }
            if (!response.ok) {
                throw userError("Gagal memperbarui data (HTTP " + response.status + "). Data terakhir tetap ditampilkan.");
            }
            return response.json();
        }).then(function (payload) {
            applyData(payload);
        }).catch(function (error) {
            var message = error && error.userMessage
                ? error.userMessage
                : "Gagal memperbarui data. Data terakhir tetap ditampilkan.";
            setStatus(message, true);
        }).finally(function () {
            inFlight = false;
            root.classList.remove("is-refreshing");
            root.removeAttribute("aria-busy");
            if (refreshBtn) {
                refreshBtn.disabled = false;
                var icon = refreshBtn.querySelector("i");
                if (icon) {
                    icon.classList.remove("fa-spin");
                }
            }
        });
    }

    try {
        applyData(initialData);
    } catch (error) {
        setStatus("Data awal grafik tidak dapat dibaca. Muat ulang halaman.", true);
    }

    if (refreshBtn) {
        refreshBtn.addEventListener("click", function () {
            refreshDashboard(true);
        });
    }

    window.setInterval(function () {
        if (document.visibilityState === "visible" && !inFlight) {
            refreshDashboard(false);
        }
    }, refreshMs);

    document.addEventListener("visibilitychange", function () {
        if (
            document.visibilityState === "visible" &&
            lastUpdated &&
            Date.now() - lastUpdated.getTime() >= refreshMs &&
            !inFlight
        ) {
            refreshDashboard(false);
        }
    });

    var resizeTimer = null;
    function resizeCharts() {
        Object.keys(charts).forEach(function (key) {
            charts[key].chart.resize();
        });
    }
    window.addEventListener("resize", function () {
        window.clearTimeout(resizeTimer);
        resizeTimer = window.setTimeout(resizeCharts, 150);
    });
    if (window.ResizeObserver) {
        var resizeObserver = new ResizeObserver(function () {
            window.clearTimeout(resizeTimer);
            resizeTimer = window.setTimeout(resizeCharts, 120);
        });
        resizeObserver.observe(root);
    }
})();
