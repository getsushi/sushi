"""Read text out of pictures: scanned PDF pages, and CVs saved as images.

Runs on this computer (RapidOCR, with its models inside the package), so a CV
is never sent anywhere to be read. Everything heavy is imported on first use:
most CVs have real text in them and never come here.
"""
from __future__ import annotations

import threading
from pathlib import Path

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}
#: A CV is a few pages. This stops a 200-page scan holding the app for minutes.
MAX_PAGES = 8
#: Points are 1/72 inch; this renders at 110 dpi. Bigger is not better: from
#: 150 dpi up, the recogniser starts running large words together
#: ("MayaThornton"), while 9pt text still reads exactly at this size.
_SCALE = 110 / 72
#: The same limit for photos: about an A4 page at that resolution.
_LONG_SIDE = 1400

_engine = None
_lock = threading.Lock()


class OCRError(RuntimeError):
    pass


def _get_engine():
    global _engine
    if _engine is None:
        try:
            from rapidocr import RapidOCR
        except ImportError as e:
            raise OCRError("This is a scan, and the OCR package is not installed. "
                           "Run: pip install rapidocr onnxruntime") from e
        _engine = RapidOCR(params={"Global.log_level": "error"})
    return _engine


def _in_reading_order(boxes, texts) -> str:
    """Join the pieces OCR found into lines, top to bottom, left to right."""
    pieces = []
    for box, text in zip(boxes, texts):
        ys = [float(pt[1]) for pt in box]
        pieces.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys),
                       min(float(pt[0]) for pt in box), text))
    pieces.sort()
    lines: list[list] = []
    last_y = last_h = 0.0
    for y, height, x, text in pieces:
        if lines and abs(y - last_y) <= max(height, last_h) * 0.5:
            lines[-1].append((x, text))
        else:
            lines.append([(x, text)])
            last_y, last_h = y, height
    return "\n".join(" ".join(t for _, t in sorted(line)) for line in lines)


def read_picture(picture) -> str:
    """The text in one PIL image."""
    import numpy as np

    if max(picture.size) > _LONG_SIDE:
        picture = picture.copy()
        picture.thumbnail((_LONG_SIDE, _LONG_SIDE))
    # OpenCV order (blue, green, red), which is what the models were fed.
    pixels = np.asarray(picture.convert("RGB"))[:, :, ::-1].copy()
    with _lock:                       # one engine, and reads run on threads
        found = _get_engine()(pixels)
    if found is None or found.boxes is None:
        return ""
    return _in_reading_order(found.boxes, found.txts)


def open_image(path: str | Path):
    """A photo the right way up: phones record rotation beside the pixels."""
    from PIL import Image, ImageOps

    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):        # see-through reads as black
            im = im.convert("RGBA")
            paper = Image.new("RGBA", im.size, "white")
            im = Image.alpha_composite(paper, im)
        return im.convert("RGB")


def read_image(path: str | Path) -> str:
    return read_picture(open_image(path))


def read_pdf_pages(path: str | Path, pages: list[int]) -> dict[int, str]:
    """OCR the given pages (counted from 0) of a PDF."""
    import pypdfium2

    out: dict[int, str] = {}
    doc = pypdfium2.PdfDocument(str(path))
    try:
        for n in pages[:MAX_PAGES]:
            if n >= len(doc):
                continue
            out[n] = read_picture(doc[n].render(scale=_SCALE).to_pil())
    finally:
        doc.close()
    return out
