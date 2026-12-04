#!/usr/bin/env python3
"""Read the saved post pages (raw/posts/YYYY/MM/slug.html) and write one record per post in data/posts/.

From each saved page it keeps what the blog itself showed for the post: the title, the "Posted by" name, the date,
the text with its photos and captions, and the topics and tags. Reader comments, the sidebar, the share buttons and
the Facebook "like" frame are left out. Nothing is added or reworded.

    python3 tools/parse.py            # every page in raw/posts
    python3 tools/parse.py 2013/05    # only pages whose path contains this text

The text is passed through a strict allow-list (the tags in KEEP below), so no script, style or frame from the
saved page reaches the rebuilt page.
"""
import glob
import gzip
import html
import json
import os
import re
import sys
import urllib.parse
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://blog.usaid.gov"
MONTHS = "january february march april may june july august september october november december".split()

KEEP = {
    "p", "h2", "h3", "h4", "h5", "ul", "ol", "li", "blockquote", "pre", "table", "thead", "tbody", "tr", "th", "td",
    "figure", "figcaption", "a", "em", "strong", "sup", "sub", "br", "hr", "img", "cite", "code", "del", "caption",
}
RENAME = {"i": "em", "b": "strong", "h1": "h2", "h6": "h5", "strike": "del", "s": "del", "tfoot": "tbody"}
BLOCK = {"p", "h2", "h3", "h4", "h5", "ul", "ol", "blockquote", "pre", "table", "figure", "hr"}
VOID = {"br", "hr", "img"}
DROP = {"script", "style", "form", "noscript", "select", "textarea", "button", "svg", "map"}
ALIGN = {"alignleft", "alignright", "aligncenter"}


def absolute(u):
    u = html.unescape(u or "").strip()
    u = re.sub(r"^https?://(www\.)?usaid\.gov/cgi-bin/goodbye\?", "", u)  # USAID's "you are leaving" wrapper
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return BASE + u
    if re.match(r"^(https?:|mailto:|#)", u):
        return u
    if re.match(r"^[\w.-]+\.[a-z]{2,}(/|$)", u):
        return "http://" + u
    return ""


def video_of(src):
    m = re.search(r"(?:youtube(?:-nocookie)?\.com/(?:embed/|v/|watch\?(?:.*&)?v=)|youtu\.be/)([\w-]{11})", src or "")
    if m:
        return "youtube", m.group(1)
    m = re.search(r"vimeo\.com/(?:video/)?(\d{6,})", src or "")
    if m:
        return "vimeo", m.group(1)
    return None


