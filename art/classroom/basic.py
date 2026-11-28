#!/usr/bin/env python3
"""Ruya's classroom, drawn: writes public/scenes/classroom/basic.svg and the
basic style's regions in scenes/classroom.json.

A classroom seen from a pupil's seat. On the back wall the blackboard, a
few sticks of chalk on its ledge and the clock over it, and the map of the
world to its left; the teacher's desk to the right, the globe on it; across
the middle a row of pupils' desks, each with its chair, its back to us. In
front, across the bottom of the picture, the pupil's own desk seen from
above, the school things spread out on it: a pencil case and a book on the
left, a ruler above an open notebook, three crayons above a calculator, a
pencil above a pen, an eraser and a pencil sharpener, a pair of scissors
above a stapler, and a paintbrush along the desk's right side. The pupil's
backpack stands on the floor beside the desk.

Each thing's region is the convex hull of its shapes; a thin one, the
pencil, the pen, the crayons, the ruler and the paintbrush, is laid at a
slant and widened so a finger finds it, and the chalk on its ledge is
widened up and down for the same reason. The desks and the chairs are a
region each. The things are drawn back to front, and their regions are in
the same order, so where a nearer thing stands over one behind it, or a
thing lies on another, a tap there is the nearer one's.

The things on the pupil's desk are drawn lying along their length, in a
frame of their own, and placed with `placed`: where each one's middle is
and how far it is turned.

Run it from anywhere, `python3 art/classroom/basic.py`, after changing a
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

SCENE = "classroom"

INK = "#2f3a44"
WHITE = "#ffffff"
WALL, WALL_LOW, RAIL = "#f2ecd9", "#e6dcc2", "#d3c4a2"
FLOOR, FLOOR_LINE, SHADOW = "#bcc6cc", "#aeb9c0", "#a3aeb6"
WOOD_DARK, WOOD, WOOD_LIGHT = "#8a6a4a", "#b98250", "#d9a66b"
DESK_TOP, DESK_EDGE, DESK_SHADOW = "#e8c48f", "#c99c6e", "#d6ad74"
METAL, METAL_DARK = "#8d979e", "#76818a"
CHAIR, CHAIR_LIGHT, CHAIR_DARK = "#4f8fa8", "#6aa6bd", "#3f7a91"
STEEL, STEEL_DARK = "#b8c2c8", "#8d969c"

# the top of the pupils' desks across the middle, and where each stands
ROW = 548
ROW_DESKS = (230, 620, 1010)


def rect(p, x, y, w, h, fill, rx=0, hull=True):
    r = f' rx="{f(rx)}"' if rx else ""
    p.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{r} fill="{fill}" />')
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


def ring(p, x, y, rx, ry, colour, width):
    """An ellipse's outline only, as a scissors' handle is."""
    p.add(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rx)}" ry="{f(ry)}" fill="none" '
          f'stroke="{colour}" stroke-width="{f(width)}" />')
    p.pts += [(x + (rx + width / 2) * math.cos(t), y + (ry + width / 2) * math.sin(t))
              for t in (2 * math.pi * k / 24 for k in range(24))]


def faint(p, d, colour, width, opacity):
    p.add(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{f(width)}" '
          f'stroke-linecap="round" stroke-linejoin="round" stroke-opacity="{f(opacity)}" />')


def placed(p, cx, cy, rot, draw):
    """Draws `draw` in a frame of its own, its middle at (0, 0) and its
    length along x, then sets that frame's middle at (cx, cy), turned `rot`
    degrees; the hull points are turned with it."""
    q = Pile()
    draw(q)
    p.add(f'<g transform="translate({f(cx)} {f(cy)}) rotate({f(rot)})">')
    for el in q.els:
        p.add("\t" + el)
    p.add("</g>")
    a = math.radians(rot)
    c, s = math.cos(a), math.sin(a)
    p.pts += [(cx + x * c - y * s, cy + x * s + y * c) for x, y in q.pts]


def widen(p, dx, dy):
    """Pushes the outline out by `dx` either side and `dy` above and below,
    so a thin thing's region is big enough for a finger."""
    p.pts += [(x + a, y + b) for x, y in list(p.pts) for a, b in ((-dx, 0), (dx, 0), (0, -dy), (0, dy))]


# ── on the back wall ──

