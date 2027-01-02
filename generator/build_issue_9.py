#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build 'One Piece of MyMind' Issue 9 — dark gallery, curated themes, no dumps/dupes/placeholders.

Writes issue-9/index.html and issue-8/assets/ inside the repo (the site serves them from there). No PDF, no vault copy.

Inputs (scratch/opom-issue9): eligible.json (the week after tag exclusions and URL dedupe) and media/ (the resolved pictures), and in the repo:
generator/issue9_selection.json (sections, members by object id, how each card is composed, and the cover) and
generator/issue9_intros.json (section intros). Edit per issue: WEEK and the input paths.
Only the week's own saves are placed (EST, 2026-12-26: no earlier-week companions). Uploaded documents and PDFs are
excluded before curation, as are screenshots of pages with no link; an uploaded picture may stay because the picture
itself is the item (EST, 2026-12-26). A video is watched, not read (EST, 2026-12-26): reading stories hold written items
only (articles, pages, posts, documents) and videos (YouTube, Instagram reels) go in their own watching stories; the
builder asserts the split.
Every card is composed to 4:3 first: a plain center crop for near-4:3 pictures, the whole picture on the page's black for
wide, square or portrait ones, and one card for a multi-photo post (a row of two or three, or a 2x2 of four).
Cards never link to access.mymind.com: an item with no source URL renders a title without a link.
Usage: python3 build_issue_8.py
"""
import json, os, re, html as htmlmod
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image, ImageOps

HOME = os.path.expanduser("~")
WORK = Path(HOME) / ".hermes/cache/scratch/opom-issue9"
REPO = Path(__file__).resolve().parent.parent
N = 9
OUT = REPO / f"issue-{N}"
ASSETS = OUT / "assets"
HTML_PATH = OUT / "index.html"
WEEK = "December 26, 2026 – January 1, 2027"

# Tag exclusions (private/noshare/mine/nsfw) were applied BEFORE this file's inputs were written;
# the filter runs again here so nothing excluded can be loaded, placed or named.
BAD_TAGS = {"private", "noshare", "mine", "nsfw"}
def flagged(o):
    return bool({str((x.get("name") if isinstance(x, dict) else x) or "").lower() for x in (o.get("tags") or [])} & BAD_TAGS)

week_all = [o for o in json.load(open(WORK / "eligible.json")) if not flagged(o)]

def otype(o):
    m = o.get("mainEntity")
    return (m.get("@type") if isinstance(m, dict) else None) or o.get("@type") or ""

def not_placeable(o):
    """An uploaded document or PDF, or a screenshot of a page nobody can open, is excluded before curation
    (EST, 2026-12-26). An uploaded picture is different: the picture itself is the item, so it may stay."""
    t = otype(o)
    has_link = bool((o.get("source") or {}).get("url"))
    # an uploaded PDF or paper has no link; a document saved from the web keeps its link and may be placed
    if t == "Document" and not has_link:
        return "uploaded document"
    if t == "Screenshot" and not has_link:
        return "screenshot without a link"
    return ""

week, excluded_kind = [], {}
for o in week_all:
    why = not_placeable(o)
    if why:
        excluded_kind[o["id"]] = why
    else:
        week.append(o)
week_ids = {o["id"] for o in week}
sel = json.load(open(REPO / "generator" / f"issue{N}_selection.json"))
INTROS = json.load(open(REPO / "generator" / f"issue{N}_intros.json"))
COVER = sel.get("cover", "")
listed = {c["id"] for s in sel["pictures"] + sel["stories"] for c in s["items"]}
# only the week's own saves are placed: a selected id from outside the window is a build error, not a companion
assert listed <= week_ids, "selected ids that are not this week's eligible saves: %s" % sorted(listed - week_ids)
objs = week
by_id = {o["id"]: o for o in objs}

def esc(s): return htmlmod.escape(s or "", quote=True)
def domain(u):
    h = urlsplit(u).hostname or ""
    return h[4:] if h.startswith("www.") else h
def clean(s):
    # no em dashes in artifact prose: a comma does the same work
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", re.sub(r"\s+", " ", s or "")).replace("—", ", ")
    return re.sub(r" ,", ",", re.sub(r"\s+", " ", s)).strip()
def trim(s, n=220):
    s = clean(s)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"

# captions for items whose MyMind summary is empty, generic, or not in English
BLURB = {
    "Damon Wayans as a pimp in fur coat - Ghetto Fabulous": "A film still of Damon Wayans in a fur coat, hard subtitles and all.",
    "New Frank Ocean Music for Xmas": "A reel carrying Frank Ocean\u2019s rare new Christmas song.",
    "figOS - n open-source OS for round ESP32-S3 devices": "An open-source operating system built for round ESP32-S3 displays.",
    "The 20 Hardest Ampersands of All Time: Part 02": "Part two of a carousel of twenty standout ampersand designs, Herb Lubalin territory.",
}

# ---- card composition ---------------------------------------------------------------------
BG = (6, 5, 5)      # the page background
MAXW = 1280

def load(rel): return ImageOps.exif_transpose(Image.open(WORK / rel)).convert("RGB")

def cover_nat(im, ca):
    """Center crop to aspect ca at the image's own resolution (no upscaling)."""
    w, h = im.size
    if w / h > ca:
        nw, nh = round(h * ca), h
    else:
        nw, nh = w, round(w / ca)
    x, y = (w - nw) // 2, (h - nh) // 2
    return im.crop((x, y, x + nw, y + nh))