class Content(HTMLParser):
    """Turns the inside of the blog's post-content box into clean HTML built only from the tags in KEEP."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.open = []  # kept tags now open in the output
        self.drop = 0
        self.captions = []  # stack: True while inside a WordPress caption box
        self.divs = []  # for each open <div>: what we opened in the output for it ('figure' or '')
        self.images = []
        self.videos = []
        self.frames = []
        self.obj = None  # set while inside an <object> (an old Flash player)
        self.broken = 0  # links dropped because their markup in the saved page is broken

    def emit(self, s):
        self.out.append(s)

    def close_to(self, tag):
        if tag not in self.open:
            return
        while self.open:
            t = self.open.pop()
            self.emit("</%s>" % t)
            if t == tag:
                return

    def start(self, tag, attrs=""):
        if tag in BLOCK and "p" in self.open:
            self.close_to("p")
        if tag == "li" and "li" in self.open:
            # close the previous item of the same list
            for t in reversed(self.open):
                if t in ("ul", "ol"):
                    break
                if t == "li":
                    self.close_to("li")
                    break
        self.emit("<%s%s>" % (tag, attrs))
        if tag not in VOID:
            self.open.append(tag)

    def video(self, src):
        v = video_of(src)
        if v:
            self.close_to("p")
            self.videos.append({"kind": v[0], "id": v[1]})
            self.emit('<video-here kind="%s" id="%s"></video-here>' % v)
            return True
        return False

    def frame(self, src):
        self.frames.append(src)
        self.close_to("p")
        self.emit('<frame-here src="%s"></frame-here>' % html.escape(src, quote=True))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in DROP:
            self.drop += 1
        if self.drop:
            return
        classes = (a.get("class") or "").split()
        if tag == "div":
            if "wp-caption" in classes:
                align = [c for c in classes if c in ALIGN]
                self.start("figure", ' class="%s"' % align[0] if align else "")
                self.divs.append("figure")
                self.captions.append(True)
            else:
                self.divs.append("")
            return
        if tag == "object":
            # an old Flash player: its address is in the tag or in the <param> and <embed> tags inside it
            self.obj = {"done": False, "url": absolute(a.get("data") or "")}
            self.obj["done"] = bool(self.obj["url"]) and self.video(self.obj["url"])
            return
        if tag == "param":
            if self.obj is not None and a.get("name") in ("movie", "src", "flashvars"):
                val = a.get("value") or ""
                if not self.obj["done"] and self.video(absolute(val) or urllib.parse.unquote(val)):
                    self.obj["done"] = True
                elif a.get("name") != "flashvars" and not self.obj["url"]:
                    self.obj["url"] = absolute(val)
            return
        if tag in ("iframe", "embed"):
            src = absolute(a.get("src") or a.get("data-src") or "")
            if self.obj is not None:
                if not self.obj["done"] and self.video(src):
                    self.obj["done"] = True
                elif not self.obj["url"]:
                    self.obj["url"] = src
            elif not self.video(src) and src and "facebook.com/plugins" not in src:
                self.frame(src)
            return
        tag = RENAME.get(tag, tag)
        if tag == "p" and "wp-caption-text" in classes:
            self.close_to("p")
            self.start("figcaption")
            return
        if tag == "img":
            src = absolute(a.get("src") or a.get("data-src") or "")
            if not src or "/wp-includes/images/smilies" in src or "feeds.feedburner" in src or a.get("width") == "1":
                return
            full = ""
            widths = []
            for part in (a.get("srcset") or "").split(","):
                bits = part.split()
                if len(bits) == 2 and bits[1].endswith("w"):
                    widths.append((int(re.sub(r"\D", "", bits[1]) or 0), absolute(bits[0])))
            img = {"src": src, "alt": (a.get("alt") or "").strip(), "srcset": sorted(widths)}
            if self.link_stack and self.link_stack[-1] and re.search(r"\.(jpe?g|png|gif)$", self.link_stack[-1], re.I):
                img["full"] = self.link_stack[-1]
            align = [c for c in classes if c in ALIGN]
            if align:
                img["align"] = align[0]
            self.images.append(img)
            self.emit('<img-here n="%d">' % (len(self.images) - 1))
            return
        if tag == "a":
            # A few saved pages have a link whose markup is broken (a missing quote or ">"), which makes the browser
            # swallow words into the address. Such a link is dropped, and the post is marked so its page says so.
            if any("<" in k or ">" in k or (v and ("<" in v or ">" in v)) for k, v in attrs):
                self.broken += 1
                self.link_stack.append("")
                return
            href = absolute(a.get("href") or "")
            self.link_stack.append(href)
            if href:
                if "a" in self.open:
                    self.close_to("a")
                self.start("a", ' href="%s"' % html.escape(href, quote=True))
            return
        if tag in KEEP:
            extra = ""
            if tag in ("td", "th"):
                for k in ("colspan", "rowspan"):
                    if (a.get(k) or "").isdigit():
                        extra += ' %s="%s"' % (k, a[k])
            self.start(tag, extra)

    link_stack = []

    def handle_endtag(self, tag):
        if tag in DROP:
            self.drop = max(0, self.drop - 1)
            return
        if self.drop:
            return
        if tag == "object":
            if self.obj is not None and not self.obj["done"]:
                self.frame(self.obj["url"])
            self.obj = None
            return
        if tag == "div":
            if self.divs and self.divs.pop() == "figure":
                self.close_to("figure")
                if self.captions:
                    self.captions.pop()
            return
        if tag == "a":
            if self.link_stack:
                self.link_stack.pop()
            self.close_to("a")
            return
        tag = RENAME.get(tag, tag)
        if tag == "p" and "figcaption" in self.open and "p" not in self.open:
            self.close_to("figcaption")
            return
        if tag in KEEP and tag not in VOID:
            self.close_to(tag)

    def handle_data(self, data):
        if not self.drop:
            self.emit(html.escape(data, quote=False))

    def result(self):
        while self.open:
            self.emit("</%s>" % self.open.pop())
        t = "".join(self.out)
        t = t.replace("\xa0", " ")
        t = re.sub(r"<(p|h[2-5]|li|em|strong|figcaption|blockquote|a[^>]*)>\s*(<br>\s*)*</(p|h[2-5]|li|em|strong|figcaption|blockquote|a)>", "", t)
        t = re.sub(r"<p>(\s|<br>)+", "<p>", t)
        t = re.sub(r"(\s|<br>)+</p>", "</p>", t)
        t = re.sub(r"<p>\s*</p>", "", t)
        t = re.sub(r"(<br>\s*){3,}", "<br><br>", t)
        t = re.sub(r"[ \t]+\n", "\n", t)
        t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip()


def inner_div(t, start):
    """The text inside the <div ...> that opens at or after `start`, up to its matching </div>."""
    i = t.find(">", start) + 1
    depth, pos = 1, i
    for m in re.finditer(r"<(/?)div\b", t[i:], flags=re.I):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return t[i : i + m.start()]
        pos = i + m.end()
    return t[i:]


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse_date(text):
    m = re.search(r"([A-Z][a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", text)
    if m and m.group(1).lower() in MONTHS:
        return "%s-%02d-%02d" % (m.group(3), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)))
    return ""


def parse(t):
    """Returns the post's record, or None if the page is not a post page of the blog.

    The blog had two page designs in the saved copies. The later one (most copies, 2013 to 2023) marks the title
    `post-title` and the text `post-content`; the earlier one (copies from 2011 and 2012) marks them `entry-title`
    and `entry-content`.
    """
    m = re.search(r'<h1 class="post-title"[^>]*>(.*?)</h1>', t, flags=re.S)
    c = t.find('class="post-content"')
    old = False
    if not m or c < 0:
        m = re.search(r'<h[12] class="entry-title"[^>]*>(.*?)</h[12]>', t, flags=re.S)
        c = t.find('class="entry-content')
        old = True
        if not m or c < 0:
            return None
    post = {"title": clean(m.group(1)), "design": "earlier" if old else "later"}
    if old:
        a = re.search(r'<span class="author vcard">(.*?)</span>', t, flags=re.S)
        by = a.group(1) if a else ""
        d = re.search(r'class="published-time" title="([^"]+)"', t)
        when = parse_date(d.group(1)) if d else ""
    else:
        a = re.search(r'<div class="post-author"[^>]*>(.*?)</div>', t, flags=re.S)
        by = a.group(1) if a else ""
        when = parse_date(clean(by.split("</a>")[-1])) or parse_date(clean(by))
    al = re.search(r'<a [^>]*href="[^"]*/author/([^/"]+)/?"[^>]*>(.*?)</a>', by, flags=re.S)
    post["author"] = clean(al.group(2)) if al else ""
    post["author_slug"] = al.group(1) if al else ""
    post["date"] = when
    p = Content()
    p.link_stack = []
    p.feed(inner_div(t, t.rfind("<div", 0, c)))
    post["html"] = p.result()
    post["images"], post["videos"], post["frames"] = p.images, p.videos, p.frames
    post["broken_links"] = p.broken
    post["topics"], post["tags"] = [], []
    if old:
        cats = re.search(r'<span class="entry-categories">(.*?)</span>', t, flags=re.S)
        tags = re.search(r'<span class="entry-tags">(.*?)</span>', t, flags=re.S)
        box = (cats.group(1) if cats else "") + (tags.group(1) if tags else "")
    else:
        b = re.search(r'<div class="tagcatbox">(.*?)</div>', t, flags=re.S)
        box = b.group(1) if b else ""
    for path, name in re.findall(r'<a href="[^"]*/category/([^"]+?)/?"[^>]*>(.*?)</a>', box, flags=re.S):
        post["topics"].append({"slug": path.strip("/").split("/")[-1], "name": clean(name)})
    for slug, name in re.findall(r'<a href="[^"]*/tag/([^/"]+)/?"[^>]*>(.*?)</a>', box, flags=re.S):
        post["tags"].append({"slug": urllib.parse.unquote(slug), "name": clean(name)})
    post["words"] = len(clean(post["html"]).split())
    return post


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    index = json.load(open(os.path.join(ROOT, "data/posts-index.json"), encoding="utf-8"))
    by_raw = {v["raw"]: (k, v) for k, v in index.items()}
    got = {}
    for line in open(os.path.join(ROOT, "raw/harvest.log"), encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) == 4 and f[3].startswith("ok"):
            got[f[2]] = f[3].split()[-1]
    done = bad = 0
    problems = []
    for f in sorted(glob.glob(os.path.join(ROOT, "raw/posts/*/*/*.html"))):
        rel = os.path.relpath(f, os.path.join(ROOT, "raw"))
        if only not in rel or rel not in by_raw:
            continue
        key, meta = by_raw[rel]
        raw = open(f, "rb").read()
        if raw[:2] == b"\x1f\x8b":  # saved still gzip-compressed
            raw = gzip.decompress(raw)
        post = parse(raw.decode("utf-8", errors="replace"))
        if not post or not post["html"]:
            bad += 1
            problems.append(rel)
            continue
        y, mth, slug = key.strip("/").split("/")
        post.update(
            key=key, year=y, month=mth, slug=slug, original=meta["url"], capture=got.get(rel) or meta["last_good"],
            listed=meta["listed"], first_good=meta["first_good"], captures=meta["captures"],
            later_status=meta.get("later_status", ""), later_ts=meta.get("later_ts", ""),
        )
        if not post["date"]:
            post["date"] = "%s-%s-00" % (y, mth)
            problems.append(rel + " (no day in the saved page)")
        out = os.path.join(ROOT, "data/posts", y, mth, os.path.basename(f)[:-5] + ".json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(post, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        done += 1
    print(done, "posts parsed;", bad, "pages that are not post pages")
    open(os.path.join(ROOT, "data/parse-problems.txt"), "w").write("\n".join(problems) + "\n")
    for p in problems[:15]:
        print("  ", p)


if __name__ == "__main__":
    main()
