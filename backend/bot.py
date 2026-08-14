"""
Nodir Biologiya — Telegram bot.

Vazifasi:
  1. Mini App'ni ochish tugmasi
  2. Admin tashlagan videolarni kutubxonaga olish (file_id saqlanadi)
  3. Sotib olingan videolarni yetkazish (api.py chaqiradi)
"""
import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup,
                           KeyboardButton, Message, ReplyKeyboardMarkup,
                           WebAppInfo)

from . import config as cfg
from . import db

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s | %(levelname)-7s | %(message)s")
log = logging.getLogger("bot")
router = Router()


def kb_app() -> InlineKeyboardMarkup:
    if not cfg.WEBAPP_URL:
        return InlineKeyboardMarkup(inline_keyboard=[])
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚  Darslarni ochish",
                              web_app=WebAppInfo(url=cfg.WEBAPP_URL))]])


def kb_menu(admin: bool) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text="📚 Darslar",
                            web_app=WebAppInfo(url=cfg.WEBAPP_URL))]] if cfg.WEBAPP_URL else []
    if admin and cfg.WEBAPP_URL:
        rows.append([KeyboardButton(text="🛠 Admin panel",
                     web_app=WebAppInfo(url=f"{cfg.WEBAPP_URL}/admin.html"))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True) if rows else None


SALOM = """<b>Assalomu alaykum, {ism}!</b>

Bu — <b>{brand}</b> video darslar platformasi.
Muallif: <b>{muallif}</b>

<b>Qanday ishlaydi:</b>
1️⃣ Ilovaga kirib ro'yxatdan o'tasiz (login va parol yaratasiz)
2️⃣ Kerakli mavzuni tanlaysiz
3️⃣ To'lovni amalga oshirib chekni yuklaysiz
4️⃣ Tasdiqlangach darslar ochiladi

Har bir darsni shu chatga yuboraman.

👇 Boshlash uchun tugmani bosing"""


@router.message(CommandStart())
async def start(m: Message):
    admin = cfg.admin_mi(m.from_user.id)
    await m.answer(
        SALOM.format(ism=m.from_user.first_name or "do'stim",
                     brand=cfg.BRAND, muallif=cfg.MUALLIF),
        reply_markup=kb_app())
    kb = kb_menu(admin)
    if kb:
        await m.answer("Menyu tayyor 👇", reply_markup=kb)


@router.message(Command("id"))
async def cmd_id(m: Message):
    await m.answer(f"<b>Chat ID:</b> <code>{m.chat.id}</code>\n"
                   f"<b>Sizning ID:</b> <code>{m.from_user.id}</code>")


@router.message(Command("yordam"))
async def cmd_help(m: Message):
    await m.answer(
        "<b>Yordam</b>\n\n"
        "• Darslar ilovada — pastdagi «Darslar» tugmasi\n"
        "• Loginni unutdingizmi? Ustozga yozing\n"
        "• Video kelmayaptimi? Botni bloklamaganingizni tekshiring\n\n"
        f"Videolar {cfg.VIDEO_TTL_MIN} daqiqadan keyin o'chadi — "
        "kerak bo'lsa ilovadan qayta so'rang.")


# =============================================================================
#  ADMIN — video kutubxonasi
# =============================================================================
#
#  Admin botga video tashlaydi → bot uni kutubxonaga oladi va file_id beradi.
#  Keyin admin panelda o'sha video kerakli mavzuga biriktiriladi.

@router.message(F.video | F.document | F.audio)
async def video_qabul(m: Message):
    if not cfg.admin_mi(m.from_user.id):
        return

    if m.video:
        tur, f = "video", m.video
        nom = m.caption or getattr(f, "file_name", None) or "Video"
        davomiylik = f.duration or 0
    elif m.audio:
        tur, f = "audio", m.audio
        nom = m.caption or f.title or "Audio"
        davomiylik = f.duration or 0
    else:
        tur, f = "document", m.document
        nom = m.caption or f.file_name or "Fayl"
        davomiylik = 0

    db.kutubxona_qosh(f.file_id, tur, nom.strip()[:120], davomiylik,
                      getattr(f, "file_size", 0) or 0)

    daqiqa = f"{davomiylik // 60}:{davomiylik % 60:02d}" if davomiylik else "—"
    mb = round((getattr(f, "file_size", 0) or 0) / 1048576, 1)

    await m.reply(
        f"✅ <b>Kutubxonaga qo'shildi</b>\n\n"
        f"Nomi: <i>{nom.strip()[:80]}</i>\n"
        f"Turi: {tur} · Davomiyligi: {daqiqa} · {mb} MB\n\n"
        f"Endi <b>Admin panel → Videolar</b> bo'limiga kirib, "
        f"bu videoni kerakli mavzuga biriktiring.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🛠 Admin panel",
             web_app=WebAppInfo(url=f"{cfg.WEBAPP_URL}/admin.html"))]
        ]) if cfg.WEBAPP_URL else None)

    # Zaxira: videoni arxiv kanalga ham yuboramiz
    if cfg.ARXIV_CHAT_ID:
        try:
            await m.copy_to(cfg.ARXIV_CHAT_ID)
        except Exception as e:
            log.warning("Arxivga nusxa: %s", e)


async def main():
    if not cfg.BOT_TOKEN:
        raise SystemExit("❌ BOT_TOKEN yo'q. .env faylini tekshiring.")
    db.init()
    bot = Bot(token=cfg.BOT_TOKEN,
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)

    me = await bot.get_me()
    log.info("Bot: @%s | Mini App: %s", me.username, cfg.WEBAPP_URL or "sozlanmagan")
    for aid in cfg.ADMIN_IDS:
        if aid:
            try:
                await bot.send_message(aid, f"✅ <b>{cfg.BRAND}</b> ishga tushdi.\n"
                                            f"Bot: @{me.username}")
            except Exception:
                pass

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Bot to'xtatildi")
