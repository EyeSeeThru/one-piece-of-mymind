#!/usr/bin/env python3
"""Build 'One Piece of MyMind' Issue 4 — dark gallery, curated themes, no dumps/dupes/placeholders."""
import json, os, re, subprocess, html as htmlmod
from pathlib import Path
from urllib.parse import urlsplit
import urllib.request

HOME = os.path.expanduser("~")
VAULT = f"{HOME}/Library/Mobile Documents/iCloud~md~obsidian/Documents/EyeOS/Second Brain/Bookmarks/One-Piece-of-MyMind"
ASSETS = Path(VAULT) / "assets"
MYMIND = f"{HOME}/bin/mymind"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HTML_PATH = Path(VAULT) / "one-piece-of-mymind-issue-4-gallery.html"
PDF_PATH = Path(VAULT) / "one-piece-of-mymind-issue-4-gallery.pdf"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
BOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"

ASSETS.mkdir(parents=True, exist_ok=True)
objs = json.load(open(os.path.expanduser("~/.hermes/cache/scratch/opm-issue4/week.json")))
# TAG EXCLUSIONS (EST 2026-11-14): private/noshare/mine/nsfw never featured or named
BAD_TAGS = {"private", "noshare", "mine", "nsfw"}
def flagged(o):
    t = o.get("tags") or []
    names = {str((x.get("name") if isinstance(x, dict) else x) or "").lower() for x in t}
    return bool(names & BAD_TAGS)
objs = [o for o in objs if not flagged(o)]

# Never repeat an item already shipped in issues 1-3
used_before = {l.strip() for l in open(os.path.expanduser("~/.hermes/cache/scratch/opm-issue4/used_ids.txt")) if l.strip()}
objs = [o for o in objs if o.get("id") not in used_before]

def esc(s): return htmlmod.escape(s or "", quote=True)

def norm(u):
    p = urlsplit(u); h = (p.hostname or "").lower()
    if h.startswith("www."): h = h[4:]
    path = re.sub(r"/+$", "", p.path)
    if h in ("youtube.com", "m.youtube.com", "youtu.be"):
        vid = p.path.strip("/") if h == "youtu.be" else None
        if not vid:
            m = re.search(r"[?&]v=([\w-]+)", u)
            vid = m.group(1) if m else None
        if vid: return f"youtube.com/watch/{vid}"
    if h == "instagram.com":
        m = re.match(r"/(p|reel|reels|tv)/([\w-]+)", p.path)
        if m: return f"instagram.com/{m.group(1)}/{m.group(2)}"
    if h in ("x.com", "twitter.com"):
        m = re.match(r"/\w+/status/(\d+)", p.path)
        if m:
            pm = re.match(r"/\w+/status/\d+/(photo/\d+)", p.path)
            return f"x.com/status/{m.group(1)}" + (f"/{pm.group(1)}" if pm else "")
    return h + path

# Multi-photo saves from one x.com post are distinct images (photo/1, /2, ...) and
# stay as separate cards, matching issue 2. Duplicate page saves collapse in place().
by_id = {o.get("id"): o for o in objs}

def domain(u):
    h = urlsplit(u).hostname or ""
    return h[4:] if h.startswith("www.") else h

def clean(s): return re.sub(r"\[\[([^\]]+)\]\]", r"\1", re.sub(r"\s+", " ", s or "")).strip()

def trim(s, n=220):
    s = clean(s)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"

def mm_link(oid): return f"https://access.mymind.com/everything#{oid}"

def existing_image(oid):
    for ext in ("webp", "jpg"):
        p = ASSETS / f"{oid}.{ext}"
        if p.exists() and p.stat().st_size > 3000:
            return f"assets/{oid}.{ext}"
    return None

def mymind_thumb(oid, dest):
    r = subprocess.run([MYMIND, "objects", "thumbnail", oid, "--size", "640x640", "--output", dest],
                       capture_output=True, text=True, timeout=90)
    return r.returncode == 0 and os.path.exists(dest) and os.path.getsize(dest) > 3000

def dl(url, dest, referer=None, ua=UA):
    try:
        h = {"User-Agent": ua}
        if referer: h["Referer"] = referer
        req = urllib.request.Request(url, headers=h)
        with urllib.request.urlopen(req, timeout=20) as r:
            b = r.read()
        if len(b) < 3000: return False
        open(dest, "wb").write(b)
        return True
    except Exception:
        return False

