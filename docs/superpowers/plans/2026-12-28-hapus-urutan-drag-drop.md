# Hapus Input Urutan dan Drag-and-Drop Admin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin tidak menampilkan input `urutan`. `Layanan` dan `AnggotaTimRedaksi` memakai drag-and-drop, sedangkan `Kelas`, `GaleriFoto`, `FotoTalent`, dan `StrukturSekolah` memakai urutan otomatis.

**Architecture:** `SortableAdminMixin` menambah template change list, endpoint reorder POST, dan script drag-and-drop untuk dua admin. Field `urutan` dihapus dari `Kelas`, `GaleriFoto`, dan `StrukturSekolah` lewat satu migrasi. `StrukturSekolah` memakai helper urutan kanonik di `struktur.py`. `FotoTalent` memakai field `section` eksplisit.

**Tech Stack:** Django 4.2, Django Admin, Jazzmin, Django templates, vanilla JavaScript, HTML5 drag-and-drop, Django test framework.

**Spec:** `docs/superpowers/specs/2026-12-28-hapus-urutan-drag-drop-design.md`

## Global Constraints

- `Layanan` dan `AnggotaTimRedaksi` tetap menyimpan field internal `urutan`.
- Form tambah, form ubah, daftar, `fieldsets`, dan aksi massal untuk `Layanan` dan `AnggotaTimRedaksi` tidak menampilkan input `urutan`.
- Drag-and-drop hanya aktif saat `request.GET` kosong. Saat filter, pencarian, atau pengurutan kolom aktif, drag-and-drop nonaktif.
- Mixin memakai `change_list_template = "admin/sortable_change_list.html"`, `list_per_page = 1000`, dan URL `admin:otak_aplikasi_<model>_reorder`.
- Endpoint reorder hanya menerima POST, memakai CSRF, memeriksa `has_change_permission`, dan memakai `transaction.atomic()`.
- Endpoint reorder menerima `{"ids": [int, ...]}`. Daftar harus unik dan sama persis dengan seluruh ID queryset admin.
- Respons endpoint reorder: `200 {"ok": true}`, `400` untuk daftar tidak valid, `403` tanpa izin atau CSRF, dan `405` untuk method selain POST.
- Endpoint reorder menetapkan `urutan` `0..n-1` sesuai urutan daftar.
- `Kelas` tidak memiliki field `urutan`. Urutan otomatis: `("tingkat", "nama", "id")`.
- `GaleriFoto` tidak memiliki field `urutan`. Urutan otomatis: `["halaman", "section", "id"]`.
- `StrukturSekolah` tidak memiliki field `urutan`. Urutan kanonik: Kepala Sekolah, Waka sesuai `WAKA_BIDANG`, Kaprodi sesuai urutan `Jurusan`, Kepala TU, Staf TU sesuai `STAF_TU_BIDANG`, lalu jabatan lain. Nilai seri diurutkan dengan `id`.
- `FotoTalent` memakai field `section` eksplisit. Form admin menampilkan `section`. Inline talent memaksa `HERO`; inline kegiatan memaksa `GALERI`.
- `FotoTalent.save()` dan `_section_from_urutan()` dihapus. `section` tidak diturunkan dari `urutan`.
- Detail berita tetap mengurutkan anggota dengan `urutan`, `id`.
- Import `Layanan` tetap menentukan urutan dari ID sumber.
- Hanya buat satu migrasi untuk penghapusan field: `0037_remove_urutan_fields.py`.
- Jangan commit `.serena/`.
- Jalankan perintah Python dengan `env/bin/python`.

## Review Focus

- Daftar ID reorder yang parsial, duplikat, berisi ID asing, atau basi setelah data berubah harus ditolak `400` tanpa mengubah urutan yang ada. Test di Task 1.
- Permintaan reorder tanpa izin change atau tanpa token CSRF harus ditolak `403` tanpa mengubah urutan. Test di Task 1.
- Form admin `FotoTalent` harus menolak `section` yang tidak cocok dengan `halaman` dan tidak menyimpan data. Test di Task 3.
- Dua node struktur dengan peringkat sama atau jabatan tak dikenal harus diurutkan secara deterministik dengan `id`. Test di Task 2.
- Inline `FotoTalent` dan `FotoKegiatan` tanpa field `section` harus tetap memaksa `HERO` dan `GALERI`; `FotoTalent` mandiri harus menyimpan `section` pilihan admin. Test di Task 3.

---

### Task 1: Mixin Drag-and-Drop, Endpoint Reorder, dan Admin Layanan/Anggota

