#!/usr/bin/env python3
"""Build the One Piece of MyMind archive (repo root index.html).
Reads every issue-*/index.html, extracts metadata, writes a searchable archive page.
Search activates automatically at 4+ issues; below that it shows a stub.
Search matches issue numbers, weeks and theme names (shows the issue card) and
piece titles and descriptions (lists each piece with a link to its issue)."""
import html as htmlmod, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # generator/ lives in repo root
SEARCH_AT = 4
# strip tags first, then turn HTML entities (&quot; &amp; ...) back into their characters
strip = lambda s: re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", s))).strip()

issues = []
for d in sorted(ROOT.glob("issue-*")):
    idx = d / "index.html"
    if not idx.exists():
        continue
    html = idx.read_text(encoding="utf-8")
    n = int(d.name.split("-")[1])
    kick = re.search(r'<p class="kicker">(.*?)</p>', html, re.S)
    kicker = strip(kick.group(1)).replace("\xa0", " ") if kick else ""
    week = re.search(r"Week of (.*?)(?:\s*·|\s*</)", kicker, re.S)
    week = week.group(1).strip() if week else kicker
    themes = [strip(m) for m in re.findall(r"<h2>([^<]+)</h2>", html)]
    themes = [t for t in themes if t not in ("The reading",)]
    # an issue marks its cover with data-cover on a card; without the mark, the first picture in the issue is the cover
    img = (re.search(r'<figure[^>]*data-cover="1"[^>]*>\s*<img src="(assets/[^"]+)"', html)
           or re.search(r'src="(assets/[^"]+)"', html))
    cover = f"{d.name}/{img.group(1)}" if img else ""
    cards = re.findall(r'<a class="t"[^>]*>(.*?)</a><span class="s">(.*?)</span>', html, re.S)
    issues.append(dict(n=n, url=f"{d.name}/", week=week, themes=themes, cover=cover,
                       cards=[dict(t=strip(t), s=strip(s)) for t, s in cards]))

issues.sort(key=lambda i: i["n"])
data = json.dumps(issues, ensure_ascii=False).replace("</", "<\\/")   # keep "</script>" out of the data
count = len(issues)
search_on = count >= SEARCH_AT

def issue_card(i):
    theme_line = " · ".join(i["themes"][:6]) + ("…" if len(i["themes"]) > 6 else "")
    return (f'<a class="issuecard" href="{i["url"]}">'
            f'<img src="{i["cover"]}" alt="Issue {i["n"]} cover">'
            f'<span class="inum">Issue No. {i["n"]}</span>'
            f'<span class="iweek">{i["week"]}</span>'
            f'<span class="ithemes">{theme_line}</span></a>')

stub = (f'<input id="q" type="text" disabled placeholder="Search arrives at Issue {SEARCH_AT} — '
        f'{count} of {SEARCH_AT} issues so far">')
live = '<input id="q" type="text" placeholder="Search issues, themes, and cards">'

# Search JS lives in its own file (one escaping layer only); __DATA__ is swapped for the issues JSON.
script = ('<script>\n' + (Path(__file__).parent / 'archive_search.js').read_text(encoding='utf-8') + '\n</script>')
script = script.replace('__DATA__', data)

html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>One Piece of MyMind · The Archive</title>
<style>
  :root {{ --bg:#060505; --red:#e5322d; --red-deep:#cf2d27; --red-dim:#9c201b; --red-line:#571311; }}
  * {{ box-sizing:border-box; }}
  html {{ background:var(--bg); }}
  body {{ margin:0; background:var(--bg); color:var(--red); font-family:Georgia,'Times New Roman',serif; line-height:1.5; }}
  .page {{ max-width:1100px; margin:0 auto; padding:46px 36px 90px; }}
  header.masthead {{ border-bottom:1px solid var(--red-line); padding:10px 0 30px; }}
  .kicker {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:11px; letter-spacing:3px;
             text-transform:uppercase; color:var(--red-dim); margin:0 0 16px; }}
  h1 {{ font-size:64px; line-height:1.0; margin:0 0 14px; font-weight:700; letter-spacing:-1px; color:var(--red); }}
  .deck {{ font-size:18px; color:var(--red-deep); margin:0; font-style:italic; }}
  .searchbar {{ margin:34px 0 40px; }}
  #q {{ width:100%; max-width:560px; background:#0d0b0b; color:var(--red); border:1px solid var(--red-line);
        padding:12px 16px; font-size:15px; font-family:Georgia,serif; outline:none; }}
  #q:disabled {{ color:var(--red-dim); }}
  #q::placeholder {{ color:var(--red-dim); }}
  .issues {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:36px 26px; }}
  .issuecard {{ display:flex; flex-direction:column; text-decoration:none; }}
  /* Archive covers are orbs (EST, 2026-12-05): circle at full card width. Issue pages keep 4:3 rectangles. */
  .issuecard img {{ width:100%; aspect-ratio:1/1; object-fit:cover; object-position:50% 42%; border-radius:50%;
                    border:1px solid var(--red-line); filter:grayscale(14%) contrast(1.04); }}
  .issuecard .inum {{ font-size:20px; font-weight:700; color:var(--red); margin-top:12px; }}
  .issuecard .iweek {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:10.5px; letter-spacing:1.6px;
                       text-transform:uppercase; color:var(--red-dim); margin-top:4px; }}
  .issuecard .ithemes {{ font-size:13.5px; color:var(--red-deep); margin-top:8px; }}
  .noresults {{ display:none; margin-top:8px; color:var(--red-deep); font-style:italic; }}
  #results .count {{ font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:11px; letter-spacing:2px;
                    text-transform:uppercase; color:var(--red-dim); margin:0 0 16px; }}
  #results .issues {{ margin-bottom:30px; }}
  .hit {{ display:block; text-decoration:none; padding:14px 0; border-top:1px solid var(--red-line); }}
  .hit:last-of-type {{ border-bottom:1px solid var(--red-line); }}
  .hit .hissue {{ display:block; font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:10.5px; letter-spacing:1.6px;
                 text-transform:uppercase; color:var(--red-dim); }}
  .hit .ht {{ display:block; font-size:18px; font-weight:700; color:var(--red); margin-top:4px; }}
  .hit .hs {{ display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;
              font-size:14px; color:var(--red-deep); margin-top:4px; }}
  .hit:hover .ht {{ text-decoration:underline; }}
  mark {{ background:var(--red); color:#000; padding:0 2px; }}
  footer {{ margin-top:90px; border-top:1px solid var(--red-line); padding-top:18px;
            font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-size:12px; color:var(--red-dim); }}
  ::selection {{ background:var(--red); color:#000; }}
</style>
</head>
<body>
<div class="page">
  <header class="masthead">
    <p class="kicker">The Archive &nbsp;·&nbsp; {count} issue{'s' if count != 1 else ''}</p>
    <h1>One Piece of MyMind</h1>
    <p class="deck">Every issue of the weekly zine built from your MyMind saves.</p>
  </header>
  <div class="searchbar">{live if search_on else stub}</div>
  <div id="results"></div>
  <div class="issues" id="issues">
    {"".join(issue_card(i) for i in issues)}
  </div>
  <p class="noresults" id="noresults">Nothing matches that. Try one word, or an issue number like "issue 3".</p>
  <footer>Weekly issues are added as they ship.{'' if search_on else f' Search arrives at Issue {SEARCH_AT}.'}</footer>
</div>
{script}
</body>
</html>'''
(ROOT / "index.html").write_text(html, encoding="utf-8")
print(f"archive written: {count} issues, search {'ON' if search_on else 'stub (activates at ' + str(SEARCH_AT) + ')'}")
