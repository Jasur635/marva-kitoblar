"""Boshlang'ich ma'lumotlar: bo'limlar, sayt sozlamalari va (ixtiyoriy) namuna kitoblar.

    python manage.py seed_marva           # bo'limlar va sozlamalar
    python manage.py seed_marva --demo    # + 4 ta namuna kitob

Buyruqni qayta ishga tushirish xavfsiz: bor yozuvlar takrorlanmaydi.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Category, Product
from apps.core.models import SiteSettings

CATEGORIES = [
    {
        "slug": "kitoblar", "uz": "Kitoblar", "en": "Books", "ru": "Книги",
        "children": [
            ("badiiy-adabiyot", "Badiiy adabiyot", "Fiction", "Художественная литература"),
            ("diniy-kitoblar", "Diniy kitoblar", "Religious books", "Религиозные книги"),
            ("bolalar-kitoblari", "Bolalar kitoblari", "Children's books", "Детские книги"),
            ("darsliklar", "Darsliklar", "Textbooks", "Учебники"),
            ("tarix", "Tarix", "History", "История"),
        ],
    },
    {
        "slug": "kanselyariya", "uz": "Kanselyariya", "en": "Stationery", "ru": "Канцелярия",
        "children": [
            ("daftarlar", "Daftarlar", "Notebooks", "Тетради"),
            ("yozuv-qurollari", "Yozuv qurollari", "Writing tools", "Письменные принадлежности"),
            ("papkalar", "Papkalar", "Folders", "Папки"),
        ],
    },
]

DEMO_BOOKS = [
    {
        "slug": "otkan-kunlar", "category": "badiiy-adabiyot", "author": "Abdulla Qodiriy",
        "title_uz": "Ötkan kunlar", "title_en": "Days Gone By", "title_ru": "Минувшие дни",
        "description_uz": "Özbek romançiligining ilk namunasi: Otabek va Kumuşning sevgi qissasi.",
        "description_en": "The first Uzbek novel: the love story of Otabek and Kumush.",
        "description_ru": "Первый узбекский роман: история любви Отабека и Кумуш.",
        "status": Product.Status.AVAILABLE,
    },
    {
        "slug": "boburnoma", "category": "tarix", "author": "Zahiriddin Muhammad Bobur",
        "title_uz": "Boburnoma", "title_en": "Baburnama", "title_ru": "Бабур-наме",
        "description_uz": "Bobur Mirzoning öz hayoti va davri haqidagi maşhur esdaliklari.",
        "description_en": "Babur's famous memoirs about his life and times.",
        "description_ru": "Знаменитые мемуары Бабура о своей жизни и эпохе.",
        "status": Product.Status.AVAILABLE,
    },
    {
        "slug": "kecha-va-kunduz", "category": "badiiy-adabiyot", "author": "Çölpon",
        "title_uz": "Keça va kunduz", "title_en": "Night and Day", "title_ru": "Ночь и день",
        "description_uz": "Jadid adabiyotining yorqin asari: XX asr boşidagi Turkiston hayoti.",
        "description_en": "A landmark of Jadid literature: life in early 20th-century Turkestan.",
        "description_ru": "Яркое произведение джадидской литературы: жизнь Туркестана начала XX века.",
        "status": Product.Status.AVAILABLE,
    },
    {
        "slug": "sariq-devni-minib", "category": "bolalar-kitoblari", "author": "Xudoyberdi Töxtaboyev",
        "title_uz": "Sariq devni minib", "title_en": "Riding the Yellow Giant", "title_ru": "Верхом на жёлтом диве",
        "description_uz": "Hoşimjonning sarguzaştlari haqidagi sevimli bolalar romani.",
        "description_en": "A beloved children's novel about the adventures of Hoshimjon.",
        "description_ru": "Любимый детский роман о приключениях Хошимджона.",
        "status": Product.Status.AVAILABLE,
    },
]


class Command(BaseCommand):
    help = "Marva uchun boshlang'ich bo'limlar va sozlamalarni yaratadi."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Namuna kitoblarni ham qo'shish")

    @transaction.atomic
    def handle(self, *args, **options):
        SiteSettings.load()
        created = 0
        for order, root in enumerate(CATEGORIES):
            parent, was_created = Category.objects.get_or_create(
                slug=root["slug"],
                defaults={"name_uz": root["uz"], "name_en": root["en"], "name_ru": root["ru"], "order": order},
            )
            created += was_created
            for child_order, (slug, uz, en, ru) in enumerate(root["children"]):
                _obj, was_created = Category.objects.get_or_create(
                    slug=slug,
                    defaults={"parent": parent, "name_uz": uz, "name_en": en, "name_ru": ru, "order": child_order},
                )
                created += was_created
        self.stdout.write(self.style.SUCCESS(f"Bo'limlar tayyor (yangi: {created})."))

        if options["demo"]:
            added = 0
            for book in DEMO_BOOKS:
                data = dict(book)
                slug = data.pop("slug")
                data["category"] = Category.objects.get(slug=data["category"])
                _obj, was_created = Product.objects.get_or_create(
                    slug=slug, defaults={**data, "kind": Product.Kind.BOOK}
                )
                added += was_created
            self.stdout.write(self.style.SUCCESS(f"Namuna kitoblar qo'shildi: {added}."))
