#!/bin/sh
# Bring what the studio has copied so far to this machine: saved post pages, the record of which capture each
# came from, and the photos. Safe to run again and again.
set -e
cd "$(dirname "$0")/.."
rsync -a --exclude "*.part" studioj:usaid-blog-work/raw/posts/ raw/posts/
ssh studioj 'cat ~/usaid-blog-work/raw/harvest.log' > raw/harvest.studio.log
python3 - <<'PY'
seen = set(open("raw/harvest.log").read().splitlines())
new = [l for l in open("raw/harvest.studio.log").read().splitlines() if l not in seen]
open("raw/harvest.log", "a").write("".join(l + "\n" for l in new))
print("log lines added:", len(new))
PY
rm -f raw/harvest.studio.log
mkdir -p public/media
rsync -a --exclude "*.part" --exclude harvest.log studioj:usaid-blog-work/public/media/ public/media/ 2>/dev/null || true
echo "post pages here: $(find raw/posts -name '*.html' | wc -l)   photos here: $(find public/media -type f | wc -l)"
