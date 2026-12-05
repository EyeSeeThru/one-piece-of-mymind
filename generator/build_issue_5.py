#!/usr/bin/env python3
"""Build 'One Piece of MyMind' Issue 5 — dark gallery, curated themes, no dumps/dupes/placeholders.

Inputs (scratch/opm5): eligible.json (week after tag exclusions), manifest.json (id -> resolved asset).
Edit per issue: WEEK, SECTIONS, STORIES, TAG_BLURB. Counts are computed from what actually renders.
Usage: python3 build_issue_5.py [--pdf]
"""
import json, os, re, subprocess, html as htmlmod, sys
from pathlib import Path
from urllib.parse import urlsplit

HOME = os.path.expanduser("~")
WORK = Path(HOME) / ".hermes/cache/scratch/opm5"
VAULT = f"{HOME}/Library/Mobile Documents/iCloud~md~obsidian/Documents/EyeOS/Second Brain/Bookmarks/One-Piece-of-MyMind"
ASSETS = Path(VAULT) / "assets"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
N = 5
HTML_PATH = Path(VAULT) / f"one-piece-of-mymind-issue-{N}-gallery.html"
PDF_PATH = Path(VAULT) / f"one-piece-of-mymind-issue-{N}-gallery.pdf"
WEEK = "November 28 – December 4, 2026"

# Exclusions (private/noshare/mine/nsfw) were applied BEFORE this file's inputs were written;
# nothing excluded is loaded here, so nothing excluded can be placed or named.
BAD_TAGS = {"private", "noshare", "mine", "nsfw"}
objs = json.load(open(WORK / "eligible.json"))
def flagged(o):
    return bool({str((x.get("name") if isinstance(x, dict) else x) or "").lower() for x in (o.get("tags") or [])} & BAD_TAGS)
objs = [o for o in objs if not flagged(o)]
man = json.load(open(WORK / "manifest.json"))
by_id = {o["id"]: o for o in objs}

def esc(s): return htmlmod.escape(s or "", quote=True)
def domain(u):
    h = urlsplit(u).hostname or ""
    return h[4:] if h.startswith("www.") else h
def clean(s): return re.sub(r"\[\[([^\]]+)\]\]", r"\1", re.sub(r"\s+", " ", s or "")).strip()
def trim(s, n=220):
    s = clean(s)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
def mm_link(oid): return f"https://access.mymind.com/everything#{oid}"

def card_html(o, img):
    oid = o.get("id", "")
    url = (o.get("source") or {}).get("url", "") or ""
    href = url if url else mm_link(oid)
    title = clean(o.get("title")) or "(untitled)"
    summ = trim(o.get("summary"))
    if not summ and title in TAG_BLURB: summ = TAG_BLURB[title]
    dom = domain(url) if url else "mymind"
    img_tag = f'<img src="{img}" alt="" loading="lazy">' if img else ""
    cls = "card" + ("" if img else " noimg")
    return (f'<figure class="{cls}">{img_tag}<div class="cap">'
            f'<a class="t" href="{esc(href)}" target="_blank" rel="noopener">{esc(title)}</a>'
            f'<span class="s">{esc(summ)}</span><span class="d">{esc(dom)}</span></div></figure>')

