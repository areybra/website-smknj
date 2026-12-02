# TASK-018: Rate limit login admin + form kontak (Medium security)

## Brief
Temuan security-privacy: tidak ada pembatasan percobaan pada login admin dan form kontak. Tambah limiter berbasis cache (LocMemCache sudah dikonfigurasi) tanpa dependency baru.

## Depends
TASK-002

## Files
- otak_aplikasi/middleware.py (baru)
- web_smknj/settings.py
- .team-board/tasks/TASK-018.md

## Interfaces
- `RateLimitMiddleware`: hanya `POST`; hitung per `(IP, path)`.
- `/admin/login/`: 5 POST / 5 menit → 429.
- `/kontak/`: 5 POST / 10 menit → 429.
- Respons 429 teks sederhana, tanpa membocorkan detail internal; tidak mengubah view.
- IP dari `REMOTE_ADDR`; di belakang proxy butuh `SECURE_PROXY_SSL_HEADER`/real-IP config (deferral operasional).
- Cache key memakai hash IP+path (bukan IP mentah di key).
- Tambahkan middleware setelah `SecurityMiddleware`, sebelum session.
- Setting opsional `RATE_LIMIT_*` agar limit bisa diubah tanpa edit kode.

## Test
- `manage.py check` exit 0.
- Client POST `/kontak/` 5 kali → 200; ke-6 → 429; setelah cache clear → 200.
- Client POST `/admin/login/` 5 kali → 200/302; ke-6 → 429.
- GET tidak terpengaruh (berulang tetap 200).
- Path lain POST tidak terkena.
- `check --deploy` tanpa warning baru.

## Evidence

### RED
[EVIDENCE: RED] Sebelum task tidak ada middleware/limiter; `POST /kontak/` dan `POST /admin/login/` menerima percobaan tanpa batas.

### GREEN
[EVIDENCE: GREEN] `task017_check.py` → exit 0:
- `/kontak/` POST 1-5 → 200; ke-6 → 429.
- GET `/kontak/` 8x → 200 semua.
- `/admin/login/` POST 1-5 → 200 (kredensial salah); ke-6 → 429.
- POST path lain (`/berita/`) 6x → tidak 429.
[EVIDENCE: GREEN] `manage.py check` → exit 0; `check --deploy` tidak menambah warning baru.
[EVIDENCE: GREEN] `RATE_LIMIT_RULES = {'/admin/login/': (5, 300), '/kontak/': (5, 600)}`; key cache = SHA-256 dari IP+path+bucket, bukan IP mentah.

## Catatan risiko
Limiter per proses (LocMemCache); dengan beberapa worker limit berlaku per worker. Restart menghapus hitungan. Serangan terdistribusi tetap bisa lolos; ini menaikkan biaya brute force, bukan penghalang mutlak. Di belakang proxy, `REMOTE_ADDR` adalah proxy — aktifkan konfigurasi real-IP saat deploy.

## Review
[REVIEW: spec PASS] Scope: middleware baru + settings + task. Tidak mengubah view.
[REVIEW: quality PASS] Hanya POST; fixed-window; 429 + `Retry-After`; cache key di-hash; limit configurable.
[REVIEW: PASS] `manage.py check` exit 0.

## Status
[VERIFIED] (gate inline @conductor; subagent limit)
