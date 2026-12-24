# One Piece of MyMind — Product

A weekly personal zine: one issue per week, each curating a small set of
pictures and reading saved in EST's MyMind account during that week.

- **Issues 1–7 live in `issue-<N>/index.html`**, each with its own local
  `assets/` directory (all images are stored in-repo, never hotlinked).
- **`index.html` at the repo root is the archive**: a searchable index of all
  issues. Search activates automatically at 4+ issues (built by
  `generator/build_archive.py`; logic in `generator/archive_search.js`).
- Each issue is organized into themed picture sections plus a reading section,
  with short editorial intros.

## Pipeline

1. Week's MyMind saves are exported to scratch inputs
   (`~/.hermes/cache/scratch/opom-issue<N>/`).
2. `generator/build_issue_<N>.py` renders the issue HTML (4:3 card
   composition, crops/composites via PIL; optional PDF via headless Chrome)
   and writes vault copies to the EyeOS Obsidian vault.
3. `generator/add_nav.py` wires the Previous/Next chain between issues.
4. `generator/build_archive.py` regenerates the root archive from all issues.

There is no build system, package.json, or test framework — plain static HTML
plus per-issue Python builders. `scripts/verify.sh` is the only automated
check.