# ---- per-issue edit points ---------------------------------------------------------------
PICTURE_SECTIONS = [
 dict(title="Cut from old pictures", ids=[
   "00000001To00O5079zEHMA", "00000001To00O509XWVSyQ", "00000001To00O50u0ZxHNK"],
  intro="Three collages saved this week, all built from pieces of older pictures. A series that rebuilds the "
        "characters of The Fifth Element out of cropped photographs, each figure set on a pale pastel background. "
        "Two process videos from the same collage artist, mendezmendez, that show the making: a staircase to the sky, "
        "a skull, a checkered floor, and an eye overhead; then a robed figure on a flying carpet above the clouds, "
        "assembled layer by layer from old paintings, rugs and a starry sky."),
 dict(title="Posted by the makers", ids=[
   "00000001To00O4ZFIL6EP6", "00000001To00O4ZiRD8ZXO", "00000001To00O4YKEhYLaE",
   "00000001To00O50u53vNxC", "00000001To00O4ZiMpQ5B6"],
  intro="Five saves this week that artists posted themselves. Three surreal paintings in reds and yellows, full of "
        "watching eyes, shown by the artist who painted them. A mixed-media series called The Girl That Wished She "
        "Could Fly, four figures with birds, feathers and gold leaf, begun as therapy. The cover of Star Wielder "
        "issue 1, a heroine with beaded braids leaping through flames. A six-panel comic in which a red demon mocks a "
        "blue figure's body and thoughts. And an animated pixel-art city street at night."),
 dict(title="Black and white, kept", ids=[
   "00000001To00O4ZawY6oFy", "00000001To00O517qiksxi", "00000001To00O4ZfdF8lbi", "00000001To00O517ENrZeM"],
  intro="Four saves this week that are black and white photographs. BRTHRHOOD, a 2019 to 2026 series by the "
        "photographer @Mariuscarl1 on friendship: boys on scooters under flying birds, friends in the water, two "
        "people hunched by an old car. A set of historical public-domain portraits of African peoples, braids and "
        "headdresses and scarification, saved by someone who likes hunting for free-to-use images. The Georgia Museum "
        "of Art's portrait of Radcliffe Bailey, the first slide of a carousel on his art of ancestry and memory. And a "
        "close-up of an eye whose iris is a turning yin-yang."),
 dict(title="Scenes from the screen", ids=[
   "00000001To00O4ZTtaWJws", "00000001To00O4ZMYwLJ3a", "00000001To00O50bnjVfuU",
   "00000001To00O4ZFMHXBQY", "00000001To00O4ZN7MM5aw"],
  intro="Five frames saved from films and clips this week. A reel on why Killer of Sheep, Charles Burnett's UCLA "
        "thesis film shot in Watts, waited thirty years for a release because the songs came from his mother's record "
        "collection. A scene from Haskell Wexler's Medium Cool (1969) where a man tells TV journalists they only show "
        "up when there is violence. Al Pacino in the first episode of Hunters, subtitled “Living well is the best "
        "revenge.” A picture of a man in a white t-shirt counting stacks of bills through a red straw. And James "
        "Baldwin and bell hooks on suffering as a bridge to love."),
]
STORIES = [
 dict(title="AI, questioned", top=True, ids=[
   "00000001To00O51jW0k6iI", "00000001To00O505X0xwYw", "00000001To00O4ZXg3NkfC", "00000001To00O505U2lRa8"],
  intro="Four saves this week about AI being held to account. Wired on Jensen Huang's congressional testimony after "
        "the chip export questions, and the lawmakers who wanted an apology. Steam cancelling February's Next Fest "
        "because a flood of AI-generated games clogged its review lines. Google adding a way to keep search history on "
        "while opting out of AI training. And a flaw in Docker Sandboxes, fixed in version 0.55.0, that let a malicious "
        "AI agent kit update quietly walk off with developers' API keys."),
 dict(title="What to build with", ids=[
   "00000001To00O4Zd9eg8ww", "00000001To00O50onzERJS", "00000001To00O50xl5nVAI", "00000001To00O50DlU8N3y",
   "00000001To00O4ZeUGImGY", "00000001To00O51aNK4h4A", "00000001To00O4ZUha1qQ8", "00000001To00O4YNFEvk08"],
  intro="The biggest cluster of the week: tools for building with AI, and the people showing how they use them. Patt "
        "Vira's talk on creative coding in the age of AI, which treats AI as a new set of creative parts rather than a "
        "replacement for coding. Stephen Robles with seven free Mac utilities he built with Claude, from a file renamer "
        "to an audio leveler. Obsidian's account on “file over app”, keeping your notes in durable files rather than in "
        "a tool. On the plumbing side: uzu, an inference engine for running models inside your own app; "
        "chrome-devtools-mcp, which lets a coding agent drive a live Chrome browser; and openshell, a Hermes plugin "
        "that runs an agent profile inside an NVIDIA sandbox. And two design tools: pen.dev, which turns a canvas "
        "design into code, and Doory, a free open-source alternative to Canva."),
 dict(title="Making videos", ids=[
   "00000001To00O50ehBXtjq", "00000001To00O4YOyEbIVq", "00000001To00O51c2Nm2GI", "00000001To00O4Zd7z3Z4s"],
  intro="Four saves about making videos, from the people who do it. Eric, formerly head of strategy at MKBHD, on why "
        "he left to build a YouTube team and what he learned about writers' rooms, fact-checking and trust. Filmmaker "
        "Kirk on shooting cinematic footage with only an iPhone: the cage and ND filters, the Blackmagic Camera app, "
        "and the grade in DaVinci Resolve. A tutorial on adding handwritten text to videos in Procreate, stroke by "
        "stroke. And VoicePrompter, a free teleprompter app that scrolls as you speak."),
 dict(title="Black artists, named and shown", ids=[
   "00000001To00O51jHaSFLG", "00000001To00O50qfKZ21y", "00000001To00O50qkR6SJy", "00000001To00O50PSbi7Ek",
   "00000001To00O4ZTv3jRhm"],
  intro="Five saves that put names and work to Black artists this week. Black Magic, a museum survey in North Miami of "
        "more than 250 paintings by Geoffrey Holder, the man better known for theater, film and dance. Poet Ed Roberson "
        "on his lifelong friend, the sculptor Thaddeus Mosley, whose early work is at Karma's new Tribeca gallery. "
        "Photographer and director Gabriel Moses winning the British Fashion Council's Trailblazer Award at "
        "twenty-eight. Ibrahim Mahama, number one on ArtReview's Power 100 this year, building cultural hubs in "
        "Tamale, Ghana. And Reggie Burrows Hodges on how playing in a reggae band shaped the negative space in his "
        "paintings."),
 dict(title="Miami Art Week", ids=[
   "00000001To00O50bhP26ty", "00000001To00O50vLEYhlC", "00000001To00O51jOQeWlO", "00000001To00O50xmjS8ww"],
  intro="Four saves from Miami Art Week. Hypebeast's guide to the week, from a monumental disco ball installation at "
        "Faena Beach to Urs Fischer's sculptural lamps. Wynwood Walls' new program, Work in Progress, with seven new "
        "murals, live painting, and a giant sculpture by Thomas Dambo built from reclaimed wood. Derrick Adams and "
        "LEGO inviting Miami Beach to build a nine-foot unicorn pool float out of bricks. And Art Basel's account "
        "showing Studio Drift's robotic swarm at Zero 10, where visitors queue to step inside it."),
 dict(title="Art, money and influence", ids=[
   "00000001To00O51jZzYpI4", "00000001To00O505VxxruE", "00000001To00O50PTfgu9a"],
  intro="Three saves about the art world's money side. The last Da Vinci, Salvatore Mundi, sold for $450 million in "
        "2017, and what experts found when they took a closer look. Silencio, David Lynch's club in Paris, and how "
        "it became the place the art world parties fifteen years on. And ArtReview's Power 100 for 2026, the annual "
        "list of who shapes what gets seen."),
 dict(title="Institutions, challenged", ids=[
   "00000001To00O51jE0pmKc", "00000001To00O51jSvREDC", "00000001To00O517zijeGQ", "00000001To00O50vMA0lvG"],
  intro="Four saves about institutions and race this week. Shanita Brackett named permanent director of the "
        "Smithsonian's African American history museum, while the White House pushes executive orders on how history "
        "is presented. HUD opening investigations into 28 colleges over housing programs that celebrate racial and "
        "cultural identity. The Muscogee Nation Freedmen's citizenship case continuing in federal court in Oklahoma. "
        "And Milan's La Scala dropping blackface from Otello for the first time since the opera premiered in 1887."),
 dict(title="Space and earth, explained", ids=[
   "00000001To00O506IG6hu8", "00000001To00O506NZgiVW", "00000001To00O50aLTqKcw",
   "00000001To00O50bgviRJC", "00000001To00O51jY02k00"],
  intro="Five explainers about how things work, far away and close to home. An embroidered patch by Tony Oursler, "
        "Star*(life), launched to the International Space Station on a NASA cargo run. The unfamiliar physics of "
        "Neptune, where the weather beats Jupiter's and parts of the planet are hot. Theories on what exists outside "
        "the universe, from bubble universes to brane cosmology. Research suggesting the Maya's love of red cinnabar "
        "poisoned their own water supply with mercury. And why there are no green mammals."),
 dict(title="Math, drawn", ids=[
   "00000001To00O50LKFkOOI", "00000001To00O4Zl3MQDYs", "00000001To00O4ZW7BQQKY", "00000001To00O4ZV1WAgne"],
  intro="Four saves where math shows up as pictures. Sona, the geometrical storytelling tradition of the Chokwe "
        "people of Angola, told in a short reel. The mathematical art galleries from the 2027 Joint Mathematics "
        "Meetings in Chicago. Akiyoshi Kitaoka's illusions, where contrast reversals along thin edges make still "
        "shapes appear to move. And Steve Mould making forces visible with photoelastic discs and polarized light, "
        "the stress showing up like lightning inside the rubber."),
 dict(title="Listening", ids=[
   "00000001To00O50qhQjwac", "00000001To00O517D21CAU", "00000001To00O51k0WDTC8", "00000001To00O51jWjFek8"],
  intro="Four saves about sound. The BBC on Songs in the Key of Life, fifty years on, and how Stevie Wonder answered "
        "1970s despair with what the piece calls defiant joy. The Womack Sisters in matching yellow dresses, singing "
        "on COLORS. Maximum Sound, a four-night festival at Powerhouse Arts in Brooklyn with a 12-channel system that "
        "gives every sound a place to move. And Alvin Ailey's opening night, with a new 46-minute ballet set to "
        "Luther Vandross."),
 dict(title="The city, looked at closely", ids=[
   "00000001To00O50PIhG6wE", "00000001To00O51jJJlwbe", "00000001To00O506Nhi3NS"],
  intro="Three saves about looking at cities closely. An architect's tour of a 39-square-metre London home carved out "
        "of a derelict West Hampstead workshop. Alex Webb's Walking Blues, a new Aperture book of layered street "
        "photographs from American cities like Memphis. And Art of the New York Subway, 470 photographs of a century "
        "of public art underground."),
 dict(title="Wanted", ids=[
   "00000001To00O50bwHiPGE", "00000001To00O4YYBmrCLu", "00000001To00O506W00giA",
   "00000001To00O50vRS0bCw", "00000001To00O50qiNDtyU", "00000001To00O51bQHwlWM"],
  intro="Six things to want this week. Manuel Bañó's OBJ-05 chair, folded from hand-hammered copper with an oxidized "
        "patina. A cropped navy bomber with a knit American flag panel across the back. Buck Mason's 1970s-style down "
        "jacket made with Sierra Designs. IKEA's KULTURELL speaker, chrome shaped like a sound wave, sized to sit "
        "inside a Kallax shelf. LEGO's 1,837-piece Dune sandworm, out January 1. And Canon's Selphy CP1500, a small "
        "dye-sublimation photo printer."),
 dict(title="On the shelf", ids=[
   "00000001To00O510Rq9TNe", "00000001To00O510RRhPr2", "00000001To00O510S2bwRy",
   "00000001To00O505Twq7yo", "00000001To00O4ZUcJIohi"],
  intro="Five books saved this week. Tomi Adeyemi's Legacy of Orïsha trilogy, saved as its three covers: Children of "
        "Blood and Bone, Children of Virtue and Vengeance, and Children of Anguish and Anarchy. Gravity and Other "
        "Substances, Daniel Liévano's visual poem about happiness and dreams, via Maria Popova. And the catalog for "
        "Erick Meyenberg's exhibition The Wheel Bears No Resemblance to a Leg."),
 dict(title="Free to read", ids=[
   "00000001To00O51ojQSyUU", "00000001To00O50a9PD4re", "00000001To00O50qp5QDdK"],
  intro="Three places to read for nothing. Project Gutenberg's library of free texts. The Public Domain Review's "
        "countdown of what enters the public domain in 2027. And the New Yorker on how the Stanford Encyclopedia of "
        "Philosophy, a free reference work, became the standard in its field."),
 dict(title="Make the work", ids=[
   "00000001To00O5079cDcDS", "00000001To00O519K9mkjS", "00000001To00O4ZfpdoL0k"],
  intro="Three saves about getting art made. Jerry Saltz at an ARTnews talk: ideas are cheap, use what you can "
        "afford, finish the work. A talk arguing that art is not optional, that it is a bodily experience and not an "
        "intellectual one. And a potter throwing on a mini wheel and firing in a microwave kiln the same day, because "
        "most of the rules about clay are myths."),
]
TAG_BLURB = {
 "The Math of African Storytelling": "Geometry, algorithms, philosophy and folktales: sona, the storytelling tradition of the Chokwe people of Angola, in a short reel.",
 "uzu": "A high-performance inference engine for AI models, so you can run AI inside your own app with no inference costs.",
 "chrome-devtools-mcp": "Chrome DevTools for coding agents: lets Claude, Cursor or Copilot control and inspect a live Chrome browser, as an MCP server or a CLI.",
 "Al Pacino Screen Grab with Subtitle": "Al Pacino in episode one of Hunters, subtitled: “Living well is the best revenge.”",
 "The Secret Formula for Cinematic iPhone Videos": "Filmmaker Kirk on shooting cinematic footage with only an iPhone: the rig, the Blackmagic Camera app settings, lighting, and the grade in DaVinci Resolve.",
 "Pottery thrown on a mini wheel and fired in a microwave kiln": "Thrown on a mini wheel and fired the same day in a microwave kiln, by a potter who says most of the rules about clay are myths.",
}
# ------------------------------------------------------------------------------------------

