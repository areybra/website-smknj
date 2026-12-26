# Radja FAQ Cache and Neat Chat UI Design

**Date:** 2026-12-26

## Intent

Make Radja's chat answers comfortable to read in the compact panel and stop paying Gemini for the same frequently asked questions over and over. Questions that recur are stored in the database and reused without calling Gemini.

## Requirements

- Bot answers use almost the full message width; user messages stay narrower. The panel grows slightly without becoming large: about `22rem` wide, with more room for messages on mobile and desktop.
- Rich Markdown stays readable: dark bold text, primary-blue links, tidy paragraph and list spacing, calmer decorative background shapes. Keep decorative shapes, compact size, 44px controls, focus styles, and reduced-motion support.
- Radja answers stay concise (roughly 60-120 words, short paragraphs, at most five bullet points) and keep source links.
- FAQ cache lives in the database (`RadjaFaq`) with a Django admin screen. JSON is not used because concurrent writes can corrupt a shared file.
- Questions are normalized (lowercase, punctuation removed, whitespace collapsed) and hashed for exact matching.
- Short/ambiguous messages (under 10 normalized characters or fewer than 2 words) are never cached.
- The Gemini answer is saved for every eligible question and increments `ask_count`. Once `ask_count` reaches `RADJA_FAQ_MIN_ASK_COUNT` (default 3), the entry is marked cached. Subsequent matching requests return the stored answer and increment `hit_count` without calling Gemini.
- Cached answers expire after `RADJA_FAQ_TTL_DAYS` (default 7); an expired hit calls Gemini and refreshes the stored answer. Inactive entries are not served from cache.
- Only question text, answer, and counters are stored; no IP address or user identity.
- Failed Gemini requests do not create or update FAQ entries.

## Approaches Considered

1. Database FAQ table with admin (chosen): safe concurrent writes, observable frequency, editable/deactivatable answers.
2. JSON file cache: no migration, but locking and corruption risks on shared hosting and no admin visibility.

## Files

- `otak_aplikasi/models.py`, migration `0031_radjafaq.py`: persistent FAQ table.
- `otak_aplikasi/radja.py`: normalization, cache lookup, save/refresh, answer helper.
- `otak_aplikasi/views.py`: use the FAQ-aware answer path.
- `otak_aplikasi/admin.py`: FAQ list/search/edit controls.
- `web_smknj/settings.py`, `README.md`, `deploy.env.example`: thresholds and documentation.
- `otak_aplikasi/test_radja.py`: cache threshold, hits, normalization, expiry, inactive, short-message, error, and UI contract tests.
- `static/css/radja-chat.css`, `static/js/radja-chat.js`, `otak_aplikasi/templates/partials/_radja_chat.html`: layout and formatting polish.
- `otak_aplikasi/templates/**` and asset query version bump for browser cache refresh.
