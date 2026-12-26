from django import template
from django.conf import settings

register = template.Library()

# Urutan dan kategori menu admin; model yang tidak terdaftar masuk "Lainnya".
ADMIN_GROUPS = (
    ("Profil Sekolah", ("IdentitasSekolah", "KataAlumni")),
    ("Beranda", ("SchoolStatistics", "Layanan", "KontakSosial", "FotoKegiatan", "FotoTalent")),
    (
        "Program & Akademik",
        ("Jurusan", "MataPelajaran", "Kelas", "MitraIndustri", "ektra", "ektraCategory"),
    ),
    (
        "Berita & Pengumuman",
        (
            "news",
            "newsCategory",
            "TimRedaksi",
            "AnggotaTimRedaksi",
            "Pengumuman",
            "categoryPengumuman",
        ),
    ),
    ("Guru & Staff", ("StaffDanGuru",)),
    ("Sarana & Fasilitas", ("FasilitasLab", "PeralatanLab")),
    ("Chatbot Radja", ("RadjaFaq", "RadjaChatLog")),
)


@register.simple_tag
def grouped_admin_menu(app_list):
    """Kelompokkan model admin dari app_list sesuai kategori dan urutan tampil."""
    jazzmin = getattr(settings, "JAZZMIN_SETTINGS", {})
    hidden_apps = set(jazzmin.get("hide_apps", ()))
    hidden_models = set(jazzmin.get("hide_models", ()))
    models = {}
    for app in app_list:
        if app["app_label"] in hidden_apps:
            continue
        for model in app.get("models", []):
            model_key = f"{app['app_label']}.{model['object_name']}".lower()
            if model_key in hidden_models:
                continue
            models[model["object_name"]] = model
    grouped = []
    used = set()
    for label, names in ADMIN_GROUPS:
        items = [
            model for name in names
            for model in (models.get(name),)
            if model is not None
        ]
        if items:
            grouped.append({"label": label, "models": items})
            used.update(names)
    remaining = [model for name, model in models.items() if name not in used]
    if remaining:
        grouped.append({"label": "Lainnya", "models": remaining})
    return grouped
