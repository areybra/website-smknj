import json

from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .admin_sorting import SortableAdminMixin
from .models import TrainerMikroTik, trainer_upload_path


class TrainerMikroTikModelTests(TestCase):
    def test_defaults_ordering_and_str(self):
        kedua = TrainerMikroTik.objects.create(
            nama="Trainer B", sertifikasi="MTCNA", urutan=2
        )
        pertama = TrainerMikroTik.objects.create(
            nama="Trainer A", sertifikasi="MTCRE", urutan=1
        )
        nol = TrainerMikroTik.objects.create(nama="Trainer C", sertifikasi="MTCNA")

        self.assertEqual(pertama.sertifikasi, "MTCRE")
        self.assertEqual(pertama.deskripsi, "")
        self.assertTrue(pertama.aktif)
        self.assertIsNotNone(pertama.created_at)
        self.assertIsNotNone(pertama.updated_at)
        self.assertEqual(str(pertama), "Trainer A")
        self.assertEqual(list(TrainerMikroTik.objects.all()), [nol, pertama, kedua])

    def test_ordering_uses_id_when_urutan_same(self):
        a = TrainerMikroTik.objects.create(nama="A", sertifikasi="MTCNA")
        b = TrainerMikroTik.objects.create(nama="B", sertifikasi="MTCNA")

        self.assertEqual(list(TrainerMikroTik.objects.all()), [a, b])

    def test_upload_path_uses_random_name_in_trainer_folder(self):
        path = trainer_upload_path(None, "Foto Trainer.JPG")

        self.assertTrue(path.startswith("trainer_mikrotik/"))
        self.assertTrue(path.endswith(".jpg"))
        self.assertNotIn("Foto Trainer", path)

    def test_preserves_alpha_for_cutout_trainer_photo(self):
        trainer = TrainerMikroTik(nama="Trainer", sertifikasi="MTCNA")

        self.assertTrue(trainer.preserve_alpha("image"))
        self.assertFalse(trainer.preserve_alpha("nama"))


class TrainerMikroTikAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            "admin-trainer", "trainer@example.com", "pass"
        )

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

    def test_changelist_renders(self):
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse("admin:otak_aplikasi_trainermikrotik_changelist")
        )
        self.assertEqual(response.status_code, 200)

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


class MikroTikAcademyPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.aktif = TrainerMikroTik.objects.create(
            nama="Trainer Aktif", sertifikasi="MTCNA", deskripsi="Instruktur jaringan", urutan=1
        )
        cls.aktif_kedua = TrainerMikroTik.objects.create(
            nama="Trainer Kedua", sertifikasi="MTCRE", urutan=2
        )
        cls.nonaktif = TrainerMikroTik.objects.create(
            nama="Trainer Nonaktif", sertifikasi="MTCRE", aktif=False
        )

    def test_page_renders_with_template_and_key_sections(self):
        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "program/mikrotik_academy.html")
        for text in (
            "MikroTik Academy",
            "MTCNA",
            "Roadmap Belajar",
            "Materi MTCNA",
            "Tanya Jawab",
        ):
            self.assertContains(response, text)
        self.assertContains(response, 'href="#roadmap"')
        self.assertContains(response, f'href="{reverse("kontak")}"')
        self.assertNotContains(response, "Untuk orang tua")

    def test_hero_uses_first_active_trainer_with_photo(self):
        TrainerMikroTik.objects.all().delete()
        TrainerMikroTik.objects.create(nama="Tanpa Foto", sertifikasi="MTCNA", urutan=0)
        berfoto = TrainerMikroTik.objects.create(
            nama="Trainer Hero",
            sertifikasi="MTCRE",
            image="trainer_mikrotik/hero-cutout.webp",
            urutan=1,
        )
        TrainerMikroTik.objects.create(
            nama="Nonaktif Hero",
            sertifikasi="MTCNA",
            image="trainer_mikrotik/nonaktif.webp",
            aktif=False,
        )

        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(response.context["hero_trainer"], berfoto)
        self.assertContains(response, 'data-hero-trainer')
        self.assertContains(response, berfoto.image.url)
        self.assertContains(response, 'alt="Foto Trainer Hero"')

    def test_hero_shows_network_fallback_without_trainer_photo(self):
        TrainerMikroTik.objects.all().delete()
        TrainerMikroTik.objects.create(nama="Tanpa Foto", sertifikasi="MTCNA")

        response = self.client.get(reverse("mikrotik_academy"))

        self.assertIsNone(response.context["hero_trainer"])
        self.assertContains(response, 'data-hero-fallback')
        self.assertNotContains(response, 'data-hero-trainer')

    def test_cards_use_varied_network_shapes_and_decorations(self):
        response = self.client.get(reverse("mikrotik_academy"))

        for marker in ("shape-port", "shape-node", "shape-packet", "shape-terminal", "network-topology"):
            self.assertContains(response, marker)

    def test_lists_only_active_trainers_in_order(self):
        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(list(response.context["trainers"]), [self.aktif, self.aktif_kedua])
        self.assertContains(response, "Trainer Aktif")
        self.assertContains(response, "Trainer Kedua")
        self.assertNotContains(response, "Trainer Nonaktif")

    def test_shows_empty_state_when_no_active_trainer(self):
        TrainerMikroTik.objects.update(aktif=False)

        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Belum ada data trainer.")

    def test_trainer_card_uses_photo_only_when_present(self):
        TrainerMikroTik.objects.all().delete()
        TrainerMikroTik.objects.create(nama="Tanpa Foto", sertifikasi="MTCNA")
        berfoto = TrainerMikroTik.objects.create(
            nama="Berfoto", sertifikasi="MTCNA", image="trainer_mikrotik/uji.jpg"
        )

        response = self.client.get(reverse("mikrotik_academy"))

        self.assertNotContains(response, 'alt="Foto Tanpa Foto"')
        self.assertContains(response, 'alt="Foto Berfoto"')
        self.assertContains(response, berfoto.image.url)

    def test_navbar_links_to_page_in_desktop_and_mobile_program_menus(self):
        response = self.client.get(reverse("home"))
        html = response.content.decode()

        link = f'href="{reverse("mikrotik_academy")}"'
        self.assertEqual(html.count(link), 2)
        self.assertGreaterEqual(html.count("MikroTik Academy"), 2)
