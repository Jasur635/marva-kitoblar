"""Do'kondan olingan sinov panoramalari asosidagi namuna 3D sayr (seed_tour buyrug'i uchun).

Har bir belgi: (tur, nishon, yaw, pitch, nom_uz, nom_en, nom_ru)
  tur "scene"    -> nishon: boshqa nuqtaning kaliti
  tur "category" -> nishon: katalog bo'limining slug'i
  tur "link"     -> nishon: sayt ichidagi manzil
"""

SCENES = [
    {
        "key": "kanselyariya",
        "file": "1-kanselyariya.jpg",
        "title": ("Kanselyariya yölagi", "Stationery aisle", "Отдел канцтоваров"),
        "orientation": "horizontal", "coverage": 360, "yaw": 0, "pitch": 0,
        "hotspots": [
            ("category", "kanselyariya", 0, 8, "Kanselyariya katalogi", "Stationery catalog", "Каталог канцтоваров"),
            ("link", "/#services", 110, -10, "Kompyuter xizmatlari", "Computer services", "Компьютерные услуги"),
            ("scene", "darsliklar", -68, -22, "Kitoblar bölimi", "Book section", "Книжный отдел"),
        ],
    },
    {
        "key": "darsliklar",
        "file": "2-darsliklar.jpg",
        "title": ("Kitoblar: darsliklar", "Books: textbooks", "Книги: учебники"),
        "orientation": "horizontal", "coverage": 200, "yaw": 0, "pitch": 0,
        "hotspots": [
            ("category", "darsliklar", 15, 6, "Darsliklar", "Textbooks", "Учебники"),
            ("scene", "darslik-javon", 30, -20, "Javonni yaqindan", "Shelf close-up", "Полка крупным планом"),
            ("scene", "badiiy", -50, -10, "Badiiy adabiyot", "Fiction", "Художественная литература"),
            ("scene", "kanselyariya", -85, -8, "Kanselyariya", "Stationery", "Канцтовары"),
        ],
    },
    {
        "key": "badiiy",
        "file": "3-badiiy.jpg",
        "title": ("Kitoblar: badiiy adabiyot", "Books: fiction", "Книги: художественная литература"),
        "orientation": "horizontal", "coverage": 200, "yaw": -20, "pitch": 0,
        "hotspots": [
            ("category", "badiiy-adabiyot", -35, 8, "Badiiy adabiyot", "Fiction", "Художественная литература"),
            ("scene", "badiiy-javon", -60, -18, "Javonni yaqindan", "Shelf close-up", "Полка крупным планом"),
            ("scene", "darsliklar", 45, -12, "Darsliklar", "Textbooks", "Учебники"),
        ],
    },
    {
        "key": "badiiy-javon",
        "file": "4-badiiy-javon.jpg",
        "title": ("Badiiy adabiyot javoni", "Fiction shelf", "Полка художественной литературы"),
        "orientation": "vertical", "coverage": 280, "yaw": 0, "pitch": 15,
        "hotspots": [
            ("category", "badiiy-adabiyot", 0, 22, "Badiiy adabiyot", "Fiction", "Художественная литература"),
            ("scene", "badiiy", 0, -4, "Orqaga", "Back", "Назад"),
        ],
    },
    {
        "key": "darslik-javon",
        "file": "5-darslik-javon.jpg",
        "title": ("Darsliklar javoni", "Textbook shelf", "Полка учебников"),
        "orientation": "vertical", "coverage": 280, "yaw": 0, "pitch": 15,
        "hotspots": [
            ("category", "darsliklar", 0, 22, "Darsliklar", "Textbooks", "Учебники"),
            ("scene", "darsliklar", 0, -4, "Orqaga", "Back", "Назад"),
        ],
    },
]
