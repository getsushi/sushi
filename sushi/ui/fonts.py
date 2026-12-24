"""Bundled fonts.

Titles are set in **Bricolage Grotesque** (SIL OFL), the display face of the
Sushi app. Body text uses Inter where it is installed, else the platform's own
sans.

Never raises: a missing folder or an unreadable file is a cosmetic difference,
not a reason to fail startup.
"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QFontDatabase

_ASSETS = Path(__file__).resolve().parent.parent / "assets" / "fonts"

#: What the stylesheet asks for when nothing is bundled.
DISPLAY = "Bricolage Grotesque"


def load_fonts() -> dict[str, str]:
    """Register every face we ship; return {role: family actually loaded}."""
    loaded: dict[str, str] = {}
    try:
        if not _ASSETS.is_dir():
            return loaded
        for path in sorted(_ASSETS.iterdir()):
            if path.suffix.lower() not in (".ttf", ".otf"):
                continue
            fid = QFontDatabase.addApplicationFont(str(path))
            families = QFontDatabase.applicationFontFamilies(fid) if fid != -1 else []
            for fam in families:
                if fam.startswith("Bricolage"):
                    loaded["display"] = fam
    except OSError:
        return loaded
    return loaded
