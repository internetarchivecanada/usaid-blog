#!/usr/bin/env python3
"""Build the static site in public/ from the post records in data/posts/ (written by tools/parse.py).

    python3 tools/build.py --worklist   # only write data/worklist-media.tsv: the photos the posts need
    python3 tools/build.py              # pages, sitemap, 404
    python3 tools/build.py --stamp      # the same, and set "Last updated" to now
    tools/index.sh                      # the search index (run after every build)

Photos are copies of Wayback Machine captures kept in public/media/ (data, not tracked in the repository).
data/media-manifest.tsv lists the ones that were copied (tools/media_manifest.py writes it); a photo that is not
in it is replaced by a short note on the page.
"""
import datetime
import glob
import html
import json
import os
import re
import sys
import urllib.parse
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rebuilt_strip  # noqa: E402  (a copy of usaid-rebuilt/shared/rebuilt_strip.py; never edit it here)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")
KEY = "usaid-blog"
TITLE = "USAID Impact Blog, Rebuilt"
HOST = "https://wayback-labs.sf.archive.org"
LIVE = HOST + "/usaid-blog/"
A11Y = ""  # the accessibility statement; filled in only after the checks pass
MONTHS = "January February March April May June July August September October November December".split()
SITEMAP_DAY = "September 27, 2021"

e = html.escape
written = []

# The bar comes from rebuilt_strip.py unchanged. It writes its links as paths on the studio ("/usaid-rebuilt/");
# on these static pages they are written out as full addresses, so every link in a page names where it goes
# and the link check does not take them for files of this repository.
BAR = rebuilt_strip.html(KEY).replace('href="/', 'href="%s/' % HOST)


def read(path):
    return open(os.path.join(ROOT, path), encoding="utf-8").read()


def day(iso):
    y, m, d = iso.split("-")
    if d == "00":
        return "%s %s" % (MONTHS[int(m) - 1], y)
    return "%s %d, %s" % (MONTHS[int(m) - 1], int(d), y)


def capture_day(ts):
    return "%s %d, %s" % (MONTHS[int(ts[4:6]) - 1], int(ts[6:8]), ts[:4])


def wayback(ts, url):
    return "https://web.archive.org/web/%s/%s" % (ts, url)


def plural(n, one, many=None):
    return "{:,} {}".format(n, one if n == 1 else (many or one + "s"))