**Files:**
- Create: `otak_aplikasi/admin_sorting.py`
- Create: `otak_aplikasi/templates/admin/sortable_change_list.html`
- Create: `static/js/admin-drag-reorder.js`
- Create: `static/css/admin-drag-reorder.css`
- Modify: `otak_aplikasi/admin.py`
- Test: `otak_aplikasi/test_admin.py`, `otak_aplikasi/test_new_models.py`

**Interfaces:**
- Produces `SortableAdminMixin` dengan atribut `change_list_template = "admin/sortable_change_list.html"` dan `list_per_page = 1000`.
- Produces method `SortableAdminMixin.get_urls(self) -> list[URLPattern]` yang menambah `reorder/` bernama `admin:otak_aplikasi_<model>_reorder`.
- Produces method `SortableAdminMixin.changelist_view(self, request, extra_context=None)` yang menambah context `sortable_reorder_url: str` dan `sortable_enabled: bool`.
- Produces method `SortableAdminMixin.reorder_view(self, request) -> JsonResponse` dengan kontrak payload dan status di Global Constraints.
- Template memakai atribut `data-sortable-reorder`, `data-reorder-url`, dan `data-sortable-enabled` bernilai `true` atau `false`.
- `LayananAdmin` dan `AnggotaTimRedaksiAdmin` memakai `SortableAdminMixin`.
- `LayananAdmin.list_display = ("nama", "icon")`; `LayananAdmin` tidak memiliki `list_editable`.
- `AnggotaTimRedaksiAdmin.list_display = ("nama", "thumbnail_preview", "job", "daftar_tim", "aktif")`; fieldset kedua bernama `"Status"` dengan field `"aktif"` saja.

- [ ] **Step 1: Tulis test admin yang gagal**

Tambahkan `SortableAdminTests(AdminTestDataMixin, TestCase)` di `otak_aplikasi/test_admin.py`. Buat `superuser`, tiga `Layanan` (`urutan` 0, 1, 2), dan tiga `AnggotaTimRedaksi` pada `setUpTestData` dengan `create_minimal_data()`.

Test wajib:

```python
def test_changelist_uses_sortable_template_and_disables_drag_on_query(self):
    url = reverse("admin:otak_aplikasi_layanan_changelist")
    response = self.client.get(url)
    self.assertTemplateUsed(response, "admin/sortable_change_list.html")
    self.assertContains(response, 'data-sortable-reorder')
    self.assertContains(response, 'data-sortable-enabled="true"')
    self.assertContains(response, "js/admin-drag-reorder.js")
    filtered = self.client.get(url, {"q": "Layanan"})
    self.assertContains(filtered, 'data-sortable-enabled="false"')
```

```python
def test_admin_forms_and_lists_hide_urutan(self):
    layanan_admin = admin.site._registry[Layanan]
    anggota_admin = admin.site._registry[AnggotaTimRedaksi]
    self.assertNotIn("urutan", layanan_admin.list_display)
    self.assertNotIn("urutan", layanan_admin.list_editable)
    self.assertNotIn("urutan", anggota_admin.list_display)
    for model_name in ("layanan", "anggotatimredaksi"):
        with self.subTest(model=model_name):
            changelist = self.client.get(
                reverse(f"admin:otak_aplikasi_{model_name}_changelist")
            )
            self.assertNotContains(changelist, 'name="urutan"')
    for url in (
        reverse("admin:otak_aplikasi_layanan_add"),
        reverse("admin:otak_aplikasi_layanan_change", args=[self.layanan_a.pk]),
        reverse("admin:otak_aplikasi_anggotatimredaksi_add"),
        reverse("admin:otak_aplikasi_anggotatimredaksi_change", args=[self.anggota_a.pk]),
    ):
        with self.subTest(url=url):
            self.assertNotContains(self.client.get(url), 'name="urutan"')
```

```python
def test_reorder_layanan_updates_order_and_clears_cache(self):
    cache.set("sortable_probe", "x")
    ids = [self.layanan_c.pk, self.layanan_b.pk, self.layanan_a.pk]
    response = self.client.post(
        reverse("admin:otak_aplikasi_layanan_reorder"),
        data=json.dumps({"ids": ids}),
        content_type="application/json",
    )
    self.assertEqual(response.status_code, 200)
    self.assertEqual(response.json(), {"ok": True})
    self.assertEqual(
        list(Layanan.objects.order_by("urutan", "id")),
        [self.layanan_c, self.layanan_b, self.layanan_a],
    )
    self.assertIsNone(cache.get("sortable_probe"))
```