def world_map(p):
    # hung from a nail on a string, a rod along its top and its foot
    p.path("M92 146L226 108L360 146", stroke=WOOD_DARK, width=3, pts=[(226, 104)])
    p.circle(226, 108, 5, "#6f5238")
    rect(p, 92, 148, 268, 180, "#a9d6ea")
    grid = "".join(f"M{x} 150V326" for x in (137, 182, 226, 271, 316))
    grid += "".join(f"M94 {y}H358" for y in (194, 239, 284))
    faint(p, grid, WHITE, 2, 0.45)
    for pts, colour in (
        # the Americas
        ([(112, 178), (150, 166), (196, 170), (206, 186), (186, 204), (178, 224), (162, 236),
          (152, 250), (142, 236), (128, 214), (114, 196)], "#8cc084"),
        ([(162, 256), (184, 252), (200, 266), (194, 290), (180, 312), (170, 316), (166, 292),
          (158, 272)], "#8cc084"),
        # Europe and Africa
        ([(236, 176), (256, 168), (268, 178), (260, 192), (242, 196), (232, 186)], "#a7cf7c"),
        ([(234, 206), (262, 200), (282, 214), (288, 236), (274, 262), (264, 292), (252, 294),
          (244, 266), (232, 242), (226, 220)], "#e0c27a"),
        # Asia and Australia
        ([(272, 174), (312, 160), (346, 170), (352, 192), (336, 210), (322, 232), (302, 236),
          (286, 222), (274, 198)], "#a7cf7c"),
        ([(312, 274), (334, 266), (348, 278), (342, 296), (320, 300), (308, 290)], "#e0a86c"),
    ):
        p.poly(pts, colour, hull=False)
    rect(p, 84, 142, 284, 10, "#6f5238", rx=5)
    rect(p, 84, 324, 284, 10, "#6f5238", rx=5)


def clock(p):
    cx, cy = 770, 66
    p.circle(cx, cy, 46, "#c94f3d")
    p.circle(cx, cy, 38, WHITE, hull=False)
    ticks = []
    for k in range(12):
        a = math.radians(30 * k)
        r0 = 28 if k % 3 == 0 else 31
        ticks.append(((cx + r0 * math.sin(a), cy - r0 * math.cos(a)),
                      (cx + 35 * math.sin(a), cy - 35 * math.cos(a))))
    p.lines(ticks, INK, 3)
    # a quarter past ten
    for deg, r, wd in ((307, 18, 6), (90, 28, 4)):
        a = math.radians(deg)
        p.path(f"M{cx} {cy}L{f(cx + r * math.sin(a))} {f(cy - r * math.cos(a))}", stroke=INK, width=wd)
    p.path(f"M{cx} {cy + 8}L{cx - 4} {cy - 30}", stroke="#c94f3d", width=2)
    p.circle(cx, cy, 4, INK, hull=False)


def blackboard(p):
    rect(p, 430, 124, 680, 254, "#a8743f", rx=6)
    rect(p, 446, 140, 648, 222, "#2f5d4a", hull=False)
    # the smudges of what was rubbed out, and what is drawn on it now
    for x, y, rx, ry in ((560, 190, 70, 26), (900, 300, 90, 24), (1010, 190, 50, 30)):
        p.ellipse(x, y, rx, ry, "#386a55", hull=False)
    chalk_marks = ("M500 316L566 200L632 316Z"
                   "M722 258A56 56 0 1 0 834 258A56 56 0 1 0 722 258Z"
                   "M880 204H984V308H880Z"
                   "M484 344Q520 330 556 344T628 344T700 344")
    faint(p, chalk_marks, "#eef3ee", 5, 0.9)
    star = [(1034 + r * math.sin(math.radians(144 * k)), 214 - r * math.cos(math.radians(144 * k)))
            for k, r in enumerate([30] * 6)]
    faint(p, "M" + "L".join(f"{f(x)} {f(y)}" for x, y in star), "#eef3ee", 5, 0.9)
    # the ledge for the chalk along its foot
    p.poly([(424, 368), (1116, 368), (1124, 380), (416, 380)], "#c4904f")
    rect(p, 416, 380, 708, 12, WOOD_DARK)


