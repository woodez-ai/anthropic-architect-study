"""Render a PDF to PNGs and contact sheets for visual checking.

Usage (inside a venv with pypdfium2 + pillow):
    python3 -I render_check.py BOOK.pdf OUT_DIR [--pages 3,7,12] [--scale 2]

Writes OUT_DIR/sheet-<n>.png (3x3 thumbnails, page numbers labelled) for the whole PDF,
and OUT_DIR/page-<n>.png at full scale for any pages listed with --pages.
"""
import argparse, pathlib
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("pdf")
ap.add_argument("out")
ap.add_argument("--pages", default="")
ap.add_argument("--scale", type=float, default=2.0)
a = ap.parse_args()

out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)
pdf = pdfium.PdfDocument(a.pdf)
n = len(pdf)
print(f"{n} pages")

zoom = {int(p) for p in a.pages.split(",") if p.strip()}
thumbs = []
for i in range(n):
    if i + 1 in zoom:
        pdf[i].render(scale=a.scale).to_pil().save(out / f"page-{i + 1}.png")
    im = pdf[i].render(scale=0.6).to_pil()
    ImageDraw.Draw(im).text((8, 6), str(i + 1), fill="red")
    thumbs.append(im)

per = 9
for s in range(0, n, per):
    batch = thumbs[s:s + per]
    w, h = batch[0].size
    sheet = Image.new("RGB", (w * 3, h * ((len(batch) + 2) // 3)), "white")
    for j, im in enumerate(batch):
        sheet.paste(im, ((j % 3) * w, (j // 3) * h))
    path = out / f"sheet-{s // per + 1}.png"
    sheet.save(path)
    print(path)
