#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — make.fun entry.

Draws one PNG image (900x900, pure standard library — no dependencies) of
a fridge's secret 3 a.m. night life and writes it to /output/entry.png:

- top shelf: the milk carton stands guard with a flashlight, the jam jar
  peeks over the shelf edge;
- middle shelf: the leftovers hold a hushed midnight meeting around a
  tiny table, one of them wearing a tie;
- bottom shelf: the cake — one bite already taken — stares back with wide
  innocent eyes, crumbs everywhere;
- on the wall, the little round clock reads 3:00.

One frame, one joke, told by the food itself. No text in the image.
"""

import math
import os
import struct
import sys
import zlib

W, H = 900, 900


def rgb(r, g, b):
    return (r, g, b)


# ---- canvas ---------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def blend(self, x, y, c, a):
        """Blend colour c over the pixel with alpha a (0..1)."""
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = round(self.px[i + k] * (1 - a) + c[k] * a)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
            for x in range(max(0, int(cx - dx)), min(self.w, int(cx + dx) + 1)):
                self.set(x, y, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            for dy in range(-(w // 2), w // 2 + 1):
                for dx in range(-(w // 2), w // 2 + 1):
                    self.set(x + dx, y + dy, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for x0, x1 in zip(xs[::2], xs[1::2]):
                for x in range(max(0, int(x0)), min(self.w, int(x1) + 1)):
                    self.set(x, y, c)

    def rounded_rect(self, x0, y0, x1, y1, r, c):
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, c)


# ---- little helpers -------------------------------------------------------
def eye(cv, x, y, r=9, look=(0, 0)):
    cv.circle(x, y, r, rgb(255, 255, 255))
    cv.circle(x + look[0], y + look[1], r // 2, rgb(20, 20, 30))


def arc_mouth(cv, cx, cy, r, c, up=False):
    """A small smile (or frown when up=True) drawn as short line segments."""
    for a in range(200, 341, 10):
        t = math.radians(a if not up else 360 - a)
        x = cx + int(r * math.cos(t))
        y = cy + int(r * math.sin(t)) * (-1 if up else 1)
        cv.set(x, y, c)
        cv.set(x + 1, y, c)


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---- the scene ------------------------------------------------------------
def draw():
    cv = Canvas(W, H, rgb(10, 18, 34))
    # night-blue gradient background
    for y in range(H):
        t = y / H
        c = (round(10 + 14 * t), round(18 + 22 * t), round(34 + 30 * t))
        cv.rect(0, y, W, y + 1, c)

    # moonbeam from the top-left corner
    for i in range(260):
        a = 0.10 * (1 - i / 260)
        x0 = 60 + i * 2
        for y in range(40, 40 + 190):
            for x in range(x0, x0 + 6):
                cv.blend(x + (y - 40), y, rgb(190, 210, 235), a * 0.25)

    # fridge interior
    cv.rounded_rect(60, 40, 840, 860, 28, rgb(38, 74, 96))
    cv.rounded_rect(78, 58, 822, 842, 20, rgb(52, 96, 122))
    # warm bulb glow at the top centre
    cv.ellipse(450, 70, 150, 68, rgb(255, 226, 150))
    cv.ellipse(450, 70, 96, 44, rgb(255, 236, 180))
    cv.ellipse(450, 70, 46, 22, rgb(255, 244, 205))
    cv.rounded_rect(420, 58, 480, 82, 10, rgb(255, 248, 220))

    # shelves
    for sy in (330, 600):
        cv.rect(78, sy, 822, sy + 18, rgb(126, 156, 172))
        cv.rect(78, sy + 18, 822, sy + 22, rgb(90, 118, 134))

    # little round clock on the wall: 3:00
    cv.circle(760, 130, 44, rgb(240, 234, 220))
    cv.circle(760, 130, 44, rgb(240, 234, 220))
    cv.circle(760, 130, 38, rgb(250, 246, 236))
    cv.line(760, 130, 760, 100, rgb(30, 30, 40), 4)   # minute hand: 12
    cv.line(760, 130, 788, 130, rgb(30, 30, 40), 4)   # hour hand: 3
    cv.circle(760, 130, 5, rgb(30, 30, 40))

    # --- top shelf: milk carton on guard, jam jar peeking ---
    # milk carton body
    cv.poly([(180, 200), (300, 200), (300, 330), (180, 330)], rgb(245, 245, 240))
    cv.poly([(180, 200), (240, 168), (300, 200)], rgb(220, 228, 235))
    cv.rect(180, 268, 300, 296, rgb(70, 130, 200))
    cv.ellipse(240, 282, 26, 10, rgb(255, 255, 255))
    # determined eyes + mouth
    eye(cv, 218, 232, 10, (3, 0))
    eye(cv, 264, 232, 10, (3, 0))
    cv.line(212, 220, 228, 224, rgb(20, 20, 30), 3)
    cv.line(270, 224, 256, 220, rgb(20, 20, 30), 3)
    cv.line(232, 258, 250, 258, rgb(20, 20, 30), 3)
    # flashlight arm + beam
    cv.line(300, 300, 330, 286, rgb(245, 245, 240), 10)
    cv.poly([(330, 278), (352, 272), (352, 300), (330, 294)], rgb(60, 60, 70))
    for i in range(120):
        a = 0.35 * (1 - i / 120)
        for y in range(272, 302):
            for x in range(352 + i, 352 + i + 2):
                cv.blend(x, y + int((i / 120) * 14) - 7, rgb(255, 240, 170), a)
    # jam jar peeking over the shelf edge
    cv.rounded_rect(560, 236, 660, 330, 14, rgb(200, 60, 60))
    cv.rounded_rect(568, 244, 652, 322, 10, rgb(224, 84, 84))
    cv.rounded_rect(566, 226, 654, 246, 8, rgb(220, 200, 120))
    eye(cv, 592, 282, 9, (0, -2))
    eye(cv, 628, 282, 9, (0, -2))
    arc_mouth(cv, 610, 300, 10, rgb(40, 10, 10))

    # --- middle shelf: the leftovers' midnight meeting ---
    # tiny round table
    cv.ellipse(450, 470, 120, 26, rgb(150, 110, 70))
    cv.rect(442, 470, 458, 540, rgb(120, 86, 52))
    cv.ellipse(450, 540, 40, 10, rgb(120, 86, 52))
    # three tubs with lids, gathered round the table
    tubs = [
        (300, 500, rgb(90, 160, 90), rgb(120, 190, 120)),    # green tub, left
        (450, 520, rgb(220, 170, 60), rgb(240, 196, 90)),    # yellow tub, front
        (600, 500, rgb(180, 90, 140), rgb(205, 120, 168)),   # pink tub, right
    ]
    for (tx, ty, body, lid) in tubs:
        cv.rounded_rect(tx - 52, ty - 34, tx + 52, ty + 34, 12, body)
        cv.rounded_rect(tx - 58, ty - 46, tx + 58, ty - 28, 10, lid)
        eye(cv, tx - 18, ty - 8, 10)
        eye(cv, tx + 18, ty - 8, 10)
        arc_mouth(cv, tx, ty + 12, 9, rgb(30, 25, 20))
    # the yellow tub wears a tie: it is chairing the meeting
    cv.poly([(450, 528), (438, 552), (450, 574), (462, 552)], rgb(180, 30, 30))
    cv.poly([(450, 522), (442, 530), (450, 538), (458, 530)], rgb(180, 30, 30))
    # a small plate of crumbs on the table: the agenda
    cv.ellipse(450, 462, 22, 7, rgb(240, 240, 230))
    for (cx, cy) in ((442, 460), (452, 458), (458, 462), (446, 464)):
        cv.circle(cx, cy, 2, rgb(120, 90, 50))
    # a cookie plate at the front of the table, for the chair of the meeting
    cv.ellipse(450, 552, 34, 11, rgb(235, 235, 225))
    cv.circle(440, 550, 9, rgb(190, 140, 70))
    cv.circle(442, 548, 2, rgb(90, 50, 20))
    cv.circle(438, 552, 2, rgb(90, 50, 20))
    cv.circle(460, 550, 9, rgb(190, 140, 70))
    cv.circle(462, 548, 2, rgb(90, 50, 20))
    cv.circle(458, 552, 2, rgb(90, 50, 20))

    # --- bottom shelf: the cake, one bite taken, playing innocent ---
    # cake slice: wedge with pink frosting
    cv.poly([(150, 770), (330, 770), (330, 700), (150, 700)], rgb(250, 220, 180))
    cv.poly([(150, 700), (330, 700), (330, 676), (150, 676)], rgb(240, 130, 170))
    cv.poly([(150, 700), (330, 700), (330, 724), (150, 724)], rgb(190, 90, 60))
    # the bite: a chunk missing from the front corner
    cv.circle(330, 748, 26, rgb(52, 96, 122))
    cv.circle(318, 762, 18, rgb(52, 96, 122))
    # wide innocent eyes + tiny "who, me?" mouth
    eye(cv, 205, 716, 13)
    eye(cv, 258, 716, 13)
    cv.circle(232, 744, 4, rgb(40, 20, 20))
    # crumbs leading away from the cake
    for (cx, cy, r) in ((360, 780, 4), (392, 792, 3), (420, 782, 4), (448, 796, 3),
                        (478, 786, 4), (506, 798, 3)):
        cv.circle(cx, cy, r, rgb(200, 150, 100))
    # strawberry witness, bottom right
    cv.poly([(640, 700), (700, 700), (672, 770)], rgb(220, 50, 70))
    cv.ellipse(670, 700, 32, 12, rgb(60, 140, 60))
    eye(cv, 660, 722, 8, (2, 0))
    eye(cv, 684, 722, 8, (2, 0))
    arc_mouth(cv, 672, 738, 8, rgb(40, 10, 10))

    return cv


def main() -> int:
    cv = draw()
    data = png_bytes(cv)
    if len(data) > 1_048_576:
        print(f"image is {len(data)} bytes, over the 1 MiB cap", file=sys.stderr)
        return 1
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    with open(path, "rb") as fh:
        head = fh.read(33)
    w, h = struct.unpack(">II", head[16:24])
    if (w, h) != (W, H) or head[:8] != b"\x89PNG\r\n\x1a\n":
        print("written PNG does not verify", file=sys.stderr)
        return 1
    print(f"wrote {len(data)}-byte {w}x{h} PNG to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
