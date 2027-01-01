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
    "stock-validation-rules": ("Stock Validation Rules", 20_000),
}
# Text that must never reach the public site.
PRIVATE = [r"/Users/", r"[\w.+-]+@[\w-]+\.(?:com|net|org|edu|io)\b", r"CloudStorage",
           r"(?<![\d.])\d{3}-\d{3}-\d{4}(?![\d.])", r"\bgh[pousr]_\w{20,}", r"\bsk-[\w-]{20,}"]
# More blocked words, comma separated, kept out of this public file.
PRIVATE += [re.escape(w.strip()) for w in os.environ.get("BLOCK_WORDS", "").split(",") if w.strip()]
LINKS = [("./#compounding", "Learn"), ("./#goal", "Goal"), ("stock-trend-metrics.html", "Metrics"),
         ("stock-trend-graph.html", "Chart"), ("stock-validation-rules.html", "Rules")]


ICON = '<link rel="icon" href="icon.svg" type="image/svg+xml">'
# The fonts every page shares. nav.css sets them for the menu and the main page.
FONTS = ("Manrope", "Playfair Display")
FONT_FILES = ("fonts/manrope.woff2", "fonts/playfair-display-500.woff2")


def font_warnings(name, html):
    """A report that stops using a shared font no longer matches the main page."""
    css = re.sub(r"@font-face\s*\{[^}]*\}", "", html)
    return [f"WARNING: {name} no longer uses the site font {f}" for f in FONTS
            if not re.search(r"font[\w-]*\s*:[^;{}]*" + f, css)]


def site_font_warnings(site):
    css = (site / "nav.css").read_text(encoding="utf-8")
    return [f"WARNING: the site font file {f} is missing or not used by nav.css" for f in FONT_FILES
            if f not in css or not (site / f).is_file()]


def nav(page):
    """The shared menu, styled by nav.css. index.html holds the same markup."""
    links = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == f"{page}.html" else "") + f">{t}</a>"
                    for h, t in LINKS)
    # The rules page has its own sticky ticker list, which must sit below the menu.
    extra = ("<style>@media(min-width:821px){.tabs{top:calc(var(--bsp-h) + 12px)!important;"
             "max-height:calc(100vh - var(--bsp-h) - 24px)!important}}</style>" if page == "stock-validation-rules" else "")
    return ('<link rel="stylesheet" href="nav.css"><script src="analytics.js" defer></script>' + extra
            + '<div class="bsp-space"></div><nav id="bsp-nav" aria-label="Beat-SP"><div>'
            + f'<a class="bsp-logo" href="./">Beat-SP</a><div class="bsp-links">{links}</div></div></nav>')


def newest(src, name):
    """The newest report. A "-rev" file is a correction: it wins over the original with the same time."""
    pat = re.compile(re.escape(name) + r"-(\d{4}-\d{2}-\d{2}-\d{6})(?:-[A-Z]{2,4})?(-rev)?\.html")
    found = [(m[1], bool(m[2]), p) for p in src.iterdir() if (m := pat.fullmatch(p.name))]
    if not found:
        raise ValueError(f"{name}: no dated file found")
    stamp, _, path = max(found)
    return stamp, path


def build(name, path):
    title, smallest = PAGES[name]
    html = path.read_text(encoding="utf-8")
    if len(html) < smallest or f"<title>{title}" not in html or not re.search(r"</(html|script)>\s*$", html):
        raise ValueError(f"{name}: {path.name} looks incomplete")
    for p in PRIVATE:
        if re.search(p, html, re.I):
            raise ValueError(f"{name}: {path.name} contains possible private text (pattern {p})")
    if re.match(r"\s*<!doctype", html, re.I):
        html, n = re.subn(r"</head>\s*<body[^>]*>", lambda m: ICON + m[0] + nav(name), html, count=1, flags=re.I)
        if n != 1:
            raise ValueError(f"{name}: could not find the page body")
        return html
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">' + ICON + '</head><body>'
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
        for w in font_warnings(name, out[name]):
            print(w)
    for w in site_font_warnings(site):
        print(w)
    for name, html in out.items():
        (site / f"{name}.html").write_text(html, encoding="utf-8")
    status_file.write_text(json.dumps(status, indent=1) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, IndexError) as e:
        sys.exit(f"STOPPED, nothing changed: {e}")
