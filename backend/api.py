"""
Nodir Biologiya — backend API (FastAPI).
"""
import asyncio
import logging
import secrets
import shutil
from pathlib import Path

from fastapi import (Depends, FastAPI, File, Form, Header, HTTPException,
                     Request, UploadFile)
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import auth
from . import config as cfg
from . import db
from . import tg

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s | %(levelname)-7s | %(message)s")
log = logging.getLogger("api")

app = FastAPI(title=cfg.BRAND, docs_url=None, redoc_url=None)


@app.on_event("startup")
async def boshlash():
    db.init()
    asyncio.create_task(tozalash_sikli())
    log.info("%s backend tayyor", cfg.BRAND)


async def tozalash_sikli():
    """Har daqiqa: vaqti tugagan videolarni chatlardan o'chiradi."""
    while True:
        try:
            await tg.eskilarni_ochir()
        except Exception as e:
            log.error("Tozalash: %s", e)
        await asyncio.sleep(60)


# =============================================================================
#  YORDAMCHILAR
# =============================================================================

def qator(r):
    return dict(r) if r else None


def qatorlar(rows):
    return [dict(r) for r in rows]


async def joriy(authorization: str = Header(default="")):
    """Har bir himoyalangan so'rovda foydalanuvchini aniqlaydi."""
    token = authorization.replace("Bearer ", "").strip()
    s = auth.token_tekshir(token)
    if not s:
        raise HTTPException(401, "Sessiya tugagan. Qayta kiring.")
    if s["bloklangan"]:
        raise HTTPException(403, s["blok_sabab"] or "Akkaunt bloklangan.")
    return s


async def joriy_admin(u=Depends(joriy)):
    if u["rol"] != "admin" and not cfg.admin_mi(u["tg_id"] or 0):
        raise HTTPException(403, "Ruxsat yo'q")
    return u


# =============================================================================
#  RO'YXAT VA KIRISH
# =============================================================================

@app.post("/api/royxat")
async def royxat(data: dict):
    login = (data.get("login") or "").strip()
    parol = data.get("parol") or ""
    ism = (data.get("ism") or "").strip()
    telefon = (data.get("telefon") or "").strip()
    init_data = data.get("init_data") or ""

    ok, xato = auth.login_tekshir(login)
    if not ok:
        raise HTTPException(400, xato)
    ok, xato = auth.parol_kuchi(parol)
    if not ok:
        raise HTTPException(400, xato)
    if len(ism) < 3:
        raise HTTPException(400, "Ism-familiyangizni to'liq yozing.")
    if len(telefon) < 9:
        raise HTTPException(400, "Telefon raqamini to'g'ri kiriting.")
    if db.login_band(login):
        raise HTTPException(400, "Bu login band. Boshqasini tanlang.")

    tg_user = auth.initdata_tekshir(init_data)
    tg_id = tg_user.get("id") if tg_user else None
    tg_username = tg_user.get("username") if tg_user else None

    if tg_id and db.user_tg_bilan(tg_id):
        raise HTTPException(400,
            "Bu Telegram akkauntda allaqachon ro'yxat bor. Login bilan kiring.")

    uid = db.user_yarat(login, auth.parol_hash(parol), ism, telefon,
                        tg_id, tg_username)
    token = auth.token_yarat(uid, tg_id)

    await tg.adminlarga(
        f"👤 <b>Yangi o'quvchi</b>\n{ism}\nLogin: <code>{login}</code>\n"
        f"Tel: {telefon}\nJami: {db.stat()['userlar']}")
    return {"token": token, "user": tozalangan(db.user_ol(uid))}


@app.post("/api/kirish")
async def kirish(data: dict):
    u = db.user_login_bilan((data.get("login") or "").strip())
    if not u or not auth.parol_tekshir(data.get("parol") or "", u["parol_hash"]):
        raise HTTPException(401, "Login yoki parol noto'g'ri.")
    if u["bloklangan"]:
        raise HTTPException(403, u["blok_sabab"] or "Akkaunt bloklangan.")

    tg_user = auth.initdata_tekshir(data.get("init_data") or "")
    tg_id = tg_user.get("id") if tg_user else u["tg_id"]

    # Telegram akkaunt hali biriktirilmagan bo'lsa — biriktiramiz
    if tg_id and not u["tg_id"]:
        if not db.user_tg_bilan(tg_id):
            db.user_yangila(u["id"], tg_id=tg_id,
                            tg_username=(tg_user or {}).get("username"))

    # Boshqa Telegram akkauntidan kirilsa — adminni ogohlantiramiz
    if tg_id and u["tg_id"] and tg_id != u["tg_id"]:
        db.qurilma_yoz(u["id"], tg_id)
        if db.qurilma_soni(u["id"]) > 2:
            await tg.adminlarga(
                f"⚠️ <b>Akkaunt baham ko'rilyapti?</b>\n"
                f"{u['ism']} (<code>{u['login']}</code>) — "
                f"{db.qurilma_soni(u['id'])} xil Telegram akkauntidan kirilgan.")

    token = auth.token_yarat(u["id"], tg_id)
    return {"token": token, "user": tozalangan(db.user_ol(u["id"]))}


