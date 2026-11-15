#!/usr/bin/env python3
"""Ruya's bathroom, drawn: writes public/scenes/bathroom/basic.svg and the
basic style's regions in scenes/bathroom.json.

A bathroom seen from the door, its back wall tiled from the floor to the
top. On the left the bathtub on its feet, a hand shower and its hose on a
bar on the wall above it, and the shower curtain on its rail, drawn back to
the tub's far end; a shampoo bottle, a sponge and a rubber duck stand on
the tub's rim, and a bath mat lies on the floor before it. In the middle
the washbasin on its pedestal, the faucet at its back and a bar of soap on
its edge; above it the mirror, and a shelf under the mirror with a
toothbrush in a cup, the toothpaste, a comb and a hairbrush. On the right
the toilet, a roll of toilet paper on its holder beside it and a towel on
a rail above it; at its other side the bidet sprayer, the shattaf, in its
clip on the wall, its hose hanging to a valve by the floor; the hair dryer
in its holder on the wall, the laundry basket in the corner, and the scale
on the floor in front.

Each thing's region is the convex hull of its shapes; a small or thin one,
the toothbrush or the comb, is drawn big and at a slant, so a finger finds
it. The tiles are the wall itself, so their region is the whole wall, and
their name stands on a bare patch of it rather than at its middle, behind
the mirror. The things are drawn back to front, and their regions are in
the same order, so where a nearer thing stands over one behind it, or
hangs on the wall, a tap there is the nearer one's.

Run it from anywhere, `python3 art/bathroom/basic.py`, after changing a
thing or where it stands; it needs nothing beyond Python. The shapes and
the hull are tools/stand.py's.
"""
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from stand import Pile, f, hull, quad, simplify, svg_comment  # noqa: E402

SCENE = "bathroom"

INK = "#2f3a44"
WOOD_DARK, WOOD, WOOD_LIGHT = "#8a6a4a", "#b98250", "#d9a66b"
WHITE = "#ffffff"
PORCELAIN, PORCELAIN_SHADE = "#fbfcfc", "#e1e8ec"
CHROME, CHROME_DARK, CHROME_LIGHT = "#c4ced5", "#9aa7b0", "#e9eef1"
FLOOR_SHADE = "#b88a5c"

# where the wall meets the floor
FLOOR = 800


def rect(p, x, y, w, h, fill, rx=0, hull=True, opacity=None):
    r = f' rx="{f(rx)}"' if rx else ""
    o = f' fill-opacity="{opacity}"' if opacity else ""
    p.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{r} fill="{fill}"{o} />')
    if hull:
        p.pts += [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def line(p, pts, colour, width, hull=True):
    """A stroke through `pts`, round at its ends; its hull points are the
    stroke's own edges."""
    d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts)
    r = width / 2
    edge = [(x + r * math.cos(a), y + r * math.sin(a))
            for x, y in pts for a in (k * math.pi / 4 for k in range(8))]
    p.path(d, stroke=colour, width=width, pts=edge if hull else None)


def cubic(p0, p1, p2, p3, n=16):
    """Points along a cubic Bézier curve, its ends included."""
    out = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def shadow(p, cx, cy, rx, ry):
    """A thing's shadow on the floor, under it, not part of its outline."""
    p.ellipse(cx, cy, rx, ry, FLOOR_SHADE, hull=False)