Tambahkan juga test untuk:
- `AnggotaTimRedaksi` reorder mengubah `urutan` menjadi `0..n-1`.
- Payload `{"ids": [id_a]}` (parsial), duplikat, ID asing, dan nilai non-integer menghasilkan `400`; urutan lama tidak berubah.
- Method GET ke URL reorder menghasilkan `405`.
- Pengguna staf tanpa izin change menghasilkan `403`; urutan lama tidak berubah.
- `Client(enforce_csrf_checks=True)` tanpa `X-CSRFToken` menghasilkan `403`; dengan token dari cookie/halaman admin menghasilkan `200`.
- `NewModelsAdminTests.test_layanan_admin_configuration` di `otak_aplikasi/test_new_models.py` mengubah assertion menjadi `assertNotIn("urutan", list_display)` dan `assertNotIn("urutan", list_editable)`.

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_admin.SortableAdminTests otak_aplikasi.test_new_models.NewModelsAdminTests`
Expected: FAIL karena `NoReverseMatch` untuk URL reorder, template belum ada, dan `urutan` masih tampil di admin.

- [ ] **Step 3: Implementasikan mixin, view reorder, template, JS, dan CSS**

Di `otak_aplikasi/admin_sorting.py`:

- `get_urls()` menambah path `"reorder/"` sebelum URL bawaan. Bungkus view dengan `self.admin_site.admin_view(...)`. Nama URL: `f"{app_label}_{model_name}_reorder"`.
- `reorder_view()` memeriksa `request.method == "POST"` (`405`), `self.has_change_permission(request)` (`403`), lalu mem-parse JSON (`400` untuk JSON atau bentuk salah).
- Validasi `ids`: harus `list`, setiap item `int` dan bukan `bool`, tanpa duplikat.
- Dalam `transaction.atomic()`, ambil `list(self.get_queryset(request).select_for_update())`. Tolak `400` bila `len(ids) != len(objects)` atau `set(ids) != {obj.pk for obj in objects}`.
- Simpan setiap objek dengan `obj.urutan = index` dan `obj.save(update_fields=["urutan"])`. Kembalikan `JsonResponse({"ok": True})`.
- `changelist_view()` mengisi `sortable_reorder_url` dengan `reverse(..., current_app=self.admin_site.name)` dan `sortable_enabled = not request.GET`.

Template `sortable_change_list.html` meng-extend `admin/change_list.html`. Isi `extrastyle` dengan `{{ block.super }}` dan `static/css/admin-drag-reorder.css`. Isi `result_list` dengan wrapper ber-atribut di Interfaces, teks bantuan `"Seret ikon pegangan untuk mengubah urutan. Perubahan langsung disimpan."`, dan `{{ block.super }}`. Isi `extrajs` dengan `{{ block.super }}` dan `static/js/admin-drag-reorder.js` dengan `defer`.

Script `admin-drag-reorder.js`:

- Berhenti bila `data-sortable-enabled` bukan `"true"`.
- Untuk setiap baris `#result_list tbody tr` yang memiliki `input[name="_selected_action"]`, ambil ID dari nilai checkbox, simpan di `row.dataset.sortableId`, dan sisipkan `button.sortable-drag-handle` dengan `draggable="true"`, `type="button"`, dan `aria-label="Ubah urutan"`.
- Saat `dragstart`, simpan ID baris yang diseret. Saat `dragover` pada baris lain, pindahkan baris sebelum atau sesudah baris target sesuai posisi kursor. Saat `dragend`, kirim POST JSON `{"ids": [...ID baris sesuai DOM...]}` ke `data-reorder-url` dengan `Content-Type: application/json` dan `X-CSRFToken` dari `#changelist-form input[name=csrfmiddlewaretoken]`.
- Tampilkan pesan sukses `"Urutan tersimpan."` atau pesan gagal `"Gagal menyimpan urutan. Muat ulang halaman lalu coba lagi."` di elemen `.sortable-admin-status` di dalam wrapper.

CSS cukup mengatur `.sortable-drag-handle` (kursor `grab`), `.sortable-row-dragging`, target drop, dan status.

Di `otak_aplikasi/admin.py`:

- `class LayananAdmin(SortableAdminMixin, admin.ModelAdmin)`: hapus `"urutan"` dari `list_display`, hapus `list_editable`, dan ubah fieldset Layanan menjadi `("nama", "icon", "deskripsi")`.
- `class AnggotaTimRedaksiAdmin(AdminImagePreviewMixin, SortableAdminMixin, admin.ModelAdmin)`: hapus `"urutan"` dari `list_display`; ubah fieldset menjadi `("Anggota", {...})`, `("Status", {"fields": ("aktif",)})`, dan `("Waktu", {...})`.
- Pertahankan `ordering = ("urutan", "id")` dan `search_fields`/`readonly_fields` yang ada.