def chalk(p):
    # a few sticks lying together on the ledge, at its left end
    def stick(ln, colour, shade):
        def draw(q):
            rect(q, -ln / 2, -5, ln, 10, colour, rx=4)
            rect(q, -ln / 2 + 2, 1, ln - 4, 4, shade, rx=2, hull=False)
        return draw

    for cx, cy, ln, rot, colour, shade in ((494, 373, 36, -5, WHITE, "#dcdad2"),
                                           (532, 371, 28, 7, "#f6e27a", "#e2cc5e"),
                                           (568, 374, 34, -3, WHITE, "#dcdad2"),
                                           (601, 372, 22, 10, "#f4b6c2", "#e09eac")):
        placed(p, cx, cy, rot, stick(ln, colour, shade))
    widen(p, 6, 20)


def teachers_desk(p):
    p.ellipse(1315, 558, 176, 9, SHADOW, hull=False)
    rect(p, 1158, 530, 18, 26, "#6f4529")
    rect(p, 1454, 530, 18, 26, "#6f4529")
    rect(p, 1156, 430, 318, 104, "#8a5a3b")
    rect(p, 1172, 446, 160, 74, "#7f5235", rx=3, hull=False)
    # its drawers, on the right
    for y in (442, 490):
        rect(p, 1346, y, 116, 40, "#9c6a48", rx=3, hull=False)
        rect(p, 1388, y + 17, 32, 6, "#e0b050", rx=3, hull=False)
    # its top, seen a little from above
    p.poly([(1160, 404), (1470, 404), (1486, 420), (1144, 420)], "#b07a4a")
    rect(p, 1144, 418, 342, 14, "#7a4e30", rx=2)


def globe(p):
    cx, cy, r = 1236, 336, 44
    rect(p, 1231, 384, 10, 22, "#6f5238")
    p.ellipse(cx, 406, 34, 8, "#6f5238")
    p.ellipse(cx, 404, 26, 4, "#8a6a4a", hull=False)
    p.circle(cx, cy, r, "#7fc0e0")
    for pts in ([(1210, 310), (1228, 300), (1244, 308), (1240, 324), (1226, 336), (1214, 330)],
                [(1226, 344), (1240, 342), (1246, 360), (1236, 374), (1228, 362)],
                [(1252, 316), (1268, 322), (1272, 342), (1260, 352), (1252, 336)]):
        p.poly(pts, "#7fb46a", hull=False)
    p.ellipse(1214, 312, 9, 5, "#d6eef8", rot=-40, hull=False)
    p.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#5aa5c8" stroke-width="3" />')
    # the half ring it turns in, tilted, pinned top and bottom
    t0, t1, rr = math.radians(-112), math.radians(68), 52
    a = (cx + rr * math.cos(t0), cy + rr * math.sin(t0))
    b = (cx + rr * math.cos(t1), cy + rr * math.sin(t1))
    arc_pts = [(cx + rr * math.cos(t), cy + rr * math.sin(t))
               for t in (t0 + (t1 - t0) * k / 16 for k in range(17))]
    p.path(f"M{f(a[0])} {f(a[1])}A{rr} {rr} 0 0 1 {f(b[0])} {f(b[1])}", stroke="#c9a24a", width=6,
           pts=[(x + dx, y + dy) for x, y in arc_pts for dx, dy in ((-3, -3), (3, 3))])
    p.circle(a[0], a[1], 5, "#a8843a")
    p.circle(b[0], b[1], 5, "#a8843a")
    p.path(f"M{f(b[0])} {f(b[1])}L{cx} 386", stroke="#6f5238", width=6)


# ── the row of pupils' desks across the middle ──

def pupils_desk(p, cx):
    t = ROW
    p.ellipse(cx, t + 140, 152, 8, SHADOW, hull=False)
    rect(p, cx - 144, t + 24, 10, 116, METAL)
    rect(p, cx + 134, t + 24, 10, 116, METAL)
    rect(p, cx - 136, t + 24, 272, 30, METAL_DARK)
    p.poly([(cx - 146, t), (cx + 146, t), (cx + 154, t + 16), (cx - 154, t + 16)], DESK_TOP)
    rect(p, cx - 154, t + 16, 308, 10, DESK_EDGE)


