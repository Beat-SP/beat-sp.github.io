#!/usr/bin/env python3
"""Copy the newest dated stock reports into the site under fixed names.

Usage: python3 -I scripts/update_pages.py SOURCE_FOLDER [SITE_FOLDER]
Every report is checked before anything is written; any failure changes nothing.
"""
import json, os, re, sys
from datetime import datetime
from pathlib import Path

PAGES = {
    "stock-trend-metrics": ("Stock Trend Metrics", 5_000),
    "stock-trend-graph": ("Stock Trend Graph", 200_000),
    "stock-exit-rules": ("Stock Exit Rules", 20_000),
}
# Text that must never reach the public site.
PRIVATE = [r"/Users/", r"[\w.+-]+@[\w-]+\.(?:com|net|org|edu|io)\b", r"CloudStorage",
           r"(?<![\d.])\d{3}-\d{3}-\d{4}(?![\d.])", r"\bgh[pousr]_\w{20,}", r"\bsk-[\w-]{20,}"]
# More blocked words, comma separated, kept out of this public file.
PRIVATE += [re.escape(w.strip()) for w in os.environ.get("BLOCK_WORDS", "").split(",") if w.strip()]
LINKS = [("./#compounding", "Learn"), ("./#goal", "Goal"), ("stock-trend-metrics.html", "Metrics"),
         ("stock-trend-graph.html", "Chart"), ("stock-exit-rules.html", "Signals")]

CREDIT = ('<p class="bsp-credit" style="margin:10px 0 0;padding:0 16px;color:var(--mut);font-size:13px;text-align:center">'
          "Data collected by Claude Agent from stockanalysis.com, Yahoo Finance and company reports.</p>")


def nav(page):
    """The shared menu, styled by nav.css. index.html holds the same markup."""
    links = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == f"{page}.html" else "") + f">{t}</a>"
                    for h, t in LINKS)
    # The signals page has its own sticky ticker list, which must sit below the menu.
    extra = ("<style>@media(min-width:821px){.tabs{top:calc(var(--bsp-h) + 12px)!important;"
             "max-height:calc(100vh - var(--bsp-h) - 24px)!important}}</style>" if page == "stock-exit-rules" else "")
    return ('<link rel="stylesheet" href="nav.css"><script src="analytics.js" defer></script>' + extra
            + '<div class="bsp-space"></div><nav id="bsp-nav" aria-label="Beat-SP"><div>'
            + f'<a class="bsp-logo" href="./">Beat-SP</a><div class="bsp-links">{links}</div></div></nav>')


def newest(src, name):
    pat = re.compile(re.escape(name) + r"-(\d{4}-\d{2}-\d{2}-\d{6})(?:-[A-Z]{2,4})?\.html")
    found = [(m[1], p) for p in src.iterdir() if (m := pat.fullmatch(p.name))]
    if not found:
        raise ValueError(f"{name}: no dated file found")
    return max(found)


def build(name, path):
    title, smallest = PAGES[name]
    html = path.read_text(encoding="utf-8")
    if len(html) < smallest or f"<title>{title}" not in html or not re.search(r"</(html|script)>\s*$", html):
        raise ValueError(f"{name}: {path.name} looks incomplete")
    for p in PRIVATE:
        if re.search(p, html, re.I):
            raise ValueError(f"{name}: {path.name} contains possible private text (pattern {p})")
    if re.match(r"\s*<!doctype", html, re.I):
        html, n = re.subn(r"</head>\s*<body[^>]*>", lambda m: m[0] + nav(name), html, count=1, flags=re.I)
        if n != 1:
            raise ValueError(f"{name}: could not find the page body")
        if name == "stock-exit-rules":
            # Name the data sources at the end of the page header. A changed layout must not stop the daily update.
            html, n = re.subn(r"</header>", lambda m: CREDIT + m[0], html, count=1)
            if n != 1:
                print(f"{name}: WARNING: no page header, so the data credit line was not added")
        return html
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body>'
            + nav(name) + html + "</body></html>\n")


def main():
    src = Path(sys.argv[1])
    site = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent
    status_file = site / "status.json"
    old = json.loads(status_file.read_text()) if status_file.exists() else {}
    status, out = {}, {}
    for name in PAGES:
        stamp, path = newest(src, name)
        if stamp < old.get(name, {}).get("stamp", ""):
            raise ValueError(f"{name}: newest file {stamp} is older than the published one")
        out[name] = build(name, path)
        status[name] = {"date": stamp[:10], "stamp": stamp}
        age = (datetime.now() - datetime.strptime(stamp, "%Y-%m-%d-%H%M%S")).days
        print(f"{name}: {path.name}" + (f"  WARNING: {age} days old" if age > 4 else ""))
    for name, html in out.items():
        (site / f"{name}.html").write_text(html, encoding="utf-8")
    status_file.write_text(json.dumps(status, indent=1) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, IndexError) as e:
        sys.exit(f"STOPPED, nothing changed: {e}")
