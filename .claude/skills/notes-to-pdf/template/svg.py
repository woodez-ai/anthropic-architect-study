"""Tiny SVG diagram DSL for clean, consistent flow diagrams."""
from html import escape

PALETTE = {
    "blue":   ("#e8f0fe", "#3b6fd4"),
    "purple": ("#efe9fb", "#7a5bc7"),
    "green":  ("#e3f4e8", "#2e8b57"),
    "yellow": ("#fff4cc", "#c99a06"),
    "red":    ("#fde8e6", "#c0392b"),
    "orange": ("#fdeedd", "#d9822b"),
    "teal":   ("#e0f4f4", "#1f8a8a"),
    "gray":   ("#f2f3f5", "#6b7280"),
    "white":  ("#ffffff", "#3b6fd4"),
}
INK = "#1f2a44"
ARROW = "#475569"


class D:
    def __init__(self, w, h, title=None):
        self.w, self.h, self.title = w, h, title
        self.els = []

    # --- primitives -------------------------------------------------------
    def _lines(self, x, y, text, size=12, weight=400, color=INK, anchor="middle", lh=1.25):
        lines = text.split("\n")
        y0 = y - (len(lines) - 1) * size * lh / 2
        spans = []
        for i, line in enumerate(lines):
            w = weight
            if line.startswith("**") and line.endswith("**"):
                line, w = line[2:-2], 700
            spans.append(
                f'<tspan x="{x}" y="{y0 + i * size * lh:.1f}" font-weight="{w}">{escape(line)}</tspan>')
        self.els.append(
            f'<text font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'dominant-baseline="central">{"".join(spans)}</text>')

    def box(self, x, y, w, h, text, kind="blue", size=12, bold_first=True, r=9):
        fill, stroke = PALETTE[kind]
        self.els.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.6"/>')
        if bold_first and "\n" in text and not text.startswith("**"):
            first, rest = text.split("\n", 1)
            text = f"**{first}**\n{rest}"
        elif bold_first and "\n" not in text and not text.startswith("**"):
            text = f"**{text}**"
        self._lines(x + w / 2, y + h / 2, text, size=size)
        return (x, y, w, h)

    def pill(self, x, y, w, h, text, kind="green", size=12):
        return self.box(x, y, w, h, text, kind, size, r=h / 2)

    def diamond(self, cx, cy, w, h, text, kind="yellow", size=12):
        fill, stroke = PALETTE[kind]
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        self.els.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        self._lines(cx, cy, f"**{text}**" if "\n" not in text else text, size=size)

    def group(self, x, y, w, h, label=None, kind="gray", size=12):
        _, stroke = PALETTE[kind]
        self.els.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" '
            f'stroke="{stroke}" stroke-width="1.3" stroke-dasharray="6 4"/>')
        if label:
            self._lines(x + w / 2, y + 14, f"**{label}**", size=size, color=stroke)

    def text(self, x, y, s, size=11, color="#475569", anchor="middle", weight=600):
        self._lines(x, y, s, size=size, color=color, anchor=anchor, weight=weight)

    def arrow(self, *pts, label=None, lx=None, ly=None, dashed=False, color=ARROW, head=True,
              both=False, size=11):
        d = " ".join(f"{px},{py}" for px, py in pts)
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        m_end = ' marker-end="url(#ah)"' if head else ""
        m_start = ' marker-start="url(#ahs)"' if both else ""
        self.els.append(
            f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="1.6"{dash}{m_end}{m_start}/>')
        if label:
            if lx is None:
                (x1, y1), (x2, y2) = pts[0], pts[1]
                lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - 9
            self.text(lx, ly, label, size=size, color="#334155")

    def line(self, *pts, dashed=False, color=ARROW):
        self.arrow(*pts, dashed=dashed, color=color, head=False)

    def raw(self, s):
        self.els.append(s)

    # --- output -----------------------------------------------------------
    def svg(self):
        defs = (
            '<defs>'
            f'<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{ARROW}"/></marker>'
            f'<marker id="ahs" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{ARROW}"/></marker>'
            '</defs>')
        body = "".join(self.els)
        cap = f'<figcaption>{escape(self.title)}</figcaption>' if self.title else ""
        return (f'<figure class="diagram"><svg viewBox="0 0 {self.w} {self.h}" '
                f'xmlns="http://www.w3.org/2000/svg" font-family="-apple-system, Helvetica Neue, Arial, sans-serif">'
                f'{defs}{body}</svg>{cap}</figure>')