@app.post("/api/chiqish")
async def chiqish(authorization: str = Header(default="")):
    db.sessiya_ochir(authorization.replace("Bearer ", "").strip())
    return {"ok": True}


def tozalangan(u):
    """Parol hech qachon tashqariga chiqmaydi."""
    d = dict(u)
    d.pop("parol_hash", None)
    d["admin"] = d.get("rol") == "admin" or cfg.admin_mi(d.get("tg_id") or 0)
    return d


@app.get("/api/men")
async def men(u=Depends(joriy)):
    return {"user": tozalangan(db.user_ol(u["id"])),
            "qurilma": db.qurilma_soni(u["id"])}


@app.post("/api/telegram-ulash")
async def telegram_ulash(data: dict, u=Depends(joriy)):
    tg_user = auth.initdata_tekshir(data.get("init_data") or "")
    if not tg_user:
        raise HTTPException(400, "Telegram ma'lumoti tasdiqlanmadi.")
    mavjud = db.user_tg_bilan(tg_user["id"])
    if mavjud and mavjud["id"] != u["id"]:
        raise HTTPException(400, "Bu Telegram akkaunt boshqa loginga biriktirilgan.")
    db.user_yangila(u["id"], tg_id=tg_user["id"],
                    tg_username=tg_user.get("username"))
    db.qurilma_yoz(u["id"], tg_user["id"])
    return {"ok": True}


# =============================================================================
#  KATALOG
# =============================================================================

@app.get("/api/mavzular")
async def mavzular(u=Depends(joriy)):
    ro = []
    for m in db.mavzular(faqat_faol=True):
        m["sotib_olingan"] = db.kirish_bormi(u["id"], m["id"])
        m["kutmoqda"] = bool(db.buyurtma_kutmoqda(u["id"], m["id"]))
        ro.append(m)
    return {"mavzular": ro}


@app.get("/api/mavzu/{mid}")
async def mavzu(mid: int, u=Depends(joriy)):
    m = db.mavzu_ol(mid)
    if not m or not m["faol"]:
        raise HTTPException(404, "Mavzu topilmadi")
    bor = db.kirish_bormi(u["id"], mid)
    videolar = []
    for v in db.videolar(mid):
        d = dict(v)
        d.pop("file_id", None)          # file_id hech qachon frontendga chiqmaydi
        d["ochiq"] = bool(bor or v["bepul"])
        videolar.append(d)
    return {
        "mavzu": dict(m),
        "videolar": videolar,
        "sotib_olingan": bor,
        "kutmoqda": bool(db.buyurtma_kutmoqda(u["id"], mid)),
    }


@app.get("/api/mening")
async def mening(u=Depends(joriy)):
    return {"mavzular": qatorlar(db.mening_mavzularim(u["id"]))}


@app.get("/api/bannerlar")
async def bannerlar_royxat(u=Depends(joriy)):
    return {"bannerlar": qatorlar(db.bannerlar(faqat_faol=True))}


# =============================================================================
#  TO'LOV
# =============================================================================

@app.get("/api/tolov/{mid}")
async def tolov(mid: int, u=Depends(joriy)):
    m = db.mavzu_ol(mid)
    if not m:
        raise HTTPException(404, "Mavzu topilmadi")
    return {
        "mavzu": dict(m),
        "karta": cfg.KARTA_RAQAM,
        "egasi": cfg.KARTA_EGASI,
        "narx": m["narx"],
        "valyuta": cfg.VALYUTA,
    }