WORDS = {1:"one",2:"two",3:"three",4:"four",5:"five",6:"six",7:"seven",8:"eight",9:"nine",10:"ten",
         11:"eleven",12:"twelve",13:"thirteen",14:"fourteen",15:"fifteen",16:"sixteen",17:"seventeen",18:"eighteen"}
ORD = ["one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve","thirteen","fourteen"]

# id -> title verification: READ THIS before trusting the build
print("=== id→title verification ===")
all_ids = [i for s in PICTURE_SECTIONS + STORIES for i in s["ids"]]
assert len(all_ids) == len(set(all_ids)), "an id appears in more than one section"
for sec in PICTURE_SECTIONS + STORIES:
    print(f"[{sec['title']}]")
    for oid in sec["ids"]:
        o = by_id.get(oid)
        print("   ", "OK " if o else "MISSING ", oid[-8:], clean(o.get("title"))[:70] if o else "NOT IN WEEK",
              "| img:" + (man.get(oid, {}).get("method") or "?"))

used, pics, textcards = set(), 0, 0
def place(oid):
    global pics, textcards
    if oid in used: return None
    used.add(oid)
    o = by_id.get(oid)
    if o is None:
        print("MISSING id:", oid); return None
    img = (ASSETS / Path(man.get(oid, {}).get("img") or "x").name)
    img_rel = man[oid]["img"] if (man.get(oid, {}).get("img") and img.exists() and img.stat().st_size > 3000) else None
    if img_rel: pics += 1
    else: textcards += 1; print("  noimg:", oid[-8:], clean(o.get("title"))[:50])
    return card_html(o, img_rel)