def slugify(s):
    s = s.lower().replace("ô", "o").replace("’", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def q(rel):
    return urllib.parse.quote(rel)


# ---------------------------------------------------------------- photos


def upload_path(url):
    p = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(p.path)
    if p.netloc.lower().replace("www.", "") == "blog.usaid.gov" and path.startswith("/wp-content/uploads/"):
        return path
    return ""


def pick(img, post):
    """Which saved file to show for one photo of a post: (path under public/, capture timestamp, address)."""
    cands = []
    src = img["src"]
    full = img.get("full", "")
    orig = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", src)
    for u in [full, orig] + [u for w, u in sorted(img.get("srcset", []), reverse=True) if w <= 1300] + [src]:
        path = upload_path(u) if u else ""
        hit = IMAGES.get(path.lower()) if path else None
        if hit and (path, hit) not in cands:
            cands.append((path, hit))
    for path, (real, ts, size) in cands:
        if size <= 900_000:
            return "media" + real[len("/wp-content/uploads") :], ts, "https://blog.usaid.gov" + real
    if cands:
        path, (real, ts, size) = min(cands, key=lambda c: c[1][2])
        return "media" + real[len("/wp-content/uploads") :], ts, "https://blog.usaid.gov" + real
    if upload_path(src):
        return "", "", src  # a file of the blog with no saved copy in the index
    if src.startswith("http"):
        p = urllib.parse.urlsplit(src)
        rel = "media/other/%s%s" % (p.netloc.lower(), urllib.parse.unquote(p.path))
        when = post["date"].replace("-", "")
        if re.search(r"\.(jpe?g|png|gif)$", rel, re.I):
            return rel, when[:6] + "01" if when.endswith("00") else when, src
    return "", "", src


def img_html(img, post, R, in_caption):
    rel, ts, url = pick(img, post)
    if not rel or rel not in MEDIA:
        STATS["photos_missing"] += 1
        return '<span class="nophoto" data-pagefind-ignore>[A picture shown here in the original post was not saved.]</span>'
    STATS["photos"] += 1
    alt = img.get("alt", "").strip()
    if re.fullmatch(r"[\w .()-]*\d[\w .()-]*", alt) and " " not in alt.strip():
        alt = ""  # a camera file name, not a description
    if alt:
        STATS["alt_own"] += 1
    elif in_caption:
        STATS["alt_caption"] += 1
        alt = "Photo. Caption follows."
    elif rel in ALT:
        STATS["alt_written"] += 1
        alt = ALT[rel]  # a description written for this photo (data/alt.json)
    else:
        STATS["alt_none"] += 1
        NEED.add(rel)
        alt = "Photo (the original post gives no description)"
    w, h = MEDIA[rel]
    dims = ' width="%d" height="%d"' % (w, h) if w else ""
    cls = ' class="%s"' % img["align"] if img.get("align") and not in_caption else ""
    return '<img src="%s%s" alt="%s"%s%s loading="lazy">' % (R, q(rel), e(alt, quote=True), dims, cls)


# ---------------------------------------------------------------- links


def link_for(href, post, R):
    """Where a link in a post should go on this site."""
    if href.startswith(("mailto:", "#")):
        return href
    p = urllib.parse.urlsplit(href)
    host = p.netloc.lower().replace("www.", "")
    path = urllib.parse.unquote(p.path)
    when = post["date"].replace("-", "")
    if when.endswith("00"):
        when = when[:6] + "01"
    if host == "blog.usaid.gov":
        m = re.fullmatch(r"/((?:19|20)\d\d)/(\d\d)/([^/]+)/?", path)
        if m and ("/%s/%s/%s" % m.groups()).lower() in BY_KEY:
            pp = BY_KEY[("/%s/%s/%s" % m.groups()).lower()]
            return "%s%s" % (R, q(pp["rel"]))
        m = re.fullmatch(r"/tag/([^/]+)/?", path)
        if m and m.group(1) in TAGS:
            return "%stag/%s/" % (R, q(m.group(1)))
        m = re.fullmatch(r"/category/(?:[^/]+/)*([^/]+)/?", path)
        if m and m.group(1) in TOPICS:
            return "%stopic/%s/" % (R, q(m.group(1)))
        m = re.fullmatch(r"/author/([^/]+)/?", path)
        if m and m.group(1) in AUTHORS:
            return "%sauthor/%s/" % (R, q(m.group(1)))
        if path.startswith("/wp-content/uploads/"):
            hit = IMAGES.get(path.lower())
            return wayback(hit[1] if hit else post["capture"], "https://blog.usaid.gov" + (hit[0] if hit else p.path))
        if path in ("", "/"):
            return R or "./"
        return wayback(post["capture"], href)
    if host == "stories.usaid.gov":
        m = re.fullmatch(r"/([a-z0-9-]+)/?", path)
        if m and m.group(1) in STORY_SLUGS:
            return "%s/usaid-stories/%s/" % (HOST, m.group(1))
    return wayback(when, href)


def render(post, R):
    """The post's text with its photos, links and video notes put in."""
    t = post["html"]
    images = post["images"]

    def img(m):
        n = int(m.group(1))
        before = t[: m.start()]
        in_caption = before.rfind("<figure") > before.rfind("</figure>")
        return img_html(images[n], post, R, in_caption)

    # A photo that was only a link to its own larger file is shown without the link (the larger copy is what we show).
    t = re.sub(r'<a href="[^"]*\.(?:jpe?g|png|gif)">\s*(<img-here n="\d+">)\s*</a>', r"\1", t, flags=re.I)
    out = re.sub(r'<img-here n="(\d+)">', img, t)
    out = re.sub(r'<a href="([^"]*)">', lambda m: '<a href="%s">' % e(link_for(html.unescape(m.group(1)), post, R), quote=True), out)

    def video(m):
        kind, vid = m.group(1), m.group(2)
        page = "https://www.youtube.com/watch?v=" + vid if kind == "youtube" else "https://vimeo.com/" + vid
        name = "YouTube" if kind == "youtube" else "Vimeo"
        when = post["date"].replace("-", "")[:6] + "01"
        return ('<p class="embed" data-pagefind-ignore>This post showed a video from %s here (<span class="addr">%s</span>). The video is not copied to this site. '
                '<a href="%s">Look for it in the Wayback Machine</a></p>') % (name, e(page.replace("https://", "")), e(wayback(when, page), quote=True))

    out = re.sub(r'<video-here kind="(\w+)" id="([\w-]+)"></video-here>', video, out)

    def frame(m):
        src = html.unescape(m.group(1))
        host = urllib.parse.urlsplit(src).netloc
        if not host:
            return '<p class="embed" data-pagefind-ignore>This post showed a video or other embedded content here. It is not copied to this site; “See the page as it was saved”, above, opens the original page.</p>'
        return '<p class="embed" data-pagefind-ignore>This post showed a video or other content from %s here. It is not copied to this site. <a href="%s">Look for it in the Wayback Machine</a></p>' % (e(host), e(wayback(post["capture"], src), quote=True))

    out = re.sub(r'<frame-here src="([^"]*)"></frame-here>', frame, out)
    # a picture link that now wraps only a "not saved" note keeps its link to the Wayback Machine
    return out


# ---------------------------------------------------------------- page shell


def shell(rel, title, desc, body, wide=False):
    """Write public/<rel>index.html. `rel` is '' for the front page, otherwise a folder path ending in '/'."""
    R = "../" * rel.count("/")
    full = title if title == TITLE else "%s | %s" % (title, TITLE)
    nav = [("", "Home"), ("years/", "By date"), ("topics/", "Topics"), ("countries/", "Countries"), ("authors/", "Authors"), ("search/", "Search"), ("about/", "About")]
    links = "".join(
        '<li><a href="%s%s"%s>%s</a></li>' % (R, href or ("./" if not R else ""), ' aria-current="page"' if href == rel else "", name)
        for href, name in nav
    )
    subject = urllib.parse.quote(TITLE, safe="")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc, quote=True)}">
