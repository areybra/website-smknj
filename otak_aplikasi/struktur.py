"""Sinkronisasi otomatis bagan Struktur Sekolah dari jabatan Guru & Staff."""
from django.db import transaction

from .models import Jurusan, StaffDanGuru, StrukturSekolah


JABATAN_KEPALA_SEKOLAH = "Kepala Sekolah"
JABATAN_GURU = "Guru Mata Pelajaran"
JABATAN_KEPALA_TU = "Kepala Tata Usaha"
WAKA_BIDANG = (
    "Wakil Kepala Sekolah Bidang HUBIN",
    "Wakil Kepala Sekolah Bidang Kesiswaan",
    "Wakil Kepala Sekolah Bidang Sarana Prasarana",
    "Wakil Kepala Sekolah Bidang Kurikulum",
)
STAF_TU_BIDANG = (
    "Staf Tata Usaha Bidang Administrasi Umum",
    "Staf Tata Usaha Bidang Keuangan",
    "Staf Tata Usaha Bidang Akademik dan Piket",
    "Staf Tata Usaha Bidang Kesiswaan dan Umum",
    "Staf Tata Usaha Bidang Sarana dan Prasarana",
)
JABATAN_TAMBAHAN = (
    "Pembina Osis Putra",
    "Pembina Osis Putri",
    "Koordinator KPK Putra",
    "Koordinator KPK Putri",
    "Koord. Keagamaan & Madin",
    "Kepala Laboratorium",
    "Staf Sarpas, Laboran",
    "Bendahara Sekolah",
    "Staf Akademik, Kesiswaan",
)

# Label hasil transkripsi foto yang perlu dipetakan ke jabatan baku.
JABATAN_ALIASES = {
    "kepala tata usaha sekolah": JABATAN_KEPALA_TU,
    "wakil kepala bidang kurikulum": "Wakil Kepala Sekolah Bidang Kurikulum",
    "wakil kepala bidang kesiswaan": "Wakil Kepala Sekolah Bidang Kesiswaan",
    "wakil kepala bidang sarana prasarana": (
        "Wakil Kepala Sekolah Bidang Sarana Prasarana"
    ),
    "wakil kepala hubin & bkk": "Wakil Kepala Sekolah Bidang HUBIN",
    "kepala kompetensi keahlian desain produksi busana - aphpj": (
        "Ketua Program Keahlian DPB; Ketua Program Keahlian APHPi"
    ),
    "staf akademik dan piket": "Staf Tata Usaha Bidang Akademik dan Piket",
    "staf kesiswaan dan umum": "Staf Tata Usaha Bidang Kesiswaan dan Umum",
    "staf sarpras dan teknis": (
        "Staf Tata Usaha Bidang Sarana dan Prasarana"
    ),
}


def _normalize(text):
    return " ".join(str(text or "").split())


def _key(text):
    return _normalize(text).casefold()


def split_jabatan(jabatan):
    return [
        part for part in (_normalize(p) for p in str(jabatan or "").split(";"))
        if part
    ]


def _canonical_role(part):
    key = _key(part)
    if key in JABATAN_ALIASES:
        return JABATAN_ALIASES[key]
    if key.startswith("kepala kompetensi keahlian "):
        suffix = " ".join(_normalize(part).split()[3:])
        if suffix:
            return f"Ketua Program Keahlian {suffix}"
    return _normalize(part)


def canonical_roles(jabatan):
    roles = []
    for part in split_jabatan(jabatan):
        mapped = _canonical_role(part)
        if mapped not in roles:
            roles.append(mapped)
    return roles


def canonical_jabatan(jabatan):
    return "; ".join(canonical_roles(jabatan))


def _is_structural_key(key):
    return bool(key) and (
        key == _key(JABATAN_KEPALA_SEKOLAH)
        or key.startswith("wakil kepala sekolah")
        or key.startswith("ketua program keahlian")
        or key == _key(JABATAN_KEPALA_TU)
        or key.startswith("staf tata usaha")
    )


def primary_jabatan_key(jabatan):
    roles = canonical_roles(jabatan)
    for role in roles:
        key = _key(role)
        if _is_structural_key(key):
            return key
    if roles:
        return _key(roles[0])
    return ""


def is_jabatan_struktural(jabatan):
    return any(
        _is_structural_key(_key(role))
        for role in canonical_roles(jabatan)
    )


def get_jabatan_choices(current_jabatan=None):
    choices = []
    seen = set()

    def add(value):
        value = _normalize(value)
        if not value or value in seen:
            return
        seen.add(value)
        choices.append((value, value))

    add(JABATAN_KEPALA_SEKOLAH)
    for label in WAKA_BIDANG:
        add(label)
    for jurusan in Jurusan.objects.order_by("id"):
        kode = _normalize(jurusan.kode_jurusan)
        if kode:
            add(f"Ketua Program Keahlian {kode}")
    add(JABATAN_KEPALA_TU)
    for label in STAF_TU_BIDANG:
        add(label)
    for label in JABATAN_TAMBAHAN:
        add(label)
    for jabatan in StrukturSekolah.objects.order_by("urutan", "id").values_list(
        "jabatan", flat=True
    ):
        add(jabatan)
    add(JABATAN_GURU)
    add(current_jabatan)
    return choices


