from collections import Counter

from django.db.models import Count, F
from django.urls import reverse
from django.utils import timezone

from .models import (
    FasilitasLab,
    GaleriFoto,
    Jurusan,
    MitraIndustri,
    Pengumuman,
    RadjaFaq,
    StaffDanGuru,
    ektra,
    news,
)

BULAN_SINGKAT = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
)
CHART_MONTHS = 12

CONTENT_MODELS = (
    ("Berita", news),
    ("Pengumuman", Pengumuman),
    ("Ekstrakurikuler", ektra),
    ("Galeri Foto", GaleriFoto),
)

FLOW_CATEGORIES = (
    ("Guru & Staff", "guru"),
    ("Laboratorium", "lab"),
    ("Mitra Industri", "mitra"),
    ("Galeri Foto", "galeri"),
)


def _recent_month_keys(now, count=CHART_MONTHS):
    keys = []
    year, month = now.year, now.month
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    keys.reverse()
    return keys


def _month_label(key):
    year, month = key.split("-")
    return f"{BULAN_SINGKAT[int(month) - 1]} {year}"


def _start_of_month(now, key):
    year, month = (int(part) for part in key.split("-"))
    return now.replace(year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0)


def _month_key(value):
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    return value.strftime("%Y-%m")


def _monthly_counts(model, start):
    counts = Counter()
    created_values = (
        model.objects.filter(created_at__gte=start)
        .values_list("created_at", flat=True)
        .iterator()
    )
    for created_at in created_values:
        if created_at is not None:
            counts[_month_key(created_at)] += 1
    return counts


def _legacy_bar_items(items):
    items = list(items)
    max_value = max((item["value"] for item in items), default=0)
    return [
        {
            "label": item["name"],
            "value": item["value"],
            "percent": round(item["value"] * 100 / max_value) if max_value else 0,
        }
        for item in items
    ]


def _students_per_jurusan():
    rows = Jurusan.objects.order_by("-jumlah_siswa", "nama").values(
        "nama", "jumlah_siswa", "kuota"
    )
    return {
        "items": [
            {
                "name": row["nama"],
                "value": row["jumlah_siswa"],
                "kuota": row["kuota"],
            }
            for row in rows
        ]
    }


def _teachers_per_jurusan():
    rows = (
        Jurusan.objects.values("id", "nama")
        .annotate(total_guru=Count("guru", distinct=True))
        .order_by("-total_guru", "nama")
    )
    return {
        "items": [
            {"name": row["nama"], "value": row["total_guru"]}
            for row in rows
        ]
    }


def _news_by_category():
    rows = (
        news.objects.values("category__name")
        .annotate(total=Count("id"))
        .order_by("-total", "category__name")
    )
    return {
        "items": [
            {
                "name": row["category__name"] or "Tanpa Label",
                "value": row["total"],
            }
            for row in rows
        ]
    }


def _staff_summary():
    total = StaffDanGuru.objects.count()
    produktif = StaffDanGuru.objects.filter(is_produktif=True).count()
    return total, produktif, total - produktif


def _staff_composition():
    total, produktif, umum = _staff_summary()
    return {
        "items": [
            {"name": "Produktif", "value": produktif},
            {"name": "Umum", "value": umum},
        ],
        "total": total,
    }


def _extracurricular_participants(limit=8):
    rows = (
        ektra.objects.order_by("-siswa_aktif", "-prestasi", "title")
        .values("title", "siswa_aktif", "prestasi", "type_ektra")[:limit]
    )
    return {
        "items": [
            {
                "name": row["title"],
                "value": row["siswa_aktif"],
                "prestasi": row["prestasi"],
                "type_ektra": row["type_ektra"],
            }
            for row in rows
        ]
    }


def _top_radja_searches(limit=5):
    rows = (
        RadjaFaq.objects.annotate(total_search=F("ask_count") + F("hit_count"))
        .order_by("-total_search", "-updated_at", "id")
        .values("question", "ask_count", "hit_count", "total_search")[:limit]
    )
    items = []
    for row in rows:
        question = (row["question"] or "").strip()
        label = question if len(question) <= 60 else question[:59].rstrip() + "…"
        items.append(
            {
                "name": label or "Tanpa Label",
                "question": question,
                "value": row["total_search"],
                "ask_count": row["ask_count"],
                "hit_count": row["hit_count"],
            }
        )
    return {"items": items}


