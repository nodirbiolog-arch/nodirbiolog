"""
Nodir Biologiya — ma'lumotlar bazasi (SQLite).
Hech narsa o'rnatish shart emas, bitta fayl.

Foydalanuvchi modeli:
  users.id        — asosiy kalit (hamma joyda shu ishlatiladi)
  users.login     — o'quvchining shaxsiy logini
  users.parol_hash— parol (ochiq holda hech qayerda saqlanmaydi)
  users.tg_id     — Telegram raqami, video yetkazish uchun
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

from . import config as cfg


def _conn():
    c = sqlite3.connect(cfg.DB_PATH, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA journal_mode=WAL")
    return c


@contextmanager
def db():
    c = _conn()
    try:
        yield c
        c.commit()
    finally:
        c.close()


def hozir() -> str:
    return datetime.now(cfg.TZ).isoformat(timespec="seconds")


def bugun() -> str:
    return datetime.now(cfg.TZ).date().isoformat()


# =============================================================================
#  SXEMA
# =============================================================================

SXEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT UNIQUE NOT NULL,
    parol_hash    TEXT NOT NULL,
    ism           TEXT,
    telefon       TEXT,
    tg_id         INTEGER UNIQUE,
    tg_username   TEXT,
    rol           TEXT DEFAULT 'oquvchi',
    bloklangan    INTEGER DEFAULT 0,
    blok_sabab    TEXT,
    created_at    TEXT,
    oxirgi_kirish TEXT
);

CREATE TABLE IF NOT EXISTS sessiyalar (
    token       TEXT PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    tg_id       INTEGER,
    created_at  TEXT,
    amal_qiladi TEXT,
    oxirgi      TEXT
);
CREATE INDEX IF NOT EXISTS ix_sess_user ON sessiyalar(user_id);

-- Bitta akkaunt nechta Telegram akkauntidan ishlatilgani (baham ko'rishni aniqlaydi)
CREATE TABLE IF NOT EXISTS qurilmalar (
    user_id  INTEGER REFERENCES users(id) ON DELETE CASCADE,
    tg_id    INTEGER,
    birinchi TEXT,
    oxirgi   TEXT,
    PRIMARY KEY (user_id, tg_id)
);

CREATE TABLE IF NOT EXISTS mavzular (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nom        TEXT NOT NULL,
    tavsif     TEXT,
    narx       INTEGER DEFAULT 0,
    emoji      TEXT DEFAULT '🧬',
    rang       TEXT DEFAULT 'emerald',
    tartib     INTEGER DEFAULT 0,
    faol       INTEGER DEFAULT 1,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS videolar (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    mavzu_id    INTEGER NOT NULL REFERENCES mavzular(id) ON DELETE CASCADE,
    nom         TEXT NOT NULL,
    tavsif      TEXT,
    file_id     TEXT NOT NULL,
    file_type   TEXT DEFAULT 'video',
    davomiylik  INTEGER DEFAULT 0,
    tartib      INTEGER DEFAULT 0,
    bepul       INTEGER DEFAULT 0,
    created_at  TEXT
);
CREATE INDEX IF NOT EXISTS ix_video_mavzu ON videolar(mavzu_id);

-- Botga tashlangan videolar shu yerga tushadi, keyin mavzuga biriktiriladi
CREATE TABLE IF NOT EXISTS kutubxona (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id     TEXT UNIQUE,
    file_type   TEXT,
    nom         TEXT,
    davomiylik  INTEGER DEFAULT 0,
    hajm        INTEGER DEFAULT 0,
    ishlatilgan INTEGER DEFAULT 0,
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS buyurtmalar (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mavzu_id    INTEGER NOT NULL REFERENCES mavzular(id) ON DELETE CASCADE,
    narx        INTEGER,
    chek_fayl   TEXT,
    holat       TEXT DEFAULT 'kutmoqda',
    izoh        TEXT,
    created_at  TEXT,
    korilgan_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_buyurtma_holat ON buyurtmalar(holat);

CREATE TABLE IF NOT EXISTS kirish (
    user_id  INTEGER REFERENCES users(id) ON DELETE CASCADE,
    mavzu_id INTEGER REFERENCES mavzular(id) ON DELETE CASCADE,
    berilgan TEXT,
    muddat   TEXT,
    PRIMARY KEY (user_id, mavzu_id)
);

CREATE TABLE IF NOT EXISTS korishlar (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id  INTEGER,
    video_id INTEGER,
    sana     TEXT,
    vaqt     TEXT
);
CREATE INDEX IF NOT EXISTS ix_korish ON korishlar(user_id, sana);

CREATE TABLE IF NOT EXISTS yuborilgan (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    tg_id      INTEGER,
    video_id   INTEGER,
    msg_id     INTEGER,
    delete_at  TEXT,
    ochirilgan INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_yuborilgan ON yuborilgan(ochirilgan, delete_at);

CREATE TABLE IF NOT EXISTS sozlama (
    kalit  TEXT PRIMARY KEY,
    qiymat TEXT
);

-- Katalog sahifasi tepasidagi reklama bannerlari (rasm + havola)
CREATE TABLE IF NOT EXISTS bannerlar (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    rasm       TEXT NOT NULL,
    havola     TEXT,
    tartib     INTEGER DEFAULT 0,
    faol       INTEGER DEFAULT 1,
    created_at TEXT
);
"""


