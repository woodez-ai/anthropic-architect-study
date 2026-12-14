def sec(n, title):
    return f'<h2><span class="n">{n}</span>{title}</h2>'


def takeaways(n, items, title="Key Takeaways"):
    lis = "".join(f"<li>{i}</li>" for i in items)
    return f'<div class="takeaways">{sec(n, title)}<ul>{lis}</ul></div>'


def table(headers, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in headers)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>'


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def steps(items):
    return '<ol class="steps">' + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def cols(left_title, left_items, right_title, right_items):
    return (f'<div class="cols"><div class="col"><h3>{left_title}</h3>{ul(left_items)}</div>'
            f'<div class="col alt"><h3>{right_title}</h3>{ul(right_items)}</div></div>')
