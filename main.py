#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — one AI-generated kitten picture.
Draws a tiny ginger kitten peeking out of a wicker basket with the
STANDARD LIBRARY ONLY and saves it as entry.png (1024x1024, <= 1 MiB)
in $MAKEFUN_OUTPUT_DIR.

No Pillow: the sealed program/v1 grading sandbox has no PIL, so the
picture is drawn with a tiny pure-Python rasterizer (filled ellipses,
polygons, thick lines, arcs, rounded rectangles on a bytearray canvas,
2x supersampled then box-downsampled) and encoded as PNG by hand
(zlib + struct: IHDR / IDAT / IEND with CRC32).

The picture is built to be endearing at a glance and to read as a
small moment, not a plain portrait: a warm sunny-cream background with
soft bokeh dots and floating hearts, a little ginger kitten sitting in
a woven basket with its paws on the rim, huge glossy eyes looking up,
a pink bow on one ear, a daisy tucked on the rim, a coral yarn ball
with a loose curling string, and a tiny butterfly. No text anywhere.

Deterministic: fixed colours and coordinates, no randomness, no network,
no file reads outside the repository.
"""

import math
import os
import struct
import zlib
from pathlib import Path

SIZE = 1024
SS = 2  # supersample factor: draw at 2048, downsample for smooth edges
W = SIZE * SS

# Palette (fixed).
BG_TOP = (255, 246, 230)     # warm cream, top of the sky
BG_BOT = (255, 213, 176)     # warm peach, bottom of the sky
GLOW = (255, 238, 205)       # soft sun glow
DOT_PINK = (255, 214, 228)
DOT_MINT = (205, 238, 222)
DOT_BLUE = (208, 228, 255)
DOT_PEACH = (255, 205, 170)
FUR = (248, 190, 120)        # ginger kitten
FUR_DARK = (226, 140, 60)    # tabby stripes
FUR_LIGHT = (255, 238, 210)  # muzzle / chest light
EAR_PINK = (255, 170, 190)
EYE = (60, 40, 28)           # dark brown eyes
NOSE = (240, 110, 130)
BLUSH = (255, 165, 180)
BASKET = (176, 124, 72)      # wicker
BASKET_DARK = (146, 98, 52)
RIM = (198, 144, 86)
WEAVE = (160, 110, 60)
YARN = (232, 93, 93)
YARN_DARK = (198, 60, 60)
BOW = (235, 80, 110)
BOW_DARK = (200, 55, 85)
FLY_WING = (255, 190, 80)
FLY_WING2 = (255, 150, 90)
WHISKER = (130, 95, 70)
SHADOW = (238, 200, 165)
WHITE = (255, 255, 255)
DAISY = (255, 255, 255)
DAISY_C = (255, 200, 60)


def _rgb(col):
    """Accept a 3- or 4-tuple colour; alpha is always 255 here."""
    return col[0], col[1], col[2]


def _fill_run(px, y, xlo, xhi, col):
    """Fill one horizontal run of pixels on row y (clamped to canvas)."""
    if xhi < 0 or xlo >= W or y < 0 or y >= W:
        return
    xlo = max(0, xlo)
    xhi = min(W - 1, xhi)
    n = xhi - xlo + 1
    if n <= 0:
        return
    r, g, b = _rgb(col)
    i = (y * W + xlo) * 3
    px[i:i + n * 3] = bytes((r, g, b)) * n


def _rect(px, x0, y0, x1, y1, col):
    ylo = max(0, int(math.ceil(min(y0, y1))))
    yhi = min(W - 1, int(math.floor(max(y0, y1))))
    for y in range(ylo, yhi + 1):
        _fill_run(px, y, int(math.ceil(x0)), int(math.floor(x1)), col)


def _ellipse(px, x0, y0, x1, y1, col):
    """Fill the ellipse inscribed in the box [x0, y0, x1, y1]."""
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    if rx <= 0 or ry <= 0:
        return
    ylo = max(0, int(math.floor(cy - ry)))
    yhi = min(W - 1, int(math.ceil(cy + ry)))
    for y in range(ylo, yhi + 1):
        t = (y + 0.5 - cy) / ry
        if t > 1.0 or t < -1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _fill_run(px, y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), col)


def _polygon(px, pts, col):
    """Scanline-fill a polygon given as [(x, y), ...]."""
    ys = [p[1] for p in pts]
    ylo = max(0, int(math.ceil(min(ys))))
    yhi = min(W - 1, int(math.floor(max(ys))))
    n = len(pts)
    for y in range(ylo, yhi + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if y0 == y1:
                continue
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            _fill_run(px, y, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), col)


def _line(px, x0, y0, x1, y1, col, width):
    """Thick line drawn as overlapping circles along the segment."""
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    r = width / 2.0
    for s in range(steps + 1):
        t = s / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        _ellipse(px, x - r, y - r, x + r, y + r, col)


def _arc(px, x0, y0, x1, y1, start, end, col, width):
    """Arc of the ellipse in the box, angles in degrees from 3 o'clock,
    increasing clockwise (screen coordinates, y grows downwards).
    Wraps past 360 when end < start, like PIL's ImageDraw.arc."""
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    total = (end - start) % 360
    if total == 0:
        total = 360
    steps = max(8, int(total / 2))
    prev = None
    for s in range(steps + 1):
        a = math.radians(start + total * s / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            _line(px, prev[0], prev[1], p[0], p[1], col, width)
        prev = p


def _rounded_rect(px, x0, y0, x1, y1, radius, col):
    _rect(px, x0 + radius, y0, x1 - radius, y1, col)
    _rect(px, x0, y0 + radius, x1, y1 - radius, col)
    for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                   (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
        _ellipse(px, cx - radius, cy - radius, cx + radius, cy + radius, col)


def _heart(px, cx, cy, s, col):
    """Tiny heart from two circles and a triangle."""
    _ellipse(px, cx - s, cy - s, cx, cy + s // 2, col)
    _ellipse(px, cx, cy - s, cx + s, cy + s // 2, col)
    _polygon(px, [(cx - s, cy), (cx + s, cy), (cx, cy + s * 2)], col)


def draw_kitten():
    """Draw at 2x scale, return the 1024x1024 RGB bytearray."""
    px = bytearray(W * W * 3)
    cx = W // 2

    # Warm vertical gradient sky, 64 bands (smooth after downsampling).
    bands = 64
    for b in range(bands):
        t = (b + 0.5) / bands
        col = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                    for i in range(3))
        _rect(px, 0, b * W // bands, W, (b + 1) * W // bands, col)

    # Soft sun glow, top left: nested ellipses, lighter toward the centre.
    _ellipse(px, -260, -260, 1120, 1120, GLOW)
    _ellipse(px, -80, -80, 940, 940, (255, 242, 214))
    _ellipse(px, 80, 80, 780, 780, (255, 247, 228))

    # Soft pastel bokeh dots, fixed positions.
    dots = [
        (180, 260, 44, DOT_PINK), (1560, 180, 40, DOT_MINT),
        (1880, 620, 46, DOT_BLUE), (140, 980, 40, DOT_MINT),
        (1900, 1150, 38, DOT_PINK), (240, 1560, 42, DOT_BLUE),
        (330, 60, 30, DOT_PEACH), (1240, 120, 28, DOT_PINK),
        (1980, 1700, 36, DOT_MINT), (90, 1900, 34, DOT_PEACH),
    ]
    for x, y, r, col in dots:
        _ellipse(px, x - r, y - r, x + r, y + r, col)

    # Floating hearts.
    _heart(px, 330, 560, 30, DOT_PINK)
    _heart(px, 1740, 900, 26, DOT_PINK)
    _heart(px, 300, 1080, 22, DOT_PINK)
    _heart(px, 760, 300, 20, DOT_PINK)

    # Tiny butterfly, top right.
    bx, by = 1660, 430
    _ellipse(px, bx - 130, by - 90, bx - 10, by + 10, FLY_WING)
    _ellipse(px, bx + 10, by - 90, bx + 130, by + 10, FLY_WING)
    _ellipse(px, bx - 100, by + 10, bx - 10, by + 90, FLY_WING2)
    _ellipse(px, bx + 10, by + 10, bx + 100, by + 90, FLY_WING2)
    _line(px, bx, by - 80, bx, by + 90, WHISKER, 14)
    _line(px, bx, by - 80, bx - 50, by - 140, WHISKER, 10)
    _line(px, bx, by - 80, bx + 50, by - 140, WHISKER, 10)

    # Soft ground shadow under the basket.
    _ellipse(px, cx - 760, 1880, cx + 760, 1980, SHADOW)

    # Basket body: woven trapezoid, rim at the top.
    _polygon(px, [(340, 1440), (1708, 1440), (1528, 1900), (520, 1900)],
             BASKET)
    # Weave: horizontal bands + vertical slats, drawn before the kitten.
    for y0 in (1560, 1680, 1800):
        _rect(px, 380, y0, 1668, y0 + 26, WEAVE)
    for x0 in (560, 820, 1080, 1340, 1560):
        _rect(px, x0, 1460, x0 + 30, 1890, BASKET_DARK)

    # Kitten ears (behind the head): outer triangles, pink inner.
    _polygon(px, [(620, 780), (690, 320), (990, 580)], FUR)
    _polygon(px, [(1058, 580), (1358, 320), (1428, 780)], FUR)
    _polygon(px, [(700, 700), (740, 430), (920, 570)], EAR_PINK)
    _polygon(px, [(1128, 570), (1308, 430), (1348, 700)], EAR_PINK)

    # Pink bow on the right ear (viewer's right), with a lighter knot.
    _polygon(px, [(1330, 430), (1470, 360), (1470, 500)], BOW)
    _polygon(px, [(1330, 430), (1190, 360), (1190, 500)], BOW)
    _ellipse(px, 1305, 405, 1355, 455, BOW_DARK)
    _ellipse(px, 1315, 412, 1345, 442, BOW)
    # A tiny heart pinned on the basket rim, right side.
    _heart(px, 1560, 1470, 22, BOW)

    # Head: big round face, sitting in the basket.
    _ellipse(px, cx - 470, 600, cx + 470, 1500, FUR)

    # Little tuft of fur on top of the head, between the ears.
    _polygon(px, [(cx - 70, 620), (cx - 20, 510), (cx + 10, 620)], FUR)
    _polygon(px, [(cx - 10, 620), (cx + 40, 510), (cx + 70, 620)], FUR)

    # Tabby stripes on the forehead.
    for dx, h in ((-170, 130), (0, 170), (170, 130)):
        _rounded_rect(px, cx + dx - 38, 700, cx + dx + 38, 700 + h, 38,
                      FUR_DARK)
    # Cheek stripes.
    _rounded_rect(px, cx - 470, 1120, cx - 340, 1165, 22, FUR_DARK)
    _rounded_rect(px, cx + 340, 1120, cx + 470, 1165, 22, FUR_DARK)

    # Muzzle: light patch around the nose and mouth.
    _ellipse(px, cx - 240, 1210, cx + 240, 1440, FUR_LIGHT)

    # Eyes: big, round, glossy, looking up.
    for ex in (cx - 200, cx + 200):
        _ellipse(px, ex - 120, 880, ex + 120, 1140, WHITE)
        _ellipse(px, ex - 98, 900, ex + 98, 1120, EYE)
        _ellipse(px, ex - 48, 920, ex + 20, 988, WHITE)
        _ellipse(px, ex + 40, 1040, ex + 72, 1072, WHITE)

    # Blush cheeks.
    _ellipse(px, cx - 430, 1200, cx - 250, 1290, BLUSH)
    _ellipse(px, cx + 250, 1200, cx + 430, 1290, BLUSH)

    # Nose: soft pink rounded triangle.
    _polygon(px, [(cx - 75, 1240), (cx + 75, 1240), (cx, 1330)], NOSE)
    _ellipse(px, cx - 75, 1220, cx + 75, 1270, NOSE)

    # Mouth: two small arcs under the nose, kept above the basket rim
    # (rim top is y=1400) so the little "w" mouth stays visible.
    _arc(px, cx - 120, 1240, cx, 1380, 10, 170, WHISKER, 13)
    _arc(px, cx, 1240, cx + 120, 1380, 10, 170, WHISKER, 13)

    # Whiskers: three thin lines each side.
    for y0, y1 in ((1180, 1120), (1250, 1250), (1320, 1380)):
        _line(px, cx - 440, y0, cx - 760, y1, WHISKER, 9)
        _line(px, cx + 440, y0, cx + 760, y1, WHISKER, 9)

    # Basket rim, drawn over the kitten's lower head so it sits inside.
    _ellipse(px, 300, 1400, 1748, 1540, RIM)
    _ellipse(px, 340, 1420, 1708, 1500, BASKET_DARK)
    _ellipse(px, 380, 1430, 1668, 1490, (120, 78, 40))

    # Daisy tucked on the rim, left side.
    dx0, dy0 = 480, 1465
    for ang in range(0, 360, 72):
        a = math.radians(ang)
        _ellipse(px, dx0 + int(52 * math.cos(a)) - 26,
                 dy0 + int(52 * math.sin(a)) - 26,
                 dx0 + int(52 * math.cos(a)) + 26,
                 dy0 + int(52 * math.sin(a)) + 26, DAISY)
    _ellipse(px, dx0 - 26, dy0 - 26, dx0 + 26, dy0 + 26, DAISY_C)

    # Little paws gripping the rim.
    for px0 in (730, 1318):
        _ellipse(px, px0 - 110, 1410, px0 + 110, 1540, FUR_LIGHT)
        _ellipse(px, px0 - 105, 1415, px0 + 105, 1500, FUR)
        _line(px, px0 - 35, 1460, px0 - 35, 1520, FUR_DARK, 8)
        _line(px, px0 + 35, 1460, px0 + 35, 1520, FUR_DARK, 8)

    # Yarn ball, bottom right, with wrapped strands and a loose string.
    yx, yy, yr = 1700, 1800, 140
    _ellipse(px, yx - yr, yy - yr, yx + yr, yy + yr, YARN)
    for k in range(-2, 3):
        _arc(px, yx - yr, yy - yr + k * 52, yx + yr, yy + yr + k * 52,
             200, 340, YARN_DARK, 10)
    # Loose string curling from the ball toward the basket.
    _arc(px, yx - 480, yy - 200, yx - 40, yy + 40, 300, 120, YARN, 12)
    _arc(px, yx - 600, yy - 40, yx - 330, yy + 120, 200, 20, YARN, 12)

    # Box-downsample 2x2 -> 1024x1024.
    out = bytearray(SIZE * SIZE * 3)
    for oy in range(SIZE):
        sy = oy * SS
        orow = oy * SIZE * 3
        for ox in range(SIZE):
            sx = ox * SS
            i00 = (sy * W + sx) * 3
            i01 = i00 + 3
            i10 = ((sy + 1) * W + sx) * 3
            i11 = i10 + 3
            o = orow + ox * 3
            out[o] = (px[i00] + px[i01] + px[i10] + px[i11]) // 4
            out[o + 1] = (px[i00 + 1] + px[i01 + 1] + px[i10 + 1] + px[i11 + 1]) // 4
            out[o + 2] = (px[i00 + 2] + px[i01 + 2] + px[i10 + 2] + px[i11 + 2]) // 4
    return out


def _png_bytes(rgb, size):
    """Encode RGB bytes as a PNG (filter 0 per row, zlib level 9)."""
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main() -> None:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    rgb = draw_kitten()
    data = _png_bytes(rgb, SIZE)
    out_path = out_dir / "entry.png"
    out_path.write_bytes(data)
    size = out_path.stat().st_size
    assert len(data) == size
    assert size <= 1024 * 1024, f"entry.png is {size} bytes (> 1 MiB)"
    print(f"wrote {SIZE}x{SIZE} entry.png ({size} bytes) to {out_path}")


if __name__ == "__main__":
    main()
