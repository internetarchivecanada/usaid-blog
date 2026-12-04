#!/usr/bin/env python3
"""Fetch saved copies from the Wayback Machine, a few at a time, and keep them on disk.

Reads a worklist (tab-separated: capture timestamp, original address, path to write under the output folder) and
fetches each capture in its original form (the `id_` address, which returns the bytes as they were saved, with no
Wayback Machine toolbar or rewritten links). Safe to stop and start again: files already on disk are skipped.

    python3 tools/harvest.py worklist.tsv outdir [workers] [first] [last]

Standard library only, so it runs on the studio's system Python as well.
"""
import gzip
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Wayback Machine Labs rebuild; info@archive.org)"
lock = threading.Lock()


def fetch(ts, url, out, min_size):
    if os.path.exists(out) and os.path.getsize(out) >= min_size:
        return "have"
    quoted = urllib.parse.quote(url, safe=":/?&=%#+,;@!$'()*~")
    address = "https://web.archive.org/web/%sid_/%s" % (ts, quoted)
    if not address.startswith("https://web.archive.org/web/"):
        return "FAIL not a Wayback Machine address"
    err = ""
    for attempt in range(4):
        try:
            req = urllib.request.Request(address, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                body = r.read()
                final = r.geturl()
            if body[:2] == b"\x1f\x8b" and not out.endswith((".gz", ".tgz")):
                # some captures hold the page still gzip-compressed, as the server sent it
                try:
                    body = gzip.decompress(body)
                except OSError:
                    pass
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out + ".part", "wb") as f:
                f.write(body)
            os.replace(out + ".part", out)
            got = final.split("/web/")[1].split("id_/")[0] if "/web/" in final else ts
            return "ok %d %s" % (len(body), got)
        except urllib.error.HTTPError as e:
            err = "HTTP %d" % e.code
            if e.code in (404, 403):
                break
        except Exception as e:  # timeouts, resets
            err = str(e)[:80]
        time.sleep(8 * (attempt + 1))
    return "FAIL " + err


def worker(items, outdir, log, min_size):
    while True:
        with lock:
            if not items:
                return
            ts, url, rel = items.pop()
        res = fetch(ts, url, os.path.join(outdir, rel), min_size)
        with lock:
            log.write("%s\t%s\t%s\t%s\n" % (ts, url, rel, res))
            log.flush()
        if res != "have":
            time.sleep(1.0)


def main():
    worklist, outdir = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    rows = [line.rstrip("\n").split("\t") for line in open(worklist, encoding="utf-8") if line.strip()]
    first = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    last = int(sys.argv[5]) if len(sys.argv) > 5 else len(rows)
    items = [tuple(r[:3]) for r in rows[first:last]][::-1]
    min_size = 200
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "harvest.log"), "a", encoding="utf-8") as log:
        threads = [threading.Thread(target=worker, args=(items, outdir, log, min_size)) for _ in range(workers)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()


if __name__ == "__main__":
    main()