def init():
    with db() as c:
        c.executescript(SXEMA)


# =============================================================================
#  FOYDALANUVCHILAR
# =============================================================================

def login_band(login: str) -> bool:
    with db() as c:
        return c.execute("SELECT 1 FROM users WHERE lower(login)=lower(?)",
                         (login,)).fetchone() is not None


def user_yarat(login, parol_hash, ism, telefon, tg_id=None, tg_username=None,
               rol="oquvchi"):
    with db() as c:
        cur = c.execute("""INSERT INTO users
            (login,parol_hash,ism,telefon,tg_id,tg_username,rol,created_at)
            VALUES (?,?,?,?,?,?,?,?)""",
            (login, parol_hash, ism, telefon, tg_id, tg_username, rol, hozir()))
        return cur.lastrowid


def user_ol(uid):
    with db() as c:
        return c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()


def user_login_bilan(login):
    with db() as c:
        return c.execute("SELECT * FROM users WHERE lower(login)=lower(?)",
                         (login,)).fetchone()


def user_tg_bilan(tg_id):
    with db() as c:
        return c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()


def user_yangila(uid, **f):
    if not f:
        return
    sets = ", ".join(f"{k}=?" for k in f)
    with db() as c:
        c.execute(f"UPDATE users SET {sets} WHERE id=?", (*f.values(), uid))


def user_kirdi(uid):
    with db() as c:
        c.execute("UPDATE users SET oxirgi_kirish=? WHERE id=?", (hozir(), uid))


def userlar(limit=200, qidiruv=""):
    with db() as c:
        base = """SELECT u.*,
                    (SELECT COUNT(*) FROM kirish k WHERE k.user_id=u.id) kurslar,
                    (SELECT COUNT(DISTINCT tg_id) FROM qurilmalar q WHERE q.user_id=u.id) qurilma
                  FROM users u"""
        if qidiruv:
            q = f"%{qidiruv}%"
            return c.execute(base + """ WHERE u.ism LIKE ? OR u.login LIKE ?
                OR u.telefon LIKE ? ORDER BY u.id DESC LIMIT ?""",
                (q, q, q, limit)).fetchall()
        return c.execute(base + " ORDER BY u.id DESC LIMIT ?", (limit,)).fetchall()


