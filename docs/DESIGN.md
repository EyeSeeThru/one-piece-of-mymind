# One Piece of MyMind — Design

## Visual

- Dark "gallery" look: black page background, images presented as 4:3 cards.
- Card composition is deterministic per image type: plain center crop for
  near-4:3 pictures; the whole picture letterboxed on the page black for wide,
  square or portrait ones; multi-photo posts become a row of two/three or a
  2×2 grid so no title or subject is cut off.
- Typography: Helvetica Neue stack, letterspaced uppercase kicker lines.
- Navigation: every issue (after 1) links back to the previous issue; the
  archive page links forward to each issue.

## Code layout

- `issue-<N>/index.html` + `issue-<N>/assets/` — published, self-contained.
- `generator/build_issue_<N>.py` — one builder per issue; edits per issue are
  `WEEK` and the input file paths. Builders embed the section selection and
  intros (or read them from `generator/issue<N>_*.json`).
- `generator/build_archive.py` + `archive_search.js` — root archive page;
  scrapes each issue HTML (kicker/week/themes/cards) rather than keeping a
  separate metadata store.
- `scripts/verify.sh` — deterministic checks: every local `src`/`href` in an
  issue resolves to a real file, no hotlinked `<img>`, issue numbering matches
  directory names, and the Previous-issue nav chain is intact.

## Conventions

- Images are re-encoded and stored locally per issue; original-source URLs are
  kept only as citation links (`domain()` shown on cards).
- Counts shown on a page are computed from what actually renders, not
  hardcoded.