- [ ] **Step 4: Jalankan test sampai lulus**

Run: `env/bin/python manage.py test otak_aplikasi.test_admin.SortableAdminTests otak_aplikasi.test_new_models.NewModelsAdminTests otak_aplikasi.test_admin.AdminSmokeTests`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/admin_sorting.py otak_aplikasi/templates/admin/sortable_change_list.html static/js/admin-drag-reorder.js static/css/admin-drag-reorder.css otak_aplikasi/admin.py otak_aplikasi/test_admin.py otak_aplikasi/test_new_models.py
git commit -m "feat: add drag-and-drop admin ordering"
```

---

### Task 2: Helper Urutan Kanonik Struktur Sekolah

**Files:**
- Modify: `otak_aplikasi/struktur.py`
- Modify: `otak_aplikasi/views.py`
- Modify: `otak_aplikasi/radja.py`
- Modify: `otak_aplikasi/models.py` (`StrukturSekolah.Meta.ordering` saja)
- Test: `otak_aplikasi/tests.py`, `otak_aplikasi/test_radja.py`

**Interfaces:**
- Consumes field `StrukturSekolah.urutan` yang masih ada sampai Task 3.
- Produces `sort_struktur_nodes(nodes) -> list[StrukturSekolah]` di `otak_aplikasi/struktur.py`.
- `sort_struktur_nodes` menerima iterable node, mengembalikan list terurut berdasarkan peringkat kanonik lalu `node.pk`.
- Peringkat kategori: Kepala Sekolah `0`, Waka `1`, Kaprodi `2`, Kepala TU `3`, Staf TU `4`, jabatan lain `5`.
- Subperingkat: indeks `WAKA_BIDANG`, indeks kode Jurusan pada `Jurusan.objects.order_by("id")`, indeks `STAF_TU_BIDANG`. Jabatan yang tidak dikenal memakai subperingkat setelah daftar yang dikenal.
- `sync_struktur_sekolah()` tidak menulis `node.urutan`; fungsi hanya mengatur `node.induk` dan menyimpan `update_fields=["induk"]`.
- `get_jabatan_choices()`, `struktur_sekolah()`, `radja._section_struktur()`, dan pencarian root di `delete_struktur_for_guru()` memakai `sort_struktur_nodes()` atau urutan `id`.

- [ ] **Step 1: Tulis test yang gagal**

Di `otak_aplikasi/tests.py`:

- Ganti `StrukturSekolahTests.test_children_follow_urutan` dengan `test_children_follow_canonical_jabatan_order`. Buat root `Kepala Sekolah`, lalu buat node Waka Kurikulum sebelum node Waka HUBIN dengan `induk=root` dan tanpa argumen `urutan`. Assert `children` berurutan `["Waka HUBIN", "Waka Kurikulum"]`.
- Tambahkan `test_kaprodi_follow_jurusan_order`. Buat Jurusan `RPL` lalu `TKJ`. Buat node Kaprodi TKJ lebih dulu, lalu node Kaprodi RPL. Assert `response.context["kaprodi"]` berurutan RPL lalu TKJ.
- Tambahkan `StrukturOrderTests(TestCase)` dengan test `test_sort_struktur_nodes_uses_canonical_rank_and_id_tie_break`. Buat node dengan urutan pembuatan yang mengacak peringkat, termasuk dua node `"Jabatan Lain"`. Panggil `sort_struktur_nodes(StrukturSekolah.objects.all())` dan assert urutan nama: Kepala Sekolah, Waka HUBIN, Waka Kurikulum, Kaprodi RPL, Kaprodi TKJ, Kepala TU, Staf TU Bidang Administrasi Umum, Staf TU Bidang Keuangan, lalu dua node `"Jabatan Lain"` sesuai `id`.

Di `otak_aplikasi/test_radja.py`, tambahkan `StrukturSekolah` ke import model, lalu tambahkan test yang membuat node Waka Kurikulum lebih dulu dan Waka HUBIN. Panggil `radja._section_struktur()` dan assert baris Waka HUBIN muncul sebelum baris Waka Kurikulum.

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.StrukturSekolahTests.test_children_follow_canonical_jabatan_order otak_aplikasi.tests.StrukturSekolahTests.test_kaprodi_follow_jurusan_order otak_aplikasi.tests.StrukturOrderTests otak_aplikasi.test_radja`
Expected: FAIL karena query masih mengurutkan `urutan`, `id` dan helper belum ada.

