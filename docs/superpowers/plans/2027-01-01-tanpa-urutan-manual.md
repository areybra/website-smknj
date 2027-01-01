# Tanpa Input Urutan Manual Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ubah admin `TrainerMikroTik` memakai drag-and-drop tanpa input `urutan` manual, lalu catat aturannya untuk tabel baru di `AGENTS.md`.

**Architecture:** Pakai `SortableAdminMixin` yang sudah ada. Field `urutan` tetap di model sebagai penyimpanan internal. Form admin tidak menampilkan field itu; daftar admin mendapat endpoint reorder dan pegangan drag.

**Tech Stack:** Django 4.2, Django Admin, Django test framework, MySQL/MariaDB development.

**Spec:** `docs/superpowers/specs/2027-01-01-tanpa-urutan-manual-design.md`

## Global Constraints

- Database development adalah MySQL `smknj` di `127.0.0.1:3306`. Jangan jalankan perintah Django dengan `DJANGO_SETTINGS_MODULE=web_smknj.production_settings`.
- Jalankan perintah Python dengan `.venv/bin/python`.
- Jangan commit `.serena/`, `.superpowers/`, `AGENTS.md`, atau `docs/agents/`.
- Commit setiap task setelah test yang disentuh lulus.
- Jangan push atau merge tanpa izin pengguna.

## Review Focus

- Endpoint reorder harus menolak POST tanpa hak ubah. Test: user staf tanpa permission reorder mendapat 403.
- Form tambah dan ubah harus tetap menyimpan trainer tanpa nilai `urutan` dari form. Test: POST tambah trainer tanpa `urutan` tersimpan dengan `urutan=0`.
- Daftar admin dengan filter atau pencarian tidak menampilkan drag. Test: GET changelist dengan `?aktif__exact=1` memuat `data-sortable-enabled="false"`.

---

### Task 1: Drag-drop TrainerMikroTik dan aturan proyek

**Files:**
- Modify: `otak_aplikasi/admin.py`
- Test: `otak_aplikasi/test_mikrotik_academy.py`
- Modify: `AGENTS.md` (tidak di-commit)

**Interfaces:**
- Consumes: `SortableAdminMixin` dari `otak_aplikasi/admin_sorting.py`, `AdminImagePreviewMixin` di `otak_aplikasi/admin.py`.
- Produces: `TrainerMikroTikAdmin(AdminImagePreviewMixin, SortableAdminMixin, admin.ModelAdmin)` dengan `fieldsets` tanpa `urutan`; URL admin `admin:otak_aplikasi_trainermikrotik_reorder`.

- [ ] **Step 1: Tulis test yang gagal**

Di `otak_aplikasi/test_mikrotik_academy.py`, tambah import yang dibutuhkan:

```python
import json

from django.urls import reverse
from .admin_sorting import SortableAdminMixin
```

Perbarui `test_registered_with_expected_configuration`:

```python
    def test_registered_with_expected_configuration(self):
        self.assertIn(TrainerMikroTik, admin.site._registry)
        model_admin = admin.site._registry[TrainerMikroTik]
        self.assertIsInstance(model_admin, SortableAdminMixin)
        self.assertEqual(model_admin.thumbnail_field, "image")
        self.assertEqual(
            tuple(model_admin.list_display),
            ("thumbnail_preview", "nama", "sertifikasi", "aktif"),
        )
        self.assertEqual(tuple(model_admin.list_filter), ("aktif",))
        self.assertEqual(tuple(model_admin.search_fields), ("nama", "sertifikasi"))
        self.assertEqual(tuple(model_admin.ordering), ("urutan", "id"))
        self.assertEqual(
            tuple(model_admin.readonly_fields), ("created_at", "updated_at")
        )
```

Di class `TrainerMikroTikAdminTests`, tambah test:

```python
    def test_add_form_hides_urutan_and_shows_fields(self):
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse("admin:otak_aplikasi_trainermikrotik_add")
        )

        self.assertEqual(response.status_code, 200)
        form = response.context["adminform"].form
        self.assertNotIn("urutan", form.fields)
        for field in ("nama", "sertifikasi", "deskripsi", "image", "aktif"):
            self.assertIn(field, form.fields)
        self.assertContains(response, "Waktu")

    def test_add_without_urutan_saves_trainer(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("admin:otak_aplikasi_trainermikrotik_add"),
            {
                "nama": "Trainer Form",
                "sertifikasi": "MTCNA",
                "deskripsi": "Deskripsi",
                "aktif": "on",
            },
        )

        self.assertEqual(response.status_code, 302)
        trainer = TrainerMikroTik.objects.get(nama="Trainer Form")
        self.assertEqual(trainer.urutan, 0)

    def test_changelist_has_drag_reorder_controls(self):
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse("admin:otak_aplikasi_trainermikrotik_changelist")
        )

        self.assertContains(response, "data-sortable-reorder")
        self.assertContains(response, 'data-sortable-enabled="true"')
        self.assertContains(
            response,
            reverse("admin:otak_aplikasi_trainermikrotik_reorder"),
        )

    def test_changelist_with_filter_disables_drag(self):
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse("admin:otak_aplikasi_trainermikrotik_changelist"),
            {"aktif__exact": "1"},
        )

        self.assertContains(response, 'data-sortable-enabled="false"')

    def test_reorder_endpoint_updates_urutan(self):
        self.client.force_login(self.superuser)
        pertama = TrainerMikroTik.objects.create(
            nama="Urutan A", sertifikasi="MTCNA", urutan=0
        )
        kedua = TrainerMikroTik.objects.create(
            nama="Urutan B", sertifikasi="MTCNA", urutan=1
        )

        response = self.client.post(
            reverse("admin:otak_aplikasi_trainermikrotik_reorder"),
            data=json.dumps({"ids": [kedua.id, pertama.id]}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})
        pertama.refresh_from_db()
        kedua.refresh_from_db()
        self.assertEqual(kedua.urutan, 0)
        self.assertEqual(pertama.urutan, 1)

    def test_reorder_endpoint_forbids_user_without_change_permission(self):
        staff = User.objects.create_user(
            "staff-trainer", password="pass", is_staff=True
        )
        self.client.force_login(staff)
        trainer = TrainerMikroTik.objects.create(
            nama="Urutan C", sertifikasi="MTCNA"
        )

        response = self.client.post(
            reverse("admin:otak_aplikasi_trainermikrotik_reorder"),
            data=json.dumps({"ids": [trainer.id]}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
```

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `.venv/bin/python manage.py test otak_aplikasi.test_mikrotik_academy.TrainerMikroTikAdminTests -v 2`
Expected: FAIL karena `TrainerMikroTikAdmin` belum memakai `SortableAdminMixin` dan belum punya `fieldsets` tanpa `urutan`.

- [ ] **Step 3: Implementasi admin**

Di `otak_aplikasi/admin.py`, ubah `TrainerMikroTikAdmin`:

```python
@admin.register(TrainerMikroTik)
class TrainerMikroTikAdmin(AdminImagePreviewMixin, SortableAdminMixin, admin.ModelAdmin):
    thumbnail_field = "image"
    list_display = ("thumbnail_preview", "nama", "sertifikasi", "aktif")
    list_filter = ("aktif",)
    search_fields = ("nama", "sertifikasi")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("urutan", "id")
    fieldsets = (
        ("Trainer", {"fields": ("nama", "sertifikasi", "deskripsi", "image", "aktif")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )
```

- [ ] **Step 4: Jalankan test dan pastikan lulus**

Run: `.venv/bin/python manage.py test otak_aplikasi.test_mikrotik_academy otak_aplikasi.test_admin -v 2`
Expected: PASS untuk seluruh test.

- [ ] **Step 5: Catat aturan proyek di `AGENTS.md`**

Tambahkan bagian berikut di `AGENTS.md`:

```markdown
### Urutan data

Model baru tidak memakai input `urutan` manual di form admin.

- Untuk urutan yang bisa diatur pengguna, pakai `SortableAdminMixin` dari `otak_aplikasi/admin_sorting.py`. Field `urutan` tetap di model, tetapi jangan masukkan ke `fieldsets`.
- Untuk urutan yang sudah baku, pakai urutan kanonik berbasis jabatan/peran seperti `otak_aplikasi/struktur.py`, tanpa field `urutan`.
```

Jangan commit `AGENTS.md`.

- [ ] **Step 6: Verifikasi akhir**

Run: `.venv/bin/python manage.py check && .venv/bin/python manage.py makemigrations --check --dry-run && .venv/bin/python manage.py test otak_aplikasi`
Expected: `System check identified no issues`, `No changes detected`, dan seluruh test lulus.

- [ ] **Step 7: Commit**

```bash
git add otak_aplikasi/admin.py otak_aplikasi/test_mikrotik_academy.py
git commit -m "feat: ubah urutan Trainer MikroTik lewat drag-and-drop"
```