def pupils_chair(p, cx):
    t = ROW
    p.ellipse(cx, t + 178, 82, 6, SHADOW, hull=False)
    # the front legs, further off, the seat, then the back's posts and the back
    rect(p, cx - 52, t + 112, 7, 50, METAL_DARK)
    rect(p, cx + 45, t + 112, 7, 50, METAL_DARK)
    p.poly([(cx - 70, t + 98), (cx + 70, t + 98), (cx + 76, t + 114), (cx - 76, t + 114)], CHAIR_LIGHT)
    rect(p, cx - 76, t + 114, 152, 8, CHAIR_DARK)
    rect(p, cx - 66, t + 52, 9, 126, METAL)
    rect(p, cx + 57, t + 52, 9, 126, METAL)
    rect(p, cx - 74, t + 50, 148, 44, CHAIR, rx=10)
    rect(p, cx - 64, t + 80, 128, 6, CHAIR_DARK, rx=3, hull=False)


# ── the pupil's own desk, in front, and what is on it ──

DESK = [(140, 730), (1250, 730), (1320, 1008), (60, 1008)]


def own_desk(p):
    p.poly(DESK, DESK_TOP)
    p.poly([(60, 1008), (1320, 1008), (1320, 1024), (60, 1024)], DESK_EDGE)
    p.path("M150 742H1240", stroke="#f1d3a6", width=4)
    faint(p, "M160 870Q520 858 860 872T1290 866M110 958Q460 944 820 958T1310 952", "#dcb57c", 3, 1)


def pencil_case(q):
    rect(q, -96, -26, 200, 60, DESK_SHADOW, rx=26, hull=False)
    rect(q, -100, -30, 200, 60, "#7d5ba6", rx=26)
    rect(q, -96, 4, 192, 22, "#6d4f94", rx=12, hull=False)
    q.path("M-84 -14H84", stroke="#5e4485", width=4)
    q.path("M-84 -14H84", stroke="#c9b8de", width=1.5)
    rect(q, 58, -20, 22, 9, "#d9d6cc", rx=3, hull=False)
    q.circle(80, -15, 4, "#d9d6cc", hull=False)


def book(q):
    rect(q, -94, -58, 196, 126, DESK_SHADOW, rx=4, hull=False)
    rect(q, -94, -60, 192, 124, "#f4efe4", rx=3)
    q.path("M-90 58H94M-90 52H94", stroke="#ddd5c4", width=2)
    rect(q, -98, -64, 190, 120, "#c94f3d", rx=4)
    rect(q, -98, -64, 22, 120, "#a63e30", rx=4, hull=False)
    rect(q, -36, -36, 96, 46, "#f3e3c3", rx=5, hull=False)
    q.circle(12, -13, 12, "#e0a84a", hull=False)


def ruler(q):
    rect(q, -140, -17, 280, 34, "#f0d277", rx=3)
    rect(q, -140, 11, 280, 6, "#d4ab45", rx=2, hull=False)
    ticks = "".join(f"M{x} -17V{-1 if (x + 130) % 50 == 0 else -9}" for x in range(-130, 131, 10))
    q.path(ticks, stroke="#6b5030", width=2)
    q.circle(-128, 2, 4, "#d4ab45", hull=False)


def notebook(q):
    rect(q, -146, -82, 300, 172, DESK_SHADOW, rx=6, hull=False)
    rect(q, -150, -86, 300, 172, "#5b8db8", rx=6)
    rect(q, -144, -80, 141, 160, "#fbfaf5", rx=2, hull=False)
    rect(q, 3, -80, 141, 160, "#fbfaf5", rx=2, hull=False)
    rect(q, -10, -80, 20, 160, "#ebe8df", hull=False)
    rules = "".join(f"M-136 {y}H-14M14 {y}H136" for y in range(-52, 76, 14))
    q.path(rules, stroke="#b9d3ea", width=2)
    q.path("M-122 -80V80M28 -80V80", stroke="#efb1b1", width=2)
    # a few lines of the pupil's writing, as squiggles, on the left page
    faint(q, "M-112 -46Q-104 -54 -96 -46T-80 -46T-64 -46T-48 -46T-32 -46"
             "M-112 -18Q-104 -26 -96 -18T-80 -18T-64 -18T-48 -18"
             "M-112 10Q-104 2 -96 10T-80 10T-64 10T-48 10T-32 10T-16 10", "#5f6b73", 2.5, 0.8)
    # its spiral down the middle
    for y in range(-74, 80, 13):
        q.ellipse(0, y, 7, 3.5, "#6d7880", hull=False)