class Turned:
    """A thing's own coordinates, for one drawn at a slant: u along it, v
    across it, from (x, y), turned `angle` degrees as SVG turns, so -90 is
    straight up and -110 up and leaning left."""

    def __init__(self, p, x, y, angle):
        self.p, self.x, self.y, self.angle = p, x, y, angle
        a = math.radians(angle)
        self.c, self.s = math.cos(a), math.sin(a)

    def at(self, u, v):
        return (self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c)

    def rect(self, u, v, w, h, fill, rx=0, hull=True):
        r = f' rx="{f(rx)}"' if rx else ""
        self.p.add(f'<rect x="{f(self.x + u)}" y="{f(self.y + v)}" width="{f(w)}" height="{f(h)}"{r} '
                   f'fill="{fill}" transform="rotate({f(self.angle)} {f(self.x)} {f(self.y)})" />')
        if hull:
            self.p.pts += [self.at(u, v), self.at(u + w, v), self.at(u + w, v + h), self.at(u, v + h)]

    def poly(self, pts, fill, hull=True):
        self.p.poly([self.at(*q) for q in pts], fill, hull=hull)

    def ellipse(self, u, v, ru, rv, fill, hull=True):
        x, y = self.at(u, v)
        self.p.ellipse(x, y, ru, rv, fill, rot=self.angle, hull=hull)

    def circle(self, u, v, r, fill, hull=True):
        x, y = self.at(u, v)
        self.p.circle(x, y, r, fill, hull=hull)

    def lines(self, segs, stroke, width):
        self.p.lines([(self.at(*a), self.at(*b)) for a, b in segs], stroke, width)


# ── the wall ──

def tile(p):
    # square tiles from the floor to the top, the bottom row whole
    rect(p, 0, 0, 1536, FLOOR, "#dbedf0")
    # a band of deeper tiles at the height of the basin's edge
    rect(p, 0, 480, 1536, 32, "#b7dde3", hull=False)
    grout = "".join(f"M0 {y}H1536" for y in range(FLOOR - 64, 0, -64))
    grout += "M0 496H1536"
    grout += "".join(f"M{x} 0V{FLOOR - 4}" for x in range(64, 1536, 64))
    p.path(grout, stroke="#c4dee3", width=4)


# ── the bath, on the left ──

def shower(p):
    # a hand shower in its holder at the top of a bar, its hose hanging in
    # a loop to the tap below
    line(p, cubic((176, 344), (164, 470), (150, 590), (246, 566)), CHROME_DARK, 10)
    rect(p, 148, 196, 12, 300, CHROME, rx=6)
    p.circle(154, 200, 10, CHROME_DARK)
    p.circle(154, 492, 10, CHROME_DARK)
    # the tap: a round plate, a lever and the hose's nut under it
    p.circle(246, 532, 26, CHROME)
    p.circle(246, 532, 11, CHROME_DARK, hull=False)
    line(p, [(246, 532), (286, 520)], CHROME_DARK, 10)
    rect(p, 238, 556, 16, 14, CHROME_DARK, rx=3)
    # the handle, held by the holder, and the head at its top, facing out
    line(p, [(178, 338), (214, 226)], CHROME, 22)
    rect(p, 142, 284, 50, 24, CHROME_DARK, rx=6)
    p.circle(226, 190, 46, CHROME)
    p.circle(226, 190, 36, CHROME_LIGHT, hull=False)
    for ring, n in ((0, 1), (13, 6), (25, 12)):
        for k in range(n):
            a = 2 * math.pi * k / n + 0.3
            p.circle(226 + ring * math.cos(a), 190 + ring * math.sin(a), 3.2, CHROME_DARK, hull=False)


def shower_curtain(p):
    # gathered at the tub's far end, hanging from rings on the rail, its
    # hem inside the tub, behind the rim
    p.add(f'<path d="M24 94H606" stroke="{CHROME_DARK}" stroke-width="10" stroke-linecap="round" fill="none" />')
    p.circle(24, 94, 11, CHROME_DARK, hull=False)
    p.circle(606, 94, 11, CHROME_DARK, hull=False)
    left = quad((482, 104), (474, 380), (430, 612), 12)
    p.poly([(598, 104), (598, 612)] + list(reversed(left)), "#ef9c8a")
    # its folds, darker, narrowing up to the rail
    for top, bottom, w0, w1 in ((506, 482, 4, 14), (532, 528, 4, 16), (558, 572, 4, 14), (584, 598, 3, 8)):
        p.poly([(top - w0, 104), (top + w0, 104), (bottom + w1, 612), (bottom - w1, 612)], "#dd8676",
               hull=False)
    # white spots, kept inside its edges
    for row in range(10):
        y = 140 + row * 50
        lx = quad((482, 104), (474, 380), (430, 612), 40)
        edge = min(lx, key=lambda q: abs(q[1] - y))[0]
        for k in range(4):
            x = 446 + (row % 2) * 22 + k * 44
            if edge + 10 < x < 590:
                p.circle(x, y, 6, "#fbe3dc", hull=False)
    for x in range(488, 600, 22):
        p.circle(x, 104, 7, CHROME_DARK, hull=False)
        p.circle(x, 104, 3.5, "#dbedf0", hull=False)