def og_image(page_url):
    for ua in (UA, BOT):
        try:
            req = urllib.request.Request(page_url, headers={"User-Agent": ua, "Accept": "text/html"})
            with urllib.request.urlopen(req, timeout=20) as r:
                page = r.read(2500000).decode("utf-8", "ignore")
        except Exception:
            continue
        for p in (re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', re.I),
                  re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I),
                  re.compile(r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)', re.I)):
            m = p.search(page)
            if m: return m.group(1).replace("&amp;", "&")
    return None

def embed_shot(embed_url, oid, crop):
    shot = f"/tmp/embed4_{oid}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--window-size=720,900",
                    f"--screenshot={shot}", embed_url], capture_output=True, timeout=90)
    if not os.path.exists(shot): return None
    from PIL import Image
    im = Image.open(shot)
    im.crop(crop).convert("RGB").save(f"{ASSETS}/{oid}.jpg", "JPEG", quality=88)
    return f"assets/{oid}.jpg"

def resolve_image(o):
    oid = o["id"]
    have = existing_image(oid)
    if have: return have
    url = o.get("source", {}).get("url", "") or ""
    dest_webp = ASSETS / f"{oid}.webp"
    if mymind_thumb(oid, str(dest_webp)):
        return f"assets/{oid}.webp"
    me = o.get("mainEntity")
    etype = me.get("@type") if isinstance(me, dict) else None
    etype = "/".join(etype) if isinstance(etype, list) else (etype or "")
    m = re.search(r"instagram\.com/(p|reel|tv)/([\w-]+)", url)
    if m and etype in ("InstagramPost", "InstagramReel"):
        img = embed_shot(f"https://www.instagram.com/{m.group(1)}/{m.group(2)}/embed/captioned/", oid, (0, 62, 720, 900))
        if img: return img
    m = re.search(r"threads\.(?:com|net)/(@[\w.]+)/post/(\w+)", url)
    if m:
        img = embed_shot(f"https://www.threads.net/{m.group(1)}/post/{m.group(2)}/embed", oid, (20, 165, 510, 445))
        if img: return img
    og = og_image(url) if url else None
    if og:
        dest_jpg = ASSETS / f"{oid}.jpg"
        if dl(og, str(dest_jpg), referer=url): return f"assets/{oid}.jpg"
        if dl(og, str(dest_webp), referer=url): return f"assets/{oid}.webp"
    return None

def get_object(oid):
    r = subprocess.run([MYMIND, "objects", "get", oid, "--json"], capture_output=True, text=True, timeout=60)
    try: return json.loads(r.stdout)
    except Exception: return None

def card_html(o, img, extra_note=None):
    oid = o.get("id", "")
    url = o.get("source", {}).get("url", "") or ""
    href = url if url else mm_link(oid)
    title = clean(o.get("title")) or "(untitled)"
    summ = trim(o.get("summary"))
    dom = domain(url) if url else "mymind"
    created = (o.get("created", "") or "")[:10]
    if extra_note:
        summ = f"Saved {created}. {summ} {extra_note}".strip()
    img_tag = f'<img src="{img}" alt="" loading="lazy">' if img else ""
    cls = "card" + ("" if img else " noimg")
    return (f'<figure class="{cls}">{img_tag}<div class="cap">'
            f'<a class="t" href="{esc(href)}" target="_blank" rel="noopener">{esc(title)}</a>'
            f'<span class="s">{esc(summ)}</span><span class="d">{esc(dom)}</span></div></figure>')

