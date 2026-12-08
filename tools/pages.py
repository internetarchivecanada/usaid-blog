"""The About page. Called by tools/build.py, which passes itself in as `b`."""
import html

e = html.escape


def about(b):
    P = b.POSTS
    n = len(P)
    listed = sum(1 for p in P if p["listed"])
    unlisted = n - listed
    first, last = P[0], P[-1]
    years = sorted({p["year"] for p in P})
    per_year = "".join("<tr><th scope=\"row\"><a href=\"../%s/\">%s</a></th><td>%s</td></tr>" % (y, y, "{:,}".format(sum(1 for p in P if p["year"] == y))) for y in years)
    photos, lost = b.STATS["photos"], b.STATS["photos_missing"]
    videos = sum(len(p["videos"]) for p in P)
    cap_years = {}
    for p in P:
        cap_years[p["capture"][:4]] = cap_years.get(p["capture"][:4], 0) + 1
    caps = ", ".join("%s from %s" % ("{:,}".format(k), y) for y, k in sorted(cap_years.items(), reverse=True))
    todo = b.EXPECTED - n
    progress = ""
    if todo > 0:
        progress = "<p><strong>Still being copied:</strong> %s of the %s posts found in the Wayback Machine are here so far; the other %s are being copied.</p>" % ("{:,}".format(n), "{:,}".format(b.EXPECTED), "{:,}".format(todo))
    body = f"""<div class="prose">
<h1>About this rebuild</h1>
<p class="lede">Impact was the official blog of the U.S. Agency for International Development (USAID), at blog.usaid.gov. USAID retired it in autumn 2023. This site puts its posts back where people can read and search them, using copies saved by the Wayback Machine.</p>

<h2 id="what">What is here</h2>
<p>{n:,} posts, published from {b.day(first["date"])} to {b.day(last["date"])}. Each post has its title, the name the blog gave after “Posted by”, its date, its text and photos, and the topics and tags the blog filed it under.</p>
{progress}
<table><caption>Posts by year</caption><thead><tr><th scope="col">Year</th><th scope="col">Posts</th></tr></thead><tbody>{per_year}</tbody></table>
<ul>
<li>{photos:,} photos, shown from copies saved by the Wayback Machine.</li>
<li>{len(b.TOPICS)} topics and {len(b.TAGS):,} tags, as the blog set them; {len(b.AUTHORS)} “Posted by” names; lists for {len(b.COUNTRIES)} countries.</li>
<li>Search across the text of every post.</li>
<li>The same addresses as the blog: a post that was at blog.usaid.gov/2013/05/its-name/ is here at /usaid-blog/2013/05/its-name/.</li>
</ul>
<p>Numbers are from the build of {b.STAMP.split(",")[0]}, {b.NOW.year}.</p>

<h2 id="sources">Where the material comes from</h2>
<p>Everything here comes from the <a href="https://web.archive.org/">Wayback Machine</a>, the Internet Archive’s archive of the web. Nothing was taken from any other source.</p>
<ul>
<li><strong>The posts.</strong> Each post is rebuilt from one saved copy of its page: the newest copy in which the post was still a working page. The copy is named and linked at the top of the post, so anyone can compare our page with the page as it was saved. The copies used: {caps}.</li>
<li><strong>The list of posts.</strong> The blog published its own list of posts (a sitemap). The Wayback Machine saved that list on September 27, 2021, with 2,253 posts, and again on August 3, 2023, with 2,232. All 2,253 are here. We also went through the Wayback Machine’s index of everything it saved from blog.usaid.gov (as listed on November 27, 2026) and found {unlisted} more posts with saved copies; see <a href="../unlisted/">posts missing from the blog’s own list</a>.</li>
<li><strong>The photos.</strong> The photos are the Wayback Machine’s saved copies of the picture files on blog.usaid.gov. Where it saved a picture in several sizes, we show one of the larger ones.</li>
<li><strong>Photo descriptions.</strong> Many photos had no description of their own on the original site. For those, the descriptions read aloud by screen readers were written afterwards by Claude, an AI model made by Anthropic, from looking at each photo, at the direction of Mark Graham. They say what is visible, do not name people, and may contain mistakes.</li>
</ul>

<h2 id="retired">What happened to blog.usaid.gov</h2>
<p>USAID itself retired this blog, more than a year before January 20, 2025. What the Wayback Machine’s copies show:</p>
<ul>
<li><strong>{b.day(last["date"])}:</strong> the date of the last post.</li>
<li><strong>August 29, 2023:</strong> the last saved copy of the working home page (<a href="https://web.archive.org/web/20230829125547/https://blog.usaid.gov/">see the copy of August 29, 2023</a>).</li>
<li><strong>September 29, 2023:</strong> the next saved copy is a short page that forwards visitors to www.usaid.gov/stories (<a href="https://web.archive.org/web/20230929194507/https://blog.usaid.gov/">see the copy of September 29, 2023</a>). No later copy in the Wayback Machine’s index is a full page.</li>
<li><strong>November 29, 2026:</strong> when we checked, the name blog.usaid.gov no longer existed.</li>
</ul>
<p>We did not check whether USAID republished any of these posts at www.usaid.gov/stories.</p>

<h2 id="different">What is different from the original</h2>
<ul>
<li><strong>The look.</strong> The blog’s own design, sidebar and menus are not rebuilt. Each post is shown as a plain page made for reading. “See the page as it was saved” at the top of each post opens the original.</li>
<li><strong>Reader comments are left out.</strong> They carry the names of members of the public. They can still be read on the saved page.</li>
<li><strong>Videos are not copied.</strong> The posts showed {videos:,} videos from YouTube or Vimeo. Where a post had one, a note gives its address and a link to look for it in the Wayback Machine.</li>
<li><strong>Links.</strong> A link to another post opens that post here. A link to one of USAID’s photo stories opens it in <a href="https://wayback-labs.sf.archive.org/usaid-stories/">USAID Stories, Rebuilt</a>. Any other link opens the Wayback Machine’s copy of the linked page from about the date of the post.</li>
<li><strong>Countries.</strong> The blog did not group posts by country. A post is listed under a country when the blog gave it a tag or topic with that country’s name; a post that names a country only in its text is not listed.</li>
<li><strong>Photo descriptions.</strong> Of the {photos:,} photos shown, {b.STATS["alt_own"]:,} carry the description the blog gave them, {b.STATS["alt_caption"]:,} have a caption in the post, and {b.STATS["alt_none"]:,} have neither (several are infographics, which are pictures of text). We have not written descriptions for those; each is labeled as having none.</li>
<li><strong>Left out.</strong> The share buttons, the Facebook “like” box and the blog’s own search.</li>
</ul>

<h2 id="missing">What is missing</h2>
<ul>
<li>{("%s pictures were never saved by the Wayback Machine. A note marks the place of each in its post." % "{:,}".format(lost)) if lost else "Every picture the posts use has a saved copy."}</li>
<li>Posts the Wayback Machine never saved cannot be known from the archive. Every post on the blog’s own list from September 2021 is here.</li>
</ul>

<h2 id="related">Related sites</h2>
<p>This is one of the sites in <a href="https://wayback-labs.sf.archive.org/usaid-rebuilt/">USAID, Rebuilt</a>, a set of USAID websites rebuilt from the Wayback Machine. USAID’s photo and video stories, retired at the same time, are rebuilt as <a href="https://wayback-labs.sf.archive.org/usaid-stories/">USAID Stories, Rebuilt</a>.</p>

<h2 id="how">How it was built</h2>
<p>Python programs read the saved pages, kept each post’s text, photos, topics and tags, and wrote these pages as plain HTML. Only a short list of plain HTML elements is let through from the saved pages; scripts and frames are not. Search uses Pagefind, which runs in your browser. The site sets no cookies and loads nothing from other websites.</p>

<h2 id="who">Who did what</h2>
<p>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive). Mark Graham decided what it should be and what it should cover; Claude did the research and wrote the code.</p>
<p>The posts and photos are the work of USAID and the writers and photographers named in them.</p>

<h2 id="archives">Web archives</h2>
<p>Web archives are welcome to capture this site. If your crawler has trouble capturing it, contact info@archive.org.</p>
{('<h2 id="accessibility">Accessibility</h2><p>' + b.A11Y + '</p>') if b.A11Y else ''}
</div>"""
    b.shell("about/", "About this rebuild", "What USAID Impact Blog, Rebuilt is, where its material comes from, and what is missing.", body)


def build(b):
    b.EXPECTED = sum(1 for line in b.read("data/worklist-posts.tsv").splitlines() if line.strip())
    about(b)
