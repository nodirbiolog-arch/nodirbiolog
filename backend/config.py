"""
Nodir Biologiya — sozlamalar.
Barcha maxfiy qiymatlar .env faylidan o'qiladi.
"""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# --- Asosiy ------------------------------------------------------------------
BRAND = "Nodir Biologiya"
MUALLIF = "Azimov Nodir"

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
BOT_USERNAME = os.getenv("BOT_USERNAME", "nodir_biologiya_bot").lstrip("@")
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "0").replace(" ", "").split(",") if x}
WEBAPP_URL = os.getenv("WEBAPP_URL", "").rstrip("/")

# Videolar shu yopiq kanalda saqlanadi (zaxira uchun)
ARXIV_CHAT_ID = int(os.getenv("ARXIV_CHAT_ID", "0") or 0)

# --- To'lov ------------------------------------------------------------------
KARTA_RAQAM = os.getenv("KARTA_RAQAM", "8600 0000 0000 0000")
KARTA_EGASI = os.getenv("KARTA_EGASI", "AZIMOV NODIR")
VALYUTA = "so'm"

# --- Fayllar -----------------------------------------------------------------
DB_PATH = os.getenv("DB_PATH", str(ROOT / "baza.db"))
CHEK_DIR = Path(os.getenv("CHEK_DIR", str(ROOT / "cheklar")))
CHEK_DIR.mkdir(parents=True, exist_ok=True)
BANNER_DIR = Path(os.getenv("BANNER_DIR", str(ROOT / "bannerlar")))
BANNER_DIR.mkdir(parents=True, exist_ok=True)
WEB_DIR = ROOT / "web"

TZ = ZoneInfo(os.getenv("TZ_NAME", "Asia/Tashkent"))

# =============================================================================
#  XAVFSIZLIK — video himoyasi
# =============================================================================
#
#  Halol gap: hech qanday tizim videoni 100% himoya qilolmaydi. Ekranni
#  yozib olishni to'xtatib bo'lmaydi. Lekin quyidagilar nusxa ko'chirishni
#  ancha qiyinlashtiradi va tarqatgan odamni aniqlash imkonini beradi.

# 1) Telegram'ning o'z himoyasi: saqlash, uzatish va nusxa olishni bloklaydi
PROTECT_CONTENT = os.getenv("PROTECT_CONTENT", "1") == "1"

# 2) Video foydalanuvchi chatida necha daqiqa turadi (keyin avtomatik o'chadi)
VIDEO_TTL_MIN = int(os.getenv("VIDEO_TTL_MIN", "180"))

# 3) Limitlar — ommaviy yuklab olishga urinishni to'xtatadi
KUNLIK_LIMIT = int(os.getenv("KUNLIK_LIMIT", "25"))       # kuniga jami video
BIR_VIDEO_LIMIT = int(os.getenv("BIR_VIDEO_LIMIT", "4"))  # bitta videoni kuniga
TEZLIK_SONIYA = int(os.getenv("TEZLIK_SONIYA", "20"))     # ketma-ket so'rovlar orasi

# 4) Shubhali faollik chegarasi — admin ogohlantiriladi
SHUBHA_CHEGARA = int(os.getenv("SHUBHA_CHEGARA", "40"))   # kuniga video so'rovi

# 5) Har videoga o'quvchining ismi va telefoni yoziladi (izlanadigan iz)
IMZO_QOSHISH = os.getenv("IMZO_QOSHISH", "1") == "1"


def admin_mi(tg_id: int) -> bool:
    return tg_id in ADMIN_IDS
