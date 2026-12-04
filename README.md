# USAID Impact Blog, Rebuilt

The posts of Impact, the official blog of the U.S. Agency for International Development (USAID), published at
blog.usaid.gov from 2010 to 2018, rebuilt as a reading archive from copies saved by the Wayback Machine. USAID
retired blog.usaid.gov in autumn 2023: the Wayback Machine's last copy of the working home page is from
August 29, 2023, and its copy of September 29, 2023 forwards to www.usaid.gov/stories.

Live at https://wayback-labs.sf.archive.org/usaid-blog/ (a Wayback Machine Labs tile, part of
[USAID, Rebuilt](https://wayback-labs.sf.archive.org/usaid-rebuilt/)). Its sister site is the USAID Stories
rebuild (`usaid-stories`).

## How it was built

Everything comes from the Wayback Machine. No other source is used.

1. **The list of posts** (`data/posts-index.json`, `data/worklist-posts.tsv`): 2,488 posts.
   - 2,253 are in the blog's own sitemap as the Wayback Machine saved it on September 27, 2021 (2,232 in the copy of
     August 3, 2023). Both copies are in `data/sitemap/`.
   - 235 more are post addresses (`/YYYY/MM/name/`) with a working saved copy that are in neither sitemap. They were
     found in the USAID Website Explorer's database on the studio (table `urls`, host stored as `gov,usaid,blog`),
     which was filled from the Wayback Machine's capture index on November 27, 2026. Forwarding pages from broken
     links and second addresses of the same post were set aside.
2. **`tools/harvest.py`** fetches the newest working capture of each post in its original form
   (`https://web.archive.org/web/<timestamp>id_/<address>`) into `raw/posts/` (not committed). It is slow on
   purpose and can be stopped and started again.
3. **`tools/parse.py`** reads each saved page and writes one record per post in `data/posts/`: title, the "Posted
   by" name, date, the text (through a strict allow-list of HTML elements), photos, topics and tags. Reader
   comments, the sidebar and the share buttons are left out.
4. **`tools/build.py --worklist`** lists the photos the posts use (`data/worklist-media.tsv`, one saved file per
   photo, chosen from `data/images-index.tsv`); `tools/harvest.py` copies them into `public/media/`;
   `tools/media_manifest.py` lists what arrived in `data/media-manifest.tsv`.
5. **`tools/build.py`** writes the site into `public/`: one page per post at its original path, lists by year and
   month, topic, tag, author and country, the page of posts missing from the blog's own list, Search, About, a
   sitemap and a 404 page. `tools/index.sh` then writes the search index with Pagefind.

Countries are not the blog's own grouping: a post is listed under a country when the blog gave it a tag or topic
named for that country (`data/countries.txt`).

Written in Python (standard library, plus Pillow for reading photo sizes). Search is
[Pagefind](https://pagefind.app/). Built by Claude (Anthropic's AI model) in Claude Code, at the direction of Mark
Graham, Internet Archive.

## Rebuilding

```sh
python3 tools/harvest.py data/worklist-posts.tsv raw 3      # hours; skips what is already there
python3 tools/parse.py                                      # raw/posts -> data/posts
python3 tools/build.py --worklist                           # which photos are needed
python3 tools/harvest.py data/worklist-media.tsv public 3   # copy them
python3 tools/media_manifest.py                             # public/media -> data/media-manifest.tsv
python3 tools/build.py                                      # data -> public/  (add --stamp to move "Last updated")
tools/index.sh                         # the search index (Pagefind)
```

`tools/build.py` needs only the files in `data/`, so the pages can be rebuilt on a machine that has neither the
saved pages nor the photos.

To look at it on your own Mac, serve a folder that holds `public/` under the name `usaid-blog`
(`python3 -m http.server` in that folder), then open `http://localhost:8000/usaid-blog/`.

## The shared "USAID, Rebuilt" bar

`tools/rebuilt_strip.py` is an unchanged copy of `shared/rebuilt_strip.py` from the `usaid-rebuilt` repository.
Never edit it here. When it changes there, copy the new file over this one, run `tools/build.py` and Pagefind
again, commit `public/` and deploy.

## On the studio

A static tile: Caddy serves `public/`. The pages, style sheet, search script and search index are committed.
The photos are data and are not: they live in `/opt/services/usaid-blog/public/media/` on the studio and a deploy
never touches them. Deploy with `deploy-tile` as described in the Wayback Labs `DEPLOY.md`.