def bathtub(p):
    shadow(p, 315, 838, 270, 9)
    for x, s in ((116, 1), (514, -1)):
        p.poly([(x - 20 * s, 780), (x + 22 * s, 780), (x + 18 * s, 812), (x + 30 * s, 834),
                (x - 18 * s, 836), (x - 12 * s, 812)], "#d4a84a")
    body = cubic((586, 616), (578, 800), (520, 792), (450, 794), 8)
    body += [(180, 794)] + cubic((180, 794), (110, 792), (52, 800), (44, 616), 8)[1:]
    p.poly([(44, 616)] + body, PORCELAIN)
    p.path("M70 730Q84 784 170 786H460Q546 784 560 730Q548 772 460 774H170Q82 772 70 730Z",
           fill=PORCELAIN_SHADE)
    rect(p, 44, 616, 542, 10, PORCELAIN_SHADE, hull=False)
    rect(p, 30, 590, 570, 28, WHITE, rx=14)


def shampoo(p):
    # a bottle, its cap up, on the near end of the rim
    rect(p, 54, 474, 58, 118, "#7d5ba6", rx=14)
    rect(p, 64, 452, 38, 26, "#5e4385", rx=6)
    rect(p, 62, 508, 42, 52, "#f1ecf7", rx=6, hull=False)
    p.circle(83, 534, 13, "#b9a6d9", hull=False)
    rect(p, 62, 486, 10, 92, "#9479bf", rx=5, hull=False)


def sponge(p):
    # a bath sponge, soft-edged, on the rim
    dx = -14
    p.path(f"M{288 + dx} 590Q{280 + dx} 566 {292 + dx} 548Q{310 + dx} 532 {336 + dx} 538"
           f"Q{362 + dx} 532 {376 + dx} 550Q{386 + dx} 570 {378 + dx} 590Z", fill="#f2c56b",
           pts=[(x + dx, y) for x, y in ((282, 590), (288, 548), (310, 536), (336, 534), (362, 534),
                                         (378, 548), (384, 590))])
    for x, y, r in ((300, 560, 4), (318, 552, 3), (334, 566, 5), (352, 552, 3.5), (366, 572, 4),
                    (312, 578, 3.5), (346, 580, 3), (296, 580, 2.5), (366, 558, 2.5)):
        p.circle(x + dx, y, r, "#d9a548", hull=False)


def rubber_duck(p):
    # sitting on the rim, facing left, towards the shower
    p.path("M402 592Q394 556 418 546Q446 540 470 552L484 540Q490 562 476 578Q470 592 456 592Z",
           fill="#f6d34e",
           pts=[(398, 592), (402, 556), (418, 544), (446, 540), (470, 548), (486, 538), (480, 574),
                (460, 592)])
    p.path("M430 566Q446 556 462 566Q452 580 432 576Z", fill="#ecc23a")
    p.circle(424, 520, 24, "#f6d34e")
    p.poly([(402, 520), (382, 526), (386, 534), (404, 532)], "#e8902a")
    p.circle(417, 513, 3.5, INK, hull=False)