- [ ] **Step 3: Implementasikan helper dan ganti seluruh consumer struktur**

Di `otak_aplikasi/struktur.py`:

- Tambahkan `sort_struktur_nodes(nodes)`. Gunakan `primary_jabatan_key(node.jabatan_tampil)` untuk menentukan kategori. Untuk Kaprodi, bangun map kode dari `Jurusan.objects.order_by("id")`; samakan dengan `key` jabatan. Untuk jabatan lain dan jabatan dikenal yang tidak ada di daftar, gunakan subperingkat setelah daftar. Kunci akhir: `(kategori, subperingkat, node.pk)`.
- `get_jabatan_choices()` mengganti `StrukturSekolah.objects.order_by("urutan", "id")` dengan `sort_struktur_nodes(StrukturSekolah.objects.all())`.
- `sync_struktur_sekolah()` menghapus `waka_order`, `staf_order`, `kaprodi_order`, `next_*`, dan semua assignment `node.urutan`. Simpan relasi dengan `node.save(update_fields=["induk"])`.
- `delete_struktur_for_guru()` mencari root dengan `.order_by("id").first()`.

Di `otak_aplikasi/views.py`:

- Pada `struktur_sekolah()`, impor `sort_struktur_nodes`; query node dengan `.order_by("id")`, lalu bungkus hasil list dengan `sort_struktur_nodes(...)` sebelum membangun `by_id`, `roots`, dan `kaprodi`.

Di `otak_aplikasi/radja.py`:

- Pada `_section_struktur()`, query aktif dengan `.order_by("id")`, urutkan dengan `sort_struktur_nodes(...)`, lalu ambil `[:80]`.

Di `otak_aplikasi/models.py`:

- Ubah `StrukturSekolah.Meta.ordering` menjadi `["id"]`.

- [ ] **Step 4: Jalankan test sampai lulus**

Run: `env/bin/python manage.py test otak_aplikasi.tests.StrukturSekolahTests otak_aplikasi.tests.StrukturOrderTests otak_aplikasi.test_radja otak_aplikasi.test_struktur_otomatis`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/struktur.py otak_aplikasi/views.py otak_aplikasi/radja.py otak_aplikasi/models.py otak_aplikasi/tests.py otak_aplikasi/test_radja.py
git commit -m "feat: order struktur sekolah by canonical jabatan"
```

---

### Task 3: Hapus Field Urutan Tiga Model dan Sesuaikan Consumer

**Files:**
- Modify: `otak_aplikasi/models.py`
- Modify: `otak_aplikasi/admin.py`
- Modify: `otak_aplikasi/views.py`
- Modify: `otak_aplikasi/radja.py`
- Modify: `otak_aplikasi/management/commands/seed_dummy.py`
- Modify: `otak_aplikasi/management/commands/seed_struktur_dummy.py`
- Modify: `otak_aplikasi/management/commands/import_datalama.py`
- Create: `otak_aplikasi/migrations/0037_remove_urutan_fields.py` (generated)
- Test: `otak_aplikasi/tests.py`, `otak_aplikasi/test_struktur_otomatis.py`, `otak_aplikasi/test_import_datalama.py`

**Interfaces:**
- Consumes `sort_struktur_nodes()` dari Task 2.
- Menghapus field `GaleriFoto.urutan`, `Kelas.urutan`, dan `StrukturSekolah.urutan`.
- `GaleriFoto.Meta.ordering = ["halaman", "section", "id"]`.
- `Kelas.Meta.ordering = ("tingkat", "nama", "id")`.
- `StrukturSekolah.Meta.ordering = ["id"]`.
- `FotoTalentAdminForm.Meta.fields = ("foto", "caption", "halaman", "section", "jurusan")`.
- `FotoTalentAdmin.fields = ("foto", "caption", "halaman", "section", "jurusan", "created_at")`.
- `FotoTalentAdmin.list_display = ("caption", "thumbnail_preview", "halaman", "section", "jurusan")`.
- `FotoTalentAdmin.list_filter = ("halaman", "section", "jurusan")`.
- `FotoKegiatanAdminForm.Meta.fields = ("foto", "caption", "halaman", "section", "jurusan")`.
- `BaseGaleriFotoForm` tetap memakai `fixed_*` untuk inline. `FotoKegiatanInlineForm.Meta.fields = ("foto", "caption")`; `FotoTalentInlineForm.Meta.fields = ("foto", "caption")`; `BaseGaleriFotoInline.fields = ("foto", "caption")`.
- `BaseGaleriFotoAdmin.fields = ("foto", "caption", "halaman", "section", "jurusan", "created_at")`; `list_display = ("caption", "thumbnail_preview", "halaman", "section", "jurusan")`; `list_editable = ()`; `ordering = ("halaman", "section", "id")`.
- `FotoTalent` tidak memiliki `save()` atau `_section_from_urutan()`.
- `FotoTalentAdminForm` tidak memiliki logika `clean()` yang menurunkan `section` dari `urutan`.
- `KelasAdmin.list_display = ("nama", "tingkat", "jurusan", "aktif")`; `list_editable = ("aktif",)`; `fields = ("nama", "tingkat", "jurusan", "aktif")`.

- [ ] **Step 1: Tulis test gagal dan sesuaikan test lama**

Tambahkan `UrutanOtomatisTests(TestCase)` di `otak_aplikasi/tests.py`:

```python
def test_field_urutan_hanya_tersisa_di_layanan_dan_anggota(self):
    for model in (GaleriFoto, Kelas, StrukturSekolah):
        with self.subTest(model=model.__name__):
            self.assertNotIn("urutan", [f.name for f in model._meta.get_fields()])
    for model in (Layanan, AnggotaTimRedaksi):
        with self.subTest(model=model.__name__):
            self.assertIn("urutan", [f.name for f in model._meta.get_fields()])

