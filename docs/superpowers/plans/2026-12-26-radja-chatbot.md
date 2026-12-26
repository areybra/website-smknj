# Rencana: Chatbot "Tanya Radja" (Gemini API)

## Tujuan
Tombol mengambang "Tanya Radja" di semua halaman publik membuka panel chat. Jawaban hanya berdasarkan data sekolah di database, dipanggil melalui proxy Django agar API key tidak pernah dikirim ke browser.

## Arsitektur
- `POST /api/radja/` menerima `{message, history}` JSON, memvalidasi input, dan dibatasi rate limit 20 request/10 menit per IP.
- `otak_aplikasi/radja.py` menyusun konteks data sekolah, prompt sistem, dan memanggil Gemini REST `generateContent` melalui `urllib` dengan header `x-goog-api-key`.
- API key dari env `GEMINI_API_KEY`; model dari env `GEMINI_MODEL` (default `gemini-3.5-flash-lite`).
- Riwayat chat disimpan di `sessionStorage` browser (maks. 12 pesan), bukan database.
- Endpoint mengembalikan error JSON yang ramah untuk key kosong, gangguan Gemini, atau validasi.

## Tugas
1. Konfigurasi `web_smknj/settings.py`: setting Gemini dan rate limit `/api/radja/`.
2. Test `otak_aplikasi/test_radja.py`: konteks, pemanggil Gemini (mock), endpoint, CSRF, rate limit, dan render tombol tanpa membocorkan API key.
3. Implementasi `radja.py`, view `radja_chat`, dan route.
4. UI: partial `_radja_chat.html`, `static/css/radja-chat.css`, `static/js/radja-chat.js`, include di layout utama + tiga template standalone, dan geser tombol mengambang lama.
5. Dokumentasi env di `deploy.env.example` dan `README.md`.
6. Verifikasi: seluruh test, `manage.py check`, `git diff --check`, uji browser lokal desktop/mobile.