def crayons(q):
    for dy, dx, colour, dark in ((-17, -6, "#d8323a", "#a8232a"), (0, 6, "#3a78c2", "#2a5a96"),
                                 (17, -2, "#4f9a4a", "#3a7a36")):
        rect(q, dx - 50, dy - 7, 84, 14, colour, rx=2)
        rect(q, dx - 30, dy - 7, 44, 14, dark, hull=False)
        q.path(f"M{dx - 26} {dy - 7}V{dy + 7}M{dx + 10} {dy - 7}V{dy + 7}", stroke=colour, width=2)
        q.poly([(dx + 34, dy - 6), (dx + 47, dy - 2), (dx + 50, dy), (dx + 47, dy + 2), (dx + 34, dy + 6)],
               colour)


def calculator(q):
    rect(q, -48, -66, 104, 140, DESK_SHADOW, rx=10, hull=False)
    rect(q, -52, -70, 104, 140, "#4a5560", rx=10)
    rect(q, -40, -58, 80, 30, "#cfe0c8", rx=4, hull=False)
    rect(q, -40, -58, 80, 6, "#bcd0b4", rx=3, hull=False)
    for r in range(4):
        for c in range(4):
            colour = "#e9a23b" if c == 3 else "#d9dee2"
            rect(q, -40 + 21 * c, -16 + 21 * r, 17, 14, colour, rx=3, hull=False)


def pencil(q):
    rect(q, -84, -7, 154, 14, "#f2c230")
    rect(q, -84, -7, 154, 4, "#f7d96a", hull=False)
    rect(q, -84, 3, 154, 4, "#d9a520", hull=False)
    rect(q, -94, -7, 11, 14, "#b8b0a2")
    q.path("M-90 -7V7M-87 -7V7", stroke="#9a9286", width=1.5)
    rect(q, -102, -7, 10, 14, "#f2a7b0", rx=3)
    q.poly([(70, -7), (88, -2), (88, 2), (70, 7)], "#cf9a5e")
    q.poly([(84, -3), (96, 0), (84, 3)], "#3a3a3a")


def pen(q):
    rect(q, -86, -7, 14, 14, "#2b3f52", rx=4)
    rect(q, -78, -8, 116, 16, "#3d5a73", rx=6)
    rect(q, 30, -7, 30, 14, "#2b3f52", hull=False)
    q.poly([(58, -7), (78, -2), (78, 2), (58, 7)], "#2b3f52")
    q.poly([(77, -2), (88, 0), (77, 2)], "#b8b0a2")
    rect(q, -78, -12, 58, 5, "#b8b0a2", rx=2)
    rect(q, -70, -4, 70, 3, "#5b7a94", rx=1.5, hull=False)


def eraser(q):
    rect(q, -36, -21, 72, 42, DESK_SHADOW, rx=8, hull=False)
    rect(q, -38, -22, 72, 42, "#f2a7b0", rx=8)
    rect(q, -2, -23, 30, 44, "#5b8db8")
    rect(q, 8, -23, 6, 44, WHITE, hull=False)


def sharpener(q):
    rect(q, -24, -27, 54, 60, DESK_SHADOW, rx=7, hull=False)
    rect(q, -28, -30, 56, 60, "#6fb07f", rx=7)
    rect(q, -28, -30, 56, 11, "#86c294", rx=6, hull=False)
    q.circle(0, -2, 14, "#3f6f4a", hull=False)
    q.circle(0, -2, 8, "#2f3a44", hull=False)
    rect(q, -19, 15, 38, 8, "#b8c2c8", rx=2, hull=False)
    q.circle(-12, 19, 2, "#76818a", hull=False)


def scissors(q):
    # the handles' two rings behind, the blades open ahead, crossing at the
    # pivot
    ring(q, -50, -15, 18, 11, "#e9a23b", 8)
    ring(q, -50, 17, 18, 11, "#e9a23b", 8)
    q.poly([(-34, -10), (-6, -4), (0, 3), (-30, -1)], "#e9a23b")
    q.poly([(-34, 13), (-6, 5), (0, -2), (-30, 5)], "#e9a23b")
    q.poly([(-8, -3), (86, 12), (92, 17), (86, 21), (-4, 10)], STEEL_DARK)
    q.poly([(-8, 7), (82, -26), (92, -25), (88, -19), (4, 9)], STEEL)
    q.path("M4 2L80 -23", stroke="#d6dde1", width=2)
    q.circle(0, 2, 4, "#5f6b73", hull=False)


