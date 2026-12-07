#!/usr/bin/env bash
# Build the study-guide PDFs: Markdown -> standalone HTML (pandoc) -> PDF (headless Chrome).
# Usage: ./build.sh            (build all)
#        ./build.sh 02-claude-code   (build one)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/src"
OUT="$HERE/pdf"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
command -v pandoc >/dev/null || { echo "pandoc not found (brew install pandoc)"; exit 1; }
[ -x "$CHROME" ] || { echo "Chrome not found at $CHROME (set CHROME=...)"; exit 1; }

mkdir -p "$OUT"

if [ $# -gt 0 ]; then names=("$@"); else
  names=()
  for f in "$SRC"/[0-9][0-9]-*.md; do names+=("$(basename "$f" .md)"); done
fi

for name in "${names[@]}"; do
  md="$SRC/$name.md"
  html="$TMP/$name.html"
  pdf="$OUT/$name.pdf"
  echo "==> $name"
  pandoc "$md" \
    --from markdown+fenced_divs+pipe_tables+raw_html \
    --to html5 --standalone --embed-resources \
    --css "$SRC/style.css" \
    --toc --toc-depth=2 \
    --syntax-highlighting=tango \
    --metadata lang=en \
    -o "$html"
  "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="$pdf" "file://$html" 2>/dev/null
  echo "    wrote $pdf"
done
