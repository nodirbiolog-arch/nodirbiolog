"""
Nodir Biologiya — autentifikatsiya.

Ikki qatlamli himoya:
  1) LOGIN + PAROL   — shaxsni aniqlaydi (har o'quvchida individual)
  2) Telegram initData — qurilmani aniqlaydi (video yetkazish uchun)

Ikkalasi birga akkauntni baham ko'rishni aniqlash imkonini beradi:
bitta login bir nechta Telegram akkauntidan ishlatilsa — admin ko'radi.
"""
import hashlib
import hmac
import json
import re
import secrets
from urllib.parse import parse_qsl

from . import config as cfg
from . import db

ITER = 200_000


# =============================================================================
#  PAROL
# =============================================================================

def parol_hash(parol: str) -> str:
    tuz = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", parol.encode(), tuz.encode(), ITER).hex()
    return f"pbkdf2${ITER}${tuz}${h}"


def parol_tekshir(parol: str, saqlangan: str) -> bool:
    try:
        _, it, tuz, h = saqlangan.split("$")
        yangi = hashlib.pbkdf2_hmac("sha256", parol.encode(), tuz.encode(), int(it)).hex()
        return hmac.compare_digest(yangi, h)
    except Exception:
        return False


LOGIN_RE = re.compile(r"^[a-zA-Z0-9_]{4,20}$")


def login_tekshir(login: str):
    if not LOGIN_RE.match(login or ""):
        return False, ("Login 4–20 ta belgidan iborat bo'lsin. "
                       "Faqat lotin harflari, raqam va pastki chiziq (_).")
    return True, ""


def parol_kuchi(parol: str):
    if len(parol or "") < 6:
        return False, "Parol kamida 6 ta belgidan iborat bo'lsin."
    if parol.isdigit() and len(parol) < 8:
        return False, "Faqat raqamdan iborat parol xavfsiz emas. Harf ham qo'shing."
    return True, ""


# =============================================================================
#  SESSIYA
# =============================================================================

def token_yarat(uid: int, tg_id=None) -> str:
    t = secrets.token_urlsafe(32)
    db.sessiya_yarat(t, uid, tg_id)
    db.qurilma_yoz(uid, tg_id)
    db.user_kirdi(uid)
    return t


def token_tekshir(token: str):
    """Sessiya qatorini qaytaradi yoki None."""
    if not token:
        return None
    return db.sessiya_ol(token)


# =============================================================================
#  TELEGRAM initData
# =============================================================================

def initdata_tekshir(init_data: str):
    """
    Telegram Mini App yuborgan initData haqiqiyligini tekshiradi.
    Bot tokeni bilan imzo solishtiriladi — soxta ma'lumot o'tmaydi.
    Muvaffaqiyatli bo'lsa user dict qaytaradi, aks holda None.
    """
    if not init_data or not cfg.BOT_TOKEN:
        return None
    try:
        juftlar = dict(parse_qsl(init_data, keep_blank_values=True))
        kelgan_hash = juftlar.pop("hash", None)
        if not kelgan_hash:
            return None
        satr = "\n".join(f"{k}={juftlar[k]}" for k in sorted(juftlar))
        maxfiy = hmac.new(b"WebAppData", cfg.BOT_TOKEN.encode(), hashlib.sha256).digest()
        hisob = hmac.new(maxfiy, satr.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(hisob, kelgan_hash):
            return None
        return json.loads(juftlar.get("user", "{}")) or None
    except Exception:
        return None
