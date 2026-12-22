from django import template
from django.db.models import Count
from django.urls import reverse

from ..models import FasilitasLab, Jurusan, StaffDanGuru, news

register = template.Library()


def _bar_items(rows, label_key, value_key):
    rows = list(rows)
    max_value = max((row[value_key] for row in rows), default=0)
    return [
        {
            "label": row[label_key] or "Tanpa Label",
            "value": row[value_key],
            "percent": round(row[value_key] * 100 / max_value) if max_value else 0,
        }
        for row in rows
    ]


@register.simple_tag
def admin_dashboard_data():
    news_categories = _bar_items(
        news.objects.values("category__name")
        .annotate(total=Count("id"))
        .order_by("-total", "category__name"),
        "category__name",
        "total",
    )
    guru_per_jurusan = _bar_items(
        Jurusan.objects.values("id", "nama")
        .annotate(total_guru=Count("guru", distinct=True))
        .order_by("-total_guru", "nama"),
        "nama",
        "total_guru",
    )
    total_guru = StaffDanGuru.objects.count()
    produktif = StaffDanGuru.objects.filter(is_produktif=True).count()
    umum = total_guru - produktif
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
    }
