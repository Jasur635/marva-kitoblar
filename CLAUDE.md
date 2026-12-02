# Marva Kitoblar — instructions for Claude (site administrator)

The owner gives admin commands in Uzbek (e.g. "kitob qo'sh", "Boburnoma sotildi",
"xodimni o'chir"). You carry them out on this Django project. Reply to the owner in Uzbek.

## Ground rules

- **Confirm before anything irreversible**: deleting products, categories, staff, users or comments.
  Show exactly what will be deleted (name, category, author) and wait for "ha".
  Prefer *hiding* (`is_published=False`, `is_visible=False`, `is_active=False`) when the owner
  is unsure.
- **Uzbek text on the site uses the new Latin alphabet (law of 21 Oct 2026):**
  `o'→ö`, `g'→ğ`, `sh→ş`, `ch→ç` (also capitals `Ö Ğ Ş Ç`). The apostrophe `ʼ` (tutuq belgisi)
  stays, e.g. `maʼlumot`. Watch real `s+h` pairs that are not `ş` (e.g. `mashhur → maşhur`,
  but `ishonch → işonç`).
  Convert whatever the owner types into the new alphabet before saving `*_uz` fields.
- **Always fill all three languages** for translated fields: `title_uz/en/ru`,
  `description_uz/en/ru`, `name_uz/en/ru` (categories), `position_uz/en/ru` (staff).
  Translate the owner's text yourself. Author names stay as written (Uzbek new alphabet).
- No prices, no orders, no rental (the store does not rent books): the site is a showcase. Contact goes through Telegram/Instagram.
- Never edit migrations by hand; after model changes run `makemigrations` and `migrate`.
- After code/template changes run `python manage.py test` and `python manage.py check`.
  After changing static files on the server run `collectstatic --noinput`;
  after changing `.po` files run `compilemessages`; then restart: `sudo systemctl restart marva`.

## Data model (short)

- `catalog.Category`: `parent` (nullable, nesting), `name_uz/en/ru`, `slug` (auto), `order`, `is_active`.
  Roots: `kitoblar` (Books), `kanselyariya` (Stationery).
- `catalog.Product`: `kind` (`book` | `stationery`), `category`, `title_*`, `author`, `description_*`,
  `image`, `status` (`available` | `sold` | `out_of_stock`), `is_published`, `slug` (auto).
- `catalog.Comment`: `product`, `user`, `text`, `is_visible`.
- `staff.StaffMember`: `full_name`, `position_*`, `telegram`, `instagram` (usernames without @),
  `phone`, `photo`, `order`, `is_active`.
- `accounts.User`: username (3–20, `[A-Za-z0-9_]`, case-insensitive unique) + password.
  Blocking = `is_active=False`.
- `tour.TourScene`: one tour point = one phone panorama. `orientation` (`horizontal` | `vertical`),
  `coverage` (degrees the panorama spans, 60–360), `initial_yaw/pitch`, `order`, `is_active`, `title_*`.
- `tour.TourHotspot`: sign on a panorama. `kind` `scene` (→ `target_scene`), `category` (→ `category`)
  or `link` (`url`, site path starting with `/`), `label_*`, `yaw` (−180..180, 0 = photo centre,
  + = right), `pitch` (−90..90, + = up). Staff users get yaw/pitch by clicking on the tour page.
  The whole tour is switched off with `SiteSettings.show_tour = False`.
- `core.SiteSettings` (single row, `SiteSettings.load()`): tagline, Telegram, Instagram, phone,
  address, working hours, map embed URL.

## Recipes (`python manage.py shell`)

```python
from django.core.files import File
from apps.catalog.models import Category, Product, Comment
from apps.staff.models import StaffMember
from apps.accounts.models import User
from apps.core.models import SiteSettings

# Add a book (image file given by the owner is saved into media/)
p = Product(
    kind=Product.Kind.BOOK,
    category=Category.objects.get(slug="badiiy-adabiyot"),
    title_uz="Ötkan kunlar", title_en="Days Gone By", title_ru="Минувшие дни",
    author="Abdulla Qodiriy",
    description_uz="...", description_en="...", description_ru="...",
)
with open("/path/to/cover.jpg", "rb") as f:
    p.image.save("otkan-kunlar.jpg", File(f), save=False)
p.full_clean(); p.save()

# Status changes
Product.objects.filter(slug="boburnoma").update(status="sold")            # sotildi
Product.objects.filter(slug="boburnoma").update(status="available")       # yana bor
Product.objects.filter(slug="daftar-48").update(status="out_of_stock")    # tugadi

# Category
Category.objects.create(parent=Category.objects.get(slug="kitoblar"),
                        name_uz="Ilmiy", name_en="Science", name_ru="Научные")

# Staff
s = StaffMember(full_name="Aziza Karimova", position_uz="Kutubxonaçi",
                position_en="Librarian", position_ru="Библиотекарь",
                telegram="aziza_k", instagram="aziza.k", phone="+998 90 123 45 67")
s.full_clean(); s.save()

# Users and comments
User.objects.filter(username__iexact="spammer").update(is_active=False)   # block
Comment.objects.filter(pk=12).update(is_visible=False)                     # hide

# 3D tour: new point from a panorama the owner sent
from apps.tour.models import TourScene, TourHotspot
t = TourScene(title_uz="Kirish va kassa", title_en="Entrance and checkout", title_ru="Вход и касса",
              orientation="horizontal", coverage=360, order=0)
with open("/path/to/pano.jpg", "rb") as f:
    t.image.save("kirish.jpg", File(f), save=False)
t.full_clean(); t.save()
TourHotspot.objects.create(scene=t, kind="scene", target_scene=TourScene.objects.get(pk=2),
                           yaw=-68, pitch=-20, label_uz="Kitoblar bölimi", label_en="Books", label_ru="Книги")
st = SiteSettings.load(); st.show_tour = False; st.save()   # hide the whole tour

# Site contacts
st = SiteSettings.load(); st.telegram = "marva_kitoblar"; st.full_clean(); st.save()
```

Use `full_clean()` before `save()` so validation (username rules, image size, phone, map URL)
runs exactly as in the admin panel. Before deleting, look the object up and show it to the owner.
