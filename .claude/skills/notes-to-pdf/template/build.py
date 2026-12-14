"""Assemble pages/p*.py into one HTML file and print it to PDF with headless Chrome.

Book-level text (cover, credit, output name) comes from book.json next to this file.
Run with:  python3 -I build.py
"""
import importlib, json, pathlib, subprocess, sys
from html import escape

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

cfg = json.loads((HERE / "book.json").read_text())
OUT_PDF = HERE / cfg["output"]
LABEL = cfg.get("chapter_label", "Question")

mods = [importlib.import_module(f"pages.{p.stem}") for p in (HERE / "pages").glob("p*.py")]
chapters = sorted(mods, key=lambda m: int(m.PAGE))

toc = "".join(
    f'<li><span class="toc-n">{m.PAGE}</span><a href="#p{m.PAGE}">{m.TITLE}</a></li>' for m in chapters)

body = "".join(
    f'<section class="chapter" id="p{m.PAGE}">'
    f'<div class="chap-head"><span class="chap-tag">{LABEL} {i + 1} · original page {m.PAGE}</span></div>'
    f'<h1>{m.TITLE}</h1>{m.HTML}</section>'
    for i, m in enumerate(chapters))

credit = ""
if cfg.get("credit_html"):
    credit = (f'<div class="cover-credit"><p>{cfg["credit_html"]}</p>'
              f'<p class="muted">{cfg.get("credit_note", "")}</p></div>')

css = (HERE / "style.css").read_text()
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>{escape(cfg["title"])} — {escape(cfg.get("subtitle", ""))}</title>
<style>{css}</style></head><body>
<section class="cover">
  <div class="cover-band"></div>
  <p class="cover-kicker">{cfg.get("kicker", "")}</p>
  <h1 class="cover-title">{cfg["title"]}</h1>
  <p class="cover-sub">{cfg.get("subtitle", "")}</p>
  <p class="cover-tags">{cfg.get("tags", "")}</p>
  {credit}
</section>
<section class="toc-page"><h1>Contents</h1><ol class="toc">{toc}</ol></section>
{body}
</body></html>"""

html_path = HERE / "book.html"
html_path.write_text(html)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={OUT_PDF}", f"file://{html_path}"],
               check=True, stderr=subprocess.DEVNULL)
print(f"wrote {OUT_PDF} ({len(chapters)} chapters)")
