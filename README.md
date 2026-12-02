# Marva Kitoblar — sayt

Kitoblar va kanselyariya dökoni sayti: katalog, kitob va kanselyariya sotuvi, çop etiş xizmati.
Django asosida, uç tilda: **özbekça (yangi lotin alifbosi: Ş, Ç, Ö, Ğ)**, inglizça va rusça.

## Imkoniyatlar

- **Katalog:** Kitoblar va Kanselyariya, ikkalasining içida ham içma-iç bölimlar. Qidiriş va sahifalaş bor.
- **Mahsulot sahifasi:** rasm (rasm bölmasa, ravoqsimon muqova avtomatik çiziladi), tavsif, holati ("Bor", "Sotilgan", "Tugagan").
- **Foydalanuvçilar:** faqat username va parol bilan röyxatdan ötadi. Username takrorlanmaydi, katta-kiçik harf farqlanmaydi.
- **Izohlar:** akkaunti bor foydalanuvçi kitoblarga izoh yozadi va öz izohini öçira oladi.
- **Xodimlar:** ism, lavozim, Telegram, Instagram, telefon.
- **3D sayr:** telefon panoramalaridan dökon içida virtual yuriş (aylantiriş, yaqinlaştiriş, strelkalar bilan nuqtadan nuqtaga ötiş, javondan katalogga ötiş, telefonda giroskop). Admin panelda «Sayt sozlamalari → 3D sayr» belgisi bilan butunlay yaşiriladi.
- **Admin panel** (Marva uslubida): mahsulot, bölim, xodim, foydalanuvçi va izohlarni qöşiş, tahrirlaş, öçiriş. Foydalanuvçini bloklaş, izohni yaşiriş, holatni bir neça mahsulotga birdaniga özgartiriş.
- **Xavfsizlik:** parol tanlaş va spamdan himoya (kiriş, röyxatdan ötiş va izohlar sonini çeklaş), HTTPS sozlamalari, CSRF.
- **SEO:** `sitemap.xml` (uç tilda), `robots.txt`.
- Narxlar körsatilmaydi va buyurtma qabul qilinmaydi.

## Loyiha tuzilişi

```
config/          sozlamalar, URL lar
apps/core/       boş sahifa, sayt sozlamalari, umumiy yordamçilar
apps/catalog/    bölimlar, mahsulotlar, izohlar
apps/accounts/   foydalanuvçilar (username + parol)
apps/staff/      xodimlar
apps/tour/       3D sayr (panorama nuqtalari va belgilar)
templates/       HTML şablonlar (admin panel uslubi ham şu yerda)
static/          CSS, JS, logotip va naqşlar
locale/          özbekça va rusça tarjimalar
deploy/          nginx va systemd namunalari
```

## Kompyuterda işga tuşiriş

Python 3.11 yoki undan yangisi kerak.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # DEBUG=True qoldiring

python manage.py makemigrations accounts core catalog staff tour
python manage.py migrate
python manage.py seed_marva --demo # bölimlar va 4 ta namuna kitob
python manage.py seed_tour         # dökon panoramalaridan namuna 3D sayr
python manage.py createsuperuser   # admin akkaunti
python manage.py runserver
```

- Sayt: http://127.0.0.1:8000/
- Admin panel: http://127.0.0.1:8000/boshqaruv/
- Testlar: `python manage.py test`

> **Muhim:** migratsiya fayllari birinçi marta `makemigrations` buyruği bilan yaratiladi.
> Ularni git'ga qöşib qöying va keyin qayta yaratmang.

## Serverga joylaş (Ubuntu VPS)

```bash
sudo apt install python3-venv python3-dev postgresql nginx gettext
sudo adduser --system --group marva
sudo mkdir -p /srv/marva && sudo chown marva:www-data /srv/marva
# loyiha fayllarini /srv/marva ga köçiring

cd /srv/marva
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # DEBUG=False, SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, DB_* ni töldiring

.venv/bin/python manage.py migrate
.venv/bin/python manage.py compilemessages
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py seed_marva
.venv/bin/python manage.py createsuperuser

sudo cp deploy/marva.service /etc/systemd/system/
sudo systemctl enable --now marva
sudo cp deploy/nginx.conf /etc/nginx/sites-available/marva
sudo ln -s /etc/nginx/sites-available/marva /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d marva.uz -d www.marva.uz
```

PostgreSQL bazasi:

```bash
sudo -u postgres psql -c "CREATE USER marva WITH PASSWORD 'kuchli-parol';"
sudo -u postgres psql -c "CREATE DATABASE marva OWNER marva;"
```

`.env` da: `DB_ENGINE=postgres`, `USE_X_REAL_IP=True`. HTTPS işlay boşlagandan keyin `SECURE_HSTS_SECONDS=31536000`.

## Tarjimalar

Sayt matnlari `locale/uz` va `locale/ru` da. Yangi matn qöşilganda:

```bash
python manage.py makemessages -l uz -l ru
# .po fayllarni töldiring
python manage.py compilemessages
```

Kitob nomi, tavsifi, bölim nomi va xodim lavozimi admin panelda uç tilda alohida kiritiladi.
Inglizça yoki rusçasi böş bölsa, saytda özbekçasi körinadi.

Eslatma: Django admin panelining öz matnlari (masalan, "Saqlash" tugmasi) Django'ning standart özbekça tarjimasidan olinadi, şuning uçun ular hozirça eski alifboda.

## Saytni yuritiş

Saytni Claude (Claude Code) admin sifatida yuritadi. Unga oddiy tilda buyruq berasiz: "kitob qöş", "Boburnoma sotildi", "xodimni öçir".
Claude uçun qöllanma: `CLAUDE.md`.
