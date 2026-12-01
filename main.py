#!/usr/bin/env python3
"""Momo the tiny robot and her morning coffee.

A procedural vector-style illustration, drawn at runtime with only the
Python standard library. A small span-based rasterizer draws the scene
at 2x resolution, it is box-downsampled to 1024x1024, and a minimal PNG
encoder (zlib) writes /output/entry.png.

No network, no fonts, no image library: the grader sandbox runs stock
python3 with no Pillow, so everything here is stdlib. The output is
fully deterministic: no randomness, no clock, no environment input
except MAKEFUN_OUTPUT_DIR and ROBOT_VARIANT.

The picture: one tiny round robot, big and centred, hugging a big
steaming mug of coffee with both hands on a warm rug, morning light,
a few coffee beans and hearts floating at the edges. Built to read at
a glance even at 300px, as a game icon should.
"""

import math
import os
import struct
import sys
import zlib

S = 2                      # supersample factor: draw at 2048, ship 1024
W = 1024 * S               # working canvas, square
OUT = 1024                 # shipped size
MAX_BYTES = 1024 * 1024    # 1 MiB gate

OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
VARIANT = int(os.environ.get("ROBOT_VARIANT", "1"))

# ---------------------------------------------------------------- palette
BROWN = (91, 58, 41)       # outlines, coffee darks
DARK = (58, 42, 32)        # eyes, mouth
CREAM = (255, 249, 240)    # robot body
BODY_HI = (255, 255, 255)
BLUSH = (255, 158, 158)
COFFEE = (92, 58, 33)
LATTE = (247, 231, 206)
TONGUE = (240, 128, 128)
HEART = (232, 93, 93)
GOLD = (242, 183, 5)
BEAN = (122, 74, 43)
BEAN_SLIT = (74, 44, 23)
WHITE = (255, 255, 255)

# Variant accents: 1 mint + terracotta (default), 2 sky + mustard,
# 3 lavender + cream. The variant only swaps accent colours.
PALETTES = {
    1: {"accent": (143, 208, 188), "cup": (217, 123, 84), "cup_dark": (184, 92, 62)},
    2: {"accent": (143, 195, 232), "cup": (224, 169, 62), "cup_dark": (196, 138, 38)},
    3: {"accent": (185, 167, 230), "cup": (242, 227, 198), "cup_dark": (214, 192, 150)},
}
PAL = PALETTES.get(VARIANT, PALETTES[1])
ACCENT = PAL["accent"]
CUP = PAL["cup"]
CUP_DARK = PAL["cup_dark"]

BG_TOP = (255, 232, 200)
BG_BOT = (255, 248, 236)
HALO = (255, 253, 246)
RUG = (243, 190, 142)
RUG_EDGE = (217, 154, 99)