SECTIONS = [{'count_label': '5 pictures',
  'eyebrow': 'Pictures · one',
  'ids': ['00000001To00O4XJ6zZv9e',
          '00000001To00O4XJ6Qgh44',
          '00000001To00O4XJ78QaWc',
          '00000001To00O4XJ7jjOYU',
          '00000001To00O4XJ7zWjLi'],
  'intro': 'One editorial from Numero Netherlands, photographed by Romario Maher and saved here as five frames. High '
           'fashion staged as classical myth: a model in a white fur shrug before painted ruins, a fur jacket beside a '
           'golden apple on a stone plinth, a red sequined dress next to a brass candlestick, a windswept figure on a '
           'coastal rock, and a swan costume in front of a painted lake. The same sepia light holds all five together.',
  'title': 'Myth & Magic'},
 {'count_label': '4 pictures',
  'eyebrow': 'Pictures · two',
  'ids': ['00000001To00O4WqnOYzaE', '00000001To00O4XfOUvntm', '00000001To00O4XT4fSWxq', '00000001To00O4XTpCNgbu'],
  'intro': 'Four pictures this week that use only black and white. A digital painting of a figure in a beanie and long '
           'coat, legs crossed on a rolling office chair. A four-panel comic where a figure says hello to darkness and '
           'gets turned down. A Notan warmup in a taped sketchbook grid, the Japanese exercise about balancing light '
           'and dark. And an animation of concentric black and white rings that opens into a tunnel.',
  'title': 'Black and white, nothing else'},
 {'count_label': '4 pictures',
  'eyebrow': 'Pictures · three',
  'ids': ['00000001To00O4XkXnRZ4I', '00000001To00O4XkYbUxDq', '00000001To00O4XkYlGg7e', '00000001To00O4XkYSUuNa'],
  'intro': "Four covers from one post, a reading list saved as pictures. Signs & Symbols, Maude Southwell Wahlman's "
           "book on African American quilts. Brian Eno's Visual Music. James Gibson's Ecological Approach to Visual "
           "Perception. And Shari Tishman's Slow Looking, with a botanical engraving of a sumac branch. Between them "
           'they cover cloth, sound, how we see, and how to look longer.',
  'title': 'A reading list, saved as its covers'},
 {'count_label': '4 pictures',
  'eyebrow': 'Pictures · four',
  'ids': ['00000001To00O4WubF8i9q', '00000001To00O4XptTC6ze', '00000001To00O4WyfAfAt2', '00000001To00O4YpV0wmDm'],
  'intro': "Saves that show the making. A motion designer cuts forty characters out of JID's The Forever Story cover "
           "in Photoshop and rigs them in After Effects. Derrick Adams's LEGO unicorn goes from pencil sketch to voxel "
           'render to a 1:20 brick model with a rainbow mane. A designer scans his own face across several expressions '
           'and morphs between the point clouds. And a seated figure drawn as wireframe under anatomical labels.',
  'title': 'How it was made'},
 {'count_label': '5 pictures',
  'eyebrow': 'Pictures · five',
  'ids': ['00000001To00O4Wyr3eHPq',
          '00000001To00O4X4bffyog',
          '00000001To00O4XelVKwNy',
          '00000001To00O4XebQ8C7m',
          '00000001To00O4XerCgSQg'],
  'intro': 'Paper, handled five ways. Tengucho, a Japanese paper thin enough to read a face through, sent through an '
           "inkjet printer. A Miura-Ori fold that opens and closes a fanzine with one pull. Jake Hollings's chair, "
           'torn from white paper on black, made after a hand operation ended his drawing style. In Between, a '
           'photobook shaped by its publisher. And Paris Photo, where the publishers upstairs drew the closer crowd '
           'than the gallery booths down.',
  'title': 'Paper, folded and printed'}]

