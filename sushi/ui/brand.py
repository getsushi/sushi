"""The Sushi logo: drawn in code, for the window, the sidebar and loading."""
from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget

from . import theme

#: The app's logo: a roll on the move under a magnifier. Drawn, not scaled from
#: a bitmap, so it is as sharp at 18px as at 1024. ``tools/make_logo.py`` renders
#: the PNG and ICO files from this same drawing.
LOGO_PATH = __import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "logo.png"

LOGO_NAVY = "#15213B"
LOGO_SALMON = "#FF6A2B"
LOGO_CREAM = "#FFF4EC"

#: Below this many device pixels the speed lines are dropped and the roll is
#: drawn larger and heavier, so the mark stays readable.
_SMALL = 40


def paint_logo(p: QPainter, x: float, y: float, size: float,
               t: float | None = None) -> None:
    """Draw the logo in a ``size`` square.

    ``t`` (0..1) sets the speed lines moving, for loading screens.
    """
    dpr = p.device().devicePixelRatioF() if p.device() else 1.0
    small = size * dpr < _SMALL
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.translate(x, y)
    p.scale(size / 512.0, size / 512.0)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(LOGO_NAVY))
    p.drawRoundedRect(QRectF(0, 0, 512, 512), 116, 116)

    if small:
        p.translate(256, 256)
        p.scale(1.22, 1.22)
        p.translate(-286, -258)
    width = 34.0 if small else 26.0

    def stroke(colour: str, w: float) -> None:
        pen = QPen(QColor(colour))
        pen.setWidthF(w)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)

    if not small:
        stroke(LOGO_CREAM, 24)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i, (x0, x1, yy) in enumerate(((66, 148, 210), (48, 140, 266), (82, 148, 322))):
            shift = 0.0 if t is None else 16.0 * math.sin((t + i / 3) * 2 * math.pi)
            p.drawLine(QPointF(x0 + shift, yy), QPointF(x1 + shift * 0.4, yy))

    # The roll: a drum seen slightly from above.
    top = QRectF(180, 112, 236, 132)
    drum = QPainterPath()
    drum.moveTo(top.left(), top.center().y())
    drum.lineTo(top.left(), 324)
    drum.cubicTo(top.left(), 410, top.right(), 410, top.right(), 324)
    drum.lineTo(top.right(), top.center().y())
    stroke(LOGO_CREAM, width)
    p.setBrush(QColor(LOGO_NAVY))
    p.drawPath(drum)
    p.drawEllipse(top)

    filling = top.adjusted(34, 23, -34, -23)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(LOGO_SALMON))
    p.drawEllipse(filling)
    clip = QPainterPath()
    clip.addEllipse(filling)
    p.save()
    p.setClipPath(clip)
    slash = QPainterPath()
    slash.moveTo(258, 236)
    slash.cubicTo(292, 196, 308, 160, 352, 126)
    stroke(LOGO_CREAM, 17 if not small else 22)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(slash)
    p.restore()

    # The magnifier, with a navy gap so it reads as sitting in front.
    lens = QPointF(372, 334)
    for colour, extra in ((LOGO_NAVY, 30.0), (LOGO_CREAM, 0.0)):
        stroke(colour, width + 2 + extra)
        p.drawLine(QPointF(420, 382), QPointF(456, 418))
        p.setBrush(QColor(LOGO_NAVY))
        p.drawEllipse(lens, 62, 62)
    p.restore()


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
    # The tile is the same navy as the sky, so it needs an edge of its own.
    edge = QColor(LOGO_CREAM)
    edge.setAlpha(70)
    p.setPen(QPen(edge, max(1.0, s * 0.014)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    corner = s * 116 / 512
    p.drawRoundedRect(QRectF(-s / 2, -s / 2, s, s), corner, corner)
    p.restore()

    if not asleep:
        return

    # Three z's on a staggered loop, fading in and then out as they rise.
    for i in range(3):
        phase = (t * 0.17 + i / 3) % 1.0
        glyph = theme.body_font(max(8, int(s * (0.15 + phase * 0.11))), 700)
        glyph.setItalic(True)
        p.setFont(glyph)
        colour = QColor(LOGO_CREAM)
        colour.setAlpha(int(215 * (1 - phase) * min(1.0, phase * 5)))
        p.setPen(colour)
        p.drawText(QRectF(x + s * (0.90 + phase * 0.34),
                          y + s * (0.10 - phase * 0.50) + bob,
                          s * 0.45, s * 0.45),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, "z")


def logo_pixmap(px: int):
    """The logo at ``px`` device pixels, on a transparent ground."""
    from PyQt6.QtGui import QPixmap
    px = max(1, int(px))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    paint_logo(p, 0, 0, float(px))
    p.end()
    return pm


def app_icon():
    """The window and taskbar icon."""
    from PyQt6.QtGui import QIcon
    icon = QIcon()
    for px in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(logo_pixmap(px))
    return icon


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