def stapler(q):
    rect(q, -71, 13, 148, 14, DESK_SHADOW, rx=6, hull=False)
    rect(q, -75, 10, 150, 14, INK, rx=6)
    rect(q, -58, 2, 118, 9, "#b8c2c8", rx=2)
    q.path("M-74 6Q-74 -22 -44 -22H62Q76 -22 76 -8V2Q76 8 68 8H-66Q-74 8 -74 6Z", fill="#3f8f86",
           pts=[(-74, -22), (76, -22), (76, 8), (-74, 8)])
    q.path("M-62 -12Q-60 -16 -44 -16H60", stroke="#62b0a6", width=3)
    q.circle(-62, 10, 7, "#5f6b73", hull=False)
    rect(q, 52, 22, 20, 4, "#b8c2c8", hull=False)


def paintbrush(q):
    q.poly([(-104, -4), (30, -7), (30, 7), (-104, 4)], "#b5653a")
    q.circle(-104, 0, 4, "#b5653a")
    rect(q, 28, -8, 30, 16, "#b8c2c8", rx=2)
    q.path("M36 -8V8M44 -8V8", stroke=STEEL_DARK, width=2)
    q.path("M58 -8Q86 -11 106 0Q86 11 58 8Z", fill="#6b4430",
           pts=[(58, -9), (86, -10), (106, 0), (86, 10), (58, 9)])
    q.path("M88 -6Q100 -4 106 0Q100 4 88 6Q84 0 88 -6Z", fill="#3a78c2")


def backpack(p):
    p.ellipse(1428, 1010, 96, 12, SHADOW, hull=False)
    line(p, quad((1402, 792), (1426, 742), (1450, 792)), "#7a3f22", 9)
    outline = [(1352, 1006)] + quad((1352, 836), (1352, 780), (1426, 780)) + \
        quad((1426, 780), (1500, 780), (1500, 836)) + [(1500, 1006)]
    p.path("M1352 1006V836Q1352 780 1426 780Q1500 780 1500 836V1006Z", fill="#e9894a", pts=outline)
    p.path("M1478 846Q1490 848 1490 870V996H1500V836Q1500 806 1478 846Z", fill="#d6743a")
    # its lid, buckled over the front
    p.path("M1352 866Q1426 846 1500 866V836Q1500 780 1426 780Q1352 780 1352 836Z", fill="#d6743a")
    p.path("M1366 828Q1426 800 1486 828", stroke="#b85d2c", width=4)
    rect(p, 1376, 892, 100, 94, "#f2a65e", rx=16, hull=False)
    p.path("M1388 912H1464", stroke="#c0662f", width=4)
    rect(p, 1450, 906, 8, 18, "#7a3f22", rx=2, hull=False)
    for x in (1394, 1446):
        rect(p, x, 852, 12, 52, "#7a3f22", rx=3, hull=False)
        rect(p, x - 3, 884, 18, 12, "#e0b050", rx=3, hull=False)
    rect(p, 1352, 990, 148, 18, "#c0662f", rx=6)


def on_desk(cx, cy, rot, draw, wide=None):
    def go(p):
        placed(p, cx, cy, rot, draw)
        if wide:
            widen(p, *wide)
    return go