@app.post("/api/buyurtma")
async def buyurtma(mavzu_id: int = Form(...), chek: UploadFile = File(...),
                   u=Depends(joriy)):
    m = db.mavzu_ol(mavzu_id)
    if not m:
        raise HTTPException(404, "Mavzu topilmadi")
    if db.kirish_bormi(u["id"], mavzu_id):
        raise HTTPException(400, "Bu kurs sizda allaqachon bor.")
    if db.buyurtma_kutmoqda(u["id"], mavzu_id):
        raise HTTPException(400, "Buyurtmangiz allaqachon tekshiruvda.")

    kengaytma = Path(chek.filename or "chek.jpg").suffix.lower() or ".jpg"
    if kengaytma not in {".jpg", ".jpeg", ".png", ".webp", ".pdf"}:
        raise HTTPException(400, "Faqat rasm (jpg/png) yoki pdf yuboring.")
    nom = f"{u['id']}_{mavzu_id}_{secrets.token_hex(6)}{kengaytma}"
    yol = cfg.CHEK_DIR / nom
    with yol.open("wb") as f:
        shutil.copyfileobj(chek.file, f)

    bid = db.buyurtma_qosh(u["id"], mavzu_id, m["narx"], nom)
    await tg.adminlarga(
        f"💳 <b>Yangi to'lov #{bid}</b>\n\n"
        f"O'quvchi: {u['ism']} (<code>{u['login']}</code>)\n"
        f"Tel: {u['telefon']}\n"
        f"Kurs: <b>{m['nom']}</b>\n"
        f"Summa: <b>{m['narx']:,} {cfg.VALYUTA}</b>".replace(",", " "),
        [[{"text": "🛠 Admin panelni ochish",
           "web_app": {"url": f"{cfg.WEBAPP_URL}/admin.html"}}]] if cfg.WEBAPP_URL else None)
    return {"ok": True, "buyurtma_id": bid}


# =============================================================================
#  VIDEO YETKAZISH
# =============================================================================

@app.post("/api/video/{vid}/yuborish")
async def video_yuborish(vid: int, u=Depends(joriy)):
    v = db.video_ol(vid)
    if not v:
        raise HTTPException(404, "Dars topilmadi")

    to_liq = db.user_ol(u["id"])
    if not v["bepul"] and not db.kirish_bormi(to_liq["id"], v["mavzu_id"]):
        raise HTTPException(403, "Bu kurs sotib olinmagan.")
    if not to_liq["tg_id"]:
        raise HTTPException(400, "Telegram akkaunt ulanmagan.")

    ruxsat, sabab = db.limit_tekshir(to_liq["id"], vid)
    if not ruxsat:
        raise HTTPException(429, sabab)

    ok, xato = await tg.video_yubor(to_liq, v, v["mavzu_nom"])
    if not ok:
        raise HTTPException(400, xato)
    return {"ok": True, "bot": cfg.BOT_USERNAME, "ttl": cfg.VIDEO_TTL_MIN}


# =============================================================================
#  ADMIN
# =============================================================================

@app.get("/api/admin/stat")
async def a_stat(u=Depends(joriy_admin)):
    return {"stat": db.stat(), "top": qatorlar(db.top_mavzular())}


# --- Mavzular ---

@app.get("/api/admin/mavzular")
async def a_mavzular(u=Depends(joriy_admin)):
    return {"mavzular": db.mavzular(faqat_faol=False)}


@app.post("/api/admin/mavzu")
async def a_mavzu_qosh(d: dict, u=Depends(joriy_admin)):
    if not (d.get("nom") or "").strip():
        raise HTTPException(400, "Mavzu nomi kerak")
    mid = db.mavzu_qosh(d["nom"].strip(), d.get("tavsif", ""),
                        int(d.get("narx") or 0), d.get("emoji") or "🧬",
                        d.get("rang") or "emerald", int(d.get("tartib") or 0))
    return {"ok": True, "id": mid}


@app.put("/api/admin/mavzu/{mid}")
async def a_mavzu_yangila(mid: int, d: dict, u=Depends(joriy_admin)):
    ruxsat = {"nom", "tavsif", "narx", "emoji", "rang", "tartib", "faol"}
    db.mavzu_yangila(mid, **{k: v for k, v in d.items() if k in ruxsat})
    return {"ok": True}


@app.delete("/api/admin/mavzu/{mid}")
async def a_mavzu_ochir(mid: int, u=Depends(joriy_admin)):
    db.mavzu_ochir(mid)
    return {"ok": True}


# --- Videolar ---

@app.get("/api/admin/videolar/{mid}")
async def a_videolar(mid: int, u=Depends(joriy_admin)):
    return {"videolar": qatorlar(db.videolar(mid))}