@transaction.atomic
def sync_struktur_sekolah():
    gurus = list(StaffDanGuru.objects.all().order_by("id"))
    structural = [guru for guru in gurus if is_jabatan_struktural(guru.jabatan)]
    structural_ids = {guru.id for guru in structural}

    node_by_guru = {}
    obsolete_ids = set()

    for node in StrukturSekolah.objects.filter(
        guru_id__in=structural_ids
    ).order_by("id"):
        if node.guru_id in node_by_guru:
            obsolete_ids.add(node.pk)
        else:
            node_by_guru[node.guru_id] = node

    obsolete_ids.update(
        StrukturSekolah.objects.filter(guru_id__isnull=False)
        .exclude(guru_id__in=structural_ids)
        .values_list("pk", flat=True)
    )

    orphan_nodes = list(
        StrukturSekolah.objects.filter(guru__isnull=True).order_by("id")
    )
    for guru in structural:
        if guru.id in node_by_guru:
            continue
        match_index = next(
            (
                index
                for index, node in enumerate(orphan_nodes)
                if node.jabatan == guru.jabatan
            ),
            None,
        )
        if match_index is not None:
            node = orphan_nodes.pop(match_index)
        else:
            node = StrukturSekolah(guru=guru)
        node_by_guru[guru.id] = node

    for guru in structural:
        node = node_by_guru[guru.id]
        node.guru = guru
        node.nama = guru.nama
        node.jabatan = canonical_jabatan(guru.jabatan)
        node.aktif = True
        node.save()

    waka_order = {
        _key(label): index for index, label in enumerate(WAKA_BIDANG, start=1)
    }
    staf_order = {
        _key(label): index for index, label in enumerate(STAF_TU_BIDANG, start=1)
    }
    kaprodi_order = {}
    for index, jurusan in enumerate(Jurusan.objects.order_by("id"), start=1):
        kode = _normalize(jurusan.kode_jurusan)
        if kode:
            kaprodi_order[_key(f"Ketua Program Keahlian {kode}")] = index

    next_waka = max(waka_order.values(), default=0) + 1
    next_staf = max(staf_order.values(), default=0) + 1
    next_kaprodi = max(kaprodi_order.values(), default=0) + 1
    for guru in structural:
        key = primary_jabatan_key(guru.jabatan)
        if key.startswith("wakil kepala sekolah") and key not in waka_order:
            waka_order[key] = next_waka
            next_waka += 1
        elif key.startswith("ketua program keahlian") and key not in kaprodi_order:
            kaprodi_order[key] = next_kaprodi
            next_kaprodi += 1
        elif key.startswith("staf tata usaha") and key not in staf_order:
            staf_order[key] = next_staf
            next_staf += 1

    def first_node(predicate):
        for guru in structural:
            if predicate(primary_jabatan_key(guru.jabatan)):
                return node_by_guru[guru.id]
        return None

    root_node = first_node(lambda key: key == _key(JABATAN_KEPALA_SEKOLAH))
    waka_kurikulum_node = first_node(
        lambda key: key.startswith("wakil kepala sekolah") and "kurikulum" in key
    )
    kepala_tu_node = first_node(lambda key: key == _key(JABATAN_KEPALA_TU))

    for guru in structural:
        node = node_by_guru[guru.id]
        key = primary_jabatan_key(guru.jabatan)
        if key == _key(JABATAN_KEPALA_SEKOLAH):
            node.induk = None
            node.urutan = 0
        elif key.startswith("wakil kepala sekolah"):
            node.induk = root_node
            node.urutan = waka_order[key]
        elif key.startswith("ketua program keahlian"):
            node.induk = waka_kurikulum_node or root_node
            node.urutan = kaprodi_order[key]
        elif key == _key(JABATAN_KEPALA_TU):
            node.induk = root_node
            node.urutan = len(waka_order) + 1
        elif key.startswith("staf tata usaha"):
            node.induk = kepala_tu_node or root_node
            node.urutan = staf_order[key]
        else:
            node.induk = root_node
            node.urutan = 99
        node.save(update_fields=["induk", "urutan"])

    if obsolete_ids:
        StrukturSekolah.objects.filter(induk_id__in=obsolete_ids).exclude(
            pk__in=obsolete_ids
        ).update(induk=root_node)
        StrukturSekolah.objects.filter(pk__in=obsolete_ids).delete()


def sync_struktur_sekolah_if_needed():
    """Sinkronkan hanya saat ada data struktural yang belum terpasang di bagan."""
    structural_ids = {
        guru.id
        for guru in StaffDanGuru.objects.only("id", "jabatan")
        if is_jabatan_struktural(guru.jabatan)
    }
    linked_ids = list(
        StrukturSekolah.objects.filter(guru_id__isnull=False)
        .values_list("guru_id", flat=True)
    )
    if set(linked_ids) != structural_ids or len(linked_ids) != len(set(linked_ids)):
        sync_struktur_sekolah()


@transaction.atomic
def delete_struktur_for_guru(guru):
    nodes = list(StrukturSekolah.objects.filter(guru=guru))
    if not nodes:
        return
    node_ids = {node.pk for node in nodes}
    root_node = (
        StrukturSekolah.objects.filter(jabatan__iexact=JABATAN_KEPALA_SEKOLAH)
        .exclude(pk__in=node_ids)
        .order_by("urutan", "id")
        .first()
    )
    StrukturSekolah.objects.filter(induk_id__in=node_ids).exclude(
        pk__in=node_ids
    ).update(induk=root_node)
    StrukturSekolah.objects.filter(pk__in=node_ids).delete()