def user_blokla(uid, blok=1, sabab=""):
    with db() as c:
        c.execute("UPDATE users SET bloklangan=?, blok_sabab=? WHERE id=?",
                  (blok, sabab, uid))
        if blok:
            c.execute("DELETE FROM sessiyalar WHERE user_id=?", (uid,))


# --- Qurilmalar (akkauntni baham ko'rishni aniqlash) -------------------------

def qurilma_yoz(uid, tg_id):
    if not tg_id:
        return
    with db() as c:
        c.execute("""INSERT INTO qurilmalar (user_id,tg_id,birinchi,oxirgi)
                     VALUES (?,?,?,?)
                     ON CONFLICT(user_id,tg_id) DO UPDATE SET oxirgi=excluded.oxirgi""",
                  (uid, tg_id, hozir(), hozir()))


def qurilma_soni(uid) -> int:
    with db() as c:
        return c.execute("SELECT COUNT(*) FROM qurilmalar WHERE user_id=?",
                         (uid,)).fetchone()[0]


def kop_qurilmali(chegara=2):
    with db() as c:
        return c.execute("""
            SELECT u.id, u.login, u.ism, u.telefon, COUNT(q.tg_id) n
            FROM users u JOIN qurilmalar q ON q.user_id=u.id
            GROUP BY u.id HAVING n >= ? ORDER BY n DESC""", (chegara,)).fetchall()


# --- Sessiyalar --------------------------------------------------------------

def sessiya_yarat(token, uid, tg_id, kun=30):
    tugash = (datetime.now(cfg.TZ) + timedelta(days=kun)).isoformat(timespec="seconds")
    with db() as c:
        c.execute("""INSERT INTO sessiyalar (token,user_id,tg_id,created_at,amal_qiladi,oxirgi)
                     VALUES (?,?,?,?,?,?)""", (token, uid, tg_id, hozir(), tugash, hozir()))


def sessiya_ol(token):
    """Foydalanuvchi qatorini qaytaradi (ustunlar chalkashmasligi uchun faqat u.*)."""
    with db() as c:
        r = c.execute("""SELECT u.*, s.amal_qiladi AS _tugash
                         FROM sessiyalar s JOIN users u ON u.id=s.user_id
                         WHERE s.token=?""", (token,)).fetchone()
        if r and r["_tugash"] >= hozir():
            c.execute("UPDATE sessiyalar SET oxirgi=? WHERE token=?", (hozir(), token))
            return r
        return None


def sessiya_ochir(token):
    with db() as c:
        c.execute("DELETE FROM sessiyalar WHERE token=?", (token,))


# =============================================================================
#  MAVZULAR
# =============================================================================

def mavzu_qosh(nom, tavsif, narx, emoji="🧬", rang="emerald", tartib=0):
    with db() as c:
        cur = c.execute("""INSERT INTO mavzular (nom,tavsif,narx,emoji,rang,tartib,created_at)
                           VALUES (?,?,?,?,?,?,?)""",
                        (nom, tavsif, narx, emoji, rang, tartib, hozir()))
        return cur.lastrowid


def mavzu_yangila(mid, **f):
    if not f:
        return
    sets = ", ".join(f"{k}=?" for k in f)
    with db() as c:
        c.execute(f"UPDATE mavzular SET {sets} WHERE id=?", (*f.values(), mid))


def mavzu_ochir(mid):
    with db() as c:
        c.execute("DELETE FROM mavzular WHERE id=?", (mid,))


def mavzu_ol(mid):
    with db() as c:
        return c.execute("SELECT * FROM mavzular WHERE id=?", (mid,)).fetchone()


def mavzular(faqat_faol=True):
    with db() as c:
        q = "SELECT * FROM mavzular"
        if faqat_faol:
            q += " WHERE faol=1"
        q += " ORDER BY tartib, id"
        natija = []
        for r in c.execute(q).fetchall():
            d = dict(r)
            d["video_soni"] = c.execute(
                "SELECT COUNT(*) FROM videolar WHERE mavzu_id=?", (r["id"],)).fetchone()[0]
            d["jami_daqiqa"] = round(c.execute(
                "SELECT COALESCE(SUM(davomiylik),0) FROM videolar WHERE mavzu_id=?",
                (r["id"],)).fetchone()[0] / 60)
            natija.append(d)
        return natija