def bath_mat(p):
    # lying on the floor before the tub, striped, a fringe at its ends
    p.path("M156 874H444Q468 874 474 896L484 934Q488 954 464 954H136Q112 954 116 934L126 896Q132 874 156 874Z",
           fill="#6fa8c9", pts=[(132, 874), (468, 874), (488, 954), (112, 954)])
    p.path("M150 888H450M142 914H458M134 940H466", stroke="#93c0db", width=8)
    ys = range(892, 947, 9)
    fringe = "".join(f"M{f(126 - 10 * (y - 892) / 54)} {y}h-14" for y in ys)
    fringe += "".join(f"M{f(474 + 10 * (y - 892) / 54)} {y}h14" for y in ys)
    p.path(fringe, stroke="#6fa8c9", width=4, pts=[(110, 890), (100, 948), (490, 890), (500, 948)])


# ── the washbasin, in the middle ──

def mirror(p):
    rect(p, 666, 70, 248, 276, WOOD_LIGHT, rx=22)
    rect(p, 682, 86, 216, 244, "#cfe7f1", rx=12)
    p.poly([(720, 330), (786, 86), (820, 86), (754, 330)], "#e3f2f8", hull=False)
    p.poly([(772, 330), (838, 86), (852, 86), (786, 330)], "#e3f2f8", hull=False)
    # the shelf under it, a fixture, not a thing to name
    p.poly([(640, 448), (652, 448), (652, 468)], CHROME_DARK, hull=False)
    p.poly([(948, 448), (960, 448), (948, 468)], CHROME_DARK, hull=False)
    rect(p, 612, 436, 376, 12, "#f5f3ee", rx=4, hull=False)
    rect(p, 616, 446, 368, 4, "#d9dfe3", hull=False)


def toothbrush(p):
    # in a cup, leaning left, its bristles to the right
    t = Turned(p, 646, 432, -105)
    t.rect(0, -6, 104, 12, "#5b8db8", rx=6)
    t.rect(20, -6, 40, 12, "#8fb4d6", rx=6, hull=False)
    t.poly([(102, -6), (114, -4), (114, 4), (102, 6)], "#5b8db8")
    t.rect(112, -7, 34, 14, "#5b8db8", rx=6)
    t.rect(115, 6, 28, 14, WHITE, rx=2)
    t.lines([((119 + 5 * k, 7), (119 + 5 * k, 19)) for k in range(5)], "#b9d7ea", 2.5)
    # the cup, of glass
    p.poly([(622, 386), (674, 386), (670, 436), (626, 436)], "#bfdfe9")
    p.poly([(630, 392), (640, 392), (638, 430), (633, 430)], "#e3f2f6", hull=False)


def toothpaste(p, x=722):
    # standing on its cap, the crimped end up; x is its middle
    rect(p, x - 12, 416, 24, 20, "#e26d5a", rx=4)
    p.poly([(x - 24, 402), (x + 24, 402), (x + 12, 420), (x - 12, 420)], "#f1f3f4")
    p.poly([(x - 30, 346), (x + 30, 346), (x + 24, 404), (x - 24, 404)], "#fbfcfc")
    p.poly([(x - 28, 366), (x + 28, 366), (x + 26, 386), (x - 26, 386)], "#5b8db8", hull=False)
    p.poly([(x - 27, 376), (x + 27, 376), (x + 27, 380), (x - 27, 380)], "#e26d5a", hull=False)
    rect(p, x - 33, 334, 66, 14, "#e3e8eb", rx=3)
    p.path("".join(f"M{x - 27 + 7 * k} 336V346" for k in range(9)), stroke="#c4ced5", width=2)


def comb(p):
    # leaning on the wall, its teeth to the right
    t = Turned(p, 864, 430, -118)
    t.rect(0, -14, 132, 15, "#3d5a73", rx=5)
    t.lines([((6 + 6 * k, 0), (6 + 6 * k, 18)) for k in range(21)], "#3d5a73", 3.5)
    p.pts += [t.at(0, 18), t.at(132, 18)]


