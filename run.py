"""
Nodir Biologiya — hammasini bitta buyruq bilan ishga tushiradi.

    python3 run.py

Ichida ikkita narsa parallel ishlaydi:
  • Web server (Mini App va API)   — 8000-portda
  • Telegram bot                    — video qabul qilish va yetkazish
"""
import asyncio
import logging
import os
import sys

import uvicorn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend import bot as botmod          # noqa: E402
from backend import config as cfg          # noqa: E402
from backend.api import app                # noqa: E402

log = logging.getLogger("run")


async def main():
    port = int(os.getenv("PORT", "8000"))
    server = uvicorn.Server(uvicorn.Config(
        app, host="0.0.0.0", port=port, log_level="info", access_log=False))

    print(f"""
╔══════════════════════════════════════════════╗
║   🧬  {cfg.BRAND:<38}║
║   {cfg.MUALLIF:<42}║
╠══════════════════════════════════════════════╣
║   Web:      http://0.0.0.0:{port:<18}║
║   Mini App: {(cfg.WEBAPP_URL or 'sozlanmagan'):<33}║
║   Adminlar: {str(sorted(cfg.ADMIN_IDS)):<33}║
╚══════════════════════════════════════════════╝
""")
    if not cfg.WEBAPP_URL:
        log.warning("WEBAPP_URL sozlanmagan — Mini App tugmasi ishlamaydi.")

    await asyncio.gather(server.serve(), botmod.main())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\nTo'xtatildi.")