# =============================================================================
#  VIDEOLAR
# =============================================================================

def video_qosh(mavzu_id, nom, file_id, tavsif="", davomiylik=0, tartib=0,
               bepul=0, file_type="video"):
    with db() as c:
        cur = c.execute("""INSERT INTO videolar
            (mavzu_id,nom,tavsif,file_id,file_type,davomiylik,tartib,bepul,created_at)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (mavzu_id, nom, tavsif, file_id, file_type, davomiylik, tartib, bepul, hozir()))
        c.execute("UPDATE kutubxona SET ishlatilgan=1 WHERE file_id=?", (file_id,))
        return cur.lastrowid


def video_yangila(vid, **f):
    if not f:
        return
    sets = ", ".join(f"{k}=?" for k in f)
    with db() as c:
        c.execute(f"UPDATE videolar SET {sets} WHERE id=?", (*f.values(), vid))


def video_ochir(vid):
    with db() as c:
        c.execute("DELETE FROM videolar WHERE id=?", (vid,))


def video_ol(vid):
    with db() as c:
        return c.execute("""SELECT v.*, m.nom mavzu_nom FROM videolar v
                            JOIN mavzular m ON m.id=v.mavzu_id WHERE v.id=?""",
                         (vid,)).fetchone()


def videolar(mavzu_id):
    with db() as c:
        return c.execute("SELECT * FROM videolar WHERE mavzu_id=? ORDER BY tartib, id",
                         (mavzu_id,)).fetchall()


def kutubxona_qosh(file_id, file_type, nom, davomiylik=0, hajm=0):
    with db() as c:
        c.execute("""INSERT OR IGNORE INTO kutubxona
                     (file_id,file_type,nom,davomiylik,hajm,created_at)
                     VALUES (?,?,?,?,?,?)""",
                  (file_id, file_type, nom, davomiylik, hajm, hozir()))


def kutubxona(faqat_bosh=False, limit=100):
    with db() as c:
        q = "SELECT * FROM kutubxona"
        if faqat_bosh:
            q += " WHERE ishlatilgan=0"
        return c.execute(q + " ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def kutubxona_ochir(kid):
    with db() as c:
        c.execute("DELETE FROM kutubxona WHERE id=?", (kid,))


# =============================================================================
#  BUYURTMA VA KIRISH
# =============================================================================

def buyurtma_qosh(uid, mavzu_id, narx, chek_fayl):
    with db() as c:
        cur = c.execute("""INSERT INTO buyurtmalar
            (user_id,mavzu_id,narx,chek_fayl,created_at) VALUES (?,?,?,?,?)""",
            (uid, mavzu_id, narx, chek_fayl, hozir()))
        return cur.lastrowid


_B_SELECT = """SELECT b.*, m.nom mavzu_nom, u.ism, u.login, u.telefon, u.tg_id
               FROM buyurtmalar b
               JOIN mavzular m ON m.id=b.mavzu_id
               JOIN users u ON u.id=b.user_id"""


def buyurtma_ol(bid):
    with db() as c:
        return c.execute(_B_SELECT + " WHERE b.id=?", (bid,)).fetchone()


def buyurtmalar(holat=None, limit=100):
    with db() as c:
        q, p = _B_SELECT, []
        if holat:
            q += " WHERE b.holat=?"
            p.append(holat)
        return c.execute(q + " ORDER BY b.id DESC LIMIT ?", (*p, limit)).fetchall()


def buyurtma_kutmoqda(uid, mavzu_id):
    with db() as c:
        return c.execute("""SELECT * FROM buyurtmalar
            WHERE user_id=? AND mavzu_id=? AND holat='kutmoqda'""",
            (uid, mavzu_id)).fetchone()


def buyurtma_hal(bid, holat, izoh=""):
    with db() as c:
        c.execute("UPDATE buyurtmalar SET holat=?, izoh=?, korilgan_at=? WHERE id=?",
                  (holat, izoh, hozir(), bid))


def kirish_ber(uid, mavzu_id, kun=None):
    muddat = None
    if kun:
        muddat = (datetime.now(cfg.TZ) + timedelta(days=kun)).isoformat(timespec="seconds")
    with db() as c:
        c.execute("""INSERT INTO kirish (user_id,mavzu_id,berilgan,muddat)
                     VALUES (?,?,?,?)
                     ON CONFLICT(user_id,mavzu_id) DO UPDATE SET muddat=excluded.muddat""",
                  (uid, mavzu_id, hozir(), muddat))


def kirish_olib_tashla(uid, mavzu_id):
    with db() as c:
        c.execute("DELETE FROM kirish WHERE user_id=? AND mavzu_id=?", (uid, mavzu_id))


def kirish_bormi(uid, mavzu_id) -> bool:
    with db() as c:
        r = c.execute("SELECT muddat FROM kirish WHERE user_id=? AND mavzu_id=?",
                      (uid, mavzu_id)).fetchone()
    return bool(r) and (not r["muddat"] or r["muddat"] >= hozir())


def mening_mavzularim(uid):
    with db() as c:
        return c.execute("""SELECT m.*, k.berilgan, k.muddat,
                (SELECT COUNT(*) FROM videolar v WHERE v.mavzu_id=m.id) video_soni
                FROM kirish k JOIN mavzular m ON m.id=k.mavzu_id
                WHERE k.user_id=? ORDER BY k.berilgan DESC""", (uid,)).fetchall()


# =============================================================================
#  XAVFSIZLIK — limitlar va jurnal
# =============================================================================

def korish_yoz(uid, video_id):
    with db() as c:
        c.execute("INSERT INTO korishlar (user_id,video_id,sana,vaqt) VALUES (?,?,?,?)",
                  (uid, video_id, bugun(), hozir()))


def limit_tekshir(uid, video_id):
    """(ruxsat, sabab). Ommaviy yuklab olishga urinishni to'xtatadi."""
    with db() as c:
        kunlik = c.execute("SELECT COUNT(*) FROM korishlar WHERE user_id=? AND sana=?",
                           (uid, bugun())).fetchone()[0]
        bitta = c.execute("""SELECT COUNT(*) FROM korishlar
                             WHERE user_id=? AND video_id=? AND sana=?""",
                          (uid, video_id, bugun())).fetchone()[0]
        oxirgi = c.execute("SELECT vaqt FROM korishlar WHERE user_id=? ORDER BY id DESC LIMIT 1",
                           (uid,)).fetchone()

    if kunlik >= cfg.KUNLIK_LIMIT:
        return False, f"Bugungi limit tugadi ({cfg.KUNLIK_LIMIT} ta). Ertaga davom eting."
    if bitta >= cfg.BIR_VIDEO_LIMIT:
        return False, f"Bu darsni bugun {cfg.BIR_VIDEO_LIMIT} marta oldingiz. Ertaga ochiladi."
    if oxirgi:
        farq = (datetime.now(cfg.TZ) - datetime.fromisoformat(oxirgi["vaqt"])).total_seconds()
        if farq < cfg.TEZLIK_SONIYA:
            return False, f"Biroz kuting — {int(cfg.TEZLIK_SONIYA - farq)} soniya."
    return True, ""


def shubhali_faollik(kun=3):
    with db() as c:
        return c.execute("""
            SELECT k.user_id, u.login, u.ism, u.telefon, k.sana, COUNT(*) n
            FROM korishlar k LEFT JOIN users u ON u.id=k.user_id
            WHERE k.sana >= date('now', ?)
            GROUP BY k.user_id, k.sana HAVING n >= ?
            ORDER BY n DESC""", (f"-{kun} day", cfg.SHUBHA_CHEGARA)).fetchall()


def yuborilgan_yoz(uid, tg_id, video_id, msg_id, delete_at):
    with db() as c:
        c.execute("""INSERT INTO yuborilgan (user_id,tg_id,video_id,msg_id,delete_at)
                     VALUES (?,?,?,?,?)""", (uid, tg_id, video_id, msg_id, delete_at))


def ochirish_navbati():
    with db() as c:
        return c.execute("SELECT * FROM yuborilgan WHERE ochirilgan=0 AND delete_at<=?",
                         (hozir(),)).fetchall()


def ochirildi(yid):
    with db() as c:
        c.execute("UPDATE yuborilgan SET ochirilgan=1 WHERE id=?", (yid,))


# =============================================================================
#  STATISTIKA
# =============================================================================

def stat():
    with db() as c:
        q = lambda s, p=(): c.execute(s, p).fetchone()[0]
        return {
            "userlar": q("SELECT COUNT(*) FROM users WHERE rol='oquvchi'"),
            "bugun_yangi": q("SELECT COUNT(*) FROM users WHERE date(created_at)=?", (bugun(),)),
            "mavzular": q("SELECT COUNT(*) FROM mavzular"),
            "videolar": q("SELECT COUNT(*) FROM videolar"),
            "kutmoqda": q("SELECT COUNT(*) FROM buyurtmalar WHERE holat='kutmoqda'"),
            "sotuvlar": q("SELECT COUNT(*) FROM buyurtmalar WHERE holat='tasdiqlangan'"),
            "daromad": q("SELECT COALESCE(SUM(narx),0) FROM buyurtmalar WHERE holat='tasdiqlangan'"),
            "bugun_daromad": q("""SELECT COALESCE(SUM(narx),0) FROM buyurtmalar
                                  WHERE holat='tasdiqlangan' AND date(korilgan_at)=?""", (bugun(),)),
            "bugun_korish": q("SELECT COUNT(*) FROM korishlar WHERE sana=?", (bugun(),)),
            "faol_kirish": q("SELECT COUNT(*) FROM kirish"),
        }


# =============================================================================
#  BANNERLAR (reklama)
# =============================================================================

def banner_qosh(rasm, havola, tartib=0):
    with db() as c:
        cur = c.execute("""INSERT INTO bannerlar (rasm,havola,tartib,created_at)
                           VALUES (?,?,?,?)""", (rasm, havola, tartib, hozir()))
        return cur.lastrowid


def bannerlar(faqat_faol=False):
    with db() as c:
        q = "SELECT * FROM bannerlar"
        if faqat_faol:
            q += " WHERE faol=1"
        q += " ORDER BY tartib, id"
        return c.execute(q).fetchall()


def banner_ol(bid):
    with db() as c:
        return c.execute("SELECT * FROM bannerlar WHERE id=?", (bid,)).fetchone()


def banner_yangila(bid, **f):
    if not f:
        return
    sets = ", ".join(f"{k}=?" for k in f)
    with db() as c:
        c.execute(f"UPDATE bannerlar SET {sets} WHERE id=?", (*f.values(), bid))


def banner_ochir(bid):
    with db() as c:
        c.execute("DELETE FROM bannerlar WHERE id=?", (bid,))


def top_mavzular(limit=10):
    with db() as c:
        return c.execute("""
            SELECT m.nom, COUNT(b.id) sotuv, COALESCE(SUM(b.narx),0) daromad
            FROM mavzular m LEFT JOIN buyurtmalar b
              ON b.mavzu_id=m.id AND b.holat='tasdiqlangan'
            GROUP BY m.id ORDER BY sotuv DESC, m.id LIMIT ?""", (limit,)).fetchall()
