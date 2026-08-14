"""
Telegram Bot API bilan to'g'ridan-to'g'ri ishlash.
Video yetkazish va xabar yuborish shu yerda.
"""
import logging
from datetime import datetime, timedelta

import httpx

from . import config as cfg
from . import db

log = logging.getLogger("tg")
API = "https://api.telegram.org/bot{}/{}"


async def chaqir(metod: str, **payload):
    """
    Telegram API ga so'rov. HECH QACHON xato tashlamaydi — faqat natija
    qaytaradi. Sabab: Telegram ishlamay qolsa ham o'quvchining ro'yxatdan
    o'tishi yoki to'lov yuborishi to'xtab qolmasligi kerak.
    """
    if not cfg.BOT_TOKEN:
        return {"ok": False, "description": "BOT_TOKEN yo'q"}
    try:
        async with httpx.AsyncClient(timeout=60) as cl:
            r = await cl.post(API.format(cfg.BOT_TOKEN, metod), json=payload)
            return r.json()
    except Exception as e:
        log.error("Telegram %s: %s", metod, e)
        return {"ok": False, "description": str(e)}


async def xabar(chat_id: int, matn: str, tugmalar=None):
    p = {"chat_id": chat_id, "text": matn, "parse_mode": "HTML",
         "disable_web_page_preview": True}
    if tugmalar:
        p["reply_markup"] = {"inline_keyboard": tugmalar}
    return await chaqir("sendMessage", **p)


async def adminlarga(matn: str, tugmalar=None):
    """Adminni ogohlantirish — asosiy oqimni hech qachon to'xtatmaydi."""
    for aid in cfg.ADMIN_IDS:
        if aid:
            try:
                await xabar(aid, matn, tugmalar)
            except Exception as e:
                log.error("Adminga xabar: %s", e)


async def ochir(chat_id: int, msg_id: int):
    return await chaqir("deleteMessage", chat_id=chat_id, message_id=msg_id)


# =============================================================================
#  VIDEO YETKAZISH — himoya shu yerda
# =============================================================================

async def video_yubor(user, video, mavzu_nom: str):
    """
    Videoni o'quvchining Telegram chatiga yuboradi.

    Himoya qatlamlari:
      1. protect_content=True — saqlash, uzatish, nusxa olish bloklanadi
      2. Izohda o'quvchining ismi va telefoni — tarqalsa kim tarqatgani bilinadi
      3. Ma'lum vaqtdan keyin chatdan avtomatik o'chadi
    """
    tg_id = user["tg_id"]
    if not tg_id:
        return False, "Telegram akkaunt ulanmagan"

    imzo = ""
    if cfg.IMZO_QOSHISH:
        tel = (user["telefon"] or "")[-4:]
        imzo = (f"\n\n<code>{user['ism'] or user['login']} · "
                f"{user['login']} · ***{tel}</code>")

    caption = (f"🎬 <b>{video['nom']}</b>\n"
               f"<i>{mavzu_nom}</i>\n\n"
               f"⚠️ Bu video faqat siz uchun. Tarqatish taqiqlanadi.\n"
               f"🕐 {cfg.VIDEO_TTL_MIN} daqiqadan keyin o'chadi.{imzo}")

    metod = {"video": "sendVideo", "document": "sendDocument",
             "audio": "sendAudio"}.get(video["file_type"], "sendVideo")
    maydon = {"sendVideo": "video", "sendDocument": "document",
              "sendAudio": "audio"}[metod]

    javob = await chaqir(metod, **{
        "chat_id": tg_id,
        maydon: video["file_id"],
        "caption": caption,
        "parse_mode": "HTML",
        "protect_content": cfg.PROTECT_CONTENT,
        "supports_streaming": True,
    })

    if not javob.get("ok"):
        tavsif = javob.get("description", "")
        if "blocked" in tavsif or "initiate" in tavsif:
            return False, "Botni bloklagansiz. Botga /start yuboring."
        return False, f"Yuborilmadi: {tavsif}"

    msg_id = javob["result"]["message_id"]
    ochish = (datetime.now(cfg.TZ) +
              timedelta(minutes=cfg.VIDEO_TTL_MIN)).isoformat(timespec="seconds")
    db.yuborilgan_yoz(user["id"], tg_id, video["id"], msg_id, ochish)
    db.korish_yoz(user["id"], video["id"])
    return True, ""


async def eskilarni_ochir():
    """Vaqti tugagan videolarni o'quvchilar chatidan o'chiradi."""
    n = 0
    for r in db.ochirish_navbati():
        await ochir(r["tg_id"], r["msg_id"])
        db.ochirildi(r["id"])
        n += 1
    if n:
        log.info("%s ta video chatlardan o'chirildi", n)
    return n