def hairbrush(p):
    # leaning on the wall, a paddle brush, its bristles facing out
    t = Turned(p, 904, 434, -70)
    t.rect(0, -9, 90, 18, WOOD, rx=9)
    t.poly([(84, -9), (96, -14), (96, 14), (84, 9)], WOOD)
    t.ellipse(126, 0, 40, 30, WOOD)
    t.ellipse(127, 0, 32, 22, "#4a3628", hull=False)
    for u in range(-24, 28, 8):
        for v in range(-16, 18, 8):
            if (u / 30) ** 2 + (v / 20) ** 2 < 1:
                t.circle(127 + u, v, 2.4, "#e8dccb", hull=False)


def sink(p):
    shadow(p, 790, 832, 70, 6)
    p.path("M754 640H826L834 806Q836 826 852 830H728Q744 826 746 806Z", fill=PORCELAIN,
           pts=[(754, 640), (826, 640), (852, 830), (728, 830)])
    p.path("M806 646L812 806Q814 820 826 824H812Q800 820 800 806L796 646Z", fill=PORCELAIN_SHADE)
    p.path("M646 566H934Q928 640 846 650H734Q652 640 646 566Z", fill=PORCELAIN,
           pts=quad((646, 566), (652, 646), (740, 650), 8) + quad((840, 650), (928, 646), (934, 566), 8))
    p.path("M670 600Q690 638 740 642H840Q890 638 910 600Q896 628 840 632H740Q684 628 670 600Z",
           fill=PORCELAIN_SHADE)
    rect(p, 632, 548, 316, 20, WHITE, rx=10)


def faucet(p):
    # at the basin's back, its spout over the bowl, a lever on top
    rect(p, 772, 540, 40, 12, CHROME_DARK, rx=4)
    line(p, quad((792, 542), (792, 470), (752, 482), 10) + [(750, 506)], CHROME, 16)
    rect(p, 742, 500, 16, 10, CHROME_DARK, rx=3)
    line(p, [(794, 494), (824, 474)], CHROME_DARK, 9)


def soap(p):
    # a bar on a little dish on the basin's edge, three bubbles over it
    p.ellipse(684, 546, 42, 7, CHROME)
    rect(p, 652, 512, 64, 32, "#f3a6b8", rx=13)
    rect(p, 662, 518, 30, 8, "#f8c7d3", rx=4, hull=False)
    for x, y, r in ((668, 496, 8), (688, 486, 6), (704, 498, 7)):
        p.circle(x, y, r, "#f6fbfd")
        p.circle(x - r * 0.35, y - r * 0.35, r * 0.3, WHITE, hull=False)


# ── the toilet, on the right ──

def toilet_paper(p):
    # a roll on a holder on the wall beside the toilet, its end hanging
    rect(p, 994, 586, 14, 46, CHROME_DARK, rx=4)
    rect(p, 1004, 576, 82, 70, WHITE, rx=12)
    rect(p, 1004, 634, 82, 10, "#e9eef1", rx=5, hull=False)
    p.ellipse(1008, 611, 13, 35, "#eef2f4")
    p.ellipse(1008, 611, 6, 15, "#c9a06b", hull=False)
    rect(p, 1044, 620, 42, 96, WHITE, rx=2)
    p.path("M1046 680H1084", stroke="#d9e0e4", width=2)
    rect(p, 1044, 620, 42, 6, "#e9eef1", hull=False)


