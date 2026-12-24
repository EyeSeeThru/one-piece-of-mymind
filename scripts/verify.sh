#!/usr/bin/env bash
# One Piece of MyMind — deterministic verify. Checks every issue's HTML against its own files.
# Exit non-zero on failure. Red output = mechanical problem, no judgment needed.
set -u
cd "$(dirname "$0")/.."
fail=0
note() { echo "FAIL: $*"; fail=1; }

issues=$(ls -d issue-*/ 2>/dev/null | sort -V)
[ -n "$issues" ] || { note "no issue dirs"; exit 1; }

for d in $issues; do
  html="$d/index.html"
  [ -f "$html" ] || { note "$html missing"; continue; }
  [ -d "$d/assets" ] || note "$d: no assets dir"

  # every local src/href target must exist
  grep -oE '(src|href)="[^"]+"' "$html" | sed 's/.*="//;s/"$//' | while read -r t; do
    case "$t" in
      http*|\#|mailto:*) ;;
      ..|../*|./|./*)
        # relative link outside the issue dir (nav to other issues / archive)
        target="$d$t"
        target="${target%/*}/"
        [ -e "${target%/}/index.html" ] || [ -e "${target%/}" ] || [ -e "$target" ] || echo "FAIL: $d: nav target missing: $t"
        ;;
      assets/*)
        [ -f "$d$t" ] || echo "FAIL: $d: referenced file missing: $t"
        ;;
    esac
  done

  # images must be local (privacy: no hotlinks)
  grep -oE '<img[^>]+src="http[^"]+"' "$html" | head -1 | grep -q . && note "$d: hotlinked <img> found (images must be local)"

  # privacy: no MyMind object links (EST decision 2026-12-24 — removed from all published issues)
  grep -q 'access.mymind.com' "$html" && note "$d: MyMind object link found (strip it)"

  # issue numbering: dir name matches <title> issue number if present
  n=$(echo "$d" | sed 's/issue-//;s/\/\/$//;s/\/$//')
  grep -q "Issue $n" "$html" || note "$d: 'Issue $n' not found in page text/title"
done

# nav chain: each issue links to the previous one (except issue-1)
prev=""
for d in $issues; do
  if [ -n "$prev" ]; then
    grep -q "issue-$prev/" "$d/index.html" || note "$d: no nav link back to issue-$prev"
  fi
  prev=$(echo "$d" | sed 's/issue-//;s/\/$//')
done

if [ "$fail" -eq 0 ]; then echo "VERIFY OK"; else echo "VERIFY FAILED"; exit 1; fi
