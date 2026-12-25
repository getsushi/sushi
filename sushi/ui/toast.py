"""Toasts: small notices that slide into the bottom-right corner and leave.

For things worth noticing that should not stop anyone working. They sit over
the window (not as separate windows), stack with the newest at the bottom,
wait while the mouse is on them, and can carry one button.
"""
from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import (QEasingCurve, QEvent, QObject, QPoint,
                          QPropertyAnimation, Qt, QTimer)
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                             QLabel, QPushButton, QVBoxLayout, QWidget)

from . import theme

WIDTH = 360
MARGIN = 20
GAP = 10
MOST = 3
SHOW_MS = 6000


class Toast(QFrame):
    def __init__(self, stack: "Toasts", title: str, text: str, action: str,
                 on_action: Callable[[], None] | None) -> None:
        super().__init__(stack.host)
        self._stack = stack
        self.title = title
        self._leaving = False
        self.setObjectName("Toast")
        self.setFixedWidth(WIDTH)
        self.setStyleSheet(
            f"QFrame#Toast{{background:{theme.SURFACE};border:1px solid {theme.LINE_2};"
            f"border-radius:{theme.R_TILE}px;}}"
            "QFrame#Toast QLabel{background:transparent;border:none;}")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(43, 27, 22, 50))
        self.setGraphicsEffect(shadow)

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 13, 10, 13)
        row.setSpacing(10)
        words = QVBoxLayout()
        words.setSpacing(2)
        head = QLabel(title)
        head.setWordWrap(True)
        head.setStyleSheet(f"color:{theme.INK};font-size:{theme.SIZE_SMALL + 1}px;"
                           "font-weight:600;")
        words.addWidget(head)
        if text:
            body = QLabel(text)
            body.setWordWrap(True)
            body.setStyleSheet(f"color:{theme.MUTED};font-size:{theme.SIZE_SMALL}px;")
            words.addWidget(body)
        row.addLayout(words, 1)

        self.action = None
        if action:
            self.action = QPushButton(action)
            self.action.setCursor(Qt.CursorShape.PointingHandCursor)
            self.action.setStyleSheet(
                f"QPushButton{{background:{theme.INK};color:{theme.SURFACE};border:none;"
                f"border-radius:7px;padding:6px 11px;font-size:12px;font-weight:600;}}"
                f"QPushButton:hover{{background:{theme.ACCENT};}}")
            self.action.clicked.connect(lambda: (self.dismiss(), on_action and on_action()))
            row.addWidget(self.action, 0, Qt.AlignmentFlag.AlignVCenter)
        close = QPushButton("✕")
        close.setAccessibleName("Dismiss")
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setFixedSize(22, 22)
        close.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;color:{theme.FAINT};"
            f"font-size:12px;padding:0;}}QPushButton:hover{{color:{theme.INK};}}")
        close.clicked.connect(self.dismiss)
        row.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)

        self._slide = QPropertyAnimation(self, b"pos", self)
        self._slide.setDuration(240)
        self._slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        self._timer.start(SHOW_MS)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()                 # being read, or about to be clicked
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if not self._leaving:
            self._timer.start(SHOW_MS // 2)
        super().leaveEvent(event)

    def move_to(self, end: QPoint) -> None:
        self._slide.stop()
        self._slide.setStartValue(self.pos())
        self._slide.setEndValue(end)
        self._slide.start()

    def dismiss(self) -> None:
        if self._leaving:
            return
        self._leaving = True
        self._timer.stop()
        self._stack.drop(self)
        self.move_to(QPoint(self._stack.host.width() + 10, self.y()))
        self._slide.finished.connect(self.deleteLater)


class Toasts(QObject):
    """The stack of toasts over one window."""

    def __init__(self, host: QWidget) -> None:
        super().__init__(host)
        self.host = host
        self.items: list[Toast] = []
        host.installEventFilter(self)

    def show(self, title: str, text: str = "", action: str = "",
             on_action: Callable[[], None] | None = None) -> Toast:
        # The same notice again replaces itself rather than piling up.
        for old in [t for t in self.items if t.title == title]:
            old.dismiss()
        while len(self.items) >= MOST:
            self.items[0].dismiss()
        toast = Toast(self, title, text, action, on_action)
        self.items.append(toast)
        toast.adjustSize()
        # adjustSize guesses a wrapped label's height; ask at the real width.
        toast.setFixedHeight(toast.layout().totalHeightForWidth(WIDTH))
        # Starts just below its place and rises into it.
        toast.move(self.host.width() - WIDTH - MARGIN, self.host.height())
        toast.show()
        toast.raise_()
        self._arrange()
        return toast

    def drop(self, toast: Toast) -> None:
        if toast in self.items:
            self.items.remove(toast)
            self._arrange()

    def _arrange(self) -> None:
        bottom = self.host.height() - MARGIN - 28       # clear of the status line
        for toast in reversed(self.items):
            bottom -= toast.height()
            toast.move_to(QPoint(self.host.width() - WIDTH - MARGIN, bottom))
            bottom -= GAP

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.host and event.type() == QEvent.Type.Resize:
            self._arrange()
        return False
