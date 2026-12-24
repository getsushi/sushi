"""The Sushi logo: the same image the Sushi app and sushijobs.cc use."""
from __future__ import annotations

import math

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QWidget

from . import theme

LOGO_PATH = __import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "logo.png"
_LOGO_CACHE: dict = {}


def logo_pixmap(px: int):
    """The logo at ``px`` device pixels, smoothly scaled and cached."""
    from PyQt6.QtGui import QPixmap
    px = max(1, int(px))
    pm = _LOGO_CACHE.get(px)
    if pm is None:
        src = QPixmap(str(LOGO_PATH))
        pm = src.scaled(px, px, Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation) if not src.isNull() else src
        _LOGO_CACHE[px] = pm
    return pm


def paint_logo(p: QPainter, x: float, y: float, size: float) -> None:
    """Draw the logo in a ``size`` square."""
    dpr = p.device().devicePixelRatioF() if p.device() else 1.0
    pm = logo_pixmap(round(size * dpr))
    if pm.isNull():
        return
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.drawPixmap(QRectF(x, y, size, size), pm, QRectF(pm.rect()))


def paint_resting_logo(p: QPainter, x: float, y: float, size: float,
                       t: float = 0.0, asleep: bool = True) -> None:
    """The logo leaning back and drifting and, when ``asleep``, snoring.

    Insane mode's claim is that it works while you do not. ``t`` is the host
    panel's animation clock, so the bob stays in step with the sky behind it.
    """
    s = float(size)
    bob = math.sin(t * 0.8) * s * 0.028

    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    # Rotated about its own centre, so the lean stays inside its box.
    p.translate(x + s / 2, y + s / 2 + bob)
    p.rotate(-12 + math.sin(t * 0.37) * 2.2)
    paint_logo(p, -s / 2, -s / 2, s)
    p.restore()

    if not asleep:
        return

    # Three z's on a staggered loop, fading in and then out as they rise.
    for i in range(3):
        phase = (t * 0.17 + i / 3) % 1.0
        glyph = theme.body_font(max(8, int(s * (0.15 + phase * 0.11))), 700)
        glyph.setItalic(True)
        p.setFont(glyph)
        colour = QColor(theme.SKY_INK)
        colour.setAlpha(int(215 * (1 - phase) * min(1.0, phase * 5)))
        p.setPen(colour)
        p.drawText(QRectF(x + s * (0.90 + phase * 0.34),
                          y + s * (0.10 - phase * 0.50) + bob,
                          s * 0.45, s * 0.45),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, "z")


def app_icon():
    """The window and taskbar icon."""
    from PyQt6.QtGui import QIcon
    ico = LOGO_PATH.with_suffix(".ico")
    return QIcon(str(ico if ico.exists() else LOGO_PATH))


class SushiMark(QWidget):
    """The logo as a widget. ``size`` is its full width in logical pixels."""

    def __init__(self, size: int = 18, on_dark: bool = False) -> None:
        super().__init__()
        self._size = size
        # Kept for call-site compatibility. Salmon and cream both read on the
        # starfield as they are; inverting would make it another character.
        self._on_dark = on_dark
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent;")

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        paint_logo(p, 0, 0, float(self._size))
        p.end()