@app.post("/api/admin/video")
async def a_video_qosh(d: dict, u=Depends(joriy_admin)):
    if not d.get("file_id"):
        raise HTTPException(400, "Video tanlanmagan. Avval botga video tashlang.")
    if not (d.get("nom") or "").strip():
        raise HTTPException(400, "Dars nomi kerak")
    vid = db.video_qosh(int(d["mavzu_id"]), d["nom"].strip(), d["file_id"],
                        d.get("tavsif", ""), int(d.get("davomiylik") or 0),
                        int(d.get("tartib") or 0), int(bool(d.get("bepul"))),
                        d.get("file_type") or "video")
    return {"ok": True, "id": vid}


@app.put("/api/admin/video/{vid}")
async def a_video_yangila(vid: int, d: dict, u=Depends(joriy_admin)):
    ruxsat = {"nom", "tavsif", "tartib", "bepul", "davomiylik", "mavzu_id"}
    db.video_yangila(vid, **{k: v for k, v in d.items() if k in ruxsat})
    return {"ok": True}


@app.delete("/api/admin/video/{vid}")
async def a_video_ochir(vid: int, u=Depends(joriy_admin)):
    db.video_ochir(vid)
    return {"ok": True}


@app.get("/api/admin/kutubxona")
async def a_kutubxona(bosh: int = 0, u=Depends(joriy_admin)):
    return {"kutubxona": qatorlar(db.kutubxona(faqat_bosh=bool(bosh)))}


@app.delete("/api/admin/kutubxona/{kid}")
async def a_kutubxona_ochir(kid: int, u=Depends(joriy_admin)):
    db.kutubxona_ochir(kid)
    return {"ok": True}


# --- To'lovlar ---

@app.get("/api/admin/buyurtmalar")
async def a_buyurtmalar(holat: str = "", u=Depends(joriy_admin)):
    return {"buyurtmalar": qatorlar(db.buyurtmalar(holat or None))}


@app.get("/api/admin/chek/{nom}")
async def a_chek(nom: str, u=Depends(joriy_admin)):
    yol = cfg.CHEK_DIR / Path(nom).name
    if not yol.exists():
        raise HTTPException(404, "Chek topilmadi")
    return FileResponse(yol)


@app.post("/api/admin/buyurtma/{bid}/tasdiq")
async def a_tasdiq(bid: int, d: dict = None, u=Depends(joriy_admin)):
    b = db.buyurtma_ol(bid)
    if not b:
        raise HTTPException(404, "Buyurtma topilmadi")
    if b["holat"] != "kutmoqda":
        raise HTTPException(400, "Bu buyurtma allaqachon ko'rilgan.")
    kun = (d or {}).get("kun") or None
    db.buyurtma_hal(bid, "tasdiqlangan", "")
    db.kirish_ber(b["user_id"], b["mavzu_id"], int(kun) if kun else None)
    if b["tg_id"]:
        await tg.xabar(b["tg_id"],
            f"✅ <b>To'lovingiz tasdiqlandi!</b>\n\n"
            f"<b>{b['mavzu_nom']}</b> kursi ochildi.\n"
            f"Ilovaga kirib darslarni boshlang.",
            [[{"text": "📚 Kursni ochish",
               "web_app": {"url": cfg.WEBAPP_URL}}]] if cfg.WEBAPP_URL else None)
    return {"ok": True}


@app.post("/api/admin/buyurtma/{bid}/rad")
async def a_rad(bid: int, d: dict = None, u=Depends(joriy_admin)):
    b = db.buyurtma_ol(bid)
    if not b:
        raise HTTPException(404, "Buyurtma topilmadi")
    izoh = (d or {}).get("izoh") or "Chek tasdiqlanmadi"
    db.buyurtma_hal(bid, "rad", izoh)
    if b["tg_id"]:
        await tg.xabar(b["tg_id"],
            f"❌ <b>To'lov tasdiqlanmadi</b>\n\n"
            f"Kurs: {b['mavzu_nom']}\nSabab: {izoh}\n\n"
            f"Savol bo'lsa yozing.")
    return {"ok": True}


# --- O'quvchilar ---

@app.get("/api/admin/userlar")
async def a_userlar(q: str = "", u=Depends(joriy_admin)):
    rows = [tozalangan(r) for r in db.userlar(qidiruv=q)]
    return {"userlar": rows}


