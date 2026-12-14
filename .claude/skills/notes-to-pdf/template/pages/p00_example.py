"""Example page module: shows every helper. Delete this file before building a real book.

Each page module defines PAGE (the original page number, an int), TITLE, and HTML.
Name real modules p<NN>.py after the original page number (p16.py, p17.py, ...).
"""
from pages import sec, takeaways, table, ul, steps, cols
from svg import D

PAGE = 0
TITLE = "Example: how does a retry loop work?"

# Diagram: a row of boxes with arrows, plus a dashed return arrow under the row.
d = D(560, 120, title="Optional caption")
for i, (label, kind) in enumerate([("Request\n(send call)", "blue"),
                                   ("Check\n(status OK?)", "yellow"),
                                   ("Done\n(return result)", "green")]):
    x = 10 + i * 190
    d.box(x, 15, 160, 54, label, kind, size=11)   # first line is bolded automatically
    if i:
        d.arrow((x - 30, 42), (x, 42))
d.arrow((280, 69), (280, 100), (90, 100), (90, 69), dashed=True, label="retry on failure", lx=185, ly=90)
diagram = d.svg()

HTML = (
    sec(1, "What is it?")
    + ul(["A bullet with <strong>bold</strong> text.", "Another bullet with <code>inline code</code>."])
    + sec(2, "Flow") + diagram
    + sec(3, "Steps")
    + steps(["First step.", "Second step, with sub-bullets:" + ul(["detail a", "detail b"])])
    + cols("Pros", ["fast", "simple"], "Cons", ["can loop forever", "adds latency"])
    + table(["Stage", "Description"], [["Send", "Make the call."], ["Check", "Inspect the status."]])
    + '<div class="note"><strong>Note:</strong> a yellow callout.</div>'
    + takeaways(4, ["Summary point one.", "Summary point two."])
)
