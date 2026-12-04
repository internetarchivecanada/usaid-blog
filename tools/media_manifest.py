#!/usr/bin/env python3
"""List the photos that are in public/media/ with their sizes, in data/media-manifest.tsv.

The build shows only photos named in that list, so it gives the same pages on a machine that has no photos.
A file that is not a real image (a saved error page, say) is left out and reported.

    python3 tools/media_manifest.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")


def main():
    rows, bad = [], []
    for folder, _, files in os.walk(os.path.join(PUB, "media")):
        for name in files:
            f = os.path.join(folder, name)
            rel = os.path.relpath(f, PUB)
            if name.endswith((".part", ".log", ".mp4", ".webm")) or "/video/" in rel:
                continue
            try:
                with Image.open(f) as im:
                    w, h = im.size
                rows.append("%s\t%d\t%d\t%d\n" % (rel, w, h, os.path.getsize(f)))
            except Exception:
                bad.append(rel)
    rows.sort()
    with open(os.path.join(ROOT, "data/media-manifest.tsv"), "w", encoding="utf-8") as out:
        out.writelines(rows)
    print(len(rows), "photos listed;", len(bad), "files that are not images")
    for b in bad[:20]:
        print("  not an image:", b)


if __name__ == "__main__":
    main()