def towel(p):
    # hanging over its rail, above the toilet, two stripes near its end
    p.add(f'<path d="M1102 238H1318" stroke="{CHROME}" stroke-width="10" stroke-linecap="round" fill="none" />')
    p.pts += [(1096, 232), (1324, 232), (1324, 244), (1096, 244)]
    p.circle(1102, 238, 10, CHROME_DARK)
    p.circle(1318, 238, 10, CHROME_DARK)
    rect(p, 1138, 226, 144, 30, "#4a7aa6", rx=14)
    rect(p, 1138, 238, 144, 196, "#5b8db8", rx=6)
    rect(p, 1138, 376, 144, 12, "#e9f1f8", hull=False)
    rect(p, 1138, 396, 144, 8, "#e9f1f8", hull=False)
    p.path("".join(f"M{x} 434V446" for x in range(1144, 1282, 10)), stroke="#5b8db8", width=4,
           pts=[(1140, 448), (1280, 448)])


def toilet(p):
    shadow(p, 1210, 838, 74, 6)
    # the tank against the wall, its button on top
    rect(p, 1198, 454, 32, 12, CHROME_DARK, rx=4)
    rect(p, 1124, 476, 172, 138, PORCELAIN, rx=10)
    rect(p, 1114, 462, 192, 20, WHITE, rx=8)
    # the bowl, its foot on the floor
    p.path("M1112 694Q1118 770 1170 790L1162 826H1258L1250 790Q1302 770 1308 694Z", fill=PORCELAIN,
           pts=[(1112, 694), (1308, 694), (1258, 826), (1162, 826)])
    p.path("M1262 704Q1284 760 1238 788L1244 822H1258L1250 790Q1294 768 1300 704Z", fill=PORCELAIN_SHADE)
    rect(p, 1150, 820, 120, 16, PORCELAIN_SHADE, rx=8)
    # the lid up, against the tank, and the seat round the bowl
    rect(p, 1144, 520, 132, 166, "#f2f5f7", rx=54)
    rect(p, 1158, 536, 104, 136, PORCELAIN, rx=44, hull=False)
    p.ellipse(1210, 692, 106, 30, WHITE)
    p.ellipse(1210, 692, 74, 17, "#a9d6e6", hull=False)
    p.ellipse(1210, 688, 74, 12, "#d4eaf1", hull=False)


def bidet_sprayer(p):
    # the shattaf: a small white trigger sprayer in a clip on the wall right
    # of the toilet, its head tipped towards it, and its hose hanging down
    # to a little angle valve near the floor; small, white and low, so it
    # doesn't read as the shower
    rect(p, 1355, 526, 12, 30, CHROME_DARK, rx=3)
    line(p, cubic((1361, 612), (1362, 690), (1386, 724), (1348, 748)), CHROME_DARK, 7)
    # the angle valve: its plate on the wall, its knob, and the nut the hose
    # screws onto
    p.circle(1342, 770, 13, CHROME)
    p.circle(1342, 770, 7, CHROME_DARK, hull=False)
    rect(p, 1336, 746, 12, 22, CHROME)
    rect(p, 1333, 740, 18, 9, CHROME_DARK, rx=3)
    rect(p, 1352, 764, 20, 12, WHITE, rx=5)
    # the handle, the trigger along its front, and the head
    rect(p, 1350, 546, 22, 68, "#f4f6f7", rx=10)
    rect(p, 1364, 552, 8, 56, PORCELAIN_SHADE, rx=4, hull=False)
    p.poly([(1350, 560), (1342, 562), (1336, 600), (1344, 602)], CHROME_DARK)
    t = Turned(p, 1361, 556, -135)
    t.rect(0, -13, 40, 26, "#f4f6f7", rx=11)
    t.rect(36, -12, 9, 24, CHROME, rx=4)
    # the clip that holds it, on the plate behind
    rect(p, 1344, 568, 34, 14, CHROME, rx=6)


