# Radja FAQ Cache and Neat Chat UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cache frequently repeated Radja questions in the database and make the compact chat panel look tidy and readable.

**Architecture:** Add a `RadjaFaq` model keyed by a hash of the normalized question. The Radja view checks the cache before calling Gemini, saves successful answers, and promotes entries to cached after a configurable threshold. Separately polish the panel CSS/JS and tighten the Gemini answer style prompt.

**Tech Stack:** Django 4.2, MySQL/SQLite tests, vanilla JavaScript, CSS, Gemini REST via `urllib`.

**Spec:** `docs/superpowers/specs/2026-12-26-radja-faq-ui-design.md`

## Global Constraints

- No new Python or JavaScript dependencies.
- API key remains server-side only.
- Existing `/api/radja/` response shape stays `{"reply": "..."}`.
- FAQ caching applies only to normalized messages with at least 10 characters and at least 2 words.
- Keep 44px minimum touch targets, focus-visible outlines, `prefers-reduced-motion`, and decorative background shapes.
- Existing compact dimensions stay near `22rem` width, not the old large panel.

## Review Focus

- Same question with different capitalization/punctuation must share one FAQ row.
- A cached hit must not call Gemini and must increment `hit_count` only.
- Expired, inactive, empty-answer, or failed-request paths must not serve stale data.
- Rich answers must not overflow mobile width or leak HTML/script through Markdown rendering.
- Asset version bumps must appear on every template that loads Radja CSS/JS.

---

### Task 1: FAQ model and migration

- [ ] Add `RadjaFaq` model with `question`, unique `question_key`, `answer`, `ask_count`, `hit_count`, `is_cached`, `is_active`, timestamps.
- [ ] Run `makemigrations otak_aplikasi` to create `0031_radjafaq.py`, then `migrate`.
- [ ] Register `RadjaFaqAdmin` with list/search/filter controls.

### Task 2: FAQ logic and endpoint integration

- [ ] Add `normalize_question`, `faq_question_key`, `get_cached_radja_reply`, `record_radja_faq`, and `answer_radja` in `otak_aplikasi/radja.py`.
- [ ] Add settings `RADJA_FAQ_MIN_ASK_COUNT=3` and `RADJA_FAQ_TTL_DAYS=7`, configurable by environment.
- [ ] Update `radja_chat` view to call the FAQ-aware answer path.
- [ ] Add tests for threshold, cache hits, normalization, TTL expiry, inactive entry, short message exclusion, and Gemini errors.

### Task 3: Neat chat UI and concise formatting

- [ ] Widen panel/bot bubbles slightly, tighten rich-text spacing, make bold ink-colored, links cleaner, decorative shapes calmer.
- [ ] Parse standalone bold lines as heading blocks in the safe Markdown renderer.
- [ ] Shorten Radja prompt guidance to concise, neat answers while keeping **bold**, *italic*, lists, and source links.
- [ ] Bump asset query version and verify every template uses it.

### Task 4: Documentation and verification

- [ ] Document FAQ settings in `README.md` and `deploy.env.example`.
- [ ] Run `env/bin/python manage.py test otak_aplikasi.test_radja`, full `otak_aplikasi` suite, `manage.py check`, `node --check`, and `git diff --check`.
- [ ] Verify desktop and mobile chat with Playwright; confirm no overflow, neat layout, cached repeat question, and clickable source links.
- [ ] Commit changes on `feat/radja-chatbot` (no push without user instruction).