# back to front, which is also the order of the regions
THINGS = [
    ("map", world_map, "a map of the world, hung on the wall"),
    ("clock", clock, "the clock over the blackboard, at a quarter past ten"),
    ("blackboard", blackboard, "the blackboard, shapes drawn on it in chalk, a ledge along its foot"),
    ("chalk", chalk, "sticks of chalk on the ledge"),
    ("teachers-desk", teachers_desk, "the teacher's desk, its drawers on the right"),
    ("globe", globe, "a globe on the teacher's desk"),
] + [
    row for cx in ROW_DESKS for row in (
        ("desk", lambda p, cx=cx: pupils_desk(p, cx), "a pupil's desk, in the row ahead"),
        ("chair", lambda p, cx=cx: pupils_chair(p, cx), "its chair, its back to us"),
    )
] + [
    ("desk", own_desk, "the pupil's own desk, in front, seen from above"),
    ("pencil-case", on_desk(268, 786, -5, pencil_case), "a pencil case, zipped shut"),
    ("book", on_desk(258, 916, 4, book), "a book, shut"),
    ("ruler", on_desk(560, 770, 4, ruler, (0, 6)), "a ruler, at a slant"),
    ("notebook", on_desk(548, 906, -2, notebook), "a notebook, open, some writing in it"),
    ("crayon", on_desk(778, 777, -10, crayons, (0, 4)), "three crayons, red, blue and green"),
    ("calculator", on_desk(770, 908, 6, calculator), "a calculator"),
    ("pencil", on_desk(944, 778, -12, pencil, (0, 6)), "a pencil, sharpened"),
    ("pen", on_desk(938, 846, 12, pen, (0, 6)), "a pen, its cap on its end"),
    ("eraser", on_desk(892, 936, -8, eraser), "an eraser in its sleeve"),
    ("pencil-sharpener", on_desk(985, 936, 4, sharpener), "a pencil sharpener"),
    ("scissors", on_desk(1114, 792, -12, scissors), "a pair of scissors, open"),
    ("stapler", on_desk(1116, 904, 4, stapler), "a stapler"),
    ("paintbrush", on_desk(1222, 880, -82, paintbrush, (6, 0)), "a paintbrush, along the desk's right side"),
    ("backpack", backpack, "the pupil's backpack, on the floor beside the desk"),
]


def main():
    svg_out = ROOT / f"public/scenes/{SCENE}/basic.svg"
    scene_file = ROOT / f"scenes/{SCENE}.json"
    svg_out.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    w = lines.append
    w('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1536 1024" width="1536" height="1024">')
    w(svg_comment("Ruya's classroom, drawn by art/classroom/basic.py: change the script and "
                  "run it again, rather than this file."))
    w("")
    w(svg_comment("the wall, its rail and lower part, the skirting and the floor, its "
                  "tiles running away from us"))
    w(f'\t<rect width="1536" height="1024" fill="{WALL}" />')
    w(f'\t<rect y="432" width="1536" height="58" fill="{WALL_LOW}" />')
    w(f'\t<rect y="426" width="1536" height="8" fill="{RAIL}" />')
    w(f'\t<rect y="490" width="1536" height="534" fill="{FLOOR}" />')
    vx, vy = 768, 120
    fan = "".join(f"M{f(vx + k * 150)} 496L{f(vx + k * 150 * (1024 - vy) / (496 - vy))} 1024"
                  for k in range(-9, 10))
    rows = "".join(f"M0 {y}H1536" for y in (532, 590, 672, 790, 960))
    w(f'\t<path d="{fan}{rows}" stroke="{FLOOR_LINE}" stroke-width="3" />')
    w(f'\t<rect y="484" width="1536" height="12" fill="{RAIL}" />')

    regions = []
    for thing, draw, comment in THINGS:
        p = Pile()
        draw(p)
        w("")
        w(svg_comment(comment))
        for el in p.els:
            w("\t" + el)
        ring_ = simplify(hull(p.pts))
        d = "M" + "L".join(f"{x} {y}" for x, y in ring_) + "Z"
        regions.append({"thing": thing, "d": d})
    w("</svg>")
    svg_out.write_text("\n".join(lines) + "\n")

    # the basic style's regions, in the scene file's own layout, one a line
    text = scene_file.read_text()
    block = re.compile(r'("basic": \{\n\t\t\t"picture": [^\n]*\n\t\t\t"regions": \[\n)(.*?)(\t\t\t\])', re.S)
    if not block.search(text):
        sys.exit(f"no basic regions in {scene_file}")
    rows = ",\n".join(f'\t\t\t\t{{ "thing": "{r["thing"]}", "d": "{r["d"]}" }}' for r in regions)
    scene_file.write_text(block.sub(lambda m: m.group(1) + rows + "\n" + m.group(3), text, count=1))
    print(f"{svg_out.relative_to(ROOT)}: {svg_out.stat().st_size} bytes; {len(regions)} regions in "
          f"{scene_file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
