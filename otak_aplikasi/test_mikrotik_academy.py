from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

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


class TrainerMikroTikAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            "admin-trainer", "trainer@example.com", "pass"
        )

    def test_registered_with_expected_configuration(self):
        self.assertIn(TrainerMikroTik, admin.site._registry)
        model_admin = admin.site._registry[TrainerMikroTik]
        self.assertEqual(model_admin.thumbnail_field, "image")
        self.assertEqual(
            tuple(model_admin.list_display),
            ("thumbnail_preview", "nama", "sertifikasi", "urutan", "aktif"),
        )
        self.assertEqual(tuple(model_admin.list_filter), ("aktif",))
        self.assertEqual(tuple(model_admin.search_fields), ("nama", "sertifikasi"))
        self.assertEqual(tuple(model_admin.ordering), ("urutan", "id"))

    def test_changelist_renders(self):
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse("admin:otak_aplikasi_trainermikrotik_changelist")
        )
        self.assertEqual(response.status_code, 200)