def test_meta_ordering_otomatis(self):
    self.assertEqual(GaleriFoto._meta.ordering, ["halaman", "section", "id"])
    self.assertEqual(Kelas._meta.ordering, ("tingkat", "nama", "id"))
    self.assertEqual(StrukturSekolah._meta.ordering, ["id"])

def test_foto_talent_menyimpan_section_eksplisit(self):
    talent = FotoTalent.objects.create(
        halaman=GaleriFoto.Halaman.BERANDA,
        section=GaleriFoto.Section.CTA,
        foto="galeri/talent.png",
    )
    talent.refresh_from_db()
    self.assertEqual(talent.section, GaleriFoto.Section.CTA)
```

Tambahkan test urutan query `Kelas` (`X A`, `X B`, `XII B`) dan `GaleriFoto` (`beranda`/`cta` sebelum `beranda`/`hero`; dua foto `hero` berurutan `id`).

Di `otak_aplikasi/tests.py`:

- `GaleriFotoAdminTests.test_inlines_scope_to_jurusan_and_photo_type`: expected fields inline menjadi `["foto", "caption"]`.
- `test_separate_admin_lists_and_forms_hide_jenis`: `kegiatan_add` dan `talent_add` sama-sama memuat `name="section"`; keduanya tidak memuat `name="urutan"`. Assert `section` ada di `fields`, `list_display`, dan `list_filter` untuk `FotoTalentAdmin`; assert `urutan` tidak ada di ketiganya.
- Ganti `test_talent_admin_section_follows_halaman_and_urutan` dengan `test_talent_admin_uses_explicit_section`. POST form tanpa `urutan` dengan `section=HERO` untuk `beranda` dan `section=CTA` untuk `beranda`; keduanya harus `302` dan menyimpan section pilihan. Tambahkan POST `section=GALERI` untuk `beranda`; respons `200`, memuat pesan `"Section tidak tersedia untuk halaman ini."`, dan jumlah data tidak bertambah.
- `test_inline_forms_fix_halaman_section_and_jenis`: hapus `urutan` dari `data`; tetap assert inline memaksa `GALERI` dan `HERO`.
- Hapus argumen `urutan=...` dari semua `GaleriFoto.objects.create(...)` di file test.
- Ganti test struktur yang masih memakai `urutan` dengan versi Task 2; assert tambahan bahwa node inline/struktur baru tidak memerlukan field `urutan`.

Di `otak_aplikasi/test_struktur_otomatis.py`:

- Hapus assertion `root.urutan == 0`. Pertahankan assertion relasi `induk` dan context view.

Di `otak_aplikasi/test_import_datalama.py`:

- Hapus assertion `struktur.urutan == 0`. Pertahankan assertion `Layanan` berurutan `1, 2` dari ID sumber.

- [ ] **Step 2: Jalankan test baru untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.UrutanOtomatisTests otak_aplikasi.tests.GaleriFotoAdminTests otak_aplikasi.tests.GaleriFotoModelTests`
Expected: FAIL karena field `urutan` masih ada, `FotoTalent.save()` masih menimpa `section`, dan form admin masih memuat `urutan`.

