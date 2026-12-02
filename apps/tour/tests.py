import io
import json
import shutil
import tempfile

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.catalog.models import Category
from apps.core.models import SiteSettings

from .models import TourHotspot, TourScene

MEDIA = tempfile.mkdtemp()


def panorama(name="p.jpg"):
    buf = io.BytesIO()
    Image.new("RGB", (400, 100), (90, 60, 40)).save(buf, "JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA)
class TourTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.a = TourScene.objects.create(title_uz="Kirish", image=panorama())
        self.b = TourScene.objects.create(title_uz="Kitoblar", image=panorama(), order=1)
        TourHotspot.objects.create(scene=self.a, kind="scene", target_scene=self.b, yaw=10, pitch=-5)
        self.cat = Category.objects.create(name_uz="Kitoblar")
        TourHotspot.objects.create(scene=self.a, kind="category", category=self.cat, yaw=0, pitch=0)

    def config(self, response):
        start = response.content.index(b'id="tour-data"')
        body = response.content[response.content.index(b">", start) + 1:]
        return json.loads(body[: body.index(b"</script>")])

    def test_tour_page(self):
        response = self.client.get(reverse("tour:index"))
        self.assertEqual(response.status_code, 200)
        cfg = self.config(response)
        self.assertEqual(cfg["start"], self.a.pk)
        kinds = sorted(h["kind"] for h in cfg["scenes"][0]["hotspots"])
        self.assertEqual(kinds, ["link", "scene"])

    def test_menu_and_home_block(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, reverse("tour:index"))

    def test_admin_can_switch_tour_off(self):
        settings_obj = SiteSettings.load()
        settings_obj.show_tour = False
        settings_obj.save()
        self.assertEqual(self.client.get(reverse("tour:index")).status_code, 404)
        self.assertNotContains(self.client.get(reverse("core:home")), reverse("tour:index"))

    def test_hidden_target_is_skipped(self):
        self.b.is_active = False
        self.b.save()
        cfg = self.config(self.client.get(reverse("tour:index")))
        self.assertEqual([h["kind"] for h in cfg["scenes"][0]["hotspots"]], ["link"])

    def test_hotspot_validation(self):
        with self.assertRaises(ValidationError):
            TourHotspot(scene=self.a, kind="scene", target_scene=self.a).full_clean()
        with self.assertRaises(ValidationError):
            TourHotspot(scene=self.a, kind="link", url="https://evil.example").full_clean()