STORIES = [{'count_label': '4 items',
  'eyebrow': 'Reading · top story',
  'ids': ['00000001To00O4Y6dTAeDC', '00000001To00O4Yor1IiXu', '00000001To00O4WS7EPg9a', '00000001To00O4WOi4AH84'],
  'intro': 'Four saves from people who kept hold of the tools. Matt Pocock on coding with AI as a collaborator rather '
           'than a replacement, without giving up your own understanding of the code. A founding designer on the tools '
           'he actually uses day to day, Claude for intent, Cursor for cloud agents, and the design canvases in '
           'between. The meta-factory, a factory that manages your other small software factories so the engineer '
           'stays near the work instead of in it. And one video about beating Jev AI with a fine-tuned open-source '
           'model on an Apple M4.',
  'title': 'AI you stay in charge of'},
 {'count_label': '7 items',
  'eyebrow': 'Reading · theme one',
  'ids': ['00000001To00O4WyevsyI0',
          '00000001To00O4WysH0fgQ',
          '00000001To00O4XwBWcAGA',
          '00000001To00O4XJMRc9G0',
          '00000001To00O4Wyo59dCg',
          '00000001To00O4XwA3IW1a',
          '00000001To00O4XRxup40U'],
  'intro': 'The biggest cluster of the week: seven saves of free things to build with. Four tool roundups: Split Type, '
           'Form and Shaper for split type, liquid metal and grid vectors; Cargo, Death to Stock and Labbet for sites, '
           'photos and film presets; Symbl, which tests a logo on stationery, signage and halftones; and Poster '
           'Studio, a custom tool built after designing posters for Maker Faire Kochi. Three archive roundups: five '
           'Internet Archive collections from rave zines to the David Rumsey maps; Cooper Hewitt, the Rijksmuseum and '
           "the Wolfsonian; and Moving Image Archive's public domain footage.",
  'title': 'Free tools and old archives'},
 {'count_label': '5 items',
  'eyebrow': 'Reading · theme two',
  'ids': ['00000001To00O4XTmgy9mo',
          '00000001To00O4XekSIWvm',
          '00000001To00O4Xek3MDhm',
          '00000001To00O4Xehzb5G8',
          '00000001To00O4XfDvwzh6'],
  'intro': 'Five saves about old things given a second job. A Manhattan apartment kept at 1978 on purpose by Tashawn '
           'Davis, known online as Whaffle. Casa Magnolia, a 1960s Mexico City house built as a home library, updated '
           "with colour. A Belsize Park mansion block turned into Mason & Fifth's apartment hotel. Fireclay Tile's "
           'Idyllwild collection, which repaints traditional textile patterns onto hand-painted tile. And vintage '
           'colour photographs of brutalist buildings chosen for having personality.',
  'title': 'Old things, new use'},
 {'count_label': '4 items',
  'eyebrow': 'Reading · theme three',
  'ids': ['00000001To00O4Yhzax7Xy', '00000001To00O4Yhryh4yY', '00000001To00O4WUQXw0bC', '00000001To00O4YhzZxqow'],
  'intro': 'Four saves about what the public gets to look at, and who picks it. The National Gallery hangs ten Van '
           'Eycks with no padding, which the Independent calls an almost indecent concentration of genius. Graces Mews '
           'gathers more than forty feminist collage artists across three generations, taking scissors to the canon. '
           "London billboards get swapped from ads for Fiona Quadri's maximalist illustrations. And a White House "
           "staffer's laptop on the Orange Line reveals a plan to overhaul the National Museum of American History.",
  'title': 'On the walls and billboards'},
 {'count_label': '7 items',
  'eyebrow': 'Reading · theme four',
  'ids': ['00000001To00O4XRyowu6k',
          '00000001To00O4X4ka3LMs',
          '00000001To00O4Xfmstkys',
          '00000001To00O4Yhr5Um0U',
          '00000001To00O4Wqx8lUsw',
          '00000001To00O4WqA6lu7u',
          '00000001To00O4XdVWC17W'],
  'intro': 'Seven saves that put names and faces to Black artists. Two lists to look people up by: Black Art Matters '
           'names ten visual artists, NoteSphere names nine African ceramicists. Three photographic records: Sanlé '
           "Sory's colour years at Volta Photo in Burkina Faso, Ian Watts's two decades of Black London music and "
           'protest, and a street and jewelry photo collection that opens with an elder pointing a handgun at the '
           'camera. And two documentaries: Kehinde Wiley painting women into classical portraiture, and the Toni Cade '
           'Bambara School of Organizing.',
  'title': 'Black artists, named and shown'},
 {'count_label': '3 items',
  'eyebrow': 'Reading · theme five',
  'ids': ['00000001To00O4WOzKqeYg', '00000001To00O4Yu88eGZ2', '00000001To00O4WtK1Wa4w'],
  'intro': 'Three saves about being deceived this week. Dragos spent five months sending AI providers millions of '
           'prompts carrying trackable canary tokens, and traced real provider compromises. Reuters reports a breach '
           "of the US Air Force's Cloud One computing platform. And a ten-step animated guide to spotting fakes, from "
           'the Calibri test for forged documents to the PDF highlight check.',
  'title': 'Breach after breach'},
 {'count_label': '6 items',
  'eyebrow': 'Reading · theme six',
  'ids': ['00000001To00O4XfFQLTGg',
          '00000001To00O4XfAnx2QU',
          '00000001To00O4XeByEhHi',
          '00000001To00O4Wqn5HtF6',
          '00000001To00O4X3QYx5Ha',
          '00000001To00O4XemDeshO'],
  'intro': "Six things to want this week. TTArtisan's $489 12mm f/2.8 ultra-wide for full-frame Sony and Nikon. "
           'PixelLoupe, a free open-source RAW editor for the Mac in the spirit of Aperture and Lightroom Classic. '
           "Teenage Engineering's EP/BC-1 pro CD player with varispeed and a jog stick. A broom built like a giant "
           "artist's paintbrush, with a palette for a dustpan. Supreme and The North Face's skeleton-print fall "
           "collection. And La Maison du Chocolat's new boutique at CityCenterDC.",
  'title': 'Wanted'}]

pics, textcards, used = 0, 0, set()

def place(o, extra_note=None):
    global pics, textcards
    oid = o.get("id")
    if oid in used: return None
    used.add(oid)
    img = resolve_image(o)
    if img: pics += 1
    else: textcards += 1
    return card_html(o, img, extra_note)