- [ ] **Step 3: Ubah model dan admin**

Di `otak_aplikasi/models.py`:

- Hapus field `urutan` dan ubah `Meta.ordering` pada `GaleriFoto`, `Kelas`, dan `StrukturSekolah` sesuai Interfaces.
- Hapus `FotoTalent.save()` dan `FotoTalent._section_from_urutan()`.
- Pertahankan field `urutan` dan `Meta.ordering = ["urutan", "id"]` pada `AnggotaTimRedaksi` serta `Layanan`.

Di `otak_aplikasi/admin.py`:

- Sesuaikan semua form, inline, dan admin galeri sesuai Interfaces.
- Hapus `__init__` dan `clean` yang mengatur `section` dari `urutan` pada `FotoTalentAdminForm`. Form ini tetap mewarisi `BaseGaleriFotoForm` untuk `fixed_jenis`.
- `BaseGaleriFotoInline` tetap memakai `fixed_jenis`; `FotoKegiatanInlineForm` tetap memaksa `fixed_halaman=JURUSAN`, `fixed_section=GALERI`; `FotoTalentInlineForm` tetap memaksa `fixed_halaman=JURUSAN`, `fixed_section=HERO`.
- Hapus `urutan` dari `BaseGaleriFotoAdmin`, `FotoTalentAdmin`, dan `KelasAdmin`. Pertahankan `FotoKegiatanAdminForm` dengan field `section`.

- [ ] **Step 4: Ubah query view, Radja, seed, dan import**

Di `otak_aplikasi/views.py`:

- `beranda`: query CTA hapus `.order_by("urutan", "id")`; query kelas ubah menjadi `.order_by("tingkat", "nama", "id")`.
- `jadwal_kelas`: ubah query kelas menjadi `.order_by("tingkat", "nama", "id")`.
- `program_studi`: hapus `.order_by("urutan", "id")` pada prefetch `foto_kegiatan`; urutan memakai `Meta.ordering`.
- `program_studi_detail`: hapus `.order_by("urutan", "id")` pada `foto_kegiatan`.
- `detail_berita`: biarkan `.order_by("urutan", "id")` untuk anggota.

Di `otak_aplikasi/radja.py`:

- `_section_fasilitas_layanan`: biarkan `Layanan.objects.order_by("urutan", "id")`.
- `_section_jadwal`: query kelas ubah menjadi `.order_by("tingkat", "nama", "id")`; query jadwal ubah menjadi `.order_by("kelas__tingkat", "kelas__nama", "kelas__id", "hari", "jam_mulai", "id")`.
- Pastikan `_section_struktur()` sudah memakai `sort_struktur_nodes()` dari Task 2.

Di `otak_aplikasi/management/commands/seed_dummy.py`:

- `seed_galeri()`: hapus dict `urutan`; `get_or_create` tidak memakai `defaults={"urutan": ...}`.
- `_seed_struktur()`: hapus `root.urutan = 0`; loop Waka dan Kaprodi memakai `for nama in ...`; hapus semua assignment `node.urutan`.

Di `otak_aplikasi/management/commands/seed_struktur_dummy.py`:

- `_ensure_node()`: hapus parameter `urutan`; query `.order_by("id").first()`; create tanpa `urutan`; `.order_by("id")` untuk query lain.
- Hapus elemen angka urutan dari data `WAKA_DATA` dan `STAF_TU`; sesuaikan unpack loop.
- Root create tanpa `urutan`; semua pemanggilan `_ensure_node` tanpa argumen `urutan`; loop Kaprodi memakai `for data in JURUSAN_SEED` tanpa `idx`.

Di `otak_aplikasi/management/commands/import_datalama.py`:

- `_import_layanan()` tetap mengurutkan `ordered = sorted(rows, key=...)` dan tetap mengisi `urutan=urutan` untuk `Layanan`.
- `StrukturSekolah.objects.create(...)` hapus `urutan=0`.

- [ ] **Step 5: Buat satu migrasi**

Run: `env/bin/python manage.py makemigrations otak_aplikasi --name remove_urutan_fields`
Expected: file `otak_aplikasi/migrations/0037_remove_urutan_fields.py` berisi tiga `RemoveField` untuk `galerifoto`, `kelas`, dan `struktursekolah`, serta perubahan `AlterModelOptions` untuk ketiga model. Jangan edit manual bila isi sudah sesuai.

- [ ] **Step 6: Jalankan test dan cek migrasi**

