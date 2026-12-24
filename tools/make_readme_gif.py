"""Render the README animation from the app itself, with made-up sample data.

Run from the repository root:  python tools/make_readme_gif.py
Nothing is read from your own Sushi data, no network is used and nothing is
applied to: every screen is drawn off-screen from the records below.
"""
from __future__ import annotations

import io
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# Set before any sushi import: a scratch profile, never the real one.
os.environ["LOCALAPPDATA"] = os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="sushi-gif-")
os.environ["SUSHI_NO_AUTOSCAN"] = "1"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt":
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from PIL import Image  # noqa: E402
from PyQt6.QtCore import QBuffer, QByteArray, QEventLoop, QIODevice  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

OUT = ROOT / "docs" / "media" / "insane-mode.gif"
WIDTH, HEIGHT, GIF_WIDTH = 1280, 800, 960

JOBS = [  # (company, title, location)
    ("Northwind Labs", "Backend Engineer", "Leeds"),
    ("Quillfeather", "Platform Engineer", "London"),
    ("Marlowe Freight", "Data Engineer", "Manchester"),
    ("Tamberline", "Software Engineer, Payments", "Remote (UK)"),
    ("Osprey & Vale", "Infrastructure Engineer", "Bristol"),
]


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)

    from sushi import jobsdb, logos, storage
    logos.fetch = logos.cached_path = lambda *a, **k: None   # lettered tiles
    from sushi.config import Settings
    Settings.llm_enabled = property(lambda self: True)   # none is called
    from sushi.extras import load_autoapply, save_autoapply
    from sushi.models import Experience, Profile, Role
    from sushi.ui import theme
    from sushi.ui.fonts import DISPLAY, load_fonts

    fonts = load_fonts()
    theme.refresh_stylesheet(display=fonts.get("display", DISPLAY),
                             body=fonts.get("body", ""))
    theme.apply_palette(app)
    from sushi.ui.main_window import MainWindow

    def settle(ms: int = 500) -> None:
        end = time.time() + ms / 1000
        while time.time() < end:
            app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 20)

    frames: list[tuple[Image.Image, int]] = []

    def shot(ms: int) -> None:
        settle()
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        window.grab().save(buffer, "PNG")
        image = Image.open(io.BytesIO(bytes(data))).convert("RGB")
        size = (GIF_WIDTH, round(image.height * GIF_WIDTH / image.width))
        frames.append((image.resize(size, Image.LANCZOS), ms))

    storage.set_setting("onboarded", "1")
    window = MainWindow()
    window.resize(WIDTH, HEIGHT)
    window.show()

    window.navigate("Home")
    window.set_status("Add your CV to start.")
    shot(2000)

    profile = Profile(
        full_name="Alex Morgan", email="alex@example.com",
        headline="Software Engineer", skills=["Python", "SQL"],
        experience=[Experience(company="Example Co", title="Engineer", start="2022")],
        target_titles=[title for _, title, _ in JOBS],
        target_locations=["United Kingdom", "Europe"])
    storage.save_profile(profile)
    storage.set_setting("cv_path", "sample-cv.pdf")
    window._profile = storage.load_profile()

    roles = [Role(company=c, title=t, location=where, score=30 - 3 * i,
                  url=f"https://example.com/jobs/{i}",
                  reasons=["Matches your Python and SQL experience"])
             for i, (c, t, where) in enumerate(JOBS)]
    # The pages read from the local job database, so the jobs go in there.
    for i, r in enumerate(roles):
        jobsdb.store_board(
            {"ats": "sample", "token": str(i), "name": r.company},
            [{"url": r.url, "title": r.title, "location": r.location}],
            profile=profile)
    window._load_feed()
    window.navigate("Matches")
    settle(2500)
    window.set_status("5 jobs match your profile. Best first.")
    shot(2600)

    window.navigate("Home")
    shot(1800)

    cfg = load_autoapply()
    cfg.enabled, cfg.daily_cap = True, 10
    save_autoapply(cfg)
    window.refresh_chrome()
    for done in range(4):
        if done:
            role = roles[done - 1]
            app_id = storage.upsert_role(role, status="needs_review")
            storage.set_status(app_id, "needs_review", "filled, waiting for you")
        window._pages["Home"].on_show()
        window.set_status(f"{roles[done].company}: filling the form…")
        shot(1500)

    window.navigate("Insane mode")
    page = window._pages["Insane mode"]
    page._paint_rows([
        {"key": str(i), "company": r.company, "title": r.title, "score": 0,
         "state": "needs_review" if i < 3 else "queued",
         "detail": "Filled, check and send" if i < 3 else "", "url": r.url}
        for i, r in enumerate(roles)])
    window.set_status("Three filled. Check each one before it is sent.")
    settle(300)
    from PyQt6.QtWidgets import QScrollArea
    for area in page.findChildren(QScrollArea):
        area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
    shot(3200)

    images = [f for f, _ in frames]
    images[0].save(OUT, save_all=True, append_images=images[1:], optimize=True,
                   duration=[ms for _, ms in frames], loop=0)
    print(f"wrote {OUT} ({len(images)} frames, {OUT.stat().st_size // 1024} KB)")
    # Leave without waiting on the app's background threads.
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    raise SystemExit(main())