def section_html(sec, eyebrow, unit):
    parts = [c for c in (place(oid) for oid in sec["ids"]) if c]
    label = f"{WORDS[len(parts)]} {unit}"
    return f'''
<section class="story">
  <div class="eyebrow">{esc(eyebrow)} · {esc(label)}</div>
  <h2>{esc(sec["title"])}</h2>
  <p class="intro">{esc(sec["intro"])}</p>
  <div class="grid">{"".join(parts)}</div>
</section>''', len(parts)

sections_html, n_pic = [], 0
for i, sec in enumerate(PICTURE_SECTIONS):
    h, n = section_html(sec, f"Pictures · {ORD[i]}", "pictures"); sections_html.append(h); n_pic += n
stories_html, n_read = [], 0
for i, sec in enumerate(STORIES):
    eyebrow = "Reading · top story" if sec.get("top") else f"Reading · {ORD[i - 1 if STORIES[0].get('top') else i]}"
    h, n = section_html(sec, eyebrow, "items"); stories_html.append(h); n_read += n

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
  .cap .t:hover {{ text-decoration:underline; }}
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
  }}
</style>
</head>
<body>
<div class="page">
  <header class="masthead">
    <p class="kicker">Issue No. {N} &nbsp;·&nbsp; Week of {WEEK} &nbsp;·&nbsp; From your MyMind saves</p>
    <h1>One Piece of MyMind</h1>
    <p class="deck">One week of your saves, arranged into {WORDS[len(PICTURE_SECTIONS)]} picture themes and {WORDS[len(STORIES)]} reading stories. Nothing repeats, and nothing is here by accident.</p>
  </header>
  {"".join(sections_html)}

  <section class="story">
    <div class="eyebrow">The reading · {WORDS[len(STORIES)]} stories</div>
    <h2>The reading</h2>
    <p class="intro">The written side of the week: the articles and videos, grouped by what they share.</p>
    {"".join(stories_html)}
  </section>

  <footer>
    Built from {len(objs)} MyMind saves for the week &nbsp;·&nbsp; {pics} pictures and {textcards} text entries across {WORDS[len(PICTURE_SECTIONS)]} picture
    themes and {WORDS[len(STORIES)]} reading stories, {placed} saves placed &nbsp;·&nbsp; pictures come from MyMind's own stored images and each page's
    own preview &nbsp;·&nbsp; <a href="../" style="color:var(--red-dim)">the archive</a> holds every issue.
  </footer>
</div>
</body>
</html>'''

HTML_PATH.write_text(html, encoding="utf-8")
print(f"\nHTML written: {HTML_PATH} ({HTML_PATH.stat().st_size} bytes)")
print(f"pictures: {pics} | text entries: {textcards} | placed: {placed} of {len(objs)} | picture themes: {len(PICTURE_SECTIONS)} ({n_pic}) | reading stories: {len(STORIES)} ({n_read})")

if "--pdf" in sys.argv:
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF_PATH}", f"file://{HTML_PATH}"], capture_output=True, timeout=240)
    print(f"PDF: {PDF_PATH} ({PDF_PATH.stat().st_size if PDF_PATH.exists() else 0} bytes)")