Run: `env/bin/python manage.py test otak_aplikasi.tests.UrutanOtomatisTests otak_aplikasi.tests.GaleriFotoAdminTests otak_aplikasi.tests.GaleriFotoModelTests otak_aplikasi.tests.StrukturSekolahTests otak_aplikasi.test_struktur_otomatis otak_aplikasi.test_import_datalama otak_aplikasi.test_features_datalama otak_aplikasi.test_admin`
Expected: PASS.

Run: `env/bin/python manage.py makemigrations --check --dry-run`
Expected: `No changes detected`.

- [ ] **Step 7: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/admin.py otak_aplikasi/views.py otak_aplikasi/radja.py otak_aplikasi/management/commands/seed_dummy.py otak_aplikasi/management/commands/seed_struktur_dummy.py otak_aplikasi/management/commands/import_datalama.py otak_aplikasi/migrations/0037_remove_urutan_fields.py otak_aplikasi/tests.py otak_aplikasi/test_struktur_otomatis.py otak_aplikasi/test_import_datalama.py
git commit -m "refactor: remove manual ordering from auto-sorted models"
```

---

### Task 4: Dokumentasi dan Verifikasi Penuh

**Files:**
- Modify: `README.md`
- Modify: `docs/pages.md`

**Interfaces:**
- Dokumentasi menyebut drag-and-drop untuk `Layanan` dan `AnggotaTimRedaksi`.
- Dokumentasi menyebut urutan otomatis untuk `Kelas`, `GaleriFoto`, dan `StrukturSekolah`.
- Dokumentasi menyebut `FotoTalent` memakai field `section` eksplisit.
- Dokumentasi detail berita tetap menyebut urutan internal `urutan`, `id`.

- [ ] **Step 1: Perbarui dokumentasi**

Di `README.md`:

- Bagian **Panel admin**: ganti frasa `urutan dengan keterangan contoh urutan` pada Anggota Tim Redaksi menjadi penjelasan drag-and-drop di daftar admin. Tambahkan penjelasan singkat bahwa `Layanan` juga memakai drag-and-drop dan input angka `urutan` tidak tampil.
- Bagian **Model Data**: ganti daftar field `AnggotaTimRedaksi` agar tidak menyebut input urutan; jelaskan `urutan` internal diatur lewat drag-and-drop. Tambahkan catatan urutan otomatis untuk `Kelas`, `GaleriFoto`, dan `StrukturSekolah`, serta `section` eksplisit untuk `FotoTalent`.

Di `docs/pages.md`:

- Bagian **Detail Berita**: pertahankan penjelasan urutan internal `urutan`, `id`.
- Bagian **Panel Admin**: ganti frasa `urutan beserta contoh keterangan urutan` menjadi drag-and-drop untuk Anggota Tim Redaksi dan Layanan. Tambahkan catatan bahwa `Kelas`, `GaleriFoto`, dan `StrukturSekolah` memakai urutan otomatis, sedangkan `FotoTalent` memilih `section` secara eksplisit.

- [ ] **Step 2: Jalankan verifikasi penuh**

Run:
```bash
env/bin/python manage.py test otak_aplikasi
env/bin/python manage.py check
env/bin/python manage.py makemigrations --check --dry-run
git diff --check
```
Expected: semua test lulus, `check` tanpa error, tidak ada migrasi tertunda, dan `git diff --check` bersih.

Jika `node` tersedia, jalankan:
```bash
node --check static/js/admin-drag-reorder.js
```
Expected: tidak ada syntax error.

- [ ] **Step 3: Verifikasi browser dan alur manual**

Jalankan server lokal. Login sebagai superuser. Periksa:

- Daftar `Layanan`: seret baris, muat ulang, urutan tetap. Saat memakai pencarian atau filter, pegangan drag nonaktif.
- Daftar `Anggota Tim Redaksi`: seret baris, muat ulang, urutan tetap.
- Form tambah/ubah `Layanan` dan `Anggota Tim Redaksi`: tidak ada input `urutan`.
- Form `FotoTalent`: pilih `halaman` dan `section`, simpan, lalu pastikan `section` tersimpan. Inline jurusan tetap memaksa `HERO` dan `GALERI`.
- Halaman struktur sekolah dan jawaban Radja tentang struktur: urutan jabatan konsisten dengan urutan kanonik.
- Endpoint reorder dengan pengguna tanpa izin change: respons `403`.

- [ ] **Step 4: Commit dokumentasi**

```bash
git add README.md docs/pages.md
git commit -m "docs: document drag-and-drop and automatic ordering"
```
