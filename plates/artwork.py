#!/usr/bin/env python3
"""
Artwork of the front side: illustration + MAPA "Ondes" logo.

Output: artwork/engraving.png (1 bit, black = silkscreen ink, K px/mm, plate
size) and artwork/preview.png (holes in red). The black is then vectorised by
potrace in build_board.py. Also writes artwork/logo_<name>.pbm for side B.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plate as G  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "artwork")
K = 25                         # px per mm
PW, PH = int(G.W * K), int(G.D * K)

# --- layout (mm, plate frame) ---------------------------------------------
ILLU_SRC = os.path.join(ART, "birds_source.jpg")
ILLU_CROP = (12, 13, 614, 614)     # useful area of the source (px)
ILLU_MIRROR = True                 # birds facing the logo
ILLU_HEIGHT = 50.0                 # height of the illustration
ILLU_POS = (1.5, 9.0)              # bottom-left corner
LOGO_C = (62.2, 51.5)              # centre of the "Ondes" logo
LOGO_R = 9.2                       # radius of the ring
WORD = "MAPA"
WORD_C = (LOGO_C[0] + 1.0, 37.1)   # centre of the word
WORD_H = 4.8                       # cap height
WORD_SPACING = 0.32                # letter spacing (fraction of the height)
SUBTITLE = ["MOBILE AND", "PERFORMATIVE", "ACOUSMONIUM"]
SUBTITLE_H = 1.3                   # cap height (silkscreen: >= 1 mm)
SUBTITLE_Y = [32.8, 30.6, 28.4]
EDGE_MARGIN = 1.2                  # nothing closer than ... to the edge
FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"
THICKEN = 1                        # px of thickening (silkscreen: lines >= 0.15 mm)


def px(x, y):
    return (x * K, (G.D - y) * K)


def illustration():
    src = Image.open(ILLU_SRC).convert("L").crop(ILLU_CROP)
    if ILLU_MIRROR:
        src = src.transpose(Image.FLIP_LEFT_RIGHT)
    h = int(ILLU_HEIGHT * K)
    w = int(src.width * h / src.height)
    return src.resize((w, h), Image.LANCZOS)


def logo(img):
    """"Ondes" logo (MAPA app icon, variant B) in monochrome, supersampled."""
    s = 4
    big = Image.new("L", (PW * s, PH * s), 255)
    d = ImageDraw.Draw(big)
    cx, cy = px(*LOGO_C)
    cx, cy = cx * s, cy * s
    u = LOGO_R / 300.0 * K * s          # icon unit (300 = radius of the ring)
    n, gap = 12, 9
    for i in range(n):
        a0 = -90 + 360 * i / n + gap / 2
        a1 = -90 + 360 * (i + 1) / n - gap / 2
        R, wd = 300 * u, 34 * u
        # thick arc with round ends
        steps = 40
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            x, y = cx + R * math.cos(a), cy + R * math.sin(a)
            d.ellipse([x - wd / 2, y - wd / 2, x + wd / 2, y + wd / 2], fill=0)
    for rr, wd in ((215, 11), (150, 13)):
        r0, r1 = (rr - wd / 2) * u, (rr + wd / 2) * u
        d.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], fill=0)
        d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=255)
    d.ellipse([cx - 78 * u, cy - 78 * u, cx + 78 * u, cy + 78 * u], fill=0)   # centre dot

    def word(text, centre, height, spacing, index=0):
        f0 = ImageFont.truetype(FUTURA, 400, index=index)
        cap = f0.getbbox("M")[3] - f0.getbbox("M")[1]
        font = ImageFont.truetype(FUTURA, int(400 * height * K * s / cap), index=index)
        sp = spacing * height * K * s
        widths = [font.getlength(c) for c in text]
        total = sum(widths) + sp * (len(text) - 1)
        tx, ty = px(*centre)
        x = tx * s - total / 2
        my = (font.getbbox("M")[1] + font.getbbox("M")[3]) / 2
        for c, lw in zip(text, widths):
            d.text((x, ty * s - my), c, font=font, fill=0)
            x += lw + sp

    word(WORD, WORD_C, WORD_H, WORD_SPACING)
    for line, y in zip(SUBTITLE, SUBTITLE_Y):
        word(line, (WORD_C[0], y), SUBTITLE_H, 0.18, index=2)
    small = big.resize((PW, PH), Image.LANCZOS)
    img.paste(Image.composite(Image.new("L", (PW, PH), 0), img, small.point(lambda v: 255 if v < 128 else 0)))


def keepouts():
    """Areas without ink: edges, screw heads."""
    m = Image.new("L", (PW, PH), 0)
    d = ImageDraw.Draw(m)
    e = EDGE_MARGIN * K
    d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=G.RADIUS * K, fill=255)
    d.rounded_rectangle([e, e, PW - 1 - e, PH - 1 - e], radius=max(G.RADIUS - EDGE_MARGIN, 0.5) * K, fill=0)

    def disc(c, dia):
        x, y = px(*c)
        r = dia / 2 * K
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)

    for h in G.HOLES:
        disc(h, G.SCREW_HEAD + 2.0)
    return m


def compose():
    img = Image.new("L", (PW, PH), 255)
    ill = illustration()
    x, y = px(*ILLU_POS)
    img.paste(ill, (int(x), int(y - ill.height)))
    img = img.point(lambda v: 0 if v < 140 else 255)
    if THICKEN:
        img = img.filter(ImageFilter.MinFilter(2 * THICKEN + 1))
    logo(img)
    ko = keepouts()
    img.paste(255, mask=ko)
    return img.convert("1"), ko


def bottom_logos():
    """artwork/logo_<name>.pbm at K px/mm for side B (vectorised in build_board.py)."""
    for name, _u, _v, width in G.BOTTOM_LOGOS:
        src = os.path.join(ART, f"logo_{name}.png")
        if os.path.exists(src):
            im = Image.open(src).convert("L")
        else:   # no image: the name in Futura Bold
            f = ImageFont.truetype(FUTURA, 400, index=2)
            x0, y0, x1, y1 = f.getbbox(name)
            im = Image.new("L", (x1 - x0 + 20, y1 - y0 + 20), 255)
            ImageDraw.Draw(im).text((10 - x0, 10 - y0), name, font=f, fill=0)
            im = im.crop(Image.eval(im, lambda v: 255 - v).getbbox())
        w = round(width * K)
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.point(lambda v: 0 if v < 128 else 255).convert("1").save(os.path.join(ART, f"logo_{name}.pbm"))
        print(f"logo {name}: {width:g} x {im.height / K:.1f} mm" + ("" if os.path.exists(src) else " (text)"))


if __name__ == "__main__":
    bottom_logos()
    if not os.path.exists(ILLU_SRC):
        # Public repository: the (third-party) source illustration is not provided;
        # the composed artwork/engraving.png is used as is.
        print("no source illustration: artwork/engraving.png reused")
        sys.exit(0)
    img, ko = compose()
    img.save(os.path.join(ART, "engraving.png"))
    pv = Image.merge("RGB", [img.convert("L")] * 3)
    red = Image.new("RGB", pv.size, (255, 120, 120))
    pv = Image.composite(red, pv, ko.point(lambda v: 90 if v else 0))
    pv.save(os.path.join(ART, "preview.png"))
    print("engraving", img.size)
