#!/usr/bin/env python3
"""The tile cover (1200x630), in the layout the other USAID rebuild tiles use on the Labs pages.

    python3 tools/make_cover.py

Reads four photos from public/media/ (so the photos must be on this machine) and writes cover/<name>-cover.jpg.
The layout (navy bar, serif headline on the left, a grid of images on the right) follows
usaid-archives/tools/make_covers.py, so the tiles on the USAID, Rebuilt page look like one set.
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, BAND, BG, INK, GREY, RED = (2, 41, 108), (242, 239, 230), (253, 252, 247), (30, 30, 30), (87, 86, 84), (168, 18, 48)
SERIF = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
SANS = "/System/Library/Fonts/Helvetica.ttc"

NAME = "usaid-blog"
KICKER = "blog.usaid.gov"
HEADLINE = "USAID’s Impact blog, rebuilt"
SUB = "2,488 posts from 2010 to 2018, to read by date, topic, country or author, from the copies the Wayback Machine saved"
FOOT, FOOT_RED = "BLOG.USAID.GOV · ", "RETIRED BY USAID, AUTUMN 2023"
PHOTOS = [  # (file under public/, how far down to start the crop: 0 = top)
    ('media/2015/04/9461937172_33c4fb1049_k.jpg', 0.1),
    ('media/2015/02/usaid-israel-day6-school-td4a8867.jpg', 0.1),
    ('media/2013/05/drc.jpg', 0.1),
    ('media/2015/12/usaid-site-visits-in-tafileh-37-e1449848129657.jpg', 0.1),
]


def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def frame(im, w, h, top=0):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = min(int(top * im.height), im.height - h)
    im = im.crop((x, y, x + w, y + h))
    out = Image.new("RGB", (w + 2, h + 2), (200, 200, 200))
    out.paste(im, (1, 1))
    return out


def main():
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 14), fill=NAVY)
    d.rectangle((0, 14, W, 44), fill=BAND)
    d.line((0, 44, W, 44), fill=(225, 222, 212))
    fk, fh, fs, ff = font(SANS, 16, 1), font(SERIF, 42), font(SANS, 19), font(SANS, 16, 1)
    y = 82
    for line in wrap(d, KICKER.upper(), fk, 330):
        d.text((56, y), line, font=fk, fill=GREY)
        y += 22
    y += 22
    for line in wrap(d, HEADLINE, fh, 380):
        d.text((56, y), line, font=fh, fill=INK)
        y += 54
    y += 10
    for line in wrap(d, SUB, fs, 350):
        d.text((56, y), line, font=fs, fill=GREY)
        y += 30
    gx0, gx1, gy0, gy1, gap, cols = 531, 1152, 83, 524, 8, 2
    rows = (len(PHOTOS) + cols - 1) // cols
    tw = (gx1 - gx0 - gap * (cols - 1)) // cols - 2
    th = (gy1 - gy0 - gap * (rows - 1)) // rows - 2
    for k, (rel, top) in enumerate(PHOTOS):
        x = gx0 + (k % cols) * (tw + 2 + gap)
        yy = gy0 + (k // cols) * (th + 2 + gap)
        im.paste(frame(Image.open(os.path.join(ROOT, "public", rel)), tw, th, top), (x, yy))
    d.rectangle((56, 555, 1152, 557), fill=NAVY)
    d.text((56, 577), FOOT, font=ff, fill=GREY)
    d.text((56 + d.textlength(FOOT, font=ff), 577), FOOT_RED, font=ff, fill=RED)
    t = "INTERNET ARCHIVE"
    d.text((1152 - d.textlength(t, font=ff), 577), t, font=ff, fill=GREY)
    out = os.path.join(ROOT, "cover", NAME + "-cover.jpg")
    im.save(out, quality=88)
    print("wrote", out)


if __name__ == "__main__":
    main()
