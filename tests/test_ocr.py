"""A scanned PDF or a photo of a CV is read, and attached as a PDF.

    python tests/test_ocr.py
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# A throwaway home, so the test never touches the real library of CVs.
_HOME = tempfile.mkdtemp(prefix="sushi-ocr-")
for _key in ("LOCALAPPDATA", "XDG_DATA_HOME", "HOME", "USERPROFILE"):
    os.environ[_key] = _HOME

from PIL import Image, ImageDraw, ImageFont          # noqa: E402

from sushi import cv                                  # noqa: E402

LINES = ["Maya Thornton", "maya.thornton@example.com   07700 900482",
         "Data Analyst with five years in retail and logistics.",
         "Experience", "Analyst, Northwind Freight, 2022 to 2026",
         "Built weekly demand forecasts in Python and SQL.",
         "Education", "BSc Mathematics, University of Leeds, 2020"]


def page() -> Image.Image:
    im = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 34)
    except OSError:
        font = ImageFont.load_default(34)
    for i, line in enumerate(LINES):
        draw.text((100, 120 + i * 90), line, fill="black", font=font)
    return im


def check(text: str, what: str) -> None:
    for word in ("Maya Thornton", "maya.thornton@example.com", "Northwind",
                 "University of Leeds"):
        assert word.lower() in text.lower(), f"{what}: lost {word!r}\n{text}"
    assert cv.hard_facts(text)["email"] == "maya.thornton@example.com", what
    assert text.index("Experience") < text.index("Education"), what


def test_scans_and_photos() -> None:
    folder = Path(tempfile.mkdtemp(prefix="sushi-ocr-files-"))

    scan = folder / "scan.pdf"
    page().save(scan, "PDF", resolution=150.0)
    check(cv.extract_text(scan), "scanned PDF")

    for name in ("photo.png", "photo.jpg"):
        page().save(folder / name)
        check(cv.extract_text(folder / name), name)

    # A phone photo stored sideways, with the rotation noted beside it.
    turned = page().rotate(90, expand=True)
    exif = turned.getexif()
    exif[0x0112] = 6
    turned.save(folder / "phone.jpg", exif=exif)
    check(cv.extract_text(folder / "phone.jpg"), "rotated photo")

    blank = folder / "blank.png"
    Image.new("RGB", (800, 800), "white").save(blank)
    try:
        cv.extract_text(blank)
    except cv.CVError:
        pass
    else:
        raise AssertionError("a blank picture was accepted as a CV")

    pdf = cv.as_pdf(folder / "photo.jpg", folder / "out")
    assert pdf.name == "photo.pdf" and pdf.stat().st_size > 1000
    assert cv.as_pdf(folder / "photo.jpg", folder / "out") == pdf
    check(cv.extract_text(pdf), "converted photo")

    from sushi import storage
    rid = storage.add_resume(str(folder / "photo.jpg"))
    assert storage.resume(rid).path.lower().endswith("photo.pdf")
    assert storage.add_resume(str(folder / "photo.jpg")) == rid


if __name__ == "__main__":
    test_scans_and_photos()
    print("ok: scans and photos are read, and attached as PDFs")
