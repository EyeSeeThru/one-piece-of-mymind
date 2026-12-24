# One Piece of MyMind — Security & Privacy

## Threat model

**Top asset: the privacy rule — objects tagged `private`, `noshare`, `mine`,
or `nsfw` must never appear in a published issue.** This repo is public
(github.com/EyeSeeThru/one-piece-of-mymind); a leak means private MyMind saves
(or their images) become publicly visible. Secondary assets: no tracking
hotlinks (image fetches would leak reader IPs / save provenance to third
parties), and no personal MyMind credentials in the repo.

## Controls (as they exist today)

- **Build-time re-filtering:** every `build_issue_<N>.py` (issues 2–7)
  defines `BAD_TAGS = {private, noshare, mine, nsfw}` and a `flagged()`
  predicate that drops any object whose tags intersect it. The filter runs
  again at build time even though inputs are supposed to be pre-filtered, so
  an upstream filter miss is caught before rendering.
- Tag matching lowercases names and accepts tags as dicts or strings.
- Images are stored locally under `issue-<N>/assets/`; `scripts/verify.sh`
  fails the build if a hotlinked `<img>` appears or a referenced file is
  missing.
- No API tokens, cookies, or MyMind credentials appear in the repo; builders
  read from local scratch/vault files only.

## Gaps

- The tag exclusion is applied by string match on tag names; a renamed,
  case-mangled-in-a-new-way, or newly-named private tag would not match.
- Nothing verifies the *published HTML* is free of excluded content; the
  control lives entirely in the builder step (though `verify.sh` does check
  image locality).

## Open questions for EST

1. Published issues contain `access.mymind.com/everything#<objectId>` links
   (issue-6 has 26, issues 1–3 have a few, 4–5 none), exposing MyMind object
   IDs publicly (they require EST's login to resolve, but the IDs are
   visible). Is that acceptable, or should these links be stripped?
2. Is there an upstream (pre-scratch) filter that applies BAD_TAGS, and can it
   be trusted, or is the builder's re-filter the only real control?
3. Should `scripts/verify.sh` also assert that no `access.mymind.com` links or
   excluded-tag names appear in published HTML?
4. Issue 1 has no per-issue builder in `generator/` (builders start at issue
   2) — how was issue 1 produced, and was the tag filter applied to it?

## Resolved
- MyMind object-ID links (access.mymind.com/everything#...) removed from all published issues 2026-12-24; verify.sh now fails if any reappear.
