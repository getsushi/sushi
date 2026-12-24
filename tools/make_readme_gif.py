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
#: How far Insane mode is scrolled so its queue fills the frame.
QUEUE_SCROLL = 560

# Invented employers and jobs; none of them exists.
COMPANIES = [
    "Northwind Labs", "Quillfeather", "Marlowe Freight", "Tamberline",
    "Osprey & Vale", "Copperfield Health", "Lanternfish", "Harbourline",
    "Bramble & Co", "Kestrel Analytics", "Fernway", "Saltmarsh Studio",
    "Juniper Grid", "Cobalt Orchard", "Ravensgate", "Meridian Loom",
]
TITLES = [
    "Backend Engineer", "Platform Engineer", "Data Engineer",
    "Software Engineer, Payments", "Infrastructure Engineer",
    "Python Developer", "Software Engineer",
]
PLACES = ["London", "Leeds", "Manchester", "Remote (UK)", "Bristol",
          "Edinburgh", "Dublin", "Berlin"]


def job(i: int) -> tuple[str, str, str]:
    title = TITLES[(i * 3) % len(TITLES)]
    # Python in the title scores highest; a few of those keeps the list mixed.
    if title == "Python Developer" and 14 <= i < 72:
        title = TITLES[i % 5]
    return COMPANIES[i % len(COMPANIES)], title, PLACES[(i * 5) % len(PLACES)]


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)

    from sushi import jobsdb, logos, storage
    logos.fetch = logos.cached_path = lambda *a, **k: None   # lettered tiles
    from sushi.config import Settings
    Settings.llm_enabled = property(lambda self: True)   # none is called
    from sushi.extras import load_autoapply, note_applied, save_autoapply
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

    profile = Profile(
        full_name="Alex Morgan", email="alex@example.com",
        headline="Software Engineer", skills=["Python", "SQL", "AWS"],
        experience=[Experience(company="Example Co", title="Software Engineer",
                               start="2022")],
        target_titles=TITLES,
        target_locations=["United Kingdom", "Europe"])
    storage.save_profile(profile)
    storage.set_setting("cv_path", "sample-cv.pdf")
    storage.set_setting("last_scan_at", str(time.time()))
    window._profile = storage.load_profile()
    window._refresh_identity()

    # Open vacancies go in the local job database, which the pages read.
    # One board a job, each found a little earlier than the last, so equal
    # scores do not list one company over and over.
    for i in [*range(72), *range(100, 118)]:
        company, title, where = job(i)
        jobsdb.store_board(
            {"ats": "sample", "token": str(i), "name": company},
            [{"url": f"https://example.com/jobs/{i}", "title": title,
              "location": where}],
            profile=profile, now=time.time() - i * 600)

    # Today's applications: most sent, a few waiting for a check.
    for i in range(100, 118):
        company, title, where = job(i)
        status = "needs_review" if i % 6 == 0 else "submitted"
        app_id = storage.upsert_role(
            Role(company=company, title=title, location=where, score=24,
                 url=f"https://example.com/jobs/{i}"), status=status)
        storage.set_status(app_id, status, "Filled, waiting for you"
                           if status == "needs_review" else "Sent")
    note_applied(15)

    window._load_feed()
    window.apps_changed.emit()
    cfg = load_autoapply()
    cfg.enabled, cfg.daily_cap = True, 25
    save_autoapply(cfg)
    window._autoapply_armed = True      # drawn as armed; no worker runs
    window.refresh_chrome()

    window.navigate("Home")
    window._pages["Home"].on_show()
    window.set_status(f"{job(0)[0]}: filling the form…")
    shot(3000)

    window.navigate("Matches")
    settle(2500)
    window.set_status("Best matches first.")
    shot(3000)

    window.navigate("Insane mode")
    page = window._pages["Insane mode"]
    queue = []
    for i in range(12):
        company, title, _ = job(i)
        state = "needs_review" if i < 3 else "queued"
        queue.append({"key": str(i), "company": company, "title": title,
                      "score": 0, "state": state, "url": "",
                      "detail": "Filled, check and send" if i < 3 else ""})
    page._paint_rows(queue)
    window.set_status("Three filled. Check each one before it is sent.")
    settle(500)
    from PyQt6.QtWidgets import QScrollArea
    for area in page.findChildren(QScrollArea):
        bar = area.verticalScrollBar()
        bar.setValue(min(bar.maximum(), QUEUE_SCROLL))
    shot(3000)

    window.navigate("Applications")
    window.set_status("18 applications today.")
    shot(3000)

    images = [f for f, _ in frames]
    preview = os.environ.get("GIF_FRAMES")
    for n, image in enumerate(images if preview else []):
        image.save(Path(preview) / f"frame{n}.png")
    images[0].save(OUT, save_all=True, append_images=images[1:], optimize=True,
                   duration=[ms for _, ms in frames], loop=0)
    print(f"wrote {OUT} ({len(images)} frames, {OUT.stat().st_size // 1024} KB)")
    # Leave without waiting on the app's background threads.
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    raise SystemExit(main())