def hair_dryer(p):
    # side on, in its holder on the wall, nozzle left, its cord hanging
    line(p, cubic((1470, 396), (1478, 446), (1420, 440), (1440, 476)) +
         cubic((1440, 476), (1452, 500), (1490, 470), (1478, 448))[1:], "#4a4f55", 6)
    t = Turned(p, 1446, 296, 78)
    t.rect(-4, -17, 106, 34, "#d9536a", rx=14)
    t.rect(90, -18, 14, 36, "#b8445a", rx=6, hull=False)
    p.poly([(1352, 276), (1388, 268), (1388, 312), (1352, 304)], CHROME_DARK)
    rect(p, 1376, 256, 112, 64, "#d9536a", rx=30)
    p.circle(1488, 288, 30, "#b8445a")
    p.circle(1488, 288, 20, "#9c3a4d", hull=False)
    p.path("M1474 288H1502M1488 274V302", stroke="#c8687b", width=3)
    rect(p, 1450, 312, 20, 10, "#f2d0d6", rx=4, hull=False)
    # the holder: a plate on the wall and its ring round the barrel
    rect(p, 1418, 226, 22, 36, CHROME_DARK, rx=4)
    rect(p, 1412, 252, 34, 72, CHROME, rx=8)


def laundry_basket(p):
    # narrowed into the corner, to leave room for the bidet sprayer
    shadow(p, 1460, 846, 68, 7)
    p.path("M1398 626H1522L1510 828Q1508 846 1490 846H1428Q1410 846 1408 828Z", fill="#d9b27c",
           pts=[(1398, 626), (1522, 626), (1510, 846), (1408, 846)])
    weave = []
    for row, y in enumerate(range(650, 832, 18)):
        k = (y - 626) / 220
        left, right = 1398 + 12 * k + 6, 1522 - 12 * k - 6
        x = left + (9 if row % 2 else 0)
        while x + 10 <= right:
            weave.append(f"M{f(x)} {y}h10")
            x += 18
    p.path("".join(weave), stroke="#c49558", width=8)
    rect(p, 1390, 612, 140, 22, "#c99c62", rx=9)
    p.ellipse(1424, 652, 14, 7, "#8a6a4a", hull=False)
    p.ellipse(1496, 652, 14, 7, "#8a6a4a", hull=False)


def scale(p):
    # on the floor in front, flat, its dial at the back
    p.path("M1290 950H1454L1446 966Q1442 972 1434 972H1310Q1302 972 1298 966Z", fill="#9aa7b0",
           pts=[(1290, 950), (1454, 950), (1446, 972), (1298, 972)])
    p.path("M1318 892H1426Q1440 892 1444 904L1454 942Q1456 952 1444 952H1300Q1288 952 1290 942L1300 904Q1304 892 1318 892Z",
           fill="#eef1f3", pts=[(1304, 892), (1440, 892), (1456, 952), (1288, 952)])
    rect(p, 1346, 898, 52, 18, "#3d5a73", rx=4, hull=False)
    p.path("M1372 900V914", stroke="#e26d5a", width=3)
    p.ellipse(1340, 932, 24, 9, "#d6dde2", hull=False)
    p.ellipse(1404, 932, 24, 9, "#d6dde2", hull=False)


# back to front, which is also the order of the regions
THINGS = [
    ("tile", tile, "the back wall, tiled from the floor to the top, a band of deeper tiles across it"),
    ("shower", shower, "the shower: a hand shower in its holder on a bar, its hose looping to the tap"),
    ("shower-curtain", shower_curtain, "the shower curtain on its rail, drawn back to the tub's far end"),
    ("bathtub", bathtub, "the bathtub, on its four feet"),
    ("shampoo", shampoo, "a bottle of shampoo on the tub's rim"),
    ("sponge", sponge, "a sponge on the tub's rim"),
    ("rubber-duck", rubber_duck, "a rubber duck on the tub's rim"),
    ("bath-mat", bath_mat, "the bath mat on the floor before the tub"),
    ("mirror", mirror, "the mirror, and the shelf under it"),
    ("toothbrush", toothbrush, "a toothbrush in a cup on the shelf"),
    ("toothpaste", toothpaste, "the toothpaste, standing on its cap"),
    ("comb", comb, "a comb, leaning on the wall"),
    ("hairbrush", hairbrush, "a hairbrush, leaning on the wall"),
    ("sink", sink, "the washbasin on its pedestal"),
    ("faucet", faucet, "the faucet at the basin's back"),
    ("soap", soap, "a bar of soap on its dish, bubbles over it"),
    ("toilet-paper", toilet_paper, "a roll of toilet paper on its holder"),
    ("towel", towel, "a towel on its rail"),
    ("bidet-sprayer", bidet_sprayer, "the bidet sprayer in its clip, its hose down to a valve by the floor"),
    ("toilet", toilet, "the toilet, its lid up"),
    ("hair-dryer", hair_dryer, "the hair dryer in its holder on the wall"),
    ("laundry-basket", laundry_basket, "the laundry basket in the corner"),
    ("scale", scale, "the bathroom scale on the floor"),
]

