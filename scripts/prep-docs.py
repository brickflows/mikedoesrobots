"""Puts the CV and the portfolio on the site in a form that loads fast.

Run from the site folder:  python scripts/prep-docs.py [cv] [portfolio]   (both if neither is named)
Needs Pillow, pypdf and pypdfium2 (pip install pypdf pypdfium2).

CV
  - copies CV_SOURCE to public/portfolio/Micheal_Adediran_CV.pdf (and to the old
    _CV_NG.pdf name, so links already sent out open the new CV too)
  - renders page 1 to public/media/cv-ng/p01.webp for the /cv-ng/ page
  - prints the PDF's link boxes as percentages, for the `links` list in cv-ng.astro

Portfolio
  - writes a light copy, public/portfolio/Micheal_Adediran_Portfolio_web.pdf: every
    picture shrunk to what an A4 page needs and saved as JPEG; text and links untouched
  - writes 1000 px page previews to public/media/portfolio/sm/ for phones
"""
import io
import shutil
import zlib
from pathlib import Path

import pypdf
import pypdfium2 as pdfium
from PIL import Image

SITE = Path(__file__).resolve().parent.parent
DL = Path.home() / "Downloads"

CV_SOURCE = SITE / "cv" / "Micheal_Adediran_CV_Automotive.pdf"  # made by cv/build.py
CV_OUT = SITE / "public" / "portfolio" / "Micheal_Adediran_CV.pdf"
CV_OLD_NAME = SITE / "public" / "portfolio" / "Micheal_Adediran_CV_NG.pdf"
CV_IMAGE = SITE / "public" / "media" / "cv-ng" / "p01.webp"

PORTFOLIO = SITE / "public" / "portfolio" / "Micheal_Adediran_Portfolio.pdf"
PORTFOLIO_WEB = SITE / "public" / "portfolio" / "Micheal_Adediran_Portfolio_web.pdf"
PREVIEWS = SITE / "public" / "media" / "portfolio"

MAX_SIDE = 1400  # px; sharp on a laptop screen, the full file is there for print
JPEG_QUALITY = 72


def kb(path):
    return f"{path.stat().st_size / 1024:,.0f} KB"


def do_cv():
    shutil.copyfile(CV_SOURCE, CV_OUT)
    shutil.copyfile(CV_SOURCE, CV_OLD_NAME)
    print(f"CV: {CV_OUT.name} {kb(CV_OUT)}")

    page = pdfium.PdfDocument(str(CV_OUT))[0]
    width_pt, height_pt = page.get_size()
    img = page.render(scale=2000 / width_pt).to_pil().convert("RGB")
    img.save(CV_IMAGE, "WEBP", quality=82, method=6)
    print(f"CV image: {img.width}x{img.height} {kb(CV_IMAGE)}")

    reader = pypdf.PdfReader(str(CV_OUT))
    pg = reader.pages[0]
    w, h = float(pg.mediabox.width), float(pg.mediabox.height)
    print("CV links for cv-ng.astro:")
    for annot in pg.get("/Annots") or []:
        a = annot.get_object()
        uri = (a.get("/A") or {}).get("/URI")
        if not uri:
            continue
        r = [float(v) for v in a["/Rect"]]
        x0, x1 = sorted((r[0], r[2]))
        y0, y1 = sorted((r[1], r[3]))
        print(
            f"  {{ href: '{uri}', x: {x0 / w * 100:.2f}, y: {(h - y1) / h * 100:.2f}, "
            f"w: {(x1 - x0) / w * 100:.2f}, h: {(y1 - y0) / h * 100:.2f} }},"
        )


def channels(obj):
    cs = obj.get("/ColorSpace")
    cs = cs.get_object() if hasattr(cs, "get_object") else cs
    if cs == "/DeviceGray":
        return 1
    if cs == "/DeviceRGB":
        return 3
    if isinstance(cs, list) and cs and cs[0] == "/ICCBased":
        return int(cs[1].get_object().get("/N", 0))
    return 0  # CMYK, indexed and the rest: left alone


def decode(obj):
    """The picture in an image object as a PIL image, or None if it is a kind we leave alone."""
    if obj.get("/ImageMask") or "/Decode" in obj or "/Mask" in obj:
        return None
    filt = obj.get("/Filter")
    filt = filt[0] if isinstance(filt, list) and len(filt) == 1 else filt
    n = channels(obj)
    if filt == "/DCTDecode" and n in (1, 3):
        return Image.open(io.BytesIO(obj._data))
    if filt == "/FlateDecode" and n in (1, 3) and obj.get("/BitsPerComponent") == 8:
        size = (int(obj["/Width"]), int(obj["/Height"]))
        return Image.frombytes("L" if n == 1 else "RGB", size, obj.get_data())
    return None


def shrink_images(writer):
    """Every image in the file, wherever it sits (pages, nested forms, soft masks),
    is brought down to MAX_SIDE. Colour goes to JPEG; grey masks stay lossless."""
    for obj in writer._objects:
        if not isinstance(obj, pypdf.generic.StreamObject) or obj.get("/Subtype") != "/Image":
            continue
        try:
            pil = decode(obj)
        except Exception:
            pil = None
        if pil is None:
            continue
        is_colour = pil.mode != "L"
        if max(pil.size) <= MAX_SIDE and (len(obj._data) < 150_000 or not is_colour):
            continue
        pil.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        for key in ("/DecodeParms", "/Interpolate"):
            obj.pop(key, None)
        if is_colour:
            buf = io.BytesIO()
            pil.convert("RGB").save(buf, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
            obj._data = buf.getvalue()
            obj[pypdf.generic.NameObject("/Filter")] = pypdf.generic.NameObject("/DCTDecode")
        else:
            obj._data = zlib.compress(pil.tobytes(), 9)
            obj[pypdf.generic.NameObject("/Filter")] = pypdf.generic.NameObject("/FlateDecode")
        if hasattr(obj, "decoded_self"):
            obj.decoded_self = None  # forget the old decoded bytes
        obj[pypdf.generic.NameObject("/Width")] = pypdf.generic.NumberObject(pil.width)
        obj[pypdf.generic.NameObject("/Height")] = pypdf.generic.NumberObject(pil.height)
        obj[pypdf.generic.NameObject("/BitsPerComponent")] = pypdf.generic.NumberObject(8)


def do_portfolio():
    # two 8000 px renders in the portfolio unpack to more than pypdf's default limit
    pypdf.overwrite_configuration(zlib_maximum_output_length=1_000_000_000)
    writer = pypdf.PdfWriter(clone_from=str(PORTFOLIO))
    shrink_images(writer)
    writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
    for page in writer.pages:
        page.compress_content_streams()
    with open(PORTFOLIO_WEB, "wb") as f:
        writer.write(f)
    print(f"Portfolio: {kb(PORTFOLIO)} -> {PORTFOLIO_WEB.name} {kb(PORTFOLIO_WEB)}")

    small = PREVIEWS / "sm"
    small.mkdir(parents=True, exist_ok=True)
    for src in sorted(PREVIEWS.glob("p*.webp")):
        im = Image.open(src)
        im.thumbnail((1000, 1000), Image.LANCZOS)
        im.save(small / src.name, "WEBP", quality=80, method=6)
    total = sum(p.stat().st_size for p in small.glob("*.webp"))
    print(f"Phone previews: {len(list(small.glob('*.webp')))} pages, {total / 1024:,.0f} KB in all")


if __name__ == "__main__":
    import sys

    jobs = sys.argv[1:] or ["cv", "portfolio"]
    if "cv" in jobs:
        do_cv()
    if "portfolio" in jobs:
        do_portfolio()