@app.get("/api/admin/user/{uid}")
async def a_user(uid: int, u=Depends(joriy_admin)):
    t = db.user_ol(uid)
    if not t:
        raise HTTPException(404, "Topilmadi")
    return {
        "user": tozalangan(t),
        "kurslar": qatorlar(db.mening_mavzularim(uid)),
        "qurilma": db.qurilma_soni(uid),
    }


@app.post("/api/admin/user/{uid}/blok")
async def a_blok(uid: int, d: dict, u=Depends(joriy_admin)):
    db.user_blokla(uid, int(bool(d.get("blok"))), d.get("sabab", ""))
    return {"ok": True}


@app.post("/api/admin/user/{uid}/kirish")
async def a_kirish_ber(uid: int, d: dict, u=Depends(joriy_admin)):
    mid = int(d["mavzu_id"])
    if d.get("olib_tashla"):
        db.kirish_olib_tashla(uid, mid)
    else:
        db.kirish_ber(uid, mid, int(d["kun"]) if d.get("kun") else None)
        t = db.user_ol(uid)
        m = db.mavzu_ol(mid)
        if t and t["tg_id"] and m:
            await tg.xabar(t["tg_id"],
                f"🎁 Sizga <b>{m['nom']}</b> kursi ochildi!")
    return {"ok": True}


@app.post("/api/admin/user/{uid}/parol")
async def a_parol_tikla(uid: int, d: dict, u=Depends(joriy_admin)):
    yangi = d.get("parol") or ""
    ok, xato = auth.parol_kuchi(yangi)
    if not ok:
        raise HTTPException(400, xato)
    db.user_yangila(uid, parol_hash=auth.parol_hash(yangi))
    return {"ok": True}


# --- Bannerlar (reklama) ---

BANNER_KENGAYTMALAR = {".jpg", ".jpeg", ".png", ".webp"}


@app.get("/api/admin/bannerlar")
async def a_bannerlar(u=Depends(joriy_admin)):
    return {"bannerlar": qatorlar(db.bannerlar(faqat_faol=False))}


@app.post("/api/admin/banner")
async def a_banner_qosh(rasm: UploadFile = File(...), havola: str = Form(""),
                        tartib: int = Form(0), u=Depends(joriy_admin)):
    kengaytma = Path(rasm.filename or "banner.jpg").suffix.lower() or ".jpg"
    if kengaytma not in BANNER_KENGAYTMALAR:
        raise HTTPException(400, "Faqat rasm (jpg, png yoki webp) yuboring.")
    nom = f"{secrets.token_hex(10)}{kengaytma}"
    yol = cfg.BANNER_DIR / nom
    with yol.open("wb") as f:
        shutil.copyfileobj(rasm.file, f)
    bid = db.banner_qosh(nom, havola.strip(), tartib)
    return {"ok": True, "id": bid}


@app.put("/api/admin/banner/{bid}")
async def a_banner_yangila(bid: int, d: dict, u=Depends(joriy_admin)):
    ruxsat = {"havola", "tartib", "faol"}
    db.banner_yangila(bid, **{k: v for k, v in d.items() if k in ruxsat})
    return {"ok": True}


@app.delete("/api/admin/banner/{bid}")
async def a_banner_ochir(bid: int, u=Depends(joriy_admin)):
    b = db.banner_ol(bid)
    if b:
        (cfg.BANNER_DIR / b["rasm"]).unlink(missing_ok=True)
    db.banner_ochir(bid)
    return {"ok": True}


# --- Xavfsizlik ---

@app.get("/api/admin/xavfsizlik")
async def a_xavfsizlik(u=Depends(joriy_admin)):
    return {
        "shubhali": qatorlar(db.shubhali_faollik()),
        "kop_qurilma": qatorlar(db.kop_qurilmali()),
        "sozlama": {
            "protect_content": cfg.PROTECT_CONTENT,
            "video_ttl": cfg.VIDEO_TTL_MIN,
            "kunlik_limit": cfg.KUNLIK_LIMIT,
            "bir_video_limit": cfg.BIR_VIDEO_LIMIT,
        },
    }


# =============================================================================
#  STATIK FAYLLAR
# =============================================================================

@app.exception_handler(HTTPException)
async def xato_handler(request: Request, exc: HTTPException):
    return JSONResponse({"xato": exc.detail}, status_code=exc.status_code)


app.mount("/bannerlar", StaticFiles(directory=str(cfg.BANNER_DIR)), name="bannerlar")
app.mount("/", StaticFiles(directory=str(cfg.WEB_DIR), html=True), name="web")
