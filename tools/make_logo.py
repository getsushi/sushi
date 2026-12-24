"""Render the logo files from the drawing in ``sushi/ui/brand.py``.

Run from the repository root:  python tools/make_logo.py
"""
from __future__ import annotations

import io
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

SIZES = (16, 24, 32, 48, 64, 128, 256)


def png_bytes(px: int) -> bytes:
    from sushi.ui.brand import logo_pixmap

    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    logo_pixmap(px).save(buffer, "PNG")
    return bytes(data)


def write_ico(path: Path) -> None:
    """An ICO holding one PNG per size, which Windows Vista and later read."""
    images = [png_bytes(px) for px in SIZES]
    head = io.BytesIO()
    head.write(struct.pack("<HHH", 0, 1, len(images)))
    offset = 6 + 16 * len(images)
    for px, data in zip(SIZES, images):
        edge = 0 if px >= 256 else px
        head.write(struct.pack("<BBBBHHII", edge, edge, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    path.write_bytes(head.getvalue() + b"".join(images))


def main() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    (ROOT / "sushi" / "data" / "logo.png").write_bytes(png_bytes(512))
    (ROOT / "docs" / "media" / "sushi-logo.png").write_bytes(png_bytes(512))
    write_ico(ROOT / "sushi" / "data" / "logo.ico")
    print("logo files written")


if __name__ == "__main__":
    main()
