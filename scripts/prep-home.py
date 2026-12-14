"""Builds the web images for the home page and the NAVI page.

Run from the site folder:  python scripts/prep-home.py
Needs Pillow, and pypdf for the images taken out of the NAVI pitch deck (pip install pypdf).
To change your photo, point PORTRAIT at another file and run it again.
"""
from pathlib import Path
from PIL import Image, ImageOps

DL = Path.home() / "Downloads"
SITE = Path(__file__).resolve().parent.parent
HOME = SITE / "public" / "media" / "home"
NAVI = SITE / "public" / "media" / "navi"

PORTRAIT = DL / "Downloads" / "micheal-photo" / "IMG_9728.PNG"
PITCH = DL / "NAVIXX" / "NAVI PITCH.pdf"
SRC = DL / "NAVIXX" / "edit" / "src"
CONTENT = DL / "Downloads" / "navi-workflow-content-pitch"
# Final design: frames from the render-farm film (Dec 2026)
FARM = DL / "NAVIXX" / "blender" / "renders" / "preview_stills" / "SH10_handle_orbit" / "SH10_handle_orbit_f2046.png"
# The printed handle with the electronics fitted
PROTO = DL / "WhatsApp Unknown 2026-11-26 at 17.16.04"

# name: (source file, longest side in px)
FILES = {
    HOME / "portrait.webp": (PORTRAIT, 1600),
    HOME / "lswug.webp": (DL / "Downloads" / "micheal-photo" / "lswug-event.jpg", 1080),
    NAVI / "first-sketch.webp": (CONTENT / "initial-sketch2.jpg", 1200),
    NAVI / "print-too-big.webp": (SRC / "too_big.jpg", 1200),
    NAVI / "print-right-size.webp": (SRC / "right_size.jpg", 1200),
    NAVI / "slicer.webp": (SRC / "slicer.jpg", 1200),
    NAVI / "research-indoor.webp": (SRC / "res09.jpg", 1400),
    NAVI / "final-box.webp": (FARM / "renders_JOB-F3DF465D" / "frame_0161.png", 1600),
    NAVI / "detect.webp": (FARM / "renders_JOB-E40D8B7A" / "frame_0931.png", 1600),
    NAVI / "final-handle.webp": (FARM / "renders_JOB-C4641E01" / "frame_2031.png", 1600),
    NAVI / "roller-tip.webp": (FARM / "renders_JOB-BA9B5788" / "frame_2545.png", 1600),
    NAVI / "glow.webp": (FARM / "renders_JOB-BA9B5788" / "frame_2753.png", 1600),
    NAVI / "prototype-electronics.webp": (PROTO / "WhatsApp Image 2026-11-26 at 16.25.22.jpeg", 1400),
    NAVI / "prototype-electronics-2.webp": (PROTO / "WhatsApp Image 2026-11-26 at 16.25.53.jpeg", 1400),
}

# Images inside the pitch deck: (page number, image name in the PDF) -> output
PDF_IMAGES = {
    (3, "X14"): NAVI / "research-outdoor.webp",
    (8, "X14"): NAVI / "esp32-cam.webp",
    (8, "X17"): NAVI / "ultrasonic.webp",
    (10, "X14"): NAVI / "testing-lab.webp",
    (10, "X15"): NAVI / "app-stairs.webp",
    (17, "X8"): NAVI / "handle-drawing.webp",
    (20, "X8"): NAVI / "tip-drawing.webp",
    (22, "X13"): NAVI / "strength-stress.webp",
    (22, "X17"): NAVI / "strength-fos.webp",
    (23, "X4"): NAVI / "heat-vents.webp",
}


def save(im, dest, size):
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((size, size), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "WEBP", quality=82, method=6)
    print(f"{dest.relative_to(SITE)}: {im.width}x{im.height}, {dest.stat().st_size // 1024} KB")


def main():
    for dest, (src, size) in FILES.items():
        save(Image.open(src), dest, size)

    import pypdf

    reader = pypdf.PdfReader(PITCH)
    for (page, name), dest in PDF_IMAGES.items():
        for img in reader.pages[page - 1].images:
            if Path(img.name).stem == name:
                save(img.image, dest, 1600)
                break
        else:
            print(f"not found: page {page} {name}")


if __name__ == "__main__":
    main()
