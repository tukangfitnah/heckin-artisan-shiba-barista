#!/usr/bin/env python3
"""One picture: a Shiba barista pouring his own portrait in latte art.

The joke is artisan pretension at maximum concentration: giant chalk
lettering, tongue-tip out, eyes locked on the milk stream, and the
foam in the cup resolving into a tiny smug Shiba face. A tip jar of
biscuits waits for payment in the only currency that matters.

Standard library only; writes a deterministic 1024x1024 PNG.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024
INK = (26, 16, 10)


class Canvas:
    def __init__(self):
        self.px = [bytearray(W * 3) for _ in range(H)]

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(W - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        row = self.px[y]
        if alpha >= 255:
            row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            a = alpha / 255.0
            for x in range(x0, x1 + 1):
                i = x * 3
                row[i] = int(row[i] * (1 - a) + color[0] * a)
                row[i + 1] = int(row[i + 1] * (1 - a) + color[1] * a)
                row[i + 2] = int(row[i + 2] * (1 - a) + color[2] * a)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
            self.span(y, x0, x1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if y1 == y2:
                    continue
                if min(y1, y2) <= y < max(y1, y2):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                          width / 2, width / 2, color, alpha)

    def outline(self, pts, width, color=INK):
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            self.line(x1, y1, x2, y2, width, color)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255):
        steps = 90
        for i in range(steps):
            a1 = 2 * math.pi * i / steps
            a2 = 2 * math.pi * (i + 1) / steps
            self.line(cx + rx * math.cos(a1), cy + ry * math.sin(a1),
                      cx + rx * math.cos(a2), cy + ry * math.sin(a2),
                      width, color, alpha)


FONT = {
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    " ": ("00000",) * 7,
}


def draw_text(c, text, x, y, scale, color):
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + gx * scale - 1, y + gy * scale - 1,
                           x + (gx + 1) * scale,
                           y + (gy + 1) * scale, color)
        x += 6 * scale


def bean(c, cx, cy, angle, size=17):
    dx, dy = math.cos(angle) * size, math.sin(angle) * size
    c.line(cx - dx, cy - dy, cx + dx, cy + dy, size * 1.25, (58, 32, 18))
    c.line(cx - dx * 0.8, cy - dy * 0.8, cx + dx * 0.8, cy + dy * 0.8,
           4, (30, 17, 9))


def background(c, rng):
    # Dark roasted cafe wall, warm in the middle, vignette at edges.
    for y in range(H):
        t = y / H
        base = (int(46 - 18 * t), int(29 - 10 * t), int(19 - 6 * t))
        c.span(y, 0, W - 1, base)
    for cx, cy, r in ((512, 430, 560), (512, 430, 420), (512, 430, 300)):
        c.ellipse(cx, cy, r, int(r * 0.82), (96, 58, 30), alpha=52)
    # Wood planks.
    for x in range(0, W, 128):
        c.rect(x, 0, x + 4, 900, (24, 14, 9), alpha=120)
    for _ in range(260):
        x = rng.randrange(W)
        y = rng.randrange(880)
        c.line(x, y, x + rng.randrange(-8, 9), y + rng.randrange(24, 70),
               3, (70, 44, 26), alpha=70)
    # Edison bulbs with halos, framing the head.
    for cx in (92, 932):
        c.line(cx, 118, cx, 196, 6, INK)
        c.ellipse(cx, 238, 86, 86, (232, 154, 60), alpha=44)
        c.ellipse(cx, 238, 54, 54, (255, 190, 92), alpha=70)
        c.ellipse(cx, 238, 30, 38, (255, 226, 160))
        c.ellipse(cx, 238, 13, 20, (255, 248, 220))
        c.rrect(cx - 16, 186, cx + 16, 210, 5, (52, 36, 24))
    # Giant chalk lettering.
    draw_text(c, "HECKIN ARTISAN", 56, 30, 11, (12, 7, 4))
    draw_text(c, "HECKIN ARTISAN", 50, 24, 11, (255, 243, 220))
    c.line(60, 122, 964, 122, 5, (255, 243, 220), alpha=170)


def shiba(c, rng):
    ginger = (217, 121, 40)
    deep = (155, 71, 22)
    cream = (245, 223, 192)
    # Apron torso, bottom left, behind the counter line.
    torso = [(96, 1024), (120, 760), (220, 660), (470, 650), (580, 760),
             (600, 1024)]
    c.poly(torso, (34, 50, 43))
    c.outline(torso, 9)
    for x in (210, 320, 440):
        c.line(x, 700, x - 26, 1024, 16, (19, 24, 24), alpha=110)
    # Cream chest, then an apron bib with pocket over it.
    c.poly([(268, 668), (448, 668), (420, 800), (296, 800)], cream)
    bib = [(252, 760), (464, 760), (500, 1024), (216, 1024)]
    c.poly(bib, (24, 38, 33))
    c.outline(bib, 8)
    c.line(268, 668, 286, 766, 24, (201, 147, 66))   # apron straps
    c.line(448, 668, 430, 766, 24, (201, 147, 66))
    c.rrect(282, 792, 386, 838, 10, (201, 147, 66))  # brass name tag
    c.rrect(292, 800, 376, 830, 8, (24, 38, 33))
    bean(c, 334, 815, 0.7, 13)
    # Ears: wide-based triangles, slight outward tilt.
    for ear, inner in (
            ([(150, 452), (188, 172), (368, 318)], [(212, 404), (232, 244), (328, 334)]),
            ([(528, 318), (692, 180), (716, 458)], [(566, 334), (656, 254), (664, 410)])):
        c.poly(ear, ginger)
        c.outline(ear, 10)
        c.poly(inner, (150, 74, 40))
        c.poly([(inner[0][0] + 16, inner[0][1] - 12),
                (inner[1][0] + 8, inner[1][1] + 30),
                (inner[2][0] - 18, inner[2][1] - 8)], (244, 178, 150))
    # Huge head.
    c.ellipse(428, 472, 292, 262, INK)
    c.ellipse(428, 472, 282, 252, ginger)
    c.ellipse(428, 420, 250, 205, (226, 138, 52))
    # Urajiro cream cheeks and muzzle.
    c.ellipse(300, 580, 168, 132, cream)
    c.ellipse(556, 580, 168, 132, cream)
    c.ellipse(428, 612, 168, 118, cream)
    c.poly([(428, 470), (352, 640), (504, 640)], cream)
    # Fur strokes around the ruff and cheeks.
    for _ in range(300):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.78, 0.99)
        x = 428 + 282 * r * math.cos(a)
        y = 472 + 252 * r * math.sin(a)
        if y > 640 and abs(x - 428) < 190:
            continue
        if y < 330 and abs(x - 428) < 200:
            continue  # keep the forehead smooth, strokes live on the ruff
        col = deep if rng.random() < 0.55 else (240, 166, 84)
        c.line(x, y, x + 20 * math.cos(a + 0.5), y + 20 * math.sin(a + 0.5),
               5, col, alpha=105)
    # Cream eyebrow spots, a Shiba signature.
    c.ellipse(318, 420, 34, 17, cream, alpha=220)
    c.ellipse(538, 420, 34, 17, cream, alpha=220)
    # Brows furrowed toward the pour (down-right).
    c.line(262, 408, 352, 436, 17, INK)
    c.line(594, 408, 504, 436, 17, INK)
    # Eyes locked down-right on the milk stream.
    for cx in (318, 538):
        c.ellipse(cx, 478, 44, 50, (255, 252, 246))
        c.ellipse(cx + 17, 496, 24, 28, INK)
        c.ellipse(cx + 24, 486, 8, 9, (255, 255, 255))
    # Nose and mouth, tongue-tip of concentration.
    c.ellipse(428, 590, 46, 34, INK)
    c.ellipse(412, 578, 15, 10, (120, 110, 110))
    c.line(428, 622, 428, 652, 9, INK)
    c.line(428, 652, 384, 668, 9, INK)
    c.line(428, 652, 470, 664, 9, INK)
    tongue = [(446, 660), (492, 656), (498, 706), (462, 722), (442, 696)]
    c.poly(tongue, (244, 130, 150))
    c.outline(tongue, 6)
    c.line(470, 668, 472, 706, 5, (204, 92, 116))
    # One sweat drop of artisan effort.
    c.poly([(706, 372), (730, 428), (706, 452), (682, 428)], (150, 214, 252))
    c.ellipse(706, 434, 24, 20, (150, 214, 252))
    c.ellipse(696, 428, 7, 10, (235, 250, 255))


def cup_and_pour(c, rng):
    # Counter.
    c.rect(0, 902, W - 1, H - 1, (62, 38, 22))
    c.rect(0, 902, W - 1, 922, (96, 60, 34))
    for _ in range(90):
        x = rng.randrange(W)
        y = rng.randrange(930, 1016)
        c.line(x, y, x + rng.randrange(40, 130), y, 4, (42, 26, 15), alpha=110)
    # Saucer with contact shadow.
    c.ellipse(742, 966, 268, 46, (10, 6, 4), alpha=150)
    c.ellipse(742, 950, 262, 52, INK)
    c.ellipse(742, 946, 252, 46, (228, 213, 190))
    c.ellipse(742, 944, 176, 30, (206, 188, 162))
    # Ceramic cup body, huge in the foreground.
    body = [(508, 796), (976, 796), (930, 934), (842, 968), (642, 968),
            (554, 934)]
    c.poly(body, (228, 213, 190))
    c.outline(body, 10)
    for _ in range(160):  # stoneware speckle
        x = rng.randrange(540, 950)
        y = rng.randrange(820, 950)
        c.ellipse(x, y, 3, 3, (170, 148, 120), alpha=140)
    c.line(566, 830, 606, 930, 20, (250, 244, 230), alpha=150)
    # Handle on the right, fully inside the frame.
    c.ring(948, 868, 46, 58, 24, INK)
    c.ring(948, 868, 46, 58, 14, (228, 213, 190))
    # Rim and crema.
    c.ellipse(742, 796, 238, 88, INK)
    c.ellipse(742, 796, 228, 80, (250, 244, 230))
    c.ellipse(742, 796, 210, 70, (91, 55, 34))
    c.ellipse(742, 790, 188, 58, (116, 72, 42))
    # Latte art: a tiny smug Shiba face in the foam.
    foam = (250, 243, 232)
    for ear in ([(648, 786), (664, 738), (706, 772)],
                [(780, 772), (822, 738), (838, 786)]):
        c.poly(ear, foam)
    c.ellipse(743, 798, 104, 50, foam)
    c.ellipse(743, 812, 62, 30, (238, 222, 196))
    for cx in (706, 780):  # closed, pleased eyes
        c.line(cx - 18, 792, cx + 18, 792, 8, (91, 55, 34))
    c.ellipse(743, 812, 17, 11, (91, 55, 34))
    c.line(743, 822, 743, 832, 6, (91, 55, 34))
    c.line(743, 832, 724, 840, 6, (91, 55, 34))
    c.line(743, 832, 762, 840, 6, (91, 55, 34))
    for cx, cy in ((620, 820), (866, 820), (660, 846), (828, 846)):
        c.ellipse(cx, cy, 20, 9, foam, alpha=200)
    # Steam curls.
    for sx in (852, 932):
        pts = [(sx + 30 * math.sin(i / 2.2), 724 - i * 19) for i in range(7)]
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   16, (255, 250, 240), alpha=150)


def pitcher_and_paws(c):
    ginger = (217, 121, 40)
    cream = (245, 223, 192)
    # Foreleg reaching from the shoulder to the pitcher handle; the
    # shoulder end tucks behind the cup rim, drawn before it in scene().
    c.line(486, 836, 646, 668, 96, INK)
    c.line(486, 836, 646, 668, 80, ginger)
    c.line(520, 812, 640, 686, 24, cream, alpha=110)
    # Steel pitcher, tilted toward the cup, spout at (756, 646).
    jug = [(622, 596), (724, 560), (770, 640), (742, 742), (650, 758),
           (606, 686)]
    c.poly(jug, (126, 141, 153))
    c.outline(jug, 9)
    c.poly([(622, 596), (724, 560), (742, 606), (640, 648)], (226, 235, 242))
    c.poly([(640, 648), (742, 606), (742, 742), (650, 758)], (96, 110, 122))
    c.line(656, 626, 668, 730, 18, (240, 248, 252), alpha=180)
    c.poly([(724, 560), (788, 622), (770, 640), (724, 600)], (226, 235, 242))
    c.outline([(724, 560), (788, 622), (770, 640), (724, 600)], 7)
    # Handle, with toes wrapped over it: contact, not floating.
    c.ring(612, 652, 44, 52, 22, INK)
    c.ring(612, 652, 44, 52, 12, (160, 174, 186))
    c.ellipse(646, 668, 56, 48, INK)
    c.ellipse(646, 668, 48, 41, cream)
    for tx in (618, 648, 678):
        c.ellipse(tx, 634, 17, 26, INK)
        c.ellipse(tx, 634, 12, 21, cream)
        c.line(tx, 650, tx, 664, 5, (190, 150, 110))
    # Milk stream: one smooth ribbon from spout tip into the foam.
    for i in range(41):
        t = i / 40
        x = (1 - t) ** 2 * 780 + 2 * (1 - t) * t * 796 + t * t * 756
        y = (1 - t) ** 2 * 632 + 2 * (1 - t) * t * 712 + t * t * 782
        c.ellipse(x, y, 11 - 4 * t, 13 - 4 * t, (252, 248, 238))
    c.ellipse(756, 786, 34, 13, (252, 248, 238))
    c.ring(756, 788, 52, 18, 6, (252, 248, 238), alpha=190)
    # Other paw planted flat on the counter, steadying the saucer.
    c.line(404, 892, 486, 928, 72, INK)
    c.line(404, 892, 486, 928, 56, ginger)
    c.line(420, 908, 486, 938, 20, cream, alpha=110)
    c.ellipse(478, 946, 70, 38, (10, 6, 4), alpha=140)
    c.ellipse(478, 936, 68, 38, INK)
    c.ellipse(478, 936, 60, 32, cream)
    for tx in (438, 478, 518):
        c.line(tx, 912, tx, 936, 6, (190, 150, 110))


def props(c, rng):
    # Tip jar of biscuits, bottom left: payment accepted.
    c.ellipse(112, 986, 104, 26, (10, 6, 4), alpha=150)
    jar = [(30, 806), (196, 806), (184, 980), (42, 980)]
    c.poly(jar, (196, 220, 226), alpha=120)
    c.outline(jar, 8)
    for cx, cy, a in ((84, 878, 0.4), (138, 850, -0.5), (102, 928, 0.9),
                      (146, 916, 0.2)):
        dx, dy = math.cos(a) * 26, math.sin(a) * 26
        c.line(cx - dx, cy - dy, cx + dx, cy + dy, 22, (222, 172, 104))
        for ex, ey in ((-dx, -dy), (dx, dy)):
            c.ellipse(cx + ex - dy * 0.32, cy + ey + dx * 0.32, 12, 12,
                       (222, 172, 104))
            c.ellipse(cx + ex + dy * 0.32, cy + ey - dx * 0.32, 12, 12,
                       (222, 172, 104))
    c.rrect(22, 782, 204, 814, 10, INK)
    c.rrect(30, 788, 196, 808, 7, (201, 147, 66))
    c.line(52, 830, 48, 960, 14, (255, 255, 255), alpha=120)
    # Scattered beans on the counter.
    for cx, cy, a in ((268, 972, 0.6), (330, 990, -0.4), (640, 992, 1.1),
                      (940, 986, 0.3), (420, 986, 0.9)):
        bean(c, cx, cy, a)


def texture(c, rng):
    # Painterly grain over everything.
    for _ in range(5200):
        x = rng.randrange(W)
        y = rng.randrange(H)
        col = (255, 240, 214) if rng.random() < 0.5 else (16, 9, 5)
        c.ellipse(x, y, rng.choice((2, 3, 4)), 2, col, alpha=34)


def scene():
    rng = random.Random(20261224)
    c = Canvas()
    background(c, rng)
    shiba(c, rng)
    cup_and_pour(c, rng)
    pitcher_and_paws(c)
    props(c, rng)
    texture(c, rng)
    return c


def png_bytes(c):
    raw = b"".join(b"\x00" + bytes(row) for row in c.px)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(scene()))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
