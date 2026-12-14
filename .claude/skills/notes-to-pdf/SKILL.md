---
name: notes-to-pdf
description: Turn a folder of photographed or scanned note pages (JPG/PNG, e.g. study-guides/study-guide-page-images/partN) into one polished, easy-to-read PDF with the diagrams redrawn as clean vector SVG, a cover with author credit, a table of contents and one chapter per question. Use when the user asks to make a PDF from note/page images, or to "do the same as Part 2" for new image files.
---

# Notes images → pretty PDF

Turns photographed note pages into a typeset PDF. The pipeline:
- Python page modules write HTML with inline SVG diagrams (made with the `svg.py` DSL).
- `style.css` sets the layout.
- Headless Chrome prints the HTML to PDF.

The reference build is `study-guides/private/agentic-part2/` (local only). Its `pages/p16.py`–`p34.py` are worked examples of every layout. Read two or three of them before writing new pages.

## 0. Ask first (AskUserQuestion), unless already answered
1. **Privacy.** Are the notes someone else's work? The repo is **public**.
   - Default (recommended): private copy in `study-guides/private/<name>/`, never committed, credit page included, uploaded to Drive.
2. **Diagrams.** Redraw them cleanly as SVG (recommended), or embed cropped photos.
3. **Text.** Faithful with typos fixed (recommended), or allowed to expand and clarify.

Also confirm the title, the part number and the author credit, as shown on the first image.

## 1. Set up
```bash
R=$(git rev-parse --show-toplevel); SK=$R/.claude/skills/notes-to-pdf
OUT=$R/study-guides/private/<name>          # e.g. agentic-part3
mkdir -p $OUT && cp -R $SK/template/. $OUT/
```
- Check that `.git/info/exclude` lists `study-guides/private/` and `study-guides/study-guide-page-images/`. Add either one if it's missing. `git status --short` must not show the new files.
- Edit `$OUT/book.json`: output file name, kicker, title, subtitle, tags, credit.
- Delete `$OUT/pages/p00_example.py` once you have read it.

## 2. Transcribe, one page module per original page
- List the images in order. Read each one with the Read tool, and zoom in on dense areas if needed.
- Write `pages/p<NN>.py`, named after the **original page number** printed on the note. Each module defines:
  - `PAGE` (int)
  - `TITLE` (the question)
  - `HTML`
- Build `HTML` from the helpers in `pages/__init__.py`:

  | Helper | Produces |
  |---|---|
  | `sec(n, title)` | numbered section heading |
  | `ul([...])` | bullets |
  | `steps([...])` | numbered circles; nested `ul` inside a step is fine |
  | `cols(lt, li, rt, ri)` | two-column comparison |
  | `table(headers, rows)` | table |
  | `takeaways(n, items)` | green summary box |

- Raw HTML is allowed:
  - `<div class="cols"><div>…</div><div>…</div></div>` for side-by-side sections.
  - `<div class="note">` for a yellow callout.
  - `<pre>` for code or JSON.
  - `<sub>` for subscripts.
  - `.side` for a figure next to text.
- Diagrams use `D(w, h, title=None)` from `svg.py`:
  - Shapes: `box`, `pill`, `diamond`, `group` (dashed container), `text`.
  - Connectors: `arrow(*pts, label=, dashed=)` and `line`.
  - Colours: blue, purple, green, yellow, red, orange, teal, gray, white.
  - Use `\n` for line breaks inside a box; its first line is bolded.
  - Keep box text short and widen boxes rather than letting text overflow.
  - Match the original's layout: same boxes, same arrows, same loop-backs.
- Faithfulness rules (when "faithful" is chosen):
  - Keep the author's wording and fix only typos.
  - Don't add sections, diagrams or facts the original lacks.
  - Keep the author's errors (e.g. a table total that doesn't add up), and tell the user about them at the end.
  - If text is cut off or illegible, fill the gap minimally and report each fill-in.
- With many pages, write them in batches and build after each batch, so errors surface early.

## 3. Build
```bash
cd $OUT && python3 -I build.py      # needs Google Chrome in /Applications
```

## 4. Verify visually (required before calling it done)
Use a venv in the scratchpad; never pip-install outside a venv.
```bash
python3 -m venv $SCRATCH/venv && source $SCRATCH/venv/bin/activate && pip install -q pypdfium2 pillow
python3 -I $SK/scripts/render_check.py $OUT/<output>.pdf $SCRATCH/check --pages 3,10
```
- Read every `sheet-*.png`, and the zoomed `page-*.png` for pages with diagrams.
- Look for:
  - text overflowing boxes
  - overlapping arrows
  - broken tables
  - stray numbering
  - pages split badly
- Fix the page module or the CSS, rebuild, and re-check.
- Whitespace at the end of a chapter (from `break-inside: avoid`) is acceptable.

## 5. Deliver
- Upload to the Google Drive folder "Anthropic Study" (id in memory: `study-guide-pdfs-drive-sync`).
  - Use `mcp__claude_ai_Google_Drive__create_file` with the file reference `sha256:<hash>:<abs path>`.
  - If a file with the same name is already there, ask before replacing it.
- Append an entry to `working-hard.md`. Never commit it.
- **Do not commit** the PDF, the page modules or the images.
- Report to the user:
  - the local path and the Drive link
  - page and chapter counts
  - any fill-ins, and any errors in the original that were kept on purpose
