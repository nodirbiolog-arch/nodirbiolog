# Nodir Biologiya — video darslar platformasi

**Muallif:** Azimov Nodir · **Turi:** Telegram Mini App

Bu qo'llanma dasturlash bilmaydigan odam uchun yozilgan. Buyruqlarni ko'chirib qo'yish yetarli.

---

# Tizim qanday ishlaydi

```
    O'QUVCHI                         SIZ (ADMIN)
       │                                  │
   Botga /start                    Videoni botga tashlaysiz
       │                                  │
  «Darslar» tugmasi              Kutubxonaga tushadi
       │                                  │
  Ro'yxat: login+parol           Admin panel → mavzuga biriktirasiz
       │                                  │
  Mavzuni tanlaydi                        │
       │                                  │
  Kartaga to'laydi                        │
  Chekni yuklaydi  ──────────────►  Chekni ko'rasiz
       │                            «Tasdiqlash» bosasiz
       │                                  │
  Kurs ochiladi  ◄──────────────────────┘
       │
  Darsni bosadi → video Telegram chatiga keladi
                  (saqlab bo'lmaydi, 3 soatdan keyin o'chadi)
```

**Videolar Telegram serverida turadi** — sizga hosting va trafik uchun pul to'lash kerak emas, hajm cheklanmagan, sekin internetda ham ishlaydi.

---

# Nima kerak

| Narsa | Nima uchun | Taxminiy narx |
|---|---|---|
| **Domen** | Mini App uchun manzil (masalan `darslar.nodirbio.uz`) | yiliga ~$10–15 |
| **VPS server** | Doimiy ishlashi uchun | oyiga ~$5 |
| **Bot** | @BotFather orqali | bepul |

*Narxlar o'zgarib turadi — buyurtma oldidan tekshiring.*

> ⚠️ **HTTPS majburiy.** Telegram Mini App'ni faqat `https://` manzildan ochadi. Bu qo'llanmada bepul sertifikat olish ham ko'rsatilgan.

---

# 1-BOSQICH · Bot yaratish (5 daqiqa)