def bbox_nonbg(im, thr=30):
    """Box around everything brighter than the page's black (for video covers that sit inside a black frame)."""
    g = im.convert("L")
    st = 8
    small = g.resize((max(1, im.width // st), max(1, im.height // st)))
    px = small.load()
    w, h = small.size
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if px[x, y] > thr:
                minx, maxx = min(minx, x), max(maxx, x)
                miny, maxy = min(miny, y), max(maxy, y)
    if maxx < 0:
        return None
    return (minx * st, miny * st, min(im.width, (maxx + 1) * st), min(im.height, (maxy + 1) * st))

def single(im, crop, anchor=0.5, margin=0.0):
    w, h = im.size
    if crop == "auto":
        crop = "cover" if 1.2 <= w / h <= 1.52 else "fit"
    if crop == "inner":
        box = bbox_nonbg(im)
        if box:
            mx, my = round((box[2] - box[0]) * margin), round((box[3] - box[1]) * margin)
            im = im.crop((max(0, box[0] - mx), max(0, box[1] - my), min(w, box[2] + mx), min(h, box[3] + my)))
        crop = "fit"
        w, h = im.size
    if crop == "cover":
        # center crop, or one slid toward the top (anchor 0) or bottom (anchor 1) to keep a caption or a face
        if w / h > 4 / 3:
            nw, nh = round(h * 4 / 3), h
        else:
            nw, nh = w, round(w * 3 / 4)
        x = (w - nw) // 2
        y = round((h - nh) * anchor)
        out = im.crop((x, y, x + nw, y + nh))
        if out.width > MAXW:
            s = MAXW / out.width
            out = out.resize((MAXW, round(out.height * s)), Image.LANCZOS)
        return out
    # fit: the whole picture, on the page's black, letterboxed to the 4:3 card
    s = min(1.0, MAXW / w, 960 / h)
    if s < 1:
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
    W = max(im.width, round(im.height * 4 / 3))
    H = round(W * 3 / 4)
    canvas = Image.new("RGB", (W, H), BG)
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas

def multi(imgs, layout):
    """One card from a post's own photos: 'row' = 2 to 4 equal cells in a row; 'grid' = 2x2."""
    n = len(imgs)
    if layout == "grid" and n >= 3:
        cols, rows = 2, 2
    else:
        cols, rows = n, 1
    ca = (4 / cols) / (3 / rows)
    crops = [cover_nat(im, ca) for im in imgs[:cols * rows]]
    s = min([1.0] + [c.width / (MAXW / cols) for c in crops])
    W, H = round(MAXW * s), round(MAXW * s * 3 / 4)
    canvas = Image.new("RGB", (W, H), BG)
    xs = [round(k * W / cols) for k in range(cols + 1)]
    ys = [round(k * H / rows) for k in range(rows + 1)]
    for k, c in enumerate(crops):
        x0, x1 = xs[k % cols], xs[k % cols + 1]
        y0, y1 = ys[k // cols], ys[k // cols + 1]
        canvas.paste(c.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    return canvas

def compose(c):
    """Write the card picture to the issue's assets folder; return its relative path."""
    dest = ASSETS / f"{c['id']}.jpg"
    if not dest.exists():
        ims = [load(r) for r in c["src"]]
        out = multi(ims, c["layout"]) if c.get("layout", "single") != "single" else single(ims[0], c.get("crop", "auto"), c.get("anchor", 0.5), c.get("margin", 0.0))
        out.save(dest, "JPEG", quality=86, optimize=True, progressive=True)
    return f"assets/{c['id']}.jpg"

def card_html(c, img):
    o = by_id.get(c["id"], {})
    url = (o.get("source") or {}).get("url", "") or ""
    title = clean(o.get("title")) or "(untitled)"
    summ = trim(o.get("summary")) or BLURB.get(title, "")
    if title in BLURB: summ = BLURB[title]
    note = c.get("note")
    if note:
        summ = (summ + " " + note).strip()
    if url:
        t = f'<a class="t" href="{esc(url)}" target="_blank" rel="noopener">{esc(title)}</a>'
        dom = domain(url)
    else:
        # no source URL (an uploaded picture, a note): the title is plain text, and never a link into the MyMind account
        t = f'<a class="t" target="_blank" rel="noopener">{esc(title)}</a>'
        dom = "mymind"
    img_tag = f'<img src="{img}" alt="" loading="lazy">' if img else ""
    cls = "card" + ("" if img else " noimg")
    # the archive reads this mark for the issue's cover; without it, the first picture in the issue is the cover
    cover_attr = ' data-cover="1"' if c["id"] == COVER else ""
    return (f'<figure class="{cls}"{cover_attr}>{img_tag}<div class="cap">{t}'
            f'<span class="s">{esc(summ)}</span><span class="d">{esc(dom)}</span></div></figure>')

# ---- render -------------------------------------------------------------------------------
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
         11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen"}
ORD = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]

PICTURE_SECTIONS = [(s["title"], s["items"]) for s in sel["pictures"]]
STORIES = [(s["title"], s["items"], i == sel["top"]) for i, s in enumerate(sel["stories"])]
WATCHING = [(s["title"], s["items"]) for s in sel.get("watching", [])]

# a video is watched, not read (EST, 2026-12-26): reading stories hold written items only and watching stories hold
# videos only. The split is enforced here so a video can never be placed in the reading section again.
VIDEO_TYPES = {"YouTubeVideo", "InstagramReel", "VideoObject"}
def kind(o):
    m = o.get("mainEntity")
    return ((m.get("@type") if isinstance(m, dict) else None) or o.get("@type") or "")

all_ids = [c["id"] for s in PICTURE_SECTIONS + STORIES + WATCHING for c in s[1]]
assert len(all_ids) == len(set(all_ids)), "an item is listed in more than one section"
for s_ in PICTURE_SECTIONS:
    assert s_[0] in INTROS["pictures"], f"no intro for section: {s_[0]}"
for s_ in STORIES:
    assert s_[0] in INTROS["reading"], f"no intro for section: {s_[0]}"
    assert all(kind(by_id[c["id"]]) not in VIDEO_TYPES for c in s_[1]), f"a video sits in the reading story: {s_[0]}"
for s_ in WATCHING:
    assert s_[0] in INTROS["watching"], f"no intro for section: {s_[0]}"
    assert all(kind(by_id[c["id"]]) in VIDEO_TYPES for c in s_[1]), f"a non-video sits in the watching story: {s_[0]}"

# id -> title verification: READ THIS before trusting the build
print("=== id→title verification ===")
for oid, why in sorted(excluded_kind.items()):
    t = next((o.get("title", "") for o in week_all if o["id"] == oid), "")
    print("   EXCLUDED (%s): %s" % (why, re.sub(r"\s+", " ", t)[:70]))
for title, items, *_ in PICTURE_SECTIONS + STORIES + WATCHING:
    print(f"[{title}]")
    for c in items:
        o = by_id.get(c["id"])
        print("   ", "OK " if o else "MISSING ", c["id"][-8:], (clean(o.get("title"))[:66] if o else "NOT IN WEEK"),
              "| card:", " ".join(f"{Image.open(WORK / r).size}" for r in c.get("src", [])))

ASSETS.mkdir(parents=True, exist_ok=True)
used, pics, textcards = set(), 0, 0
def place(c):
    global pics, textcards
    oid = c["id"]
    if oid in used: return None
    used.add(oid)
    if by_id.get(oid) is None:
        print("MISSING id:", oid); return None
    img = None
    try:
        p = compose(c)
        if p and (ASSETS / Path(p).name).stat().st_size > 3000:
            img = p
    except Exception as e:
        print("  card failed:", oid[-8:], e)
    if img: pics += 1
    else: textcards += 1
    return card_html(c, img)

def section_html(title, items, eyebrow, unit, intro):
    parts = [c for c in (place(c) for c in items) if c]
    u = unit[:-1] if len(parts) == 1 else unit
    return f'''
<section class="story">
  <div class="eyebrow">{esc(eyebrow)} · {esc(f"{WORDS[len(parts)]} {u}")}</div>
  <h2>{esc(title)}</h2>
  <p class="intro">{esc(intro)}</p>
  <div class="grid">{" ".join(parts)}</div>
</section>''', len(parts)

sections_html, n_pic = [], 0
for i, (title, items) in enumerate(PICTURE_SECTIONS):
    h, n = section_html(title, items, f"Pictures · {ORD[i]}", "pictures", INTROS["pictures"][title])
    sections_html.append(h); n_pic += n
stories_html, n_read = [], 0
for i, (title, items, top) in enumerate(STORIES):
    eyebrow = "Reading · top story" if top else f"Reading · {ORD[i - 1 if STORIES[0][2] else i]}"
    h, n = section_html(title, items, eyebrow, "items", INTROS["reading"][title])
    stories_html.append(h); n_read += n
watching_html, n_watch = [], 0
for i, (title, items) in enumerate(WATCHING):
    h, n = section_html(title, items, f"Watching · {ORD[i]}", "videos", INTROS["watching"][title])
    watching_html.append(h); n_watch += n

placed = len(used)
html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>One Piece of MyMind · Issue {N}</title>
<style>
  :root {{ --bg:#060505; --red:#e5322d; --red-deep:#cf2d27; --red-dim:#9c201b; --red-line:#571311; }}
  * {{ box-sizing:border-box; print-color-adjust:exact; -webkit-print-color-adjust:exact; }}
  html {{ background:var(--bg); }}
  body {{ margin:0; background:var(--bg); color:var(--red);
         font-family:Georgia,'Times New Roman',serif; line-height:1.5; }}
  .page {{ max-width:1240px; margin:0 auto; padding:46px 36px 90px; }}
  header.masthead {{ border-bottom:1px solid var(--red-line); padding:10px 0 30px; }}
  .kicker {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:11px; letter-spacing:3px;
             text-transform:uppercase; color:var(--red-dim); margin:0 0 16px; }}
  h1 {{ font-size:72px; line-height:1.0; margin:0 0 14px; font-weight:700; letter-spacing:-1px; color:var(--red); }}
  .deck {{ font-size:18px; color:var(--red-deep); margin:0; font-style:italic; }}
  section.story {{ margin-top:80px; }}
  .eyebrow {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:11px; letter-spacing:2.6px;
              text-transform:uppercase; color:var(--red-dim); font-weight:700; }}
  h2 {{ font-size:42px; line-height:1.05; margin:10px 0 20px; color:var(--red); }}
  .intro {{ font-size:18px; max-width:80ch; margin:0 0 32px; color:var(--red); }}
  .grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:36px 26px; }}
  @media (max-width:900px) {{ .grid {{ grid-template-columns:repeat(2,1fr); }} }}
  @media (max-width:600px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .card {{ margin:0; display:flex; flex-direction:column; }}
  .card img {{ width:100%; aspect-ratio:4/3; object-fit:cover; display:block;
               filter:grayscale(14%) contrast(1.04); border:1px solid var(--red-line); }}
  .card .cap {{ display:flex; flex-direction:column; gap:7px; padding-top:12px; }}
  .card.noimg {{ border-left:2px solid var(--red-line); padding:2px 0 2px 16px; justify-content:center; }}
  .cap .t {{ font-size:16px; font-weight:700; color:var(--red); text-decoration:none; line-height:1.3; }}
  .cap a.t:hover {{ text-decoration:underline; }}
  .cap .s {{ font-size:13.5px; color:var(--red-deep); }}
  .cap .d {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:10.5px;
             letter-spacing:1.6px; text-transform:uppercase; color:var(--red-dim); }}
  a {{ color:var(--red); }}
  ::selection {{ background:var(--red); color:#000; }}
  footer {{ margin-top:90px; border-top:1px solid var(--red-line); padding-top:18px;
            font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:12px; color:var(--red-dim);
            letter-spacing:0.4px; }}
  @media print {{
    html, body {{ background:#000; }}
    .page {{ max-width:none; padding:0 8mm; }}
    .card {{ break-inside:avoid; }}
    /* no CSS filter in print: with it, Chrome re-rasterizes every card as a lossless bitmap and the PDF quadruples */
    .card img {{ filter:none; }}
  }}
</style>
</head>
<body>
<div class="page">
  <header class="masthead">
    <p class="kicker">Issue No. {N} &nbsp;·&nbsp; Week of {WEEK} &nbsp;·&nbsp; From your MyMind saves</p>
    <h1>One Piece of MyMind</h1>
    <p class="deck">One week of your saves, arranged into {WORDS[len(PICTURE_SECTIONS)]} picture themes, {WORDS[len(STORIES)]} reading stories and {WORDS[len(WATCHING)]} watching stories. Nothing repeats, and nothing is here by accident.</p>
  </header>
  {"".join(sections_html)}

  <section class="story">
    <div class="eyebrow">The reading · {WORDS[len(STORIES)]} stories</div>
    <h2>The reading</h2>
    <p class="intro">The written side of the week: the articles, pages and posts, grouped by what they share.</p>
    {"".join(stories_html)}
  </section>

  <section class="story">
    <div class="eyebrow">The watching · {WORDS[len(WATCHING)]} stories</div>
    <h2>The watching</h2>
    <p class="intro">The video side of the week: YouTube videos and Instagram reels, grouped by what they share.</p>
    {"".join(watching_html)}
  </section>

  <footer>
    Built from {len(week)} MyMind saves for the week &nbsp;·&nbsp; {pics} pictures and {textcards} text entries across {WORDS[len(PICTURE_SECTIONS)]} picture
    themes, {WORDS[len(STORIES)]} reading stories and {WORDS[len(WATCHING)]} watching stories, {placed} saves placed &nbsp;·&nbsp; pictures come from MyMind's own stored images and each page's
    own preview &nbsp;·&nbsp; <a href="../" style="color:var(--red-dim)">the archive</a> holds every issue.
  </footer>
</div>
</body>
</html>'''

assert "access.mymind.com" not in html
HTML_PATH.write_text(html, encoding="utf-8")
print(f"\nHTML written: {HTML_PATH} ({HTML_PATH.stat().st_size} bytes)")
print(f"pictures: {pics} | text entries: {textcards} | placed: {placed} of {len(week)} eligible saves, all from this week ({len(excluded_kind)} excluded as documents or linkless screenshots) | picture themes: {len(PICTURE_SECTIONS)} ({n_pic}) | reading stories: {len(STORIES)} ({n_read}) | watching stories: {len(WATCHING)} ({n_watch})")