# where a name stands when its region's middle would put it on another's:
# the tiles' on a bare patch of wall, not behind the mirror; the curtain's
# high, clear of the shelf; the shelf's four in two rows, so they don't run
# into each other; the duck's on its head, above the sponge's; the bidet
# sprayer's on its handle, above the toilet's
AT = {
    "tile": (1000, 230),
    "shower-curtain": (530, 250),
    "rubber-duck": (424, 516),
    "toothbrush": (628, 322),
    "toothpaste": (722, 404),
    "comb": (846, 404),
    "hairbrush": (942, 318),
    "bidet-sprayer": (1360, 566),
}


def main():
    svg_out = ROOT / f"public/scenes/{SCENE}/basic.svg"
    scene_file = ROOT / f"scenes/{SCENE}.json"
    svg_out.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    w = lines.append
    w('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1536 1024" width="1536" height="1024">')
    w(svg_comment("Ruya's bathroom, drawn by art/bathroom/basic.py: change the script and "
                  "run it again, rather than this file."))
    w("")
    w(svg_comment("the wooden floor, its planks, and the shade where it meets the wall"))
    w(f'\t<rect y="{FLOOR}" width="1536" height="{1024 - FLOOR}" fill="#c99c6e" />')
    w('\t<path d="M0 850H1536M0 905H1536M0 965H1536" stroke="#b88a5c" stroke-width="3" />')
    w('\t<path d="M300 800V850M960 850V905M1240 800V850M180 905V965M760 905V965M1100 965V1024'
      'M420 965V1024" stroke="#b88a5c" stroke-width="3" />')
    w(f'\t<rect y="{FLOOR}" width="1536" height="8" fill="#b88a5c" />')

    regions = []
    for thing, draw, comment in THINGS:
        p = Pile()
        draw(p)
        w("")
        w(svg_comment(comment))
        for el in p.els:
            w("\t" + el)
        ring = simplify(hull(p.pts))
        d = "M" + "L".join(f"{x} {y}" for x, y in ring) + "Z"
        regions.append({"thing": thing, "d": d, "at": AT.get(thing)})
    w("</svg>")
    svg_out.write_text("\n".join(lines) + "\n")

    # the basic style's regions, in the scene file's own layout, one a line
    text = scene_file.read_text()
    block = re.compile(r'("basic": \{\n\t\t\t"picture": [^\n]*\n\t\t\t"regions": \[\n)(.*?)(\t\t\t\])', re.S)
    if not block.search(text):
        sys.exit(f"no basic regions in {scene_file}")

    def row(r):
        at = f', "at": [{r["at"][0]}, {r["at"][1]}]' if r["at"] else ""
        return f'\t\t\t\t{{ "thing": "{r["thing"]}", "d": "{r["d"]}"{at} }}'

    rows = ",\n".join(row(r) for r in regions)
    scene_file.write_text(block.sub(lambda m: m.group(1) + rows + "\n" + m.group(3), text, count=1))
    print(f"{svg_out.relative_to(ROOT)}: {svg_out.stat().st_size} bytes; {len(regions)} regions in "
          f"{scene_file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