1. Telegram'da **@BotFather** → `/start` → `/newbot`
2. Nomi: `Nodir Biologiya`
3. Username: `nodir_biologiya_bot` (band bo'lsa boshqasi, **bot** bilan tugashi shart)
4. Token oling:

```
7891234567:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw
```

> Tokenni hech kimga bermang — bu botning paroli.

**Tavsifni sozlang:**

- `/setdescription` → *Biologiyadan video darslar. Azimov Nodir*
- `/setuserpic` → rasm yuboring

**O'z ID raqamingizni oling:** @userinfobot → `/start` → `Id: 123456789`

---

# 2-BOSQICH · Domen va server (20 daqiqa)

## Domen

Har qanday registratordan oling. Keyin DNS bo'limida **A-yozuv** qo'shing:

| Turi | Nomi | Qiymati |
|---|---|---|
| A | `darslar` | serveringiz IP manzili |

## Server

Ubuntu 24.04 bilan VPS oling (Hetzner, DigitalOcean, Vultr, Contabo). Sizga IP va parol beriladi.

Terminal'ni oching:

```bash
ssh root@123.45.67.89
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv nginx certbot python3-certbot-nginx
```

---

# 3-BOSQICH · Fayllarni yuklash

O'z kompyuteringizda **yangi Terminal oynasi** oching:

```bash
cd "/Users/nodir/Desktop/bu yilgi kitoblar/darsliklar bo'yicha/1- takror"
scp -r webapp root@123.45.67.89:/opt/nodirbio
```

Server oynasiga qayting:

```bash
cd /opt/nodirbio
python3 -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env
nano .env
```

`.env` da to'ldiring:

```
BOT_TOKEN=7891234567:AAHdqTcvCH...
BOT_USERNAME=nodir_biologiya_bot
ADMIN_IDS=123456789
WEBAPP_URL=https://darslar.nodirbio.uz
KARTA_RAQAM=8600 1234 5678 9012
KARTA_EGASI=AZIMOV NODIR
```

Saqlash: `Ctrl+O` → `Enter` → `Ctrl+X`

---

# 4-BOSQICH · HTTPS sozlash

**1. Nginx sozlamasi:**

```bash
nano /etc/nginx/sites-available/nodirbio
```

Ichiga (domenni o'zingiznikiga almashtiring):

```nginx
server {
    listen 80;
    server_name darslar.nodirbio.uz;

    client_max_body_size 25M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**2. Yoqish va sertifikat olish:**

```bash
ln -s /etc/nginx/sites-available/nodirbio /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
certbot --nginx -d darslar.nodirbio.uz
```

Certbot email so'raydi, shartlarga rozilik so'raydi va **HTTPS ni avtomatik yoqadi**. Sertifikat har 90 kunda o'zi yangilanadi.

---

# 5-BOSQICH · Ishga tushirish

```bash
nano /etc/systemd/system/nodirbio.service
```

```ini
[Unit]
Description=Nodir Biologiya
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/nodirbio
ExecStart=/opt/nodirbio/venv/bin/python3 /opt/nodirbio/run.py
Restart=always
RestartSec=10
User=root

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable nodirbio
systemctl start nodirbio
systemctl status nodirbio
```

Yashil **`active (running)`** — tayyor.

Brauzerda `https://darslar.nodirbio.uz` ni oching — kirish sahifasi chiqishi kerak.

---

# 6-BOSQICH · Mini App'ni Telegram'ga ulash

@BotFather'da:

1. `/mybots` → botingizni tanlang
2. **Bot Settings** → **Menu Button** → **Configure menu button**
3. Manzil: `https://darslar.nodirbio.uz`
4. Nomi: `📚 Darslar`

Endi botda pastda doimiy tugma paydo bo'ladi.

---

# 7-BOSQICH · Birinchi ishga tushirish

**1. Botga `/start`** yozing → «Darslarni ochish» tugmasini bosing

**2. Ro'yxatdan o'ting** — o'zingiz uchun ham login/parol yarating

> `.env` dagi `ADMIN_IDS` da sizning ID ingiz borligi uchun tizim sizni **avtomatik admin** deb taniydi. Profil bo'limida «🛠 Admin panel» tugmasi paydo bo'ladi.

**3. Birinchi mavzuni qo'shing:**

Admin panel → **🧫 Mavzular** → **➕ Yangi mavzu**

```
Nomi:   Molekulyar biologiya
Tavsif: DNK, RNK va oqsil biosintezi masalalari.
        Sertifikat imtihoniga to'liq tayyorgarlik.
Narx:   150000
Belgi:  🧬
```

**4. Videolarni qo'shing:**

- **Botga video tashlang** → bot «✅ Kutubxonaga qo'shildi» deb javob beradi
- Admin panel → **🎬 Videolar** → mavzuni tanlang → **➕ Dars qo'shish**
- Kutubxonadan videoni tanlang, nomini yozing, tartibini belgilang
- **Birinchi darsni «Bepul» qiling** — bu sotuvni sezilarli oshiradi

**5. Sinab ko'ring:** boshqa Telegram akkaunt bilan ro'yxatdan o'ting, kurs sotib oling, chek yuklang va o'zingiz tasdiqlang.

---

# Kundalik ish

## Video qo'shish (2 daqiqa)

1. Videoni **botga tashlaysiz**
2. Admin panel → Videolar → mavzuni tanlaysiz → ➕ Dars qo'shish
3. Kutubxonadan tanlab, nom yozasiz → Saqlash

## To'lovni tasdiqlash (10 soniya)

1. O'quvchi chek yuklaganda sizga **darhol xabar keladi**
2. Admin panel → 💳 To'lovlar
3. Chekni ko'rasiz → **✅ Tasdiqlash**
4. Kurs avtomatik ochiladi, o'quvchiga xabar ketadi

## Har hafta ko'rib chiqing

- **📊 Statistika** — daromad, sotuvlar, faollik
- **🔒 Xavfsizlik** — ko'p qurilmali hisoblar va shubhali faollik

---

# Video himoyasi — nima qilinadi

| Himoya | Nima qiladi |
|---|---|
| **Saqlash bloki** | Telegram videoni saqlash, uzatish va nusxa olishga yo'l qo'ymaydi |
| **Avtomatik o'chirish** | Video 3 soatdan keyin chatdan o'chadi |
| **Kunlik limit** | Kuniga 25 ta video, bitta darsni 4 martadan ko'p emas |
| **Tezlik cheklovi** | Ketma-ket so'rovlar orasida 20 soniya |
| **Shaxsiy imzo** | Har videoda o'quvchining ismi va telefoni — tarqalsa kim tarqatgani bilinadi |
| **Qurilma nazorati** | Bir login bir necha Telegram akkauntidan ishlatilsa — panelda ko'rinadi |
| **Bloklash** | Bir bosishda hisobni yopasiz, barcha sessiyalari bekor bo'ladi |

> **Halol gap:** hech qanday tizim ekranni yozib olishni to'xtata olmaydi. Yuqoridagilar nusxa ko'chirishni ancha qiyinlashtiradi va tarqatgan odamni aniqlash imkonini beradi. Bu — real himoyaning chegarasi.

Sozlamalarni `.env` faylida o'zgartirasiz:

```
VIDEO_TTL_MIN=180     # video necha daqiqa turadi
KUNLIK_LIMIT=25       # kuniga nechta video
BIR_VIDEO_LIMIT=4     # bitta darsni kuniga necha marta
```

O'zgartirgach: `systemctl restart nodirbio`

---

# Server buyruqlari

```bash
systemctl status nodirbio      # holat
systemctl restart nodirbio     # qayta ishga tushirish
journalctl -u nodirbio -n 50   # oxirgi 50 qator log
journalctl -u nodirbio -f      # jonli kuzatish
```

**Zaxira nusxa** (haftada bir marta — bu eng qimmatli aktivingiz):

```bash
scp root@123.45.67.89:/opt/nodirbio/baza.db ~/Desktop/baza-zaxira.db
scp -r root@123.45.67.89:/opt/nodirbio/cheklar ~/Desktop/cheklar-zaxira
```

---

# Muammolar va yechimlari

| Muammo | Sabab | Yechim |
|---|---|---|
| Mini App ochilmayapti | HTTPS yo'q yoki domen noto'g'ri | `certbot --nginx -d domeningiz` |
| «Ruxsat yo'q» admin panelda | `ADMIN_IDS` da ID yo'q | @userinfobot dan ID oling, `.env` ga yozing, restart |
| Video kelmayapti | O'quvchi botni bloklagan | «Botga /start yuboring» deb ayting |
| Kutubxona bo'sh | Video botga tashlanmagan | Videoni **botga** yuboring, kanalga emas |
| Chek ko'rinmayapti | Nginx hajm chegarasi | `client_max_body_size 25M;` qatorini tekshiring |
| Sayt ochilmayapti | Xizmat to'xtagan | `systemctl status nodirbio` |
| To'lov xabari kelmayapti | Botga /start bosmagansiz | Botga bir marta `/start` yozing |

Log har doim javob beradi:

```bash
journalctl -u nodirbio -n 100
```

---

# Xavfsizlik — uchta qoida

1. **`.env` faylini hech kimga bermang.** Ichida bot tokeni bor.
2. **`baza.db` ni haftada bir marta zaxiralang.** Yo'qolsa, o'quvchilar va sotuvlar qaytmaydi.
3. **Parollar hech qayerda ochiq saqlanmaydi** — faqat qaytarib bo'lmaydigan hash. Siz ham o'quvchining parolini ko'ra olmaysiz, faqat yangisini o'rnatib bera olasiz.

---

# Keyingi bosqich: Click / Payme

Hozir to'lov qo'lda tasdiqlanadi — bu **bugundan** ishlaydi va shartnoma talab qilmaydi.

Sotuvlar barqarorlashgach (oyiga 30+ to'lov) avtomatik to'lovga o'tish mantiqli bo'ladi. Buning uchun merchant shartnomasi, kassa ID va maxfiy kalitlar kerak. Kalitlar qo'lingizda bo'lganda ayting — mavjud kodga ulab beraman, qayta yozish shart emas.

---

*Savol yoki xatolik bo'lsa — log matnini yuboring.*