def _jurusan_flow():
    jurusan_rows = list(Jurusan.objects.order_by("nama").values("id", "nama"))
    if not jurusan_rows:
        return {"nodes": [], "links": []}

    guru_counts = {
        row["id"]: row["total"]
        for row in Jurusan.objects.annotate(total=Count("guru", distinct=True)).values("id", "total")
    }
    lab_counts = {
        row["jurusan_id"]: row["total"]
        for row in FasilitasLab.objects.filter(jurusan__isnull=False)
        .values("jurusan_id")
        .annotate(total=Count("id"))
    }
    mitra_counts = {
        row["jurusan_id"]: row["total"]
        for row in MitraIndustri.objects.filter(jurusan__isnull=False)
        .values("jurusan_id")
        .annotate(total=Count("id"))
    }
    galeri_counts = {
        row["jurusan_id"]: row["total"]
        for row in GaleriFoto.objects.filter(jurusan__isnull=False)
        .values("jurusan_id")
        .annotate(total=Count("id"))
    }
    counts_by_category = {
        "guru": guru_counts,
        "lab": lab_counts,
        "mitra": mitra_counts,
        "galeri": galeri_counts,
    }

    nodes = []
    links = []
    seen_nodes = set()

    def add_node(name):
        if name not in seen_nodes:
            seen_nodes.add(name)
            nodes.append({"name": name})

    for jurusan in jurusan_rows:
        source = f"Jurusan: {jurusan['nama']}"
        for category_label, category_key in FLOW_CATEGORIES:
            total = counts_by_category[category_key].get(jurusan["id"], 0)
            if total <= 0:
                continue
            add_node(source)
            add_node(category_label)
            links.append({"source": source, "target": category_label, "value": total})

    return {"nodes": nodes, "links": links}


def _chart_data(now):
    month_keys = _recent_month_keys(now)
    start = _start_of_month(now, month_keys[0])
    labels = [_month_label(key) for key in month_keys]

    news_counts = _monthly_counts(news, start)
    content_counts = {
        name: _monthly_counts(model, start)
        for name, model in CONTENT_MODELS
    }

    baseline = sum(
        model.objects.filter(created_at__lt=start).count()
        for _, model in CONTENT_MODELS
    )
    cumulative_values = []
    running_total = baseline
    for key in month_keys:
        running_total += sum(counts.get(key, 0) for counts in content_counts.values())
        cumulative_values.append(running_total)

    composition = [
        {"name": name, "value": model.objects.count()}
        for name, model in CONTENT_MODELS
    ]
    contribution_total = sum(item["value"] for item in composition)

    return {
        "students_per_jurusan": _students_per_jurusan(),
        "teachers_per_jurusan": _teachers_per_jurusan(),
        "staff_composition": _staff_composition(),
        "news_by_category": _news_by_category(),
        "extracurricular_participants": _extracurricular_participants(),
        "news_trend": {
            "labels": labels,
            "values": [news_counts.get(key, 0) for key in month_keys],
        },
        "content_growth": {
            "labels": labels,
            "values": cumulative_values,
        },
        "content_composition": composition,
        "content_contribution": {
            "labels": [item["name"] for item in composition],
            "values": [item["value"] for item in composition],
            "total": contribution_total,
        },
        "top_radja_searches": _top_radja_searches(),
        "jurusan_flow": _jurusan_flow(),
    }


def build_admin_dashboard_data():
    now = timezone.localtime()
    charts = _chart_data(now)
    news_categories = _legacy_bar_items(charts["news_by_category"]["items"])
    guru_per_jurusan = _legacy_bar_items(charts["teachers_per_jurusan"]["items"])
    staff_items = {
        item["name"]: item["value"]
        for item in charts["staff_composition"]["items"]
    }
    total_guru = charts["staff_composition"]["total"]
    produktif = staff_items["Produktif"]
    umum = staff_items["Umum"]
    produktif_percent = round(produktif * 100 / total_guru) if total_guru else 0

    stats = [
        {
            "label": "Berita",
            "value": news.objects.count(),
            "icon": "fas fa-newspaper",
            "url": reverse("admin:otak_aplikasi_news_changelist"),
            "tone": "primary",
        },
        {
            "label": "Guru & Staff",
            "value": total_guru,
            "icon": "fas fa-users-cog",
            "url": reverse("admin:otak_aplikasi_staffdanguru_changelist"),
            "tone": "accent",
        },
        {
            "label": "Program Keahlian",
            "value": Jurusan.objects.count(),
            "icon": "fas fa-graduation-cap",
            "url": reverse("admin:otak_aplikasi_jurusan_changelist"),
            "tone": "pesantren",
        },
        {
            "label": "Laboratorium",
            "value": FasilitasLab.objects.count(),
            "icon": "fas fa-flask",
            "url": reverse("admin:otak_aplikasi_fasilitaslab_changelist"),
            "tone": "amber",
        },
    ]

    return {
        "stats": stats,
        "news_categories": news_categories,
        "guru_per_jurusan": guru_per_jurusan,
        "total_guru": total_guru,
        "produktif": produktif,
        "umum": umum,
        "produktif_percent": produktif_percent,
        "umum_percent": (100 - produktif_percent) if total_guru else 0,
        "charts": charts,
        "generated_at": now.isoformat(timespec="seconds"),
    }