# ---------------------------------------------------------------- rasterizer
class Canvas:
    """An RGB canvas drawn with row spans (fast slice fills)."""

    def __init__(self, w):
        self.w = w
        self.px = bytearray(w * w * 3)

    def span(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        r, g, b = color
        base = (y * self.w + x0) * 3
        n = x1 - x0
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes((r, g, b)) * n
            return
        px = self.px
        ia = 1.0 - alpha
        for i in range(n):
            o = base + i * 3
            px[o] = int(px[o] * ia + r * alpha)
            px[o + 1] = int(px[o + 1] * ia + g * alpha)
            px[o + 2] = int(px[o + 2] * ia + b * alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, outline=None, ow=0):
        if outline is not None and ow > 0:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline, alpha)
        for dy in range(-ry, ry + 1):
            y = cy + dy
            if y < 0 or y >= self.w:
                continue
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t <= 0:
                continue
            hw = int(rx * math.sqrt(t))
            self.span(y, cx - hw, cx + hw + 1, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0, outline=None, ow=0):
        self.ellipse(cx, cy, r, r, color, alpha, outline, ow)

    def round_rect(self, x0, y0, x1, y1, rad, color, alpha=1.0,
                   outline=None, ow=0):
        if outline is not None and ow > 0:
            self.round_rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, rad + ow,
                            outline, alpha)
        for y in range(y0 + rad, y1 - rad + 1):
            self.span(y, x0, x1 + 1, color, alpha)
        for y in range(y0, y0 + rad + 1):
            dy = (y0 + rad) - y
            hw = int(math.sqrt(max(0, rad * rad - dy * dy)))
            self.span(y, x0 + rad - hw, x1 - rad + hw + 1, color, alpha)
        for y in range(y1 - rad, y1 + 1):
            dy = y - (y1 - rad)
            hw = int(math.sqrt(max(0, rad * rad - dy * dy)))
            self.span(y, x0 + rad - hw, x1 - rad + hw + 1, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        y_lo = max(0, min(ys))
        y_hi = min(self.w - 1, max(ys))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / float(y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(math.ceil(xs[i])),
                          int(math.floor(xs[i + 1])) + 1, color, alpha)

    def thick_line(self, pts, width, color, alpha=1.0):
        r = width // 2
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / (r * 0.75)) + 1)
            for s in range(steps + 1):
                t = s / steps
                cx = int(x0 + (x1 - x0) * t)
                cy = int(y0 + (y1 - y0) * t)
                self.ellipse(cx, cy, r, r, color, alpha)
        self.ellipse(pts[0][0], pts[0][1], r, r, color, alpha)
        self.ellipse(pts[-1][0], pts[-1][1], r, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        pts = []
        steps = 24
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
        self.thick_line(pts, width, color, alpha)

    def heart(self, cx, cy, s, color, alpha=1.0, outline=None, ow=0):
        if outline is not None and ow > 0:
            self.heart(cx, cy, s + ow, outline, alpha)
        r = int(s * 0.52)
        self.ellipse(cx - r, cy - int(s * 0.18), r, r, color, alpha)
        self.ellipse(cx + r, cy - int(s * 0.18), r, r, color, alpha)
        self.polygon([(cx - 2 * r, cy + int(s * 0.05)),
                      (cx + 2 * r, cy + int(s * 0.05)),
                      (cx, cy + s)], color, alpha)

    def sparkle(self, cx, cy, s, color, alpha=1.0):
        q = max(2, s // 4)
        self.polygon([(cx, cy - s), (cx + q, cy - q), (cx + s, cy),
                      (cx + q, cy + q), (cx, cy + s), (cx - q, cy + q),
                      (cx - s, cy), (cx - q, cy - q)], color, alpha)

    def bean(self, cx, cy, rx, ry, color, slit):
        self.ellipse(cx, cy, rx, ry, color, outline=BROWN, ow=5)
        self.thick_line([(cx - 2, cy - ry + 10), (cx + 7, cy - 4),
                         (cx - 3, cy + 8), (cx + 4, cy + ry - 10)],
                        7, slit)


# ---------------------------------------------------------------- scene
def draw(cv):
    """Draw the whole picture in 1024-space coordinates, scaled by S."""
    k = S

    # --- background: warm vertical gradient
    for y in range(W):
        t = y / float(W - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                  for i in range(3))
        cv.span(y, 0, W, c)

    # --- soft halo behind the robot: stepped solid circles (no alpha
    #     loop over two million pixels, just a smooth-looking stack)
    cx, cy = 512 * k, 480 * k
    steps = 12
    for i in range(steps, 0, -1):
        f = i / float(steps)
        r = int(400 * k * f)
        c = tuple(int(BG_TOP[j] + (HALO[j] - BG_TOP[j]) * (1.0 - f * 0.45))
                  for j in range(3))
        cv.ellipse(cx, cy, r, r, c)

    # --- edge decor: hearts and sparkles at the frame edges so the
    #     centre stays clean for the robot and its cup
    cv.heart(168 * k, 296 * k, 26 * k, HEART)
    cv.heart(856 * k, 330 * k, 22 * k, HEART)
    cv.sparkle(836 * k, 176 * k, 16 * k, GOLD)
    cv.sparkle(188 * k, 168 * k, 13 * k, GOLD)
    cv.sparkle(872 * k, 640 * k, 12 * k, GOLD)

    # --- rug and soft shadow: the robot stands ON something
    cv.ellipse(512 * k, 884 * k, 330 * k, 66 * k, RUG,
               outline=RUG_EDGE, ow=5 * k)
    cv.ellipse(512 * k, 866 * k, 195 * k, 30 * k, BROWN, alpha=0.18)
    # coffee beans resting on the rug (drawn after it, or it buries them)
    cv.bean(258 * k, 902 * k, 30 * k, 20 * k, BEAN, BEAN_SLIT)
    cv.bean(768 * k, 898 * k, 26 * k, 17 * k, BEAN, BEAN_SLIT)

    # --- antenna: stem first, body covers its base; heart on top
    cv.thick_line([(512 * k, 404 * k), (512 * k, 338 * k)], 12 * k, BROWN)
    cv.heart(512 * k, 312 * k, 30 * k, HEART, outline=BROWN, ow=5 * k)

    # --- body: one big soft capsule, the whole robot in one silhouette
    cv.round_rect(350 * k, 400 * k, 674 * k, 872 * k, 160 * k, CREAM,
                  outline=BROWN, ow=10 * k)
    # gentle top light so the body is not flat
    cv.ellipse(512 * k, 478 * k, 120 * k, 58 * k, BODY_HI, alpha=0.30)

    # --- ears: little mint bolts on the sides
    cv.circle(338 * k, 570 * k, 26 * k, ACCENT, outline=BROWN, ow=8 * k)
    cv.circle(686 * k, 570 * k, 26 * k, ACCENT, outline=BROWN, ow=8 * k)
    cv.circle(338 * k, 570 * k, 11 * k, CUP_DARK)
    cv.circle(686 * k, 570 * k, 11 * k, CUP_DARK)

    # --- feet: mint ovals peeking out under the body
    cv.ellipse(448 * k, 860 * k, 56 * k, 28 * k, ACCENT,
               outline=BROWN, ow=8 * k)
    cv.ellipse(576 * k, 860 * k, 56 * k, 28 * k, ACCENT,
               outline=BROWN, ow=8 * k)

    # --- face: big eyes, happy open smile, blush, raised brows
    for ex in (452, 572):
        cv.ellipse(ex * k, 560 * k, 30 * k, 42 * k, DARK)
        cv.circle((ex - 10) * k, 544 * k, 11 * k, WHITE)
        cv.circle((ex + 11) * k, 574 * k, 5 * k, WHITE, alpha=0.85)
    # happy raised brows
    cv.arc(452 * k, 552 * k, 36 * k, 205, 335, 8 * k, BROWN)
    cv.arc(572 * k, 552 * k, 36 * k, 205, 335, 8 * k, BROWN)
    # open smile: dark half-ellipse with a little tongue
    cv.ellipse(512 * k, 648 * k, 46 * k, 34 * k, DARK)
    cv.polygon([(466 * k, 614 * k), (558 * k, 614 * k),
                (558 * k, 648 * k), (466 * k, 648 * k)], CREAM)
    cv.ellipse(512 * k, 664 * k, 24 * k, 13 * k, TONGUE)
    # blush
    cv.ellipse(398 * k, 646 * k, 32 * k, 19 * k, BLUSH, alpha=0.85)
    cv.ellipse(626 * k, 646 * k, 32 * k, 19 * k, BLUSH, alpha=0.85)

    # --- arms: stubby tubes reaching in to hug the cup
    for pts in ([(368 * k, 712 * k), (392 * k, 748 * k),
                 (424 * k, 772 * k), (446 * k, 778 * k)],
                [(656 * k, 712 * k), (632 * k, 748 * k),
                 (600 * k, 772 * k), (578 * k, 778 * k)]):
        cv.thick_line(pts, 62 * k, BROWN)
        cv.thick_line(pts, 48 * k, CREAM)

    # --- the coffee cup: big, terracotta, held at chest height
    # handle ring on the right (hole shows the body cream behind it)
    cv.circle(614 * k, 778 * k, 36 * k, BROWN)
    cv.circle(614 * k, 778 * k, 20 * k, CREAM)
    # mug
    cv.round_rect(422 * k, 700 * k, 602 * k, 852 * k, 30 * k, CUP,
                  outline=BROWN, ow=10 * k)
    cv.ellipse(512 * k, 836 * k, 76 * k, 14 * k, CUP_DARK, alpha=0.30)
    # coffee surface with a little latte heart
    cv.ellipse(512 * k, 714 * k, 76 * k, 20 * k, COFFEE)
    cv.heart(512 * k, 712 * k, 13 * k, LATTE)
    # cream heart on the mug front
    cv.heart(512 * k, 792 * k, 20 * k, (255, 243, 224))

    # --- hands: little paws gripping the cup sides, drawn over the mug
    cv.circle(430 * k, 780 * k, 25 * k, CREAM, outline=BROWN, ow=8 * k)
    cv.circle(594 * k, 780 * k, 25 * k, CREAM, outline=BROWN, ow=8 * k)

    # --- steam: two smooth S-curls rising from the coffee, kept wide
    #     of the face (clear of the blush) so they read as steam
    for cx0 in (445, 579):
        pts = []
        for i in range(13):
            t = i / 12.0
            y = 700 - t * 90
            x = cx0 + 11 * math.sin(t * math.pi * 1.6)
            pts.append((int(x * k), int(y * k)))
        cv.thick_line(pts, 10 * k, WHITE, alpha=0.75)


# ---------------------------------------------------------------- output
def downsample(src):
    """Box-average the 2048 canvas down to 1024 RGB bytes."""
    px = src.px
    w2 = src.w
    out = bytearray(OUT * OUT * 3)
    for oy in range(OUT):
        y0 = oy * 2
        r0 = y0 * w2 * 3
        r1 = r0 + w2 * 3
        o_base = oy * OUT * 3
        for ox in range(OUT):
            x0 = ox * 6
            o = o_base + ox * 3
            a = r0 + x0
            b = r1 + x0
            out[o] = (px[a] + px[a + 3] + px[b] + px[b + 3]) // 4
            out[o + 1] = (px[a + 1] + px[a + 4] + px[b + 1] + px[b + 4]) // 4
            out[o + 2] = (px[a + 2] + px[a + 5] + px[b + 2] + px[b + 5]) // 4
    return bytes(out)


def write_png(path, rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    return len(data)


def validate_png(path):
    with open(path, "rb") as f:
        head = f.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("not a PNG: bad magic")
    w, h = struct.unpack(">II", head[16:24])
    if (w, h) != (OUT, OUT):
        raise SystemExit("bad dimensions: %dx%d" % (w, h))
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise SystemExit("too big: %d bytes" % size)
    return w, h, size


def main():
    cv = Canvas(W)
    draw(cv)
    rgb = downsample(cv)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "entry.png")
    size = write_png(path, rgb, OUT, OUT)
    w, h, checked = validate_png(path)
    print("entry.png: %dx%d, %d bytes -> %s" % (w, h, checked, path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