<link rel="canonical" href="{LIVE}{q(rel)}">
<link rel="stylesheet" href="{R}style.css">
{rebuilt_strip.css_tag()}
</head>
<body>
<a class="skip" href="#main">Skip to main content</a>
{BAR}
<header class="site">
<div class="in">
<a class="ia" href="https://archive.org/"><img src="{R}img/internet-archive.png" alt="Internet Archive" width="36" height="36"></a>
<a class="name" href="{R or './'}">{e(TITLE)}</a>
<nav aria-label="This site"><ul>{links}</ul></nav>
</div>
<p class="notice"><span class="in">USAID retired its blog, blog.usaid.gov, in autumn 2023. This is a rebuild from copies saved by the <a href="https://web.archive.org/">Wayback Machine</a>, not a USAID website. <a href="{R}about/">About this rebuild</a></span></p>
</header>
<main id="main"{' class="wide"' if wide else ''}>
{body}
</main>
<footer class="site">
<div class="in">
<p>A Wayback Machine Labs experiment, Internet Archive. Not an official USAID or U.S. government website.</p>
<p>Feedback? <a href="mailto:info@archive.org?subject={subject}">Email us</a></p>
<p>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive). <a href="{R}about/#who">Who did what</a></p>
{('<p>' + A11Y + '</p>') if A11Y else ''}
<p>Last updated <time datetime="{NOW.isoformat(timespec='minutes')}">{STAMP}</time></p>
</div>
</footer>
</body>
</html>
"""
    out = os.path.join(PUB, rel, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    written.append(rel)


def rows(posts, R, with_year=True):
    """A list of posts: title, who posted it, and the date."""
    out = ['<ul class="posts">']
    for p in posts:
        by = ' <span class="by">%s</span>' % e(p["author"]) if p["author"] else ""
        out.append('<li><a href="%s%s">%s</a>%s <time datetime="%s">%s</time></li>' % (R, q(p["rel"]), e(p["title"]), by, p["date"].replace("-00", ""), day(p["date"]) if with_year else day(p["date"]).rsplit(",", 1)[0]))
    out.append("</ul>")
    return "\n".join(out)


def by_year(posts, R):
    """The same list, split by year with a jump line when it is long."""
    posts = sorted(posts, key=lambda p: (p["date"], p["key"]), reverse=True)
    years = sorted({p["year"] for p in posts}, reverse=True)
    if len(posts) <= 25 or len(years) == 1:
        return rows(posts, R)
    out = ['<p class="jump"><span>Jump to:</span> %s</p>' % " ".join('<a href="#y%s">%s</a>' % (y, y) for y in years)]
    for y in years:
        ps = [p for p in posts if p["year"] == y]
        out.append('<h2 id="y%s">%s <span class="count">%s</span></h2>' % (y, y, plural(len(ps), "post")))
        out.append(rows(ps, R))
    return "\n".join(out)


def crumbs(R, *parts):
    return '<p class="kicker" data-pagefind-ignore><a href="%s">USAID Impact blog</a>%s</p>' % (R or "./", "".join(" · " + x for x in parts))


# ---------------------------------------------------------------- pages


def post_page(p):
    R = "../../../"
    y, m = p["year"], p["month"]
    body = ['<article data-pagefind-body>']
    body.append(crumbs(R, '<a href="%s%s/">%s</a>' % (R, y, y), '<a href="%s%s/%s/">%s</a>' % (R, y, m, MONTHS[int(m) - 1])))
    body.append("<h1>%s</h1>" % e(p["title"]))
    by = 'Posted by <a href="%sauthor/%s/">%s</a> on ' % (R, q(p["author_slug"]), e(p["author"])) if p["author"] else "Posted on "
    body.append('<p class="byline" data-pagefind-ignore>%s<time datetime="%s">%s</time></p>' % (by, p["date"].replace("-00", ""), day(p["date"])))
    note = 'Rebuilt from the copy of <span class="addr">%s</span> that the Wayback Machine saved on %s. <a href="%s">See the page as it was saved</a>' % (
        e(urllib.parse.unquote(p["original"]).replace("https://", "").rstrip("/")), capture_day(p["capture"]), e(wayback(p["capture"], p["original"]), quote=True))
    if p.get("broken_links"):
        note += '</p><p>The saved copy of this post has %s whose markup is broken, so a few words around %s are missing from the saved page itself, and are missing here.' % (
            "a link" if p["broken_links"] == 1 else "%d links" % p["broken_links"], "it" if p["broken_links"] == 1 else "them")
    if not p["listed"]:
        note += '</p><p>This post was not in the blog’s own list of posts when the Wayback Machine saved that list on %s.' % SITEMAP_DAY
        if p.get("later_status") == "404":
            note += " On %s the blog answered “not found” at this address." % capture_day(p["later_ts"])
        note += ' <a href="%sunlisted/">More about these posts</a>' % R
    body.append('<aside class="source" aria-label="Where this page comes from" data-pagefind-ignore><p>%s</p></aside>' % note)
    body.append('<div class="post">%s</div>' % render(p, R))
    tags = []
    if p["countries"]:
        tags.append("<dt>%s</dt><dd>%s</dd>" % ("Country" if len(p["countries"]) == 1 else "Countries", ", ".join('<a href="%scountry/%s/">%s</a>' % (R, c, e(COUNTRIES[c][0])) for c in p["countries"])))
    if p["topics"]:
        tags.append("<dt>Topics</dt><dd>%s</dd>" % ", ".join('<a href="%stopic/%s/">%s</a>' % (R, q(t["slug"]), e(t["name"])) for t in p["topics"]))
    if p["tags"]:
        tags.append("<dt>Tags</dt><dd>%s</dd>" % ", ".join('<a href="%stag/%s/">%s</a>' % (R, q(t["slug"]), e(t["name"])) for t in p["tags"]))
    if tags:
        body.append('<dl class="tags" data-pagefind-ignore>%s</dl>' % "".join(tags))
    body.append("</article>")
    i = ORDER[p["key"]]
    nav = []
    if i > 0:
        o = POSTS[i - 1]
        nav.append('<a class="prev" href="%s%s"><span>Earlier post</span> %s</a>' % (R, q(o["rel"]), e(o["title"])))
    if i < len(POSTS) - 1:
        o = POSTS[i + 1]
        nav.append('<a class="next" href="%s%s"><span>Later post</span> %s</a>' % (R, q(o["rel"]), e(o["title"])))
    body.append('<nav class="pager" aria-label="Earlier and later posts">%s</nav>' % "".join(nav))
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", p["html"]))).strip()
    desc = text[:200].rsplit(" ", 1)[0] + "…" if len(text) > 200 else (text or p["title"])
    shell(p["rel"], p["title"], desc, "\n".join(body))


def front():
    n = len(POSTS)
    years = sorted({p["year"] for p in POSTS})
    top = max(sum(1 for p in POSTS if p["year"] == y) for y in years)
    bars = []
    for y in years:
        k = sum(1 for p in POSTS if p["year"] == y)
        bars.append('<li><a href="%s/">%s</a><span class="bar" style="width:%.1f%%"></span><span class="n">%s</span></li>' % (y, y, 100.0 * k / top * 0.7, plural(k, "post")))
    latest = sorted(POSTS, key=lambda p: (p["date"], p["key"]), reverse=True)[:8]
    topics = sorted(TOPICS.items(), key=lambda kv: -len(kv[1][1]))[:14]
    places = sorted(COUNTRIES.items(), key=lambda kv: -len(kv[1][1]))[:14]
    body = f"""<h1>{e(TITLE)}</h1>
