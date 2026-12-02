"""Namuna 3D sayrni yaratadi (deploy/sayr_namuna papkasidagi panoramalardan).

    python manage.py seed_tour            # sayr bo'sh bo'lsa yaratadi
    python manage.py seed_tour --replace  # mavjud sayrni o'chirib, qaytadan yaratadi

Oldin `python manage.py seed_marva` bajarilgan bo'lishi kerak (katalog bo'limlari uchun).
"""
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import Category
from apps.tour.demo_data import SCENES
from apps.tour.models import TourHotspot, TourScene


class Command(BaseCommand):
    help = "Do'kon panoramalaridan namuna 3D sayr yaratadi."

    def add_arguments(self, parser):
        parser.add_argument("--folder", default=str(Path(settings.BASE_DIR) / "deploy" / "sayr_namuna"))
        parser.add_argument("--replace", action="store_true", help="Mavjud sayrni o'chirib, qaytadan yaratish")

    @transaction.atomic
    def handle(self, *args, **options):
        folder = Path(options["folder"])
        if not folder.is_dir():
            raise CommandError(f"Papka topilmadi: {folder}")
        if TourScene.objects.exists():
            if not options["replace"]:
                self.stdout.write("Sayr allaqachon bor. Qaytadan yaratish uchun: --replace")
                return
            TourScene.objects.all().delete()

        scenes = {}
        for order, data in enumerate(SCENES):
            uz, en, ru = data["title"]
            scene = TourScene(
                title_uz=uz, title_en=en, title_ru=ru,
                orientation=data["orientation"], coverage=data["coverage"],
                initial_yaw=data["yaw"], initial_pitch=data["pitch"], order=order,
            )
            with open(folder / data["file"], "rb") as fh:
                scene.image.save(data["file"], File(fh), save=False)
            scene.save()
            scenes[data["key"]] = scene

        signs = 0
        for data in SCENES:
            for kind, target, yaw, pitch, uz, en, ru in data["hotspots"]:
                hotspot = TourHotspot(scene=scenes[data["key"]], kind=kind, yaw=yaw, pitch=pitch,
                                      label_uz=uz, label_en=en, label_ru=ru)
                if kind == TourHotspot.Kind.SCENE:
                    hotspot.target_scene = scenes[target]
                elif kind == TourHotspot.Kind.CATEGORY:
                    hotspot.category = Category.objects.filter(slug=target).first()
                    if hotspot.category is None:
                        self.stdout.write(self.style.WARNING(f"Bo'lim topilmadi: {target} (belgi o'tkazib yuborildi)"))
                        continue
                else:
                    hotspot.url = target
                hotspot.full_clean()
                hotspot.save()
                signs += 1

        self.stdout.write(self.style.SUCCESS(f"3D sayr tayyor: {len(scenes)} ta nuqta, {signs} ta belgi."))
