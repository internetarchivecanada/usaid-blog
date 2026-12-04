# Security and accessibility checks

**Status: not passing.** 1 of 3 checks have open items. Each one below has a recommended fix. Make the fixes, then re-run the explorer-checks skill. This file is replaced on every run.

| | |
|---|---|
| Explorer | USAID Impact Blog, Rebuilt (https://wayback-labs.sf.archive.org/usaid-blog/) |
| Commit | `2049a6e860` on `explorer-checks` |
| Date | 2026-12-03 |
| Pages checked | `./`, `2010/05/a-visit-to-otash-camp-3/`, `2010/08/live-presidential-town-hall-with-young-african-leaders/`, `2013/01/anne-richard-and-nancy-lindborg-meet-syrian-refugees/`, `2010/07/sec-clinton-stresses-importance-of-science-tech-innovation-in-development-at-usaid-conference/`, `2011/04/african-youth-forum-brings-together-inspiring-leaders/`, `2011/09/50-years-of-stabilizing-countries-and-supporting-national-security/`, `2010/07/usaid-testifies-on-agent-orange-in-vietnam/`, `2010/09/building-business-opportunities-in-haiti/`, `2010/08/usaid-in-the-news-august-21-27/`, `2013/`, `2013/05/`, `years/`, `topics/`, `topic/health/`, `tags/`, `tag/malaria/`, `authors/`, `author/chthomas/`, `countries/`, `country/kenya/`, `unlisted/`, `search/?q=malaria`, `about/` |
| Served from | http://localhost:8427/usaid-blog/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-5) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 2 |
| Code security | Pass | 0 | 0 | 1 |
| Accessibility (WCAG 2.2 AA) | **Not passing** | 1 | 0 | 0 |

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

<details><summary>Cleared on review (1)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `V-f3fe57` | JavaScript file does not compile | `public/pagefind/pagefind.js` | public/pagefind/pagefind.js is the generated, minified module that Pagefind writes (version pinned in tools/index.sh). It is loaded with a dynamic import() from public/search.js, which is valid only in a module; the checker compiles it as a classic script and stops at 'import.meta'. It loads and ans |

</details>

## Code security

No open items.

<details><summary>Manual checklist (9 pass, 0 fail, 12 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | No credentials in the files or the history of either repository (searched for key-shaped strings; the checker found none). The site has no server code and no environment secrets. |
| Untrusted data is escaped | pass | Every value from the saved pages that is written into a page goes through html.escape in tools/build.py, or, for the body text of a post, through the allow-list parser in tools/parse.py (only the HTML elements it names pass; scripts, frames, styles, forms and event attributes are dropped). The one s |
| URLs from data are safe | pass | Addresses from saved pages go through absolute() in tools/parse.py (http, https, mailto, #) and then through link_for() or fix_links() in tools/build.py, which send any outside link to https://web.archive.org/web/<date>/... or to this site; the result is escaped in the attribute. The search page's r |
| Harvested data is validated | pass | tools/build.py rejects, and prints, any record whose key, date, capture timestamp, original address, video id, categories or author do not fit their pattern, and any media path with '..' (invalid() in both builds). tools/harvest.py only opens https://web.archive.org/web/ addresses. |
| Third-party code is pinned | pass | No third-party code is loaded by a page. The search library (Pagefind 1.6.0, pinned in tools/index.sh) is copied into the site by the build. |
| No mixed content | pass | No http: src or href in any built page (searched all pages); outside links are https://web.archive.org/... |
| Dependencies are pinned and maintained | pass | requirements.txt pins Pillow==13.0.0 (needed only to read photo sizes and draw the tile cover); Python 3.13; no workflow files. |
| Dependencies have no known vulnerabilities | pass | pip-audit on Pillow 13.0.0: no known vulnerabilities (2026-12-03). Pillow 12.2.0, first pinned, had 54 and was replaced. No JavaScript library is vendored apart from Pagefind's generated files. |
| Third parties a visitor's browser contacts | pass | None: pages load only their own style.css, search.js, Pagefind files, photos and videos. Outside links open only when clicked. |
| What Pages publishes | n/a | Not served by GitHub Pages; the studio serves public/. The public folder holds only built pages, the style sheet, the search script and index, and the copied photos and videos. |
| Server input is validated | n/a | Static files only; no server code. |
| Response headers reflect no CR or LF | n/a | No server code. |
| Configuration is safe to serve | n/a | No server code; the web server snippet (caddy) serves public/ and answers missing addresses with a 404 page. |
| Errors are handled and do not leak | n/a | No server code. |
| Commands built from data | n/a | No subprocess calls. |
| Who can write | n/a | No writes. |
| Fetches of submitted URLs | n/a | No visitor-supplied URLs are fetched. |
| Scope of writes | n/a | No uploads. |
| Limits | n/a | No queue anyone can feed. |
| Model output is untrusted | n/a | No model runs on the site. The country lists were written by Claude when the site was built and are static data in the repository. |
| Models are pinned | n/a | No model is downloaded. |

</details>

<details><summary>Cleared on review (1)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-d5fa23` | Audit url open for permitted schemes. Allowing use of file:/ or custom schemes is often unexpected. | `tools/harvest.py:36` | tools/harvest.py builds the address itself as 'https://web.archive.org/web/<timestamp>id_/<address>' and returns 'FAIL not a Wayback Machine address' unless it starts with 'https://web.archive.org/web/' (checked just before urlopen). The worklist is a file in the repository, not input from a visitor |

</details>

## Accessibility (WCAG 2.2 AA)

### `A-678f0a` Some blog photos have neither a description nor a caption (WCAG 1.1.1)

- **Must fix** · found by review · WCAG 1.1.1
- **Where:** `public/*/*/*/index.html (alt text built in tools/build.py, img_html())`

```text
Of 2,571 photos shown, 1,511 carry the description the blog gave them, 914 have a caption in the post, and 146 have neither. They are labeled 'Photo (the original post gives no description)', which does not say what they show. Several are infographics (pictures of text), for example the 2013 infographic in /2013/03/infographic-usaid-forward-progress-report/.
```

**Recommended fix:** List the 146 posts and photos (the build prints them when STATS['alt_none'] is counted; add a data/photo-descriptions.json keyed by the photo's path under media/), write a short factual description for each, and make img_html() in tools/build.py use it. For an infographic, the description has to give the text it contains. The count still without a description belongs on the About page (it is already stated there). Writing them is a decision for the owner.

<details><summary>Manual checklist (36 pass, 2 fail, 15 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | fail | See the finding: 146 blog photos have neither a description nor a caption. |
| 1.3.1 Info and relationships | pass | One h1 per page and no skipped heading levels (checked on a story page: 16 headings, 0 skips); lists are lists; the metadata under each post is a definition list; tables have th and scope (the About page's table also has a caption). |
| 1.3.2 Meaningful sequence | pass | The pages are plain HTML in reading order; CSS grids only lay out cards and photos in the order of the markup. |
| 1.4.1 Use of color | pass | Links in running text are underlined; the current page in the header menu is underlined as well as marked aria-current; nothing is shown by color alone. |
| 1.4.11 Non-text contrast | pass | Search box border #6b7480 on white is 4.8:1; buttons are #0a5a85 on white; focus outlines are #0a5a85 on white or white on the dark header (all above 3:1). |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | Sizes are in px for body but the layout has no fixed-height text boxes; at the WCAG text-spacing values no box clipped its content (checked on a story page). |
| 1.4.10 Reflow | pass | At 320 px wide the page scrolls only vertically on every page type: measured scrollWidth = 320 on 15 blog page types (front, posts with photos, tables and old markup, year, month, topic, tag, author and country lists, about, search). |
| 1.4.3 Contrast (minimum) | pass | Measured: body text 16.2:1, secondary text #525c69 6.79:1 on white, footer and notice 14.8:1, header links white on #15191f 17.6:1. |
| 2.4.4 Link purpose | pass | Link text says where it goes or sits next to what it opens ('See the page as it was saved', 'Open the video file' after the caption, 'Email us' with the site's name as the subject). Card links use the title. |
| 2.4.6 Headings and labels | pass | Headings describe their sections; the search box has a visible label. |
| 3.1.1 Language of page | pass | <html lang="en"> on every page. |
| 2.1.1 Keyboard | pass | Everything is a link, button, form field or the browser's video player; tabbed through a story page from the top to the footer. |
| 2.1.2 No keyboard trap | pass | Focus enters and leaves the video player and the bar's menu (Escape closes the menu). |
| 2.4.1 Bypass blocks | pass | A skip link to #main is the first focusable element; header, nav, main, aside and footer landmarks are present. |
| 2.4.3 Focus order | pass | Tab order follows the page; the search page keeps focus where it was while results load. |
| 2.4.7 Focus visible | pass | 3 px outlines on every focusable element by keyboard; the video player's own controls show the browser's focus ring. |
| 2.4.11 Focus not obscured | pass | Nothing on the page is sticky or fixed; the bar and header scroll away. |
| 2.5.8 Target size | pass | Measured at 320 px: list, facet and result links are at least 24 px tall; the few short ones (tag names such as 'TB' at 21 px wide) have more than 24 px between them. |
| 1.4.13 Content on hover or focus | pass | No tooltips or hover popups; the bar's menu opens on click and closes with Escape, focus leaving or a click outside. |
| 2.2.2 Pause, stop, hide | pass | Nothing moves or updates; videos do not play by themselves. |
| 3.2.2 On input | pass | The only form is the search form, which submits on the button. |
| 3.3.2 Labels or instructions | pass | The search box has a visible label on every page that has one. |
| 4.1.2 Name, role, value | pass | Native elements only (links, buttons, details/summary, video); the current page in the menu has aria-current. |
| 4.1.3 Status messages | pass | The result count on the search page is in a role=status, aria-live=polite element. |
| 1.2.2 Captions | n/a | No video is copied on the blog; where a post showed one, a note links to the Wayback Machine. |
| 1.2.1 Audio-only and video-only | n/a | No audio or video on the page. |
| 1.2.3 / 1.2.5 Audio description | n/a | No video on the pages. |
| 1.2.4 Captions (live) | n/a | No live media. |
| 1.4.2 Audio control | pass | No audio. |
| 1.3.3 Sensory characteristics | pass | No instruction depends on shape, color or position. |
| 1.3.4 Orientation | pass | Responsive layout; no orientation lock. |
| 1.3.5 Identify input purpose | n/a | The search box asks for a search, not the visitor's own details. |
| 1.4.5 Images of text | fail | Some archived infographics in the original posts are pictures of text; they are the posts' own content and are covered by the 1.1.1 finding. |
| 2.1.4 Character key shortcuts | n/a | No keyboard shortcuts. |
| 2.2.1 Timing adjustable | n/a | No time limits. |
| 2.3.1 Three flashes or below threshold | pass | Nothing flashes. |
| 2.4.2 Page titled | pass | Each page's title names the page and the site. |
| 2.4.5 Multiple ways | pass | Navigation menu, search, lists by year, month, topic, tag, author and country, and the front page's list. |
| 2.5.1 Pointer gestures | n/a | No gesture-based controls. |
| 2.5.2 Pointer cancellation | pass | Only native controls. |
| 2.5.3 Label in name | pass | Visible text is the accessible name (Search, Email us, the links). |
| 2.5.4 Motion actuation | n/a | No motion-triggered features. |
| 2.5.7 Dragging movements | n/a | Nothing is dragged. |
| 3.1.2 Language of parts | pass | English text throughout the pages checked; names in other languages are proper names. Not read for all 2,488 posts. |
| 3.2.1 On focus | pass | Focus changes nothing. |
| 3.2.3 Consistent navigation | pass | The same header menu in the same order on every page. |
| 3.2.4 Consistent identification | pass | Same names for the same controls. |
| 3.2.6 Consistent help | pass | 'Feedback? Email us' is in the footer of every page. |
| 3.3.1 Error identification | n/a | The search form cannot produce an input error; an empty search shows no results and says nothing is found. |
| 3.3.3 Error suggestion | n/a | No input errors. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read-only site. |
| 3.3.7 Redundant entry | n/a | No multi-step process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

<details><summary>Cleared on review (2)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-03b0e5` | Elements must meet minimum color contrast ratio thresholds | `/usaid-blog/2010/05/a-visit-to-otash-camp-3/ color-contrast` | The element is a figure caption (color #525c69) over the page's white background; measured 6.79:1 against #fff (needs 4.5:1). axe could not determine the background only because the floated figure overlaps the text column; the figure and its caption now have an explicit white background. |
| `A-8ac6f6` | Elements must meet minimum color contrast ratio thresholds | `/usaid-blog/2010/09/building-business-opportunities-in-haiti/ color-contrast` | The element is a figure caption (color #525c69) over the page's white background; measured 6.79:1 against #fff (needs 4.5:1). axe could not determine the background only because the floated figure overlaps the text column; the figure and its caption now have an explicit white background. |

</details>

## Advisory (3)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-d3ba44` | validity | Local variable `full` is assigned to but never used | `tools/parse.py:168` |  | Remove assignment to unused variable `full` |
| `V-fde934` | validity | Local variable `pos` is assigned to but never used | `tools/parse.py:263` |  | Remove assignment to unused variable `pos` |
| `S-88610d` | security | Third-party link without integrity hash: wayback-labs.sf.archive.org/usaid-blog/style.css | `public/404.html:9` | A08:2025 · ASVS V3 | Pin an exact version and add integrity="sha384-..." crossorigin="anonymous", or vendor the file into the repository. |

<!-- explorer-checks:state {"passing": false, "date": "2026-12-03", "commit": "2049a6e860c4c4f039a606e7dd036dc6bc1f0f10", "open": ["A-678f0a"], "titles": {"A-678f0a": "Some blog photos have neither a description nor a caption (WCAG 1.1.1)"}} -->
