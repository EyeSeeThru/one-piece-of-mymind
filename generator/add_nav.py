#!/usr/bin/env python3
"""Inject (or replace) a prev · archive · next nav strip in an issue page. Idempotent.
Usage: python3 add_nav.py issue-2/index.html --prev issue-1/ --next issue-3/

Issue pages live one level below the site root (issue-N/index.html), so every
link is written relative to the issue folder: ../ for the archive, ../issue-M/
for neighbours. The script adds that prefix itself, so --prev/--next accept
"issue-1/", "../issue-1/" or "/issue-1/" alike."""
import re, sys
from pathlib import Path

path = Path(sys.argv[1])
prev = sys.argv[sys.argv.index("--prev") + 1] if "--prev" in sys.argv else ""
nxt = sys.argv[sys.argv.index("--next") + 1] if "--next" in sys.argv else ""

def rel(target: str) -> str:
    """Normalise a sibling issue path to '../issue-M/'."""
    target = target.strip().strip("/").replace("../", "")
    return f"../{target}/" if target else ""

html = path.read_text(encoding="utf-8")
prev, nxt = rel(prev), rel(nxt)

links = ['<a href="../">Archive</a>']
if prev: links.append(f'<a href="{prev}">&larr; Previous</a>')
if nxt: links.append(f'<a href="{nxt}">Next &rarr;</a>')
nav = '<nav class="issuenav">' + " &nbsp;·&nbsp; ".join(links) + "</nav>"
css = ('.issuenav { font-family:"Helvetica Neue",Helvetica,Arial,sans-serif; font-size:11px; letter-spacing:2px; '
       'text-transform:uppercase; color:var(--red-dim); margin:0 0 18px; } '
       '.issuenav a { color:var(--red-deep); text-decoration:none; } .issuenav a:hover { color:var(--red); }')

existing = re.search(r'<nav class="issuenav">.*?</nav>', html, re.S)
if existing:
    if existing.group(0) == nav:
        print(f"nav already correct: {path.name}")
        sys.exit(0)
    html = html.replace(existing.group(0), nav, 1)
    action = "nav replaced"
else:
    html = html.replace('<div class="page">', '<div class="page">\n  ' + nav, 1)
    action = "nav injected"

if ".issuenav {" not in html:
    html = html.replace("</style>", css + "</style>", 1)

path.write_text(html, encoding="utf-8")
print(f"{action}: {path.name} (prev={prev or 'none'}, next={nxt or 'none'})")