<p class="lede">{e(DESC)}</p>
<form class="find" action="search/" role="search"><label for="q">Search the text of all {n:,} posts</label>
<input id="q" name="q" type="search" autocomplete="off"><button>Search</button></form>
<div class="cols">
<section aria-labelledby="h-years"><h2 id="h-years">Read by year</h2>
<ul class="years">{"".join(bars)}</ul>
<p><a href="years/">Every month, 2010 to 2018</a></p></section>
<section aria-labelledby="h-last"><h2 id="h-last">The blog’s last posts</h2>
{rows(latest, "")}
<p><a href="{q(POSTS[0]["rel"])}">Read the first post, from {day(POSTS[0]["date"])}</a></p></section>
</div>
<div class="cols">
<section aria-labelledby="h-topics"><h2 id="h-topics">Topics</h2>
<ul class="chips">{"".join('<li><a href="topic/%s/">%s</a> <span>%d</span></li>' % (q(s), e(v[0]), len(v[1])) for s, v in topics)}</ul>
<p><a href="topics/">All {len(TOPICS)} topics</a> · <a href="tags/">All {len(TAGS):,} tags</a></p></section>
<section aria-labelledby="h-places"><h2 id="h-places">Countries</h2>
<ul class="chips">{"".join('<li><a href="country/%s/">%s</a> <span>%d</span></li>' % (s, e(v[0]), len(v[1])) for s, v in places)}</ul>
<p><a href="countries/">All {len(COUNTRIES)} countries</a> · <a href="authors/">All {len(AUTHORS)} authors</a></p></section>
</div>
"""
    shell("", TITLE, DESC, body, wide=True)


def dates():
    years = sorted({p["year"] for p in POSTS})
    parts = ["<h1>Posts by date</h1>", '<p class="lede">Every month in which the blog published a post, from %s to %s.</p>' % (day(POSTS[0]["date"]).rsplit(" ", 2)[0].split(" ")[0] + " " + POSTS[0]["year"], MONTHS[int(POSTS[-1]["month"]) - 1] + " " + POSTS[-1]["year"])]
    for y in years:
        ps = [p for p in POSTS if p["year"] == y]
        months = sorted({p["month"] for p in ps})
        parts.append('<h2><a href="../%s/">%s</a> <span class="count">%s</span></h2><ul class="chips">%s</ul>' % (y, y, plural(len(ps), "post"), "".join(
            '<li><a href="../%s/%s/">%s</a> <span>%d</span></li>' % (y, m, MONTHS[int(m) - 1], sum(1 for p in ps if p["month"] == m)) for m in months)))
        body = [crumbs("../", '<a href="../years/">By date</a>'), "<h1>Posts from %s</h1>" % y, '<p class="lede">%s, oldest first.</p>' % plural(len(ps), "post"),
                '<p class="jump"><span>Jump to:</span> %s</p>' % " ".join('<a href="#m%s">%s</a>' % (m, MONTHS[int(m) - 1]) for m in months)]
        for m in months:
            mp = [p for p in ps if p["month"] == m]
            body.append('<h2 id="m%s"><a href="%s/">%s %s</a> <span class="count">%s</span></h2>' % (m, m, MONTHS[int(m) - 1], y, plural(len(mp), "post")))
            body.append(rows(mp, "../", with_year=False))
            mb = [crumbs("../../", '<a href="../../years/">By date</a>', '<a href="../">%s</a>' % y), "<h1>Posts from %s %s</h1>" % (MONTHS[int(m) - 1], y),
                  '<p class="lede">%s, oldest first.</p>' % plural(len(mp), "post"), rows(mp, "../../", with_year=False)]
            shell("%s/%s/" % (y, m), "Posts from %s %s" % (MONTHS[int(m) - 1], y), "The %s the USAID Impact blog published in %s %s." % (plural(len(mp), "post"), MONTHS[int(m) - 1], y), "\n".join(mb))
        shell("%s/" % y, "Posts from %s" % y, "The %s the USAID Impact blog published in %s." % (plural(len(ps), "post"), y), "\n".join(body))
    shell("years/", "Posts by date", "Every year and month of the USAID Impact blog, 2010 to 2018.", "\n".join(parts))


def facet(kind, index_rel, index_title, one, table, intro, item_intro, letters=False):
    """An index page and one page per topic, tag, author or country."""
    items = sorted(table.items(), key=lambda kv: kv[1][0].lower())
    parts = ["<h1>%s</h1>" % index_title, '<p class="lede">%s</p>' % intro]
    if letters:
        groups = {}
        for s, v in items:
            ch = v[0][:1].upper()
            groups.setdefault(ch if ch.isalpha() else "0–9 and other", []).append((s, v))
        keys = sorted(groups, key=lambda k: (k[0].isalpha(), k))
        parts.append('<p class="jump"><span>Jump to:</span> %s</p>' % " ".join('<a href="#l-%s">%s</a>' % (slugify(k) or "other", e(k)) for k in keys))
        for k in keys:
            parts.append('<h2 id="l-%s">%s</h2><ul class="facet">%s</ul>' % (slugify(k) or "other", e(k), "".join(
                '<li><a href="../%s/%s/">%s</a> <span>%d</span></li>' % (kind, q(s), e(v[0]), len(v[1])) for s, v in groups[k])))
    else:
        parts.append('<ul class="facet">%s</ul>' % "".join('<li><a href="../%s/%s/">%s</a> <span>%d</span></li>' % (kind, q(s), e(v[0]), len(v[1])) for s, v in items))
    shell(index_rel, index_title, re.sub(r"<[^>]+>", "", intro), "\n".join(parts))
    for s, (name, ps) in items:
        body = [crumbs("../../", '<a href="../../%s">%s</a>' % (index_rel, index_title)), "<h1>%s</h1>" % e(one % name),
                '<p class="lede">%s</p>' % (item_intro % {"n": plural(len(ps), "post"), "name": e(name)}), by_year(ps, "../../")]
        shell("%s/%s/" % (kind, s), one % name, re.sub(r"<[^>]+>", "", item_intro % {"n": plural(len(ps), "post"), "name": name}), "\n".join(body))


def unlisted():
    ps = [p for p in POSTS if not p["listed"]]
    gone = sum(1 for p in ps if p.get("later_status") == "404")
    body = [crumbs("../"), "<h1>Posts missing from the blog’s own list</h1>",
            '<p class="lede">%s here were not in the blog’s own list of posts (its sitemap) when the Wayback Machine saved that list on %s, or when it saved it again on August 3, 2023. The Wayback Machine holds copies of them from earlier years, and they are rebuilt here from those copies.</p>' % (plural(len(ps), "post"), SITEMAP_DAY),
            "<p>That is what the saved copies show. They do not show who took a post off the list, or why. For %s of these posts, a later capture shows the blog answering “not found” at the post’s address; each of those posts says so, with the date.</p>" % gone,
            by_year(ps, "../")]
    shell("unlisted/", "Posts missing from the blog’s own list", "Posts that were not in the USAID Impact blog's own sitemap in 2021 but are held by the Wayback Machine.", "\n".join(body))


def search():
    body = """<h1>Search the blog</h1>
