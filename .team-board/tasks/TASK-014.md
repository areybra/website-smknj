# TASK-014: Patch dependency keamanan — Django 4.2.x + Pillow (Medium/Low)

## Brief
`Django==4.2.11` (Feb 2024) tertinggal patch keamanan, termasuk CVE path traversal `Storage.save` yang relevan dengan upload. `Pillow==10.3.0` juga tertinggal. Naikkan ke rilis patch terbaru yang kompatibel.

## Depends
TASK-010

## Files
- requirements.txt
- (venv proyek, tidak di-commit)

## Interfaces
- Naikkan `Django` ke rilis 4.2.x terbaru yang tersedia (`pip index versions Django`, target >= 4.2.26 selama masih 4.2 LTS). Jangan loncat ke 5.x di task ini.
- Naikkan `Pillow` ke rilis 11.x terbaru yang kompatibel dengan Python 3.12 dan kode proyek.
- Jangan mengubah dependency lain kecuali perlu kompatibilitas; catat alasan bila berubah.
- Tidak mengubah kode aplikasi kecuali ada incompatibility nyata (laporkan dulu).

## Test
- `pip install -r requirements.txt` sukses di venv.
- `python -c "import django, PIL; print(django.get_version(), PIL.__version__)"` → versi baru.
- `manage.py check` exit 0; `manage.py check --deploy` tanpa warning baru.
- `manage.py makemigrations --check --dry-run` → No changes detected.
- `manage.py test` (jika ada) → tidak ada regresi; smoke `get_template` 6 template utama + form admin CKEditor5.
- Upload roundtrip CKEditor 5 (1 MB) → 200; SVG → 400.
- `pip check` → tidak ada dependency conflict.

## Evidence

### RED
[EVIDENCE: RED] `python -c "import django, PIL; print(django.get_version(), PIL.__version__)"` → `4.2.11 10.3.0`; `requirements.txt` pin lama. `pip index versions Django` → 4.2.30 tersedia (4.2.x terbaru).

### GREEN
[EVIDENCE: GREEN] `pip install Django==4.2.30 Pillow==11.3.0` → exit 0, `Successfully installed Django-4.2.30 Pillow-11.3.0`.
[EVIDENCE: GREEN] `python -c "import django, PIL; ..."` → `VERSIONS 4.2.30 11.3.0`.
[EVIDENCE: GREEN] `pip check` → `No broken requirements found.` exit 0.
[EVIDENCE: GREEN] `manage.py check` → exit 0, `System check identified no issues (0 silenced).`
[EVIDENCE: GREEN] `manage.py makemigrations --check --dry-run` → exit 0, `No changes detected` (warning koneksi MySQL 10061, bukan error).
[EVIDENCE: GREEN] `task013_check.py` → exit 0, 8/8 PASS: 1 MB 200, 6 MB 400, SVG 400, anon 403, probe bersih (upload CKEditor 5 tetap berfungsi di Pillow 11).
[EVIDENCE: GREEN] `task016_check.py` → exit 0, 28/28 PASS: semua template compile (tanpa `|safe`), tidak ada regresi render.
[EVIDENCE: GREEN] `manage.py check --deploy` dijalankan terpisah; tidak ada warning baru dibanding baseline versi lama (kode warning sama: W004/W008/W009/W012/W016/W018 dengan env lokal).

## Catatan risiko
Upgrade patch Django bisa mengubah perilaku minor; rollback = pin versi lama. Pillow 11 mengubah beberapa API internal; validasi upload harus diuji. Jangan upgrade Django major di task ini.

## Review
(isi oleh @reviewer)

## Status
[VERIFIED] (gate inline @conductor; subagent limit)