sections_html = []
for sec in SECTIONS:
    parts = []
    for oid in sec["ids"]:
        o = by_id.get(oid) or get_object(oid)
        if o is None:
            print(f"MISSING id in section '{sec['title']}': {oid}")
            continue
        c = place(o)
        if c: parts.append(c)
    for oid in sec.get("extra_ids", []):
        o = get_object(oid)
        if o is None: continue
        c = place(o, "Found by same-vibe from this week.")
        if c: parts.append(c)
    ra = ""
    if sec.get("read_along"):
        o = by_id.get(sec["read_along"]) or get_object(sec["read_along"])
        if o:
            url = o.get("source", {}).get("url", "") or mm_link(o.get("id",""))
            ra = (f'<div class="readalong">Read alongside: '
                  f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(clean(o.get("title")))}</a></div>')
    sections_html.append(f'''
<section class="story">
  <div class="eyebrow">{esc(sec["eyebrow"])} · {esc(sec["count_label"])}</div>
  <h2>{esc(sec["title"])}</h2>
  <p class="intro">{esc(sec["intro"])}</p>
  <div class="grid">{"".join(parts)}</div>
  {ra}
</section>''')

stories_html = []
for sec in STORIES:
    parts = []
    for oid in sec["ids"]:
        o = by_id.get(oid) or get_object(oid)
        if o is None:
            print(f"MISSING id in story '{sec['title']}': {oid}")
            continue
        c = place(o)
        if c: parts.append(c)
    stories_html.append(f'''
<section class="story">
  <div class="eyebrow">{esc(sec["eyebrow"])} · {esc(sec["count_label"])}</div>
  <h2>{esc(sec["title"])}</h2>
  <p class="intro">{esc(sec["intro"])}</p>
  <div class="grid">{"".join(parts)}</div>
</section>''')

placed = len(used)
WORDS = {1:"one",2:"two",3:"three",4:"four",5:"five",6:"six",7:"seven",8:"eight",9:"nine",10:"ten"}
WEEK = "November 21 – 27, 2026"
html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>One Piece of MyMind · Issue 4</title>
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
  .cap .t:hover {{ text-decoration:underline; }}
  .cap .s {{ font-size:13.5px; color:var(--red-deep); }}
  .cap .d {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:10.5px;
             letter-spacing:1.6px; text-transform:uppercase; color:var(--red-dim); }}
  .readalong {{ margin-top:18px; font-size:14.5px; color:var(--red-deep); border-top:1px solid var(--red-line);
                padding-top:12px; }}
  .readalong a {{ color:var(--red); font-weight:700; }}
  a {{ color:var(--red); }}
  ::selection {{ background:var(--red); color:#000; }}
  footer {{ margin-top:90px; border-top:1px solid var(--red-line); padding-top:18px;
            font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:12px; color:var(--red-dim);
            letter-spacing:0.4px; }}
  @media print {{
    html, body {{ background:#000; }}
    .page {{ max-width:none; padding:0 8mm; }}
    .card {{ break-inside:avoid; }}
  }}
</style>
</head>
<body>
<div class="page">
  <header class="masthead">
    <p class="kicker">Issue No. 4 &nbsp;·&nbsp; Week of {WEEK} &nbsp;·&nbsp; From your MyMind saves</p>
    <h1>One Piece of MyMind</h1>
    <p class="deck">One week of your saves, arranged into {WORDS[len(SECTIONS)]} picture themes and {WORDS[len(STORIES)]} reading stories. Nothing repeats, and nothing is here by accident.</p>
  </header>
  {"".join(sections_html)}

  <section class="story">
    <div class="eyebrow">The reading · {WORDS[len(STORIES)]} stories</div>
    <h2>The reading</h2>
    <p class="intro">The written side of the week: the articles and videos, grouped by what they share.</p>
    {"".join(stories_html)}
  </section>

  <footer>
    Built from {len(objs)} MyMind saves for the week &nbsp;·&nbsp; {pics} pictures and {textcards} text entries across {WORDS[len(SECTIONS)]} picture
    themes and {WORDS[len(STORIES)]} reading stories, {placed} saves placed &nbsp;·&nbsp; pictures come from MyMind's own stored images and each page's
    own preview &nbsp;·&nbsp; <a href="../" style="color:var(--red-dim)">the archive</a> holds every issue.
  </footer>
</div>
</body>
</html>'''

HTML_PATH.write_text(html, encoding="utf-8")
print(f"HTML written: {HTML_PATH} ({HTML_PATH.stat().st_size} bytes)")
print(f"pictures: {pics} | text entries: {textcards} | placed saves: {placed} of {len(objs)}")

subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={PDF_PATH}", f"file://{HTML_PATH}"], capture_output=True, timeout=180)
print(f"PDF: {PDF_PATH} ({PDF_PATH.stat().st_size if PDF_PATH.exists() else 0} bytes)")