<form class="find" action="./" role="search"><label for="q">Search the text of all %s posts</label>
<input id="q" name="q" type="search" autocomplete="off"><button>Search</button></form>
<p id="status" role="status" aria-live="polite"></p>
<ol id="results" class="results"></ol>
<p><button id="more" type="button" hidden>Show more results</button></p>
<noscript><p>This search needs JavaScript. Without it, the posts can be browsed <a href="../years/">by date</a>, <a href="../topics/">by topic</a> or <a href="../countries/">by country</a>.</p></noscript>
<script src="../search.js" defer></script>
""" % "{:,}".format(len(POSTS))
    shell("search/", "Search", "Search the text of the rebuilt USAID Impact blog.", body)


def not_found():
    shell("404/", "Page not found", "This page is not part of the rebuild.", '<h1>Page not found</h1>\n<p>This address is not part of the rebuild. If you followed an old blog.usaid.gov link, the post may be here under the same year and month: <a href="../years/">browse by date</a> or <a href="../search/">search the posts</a>.</p>')
    t = open(os.path.join(PUB, "404/index.html"), encoding="utf-8").read()
    t = re.sub(r'(href|src)="\.\./', r'\1="%s' % LIVE, t)
    open(os.path.join(PUB, "404.html"), "w", encoding="utf-8").write(t)
    os.remove(os.path.join(PUB, "404/index.html"))
    os.rmdir(os.path.join(PUB, "404"))
    written.remove("404/")


def sitemap():
    urls = "".join("<url><loc>%s%s</loc></url>\n" % (LIVE, q(r)) for r in written)
    open(os.path.join(PUB, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)


# ---------------------------------------------------------------- load


def invalid(p):
    """Why a post record must not be used, or '' when it fits. The records come from saved web pages, so every
    field that ends up in an address or a file path is checked here, before any page is written."""
    if not re.fullmatch(r"/(19|20)\d\d/(0[1-9]|1[0-2])/[^/\s<>\"]+", p.get("key", "")) or ".." in p["key"]:
        return "key"
    if p["key"] != "/%s/%s/%s" % (p.get("year"), p.get("month"), p.get("slug")):
        return "year, month or slug does not match the key"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.get("date", "")) or p["date"][:7] != "%s-%s" % (p["year"], p["month"]):
        return "date"
    if not re.fullmatch(r"\d{14}", p.get("capture", "")):
        return "capture timestamp"
    if not re.match(r"https?://blog\.usaid\.gov(:80)?/", p.get("original", "")):
        return "original address"
    if p.get("author_slug") and not re.fullmatch(r"[A-Za-z0-9_.%-]+", p["author_slug"]):
        return "author"
    for t in p.get("topics", []) + p.get("tags", []):
        if not t.get("slug") or "/" in t["slug"] or ".." in t["slug"] or re.search(r"[\s<>\"]", t["slug"]):
            return "topic or tag"
    if re.search(r"<(?!/?(?:%s|img-here|video-here|frame-here)\b)" % "|".join(sorted(ALLOWED)), p.get("html", "")):
        return "an element outside the allow-list in the text"
    return ""


ALLOWED = {"p", "h2", "h3", "h4", "h5", "ul", "ol", "li", "blockquote", "pre", "table", "thead", "tbody", "tr", "th", "td",
           "figure", "figcaption", "a", "em", "strong", "sup", "sub", "br", "hr", "cite", "code", "del", "caption"}


ALT = {}  # photo path -> description written for it
NEED = set()  # photos with no description of any kind (data/alt-needed.tsv)


def load():
    global POSTS, BY_KEY, ORDER, IMAGES, MEDIA, TOPICS, TAGS, AUTHORS, COUNTRIES, STORY_SLUGS, DESC, STATS
    STATS = {"photos": 0, "photos_missing": 0, "alt_own": 0, "alt_caption": 0, "alt_written": 0, "alt_none": 0}
    NEED.clear()
    ap = os.path.join(ROOT, "data/alt.json")
    ALT.clear()
    if os.path.exists(ap):
        ALT.update(json.load(open(ap, encoding="utf-8")))
    POSTS = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data/posts/*/*/*.json"))):
        p = json.load(open(f, encoding="utf-8"))
        why = invalid(p)
        if why:
            print("left out, record does not fit:", os.path.relpath(f, ROOT), "-", why)
            continue
        POSTS.append(p)
    POSTS.sort(key=lambda p: (p["date"], p["key"]))
    IMAGES = {}
    for line in read("data/images-index.tsv").splitlines():
        path, ts, size, mime = line.split("\t")
        IMAGES[path.lower()] = (path, ts, int(size or 0))
    MEDIA = {}
    mf = os.path.join(ROOT, "data/media-manifest.tsv")
    if os.path.exists(mf):
        for line in open(mf, encoding="utf-8"):
            rel, w, h = line.rstrip("\n").split("\t")[:3]
            if rel.startswith("media/") and ".." not in rel.split("/"):
                MEDIA[rel] = (int(w), int(h))
    STORY_SLUGS = set(read("data/stories-slugs.txt").split())
    names = {}
    for line in read("data/countries.txt").splitlines():
        if line.strip() and not line.startswith("#"):
            parts = [x.strip() for x in line.split("|")]
            for x in parts:
                names[x.lower().replace("’", "'")] = parts[0]
    TOPICS, TAGS, AUTHORS, COUNTRIES, BY_KEY, ORDER = {}, {}, {}, {}, {}, {}
    for i, p in enumerate(POSTS):
        p["rel"] = "%s/%s/%s/" % (p["year"], p["month"], p["slug"])
        BY_KEY[p["key"]] = p
        ORDER[p["key"]] = i
        found = []
        for t in p["topics"]:
            TOPICS.setdefault(t["slug"], [t["name"], []])[1].append(p)
        for t in p["tags"]:
            TAGS.setdefault(t["slug"], [t["name"], []])[1].append(p)
        for t in p["topics"] + p["tags"]:
            c = names.get(t["name"].lower().replace("’", "'").strip())
            if c and c not in found:
                found.append(c)
        p["countries"] = [slugify(c) for c in found]
        for c in found:
            COUNTRIES.setdefault(slugify(c), [c, []])[1].append(p)
        if p["author_slug"]:
            AUTHORS.setdefault(p["author_slug"], [p["author"], []])[1].append(p)
    first, last = POSTS[0], POSTS[-1]
    DESC = ("The {:,} posts of Impact, the official blog of the U.S. Agency for International Development, published at blog.usaid.gov "
            "from {} {} to {} {}, rebuilt from copies saved by the Wayback Machine. USAID retired the blog in autumn 2023.").format(
        len(POSTS), MONTHS[int(first["month"]) - 1], first["year"], MONTHS[int(last["month"]) - 1], last["year"])


def worklist():
    """The photos the posts need: one saved file per photo."""
    need = {}
    for p in POSTS:
        for img in p["images"]:
            rel, ts, url = pick(img, p)
            if rel:
                need.setdefault(rel, (ts, url))
    with open(os.path.join(ROOT, "data/worklist-media.tsv"), "w", encoding="utf-8") as f:
        for rel, (ts, url) in sorted(need.items()):
            f.write("%s\t%s\t%s\n" % (ts, url, rel))
    print(len(need), "photos in data/worklist-media.tsv;", sum(1 for r in need if r.startswith("media/other/")), "of them from other websites")


def main():
    global NOW, STAMP
    load()
    if "--worklist" in sys.argv:
        return worklist()
    stamp_file = os.path.join(ROOT, "data/last-updated.txt")
    if "--stamp" in sys.argv or not os.path.exists(stamp_file):
        open(stamp_file, "w").write(datetime.datetime.now(ZoneInfo("America/Los_Angeles")).replace(second=0, microsecond=0).isoformat() + "\n")
    NOW = datetime.datetime.fromisoformat(open(stamp_file).read().strip()).astimezone(ZoneInfo("America/Los_Angeles"))
    STAMP = "%s %d, %d, %d:%02d %s %s" % (MONTHS[NOW.month - 1], NOW.day, NOW.year, (NOW.hour % 12) or 12, NOW.minute, "AM" if NOW.hour < 12 else "PM", NOW.tzname())
    front()
    for p in POSTS:
        post_page(p)
    dates()
    facet("topic", "topics/", "Topics", "Topic: %s", TOPICS, "The blog filed every post under one or more topics. These are the blog’s own topics, with the number of posts in each.", "%(n)s the blog filed under the topic “%(name)s”.")
    facet("tag", "tags/", "Tags", "Tag: %s", TAGS, "The blog’s own tags, with the number of posts carrying each.", "%(n)s the blog tagged “%(name)s”.", letters=True)
    facet("author", "authors/", "Authors", "Posted by %s", AUTHORS, "The names the blog gave after “Posted by”. Some are people and some are USAID offices; a post’s own text often names its writer as well.", "%(n)s the blog shows as posted by %(name)s.")
    facet("country", "countries/", "Countries", "Posts about %s", {k: (v[0], v[1]) for k, v in COUNTRIES.items()},
          "The blog did not group posts by country. A post is listed under a country here when the blog gave it a tag or a topic with that country’s name, so a post that mentions a country only in its text is not listed.", "%(n)s the blog gave a tag or topic named for %(name)s.")
    unlisted()
    search()
    import pages  # the About page (tools/pages.py)

    pages.build(sys.modules[__name__])
    not_found()
    sitemap()
    open(os.path.join(ROOT, "data/alt-needed.tsv"), "w", encoding="utf-8").write("".join(r + "\n" for r in sorted(NEED)))
    print("wrote", len(written), "pages;", STATS)


if __name__ == "__main__":
    main()
