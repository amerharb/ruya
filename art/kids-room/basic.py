#!/usr/bin/env python3
"""Ruya's kids' room, drawn: writes public/scenes/kids-room/basic.svg and the
basic style's regions in scenes/kids-room.json.

A child's bedroom. On the left the wardrobe, both its doors open: a dress
and a shirt hang inside on hangers, and beside them on the rail one hanger
hangs empty. In the middle the bed, side on, its headboard to the left: a
pillow at its head, the blanket over it, a teddy bear sitting on the
blanket and a pair of pajamas folded at its foot; the nightstand stands by
its head, an alarm clock on it; above the bed a row of pegs on the wall,
a jacket, a hat and a scarf hanging from them. On the right the dresser,
a doll sitting on top. On the floor, left to right, a pair of shoes, a
pair of socks, a pair of slippers by the bed, a ball, a toy car and three
building blocks, one stacked on the other two. Nothing else in the room
would want a name, so no window and no lamp: the wall is papered in dots
above a rail, and plain below it.

Each thing's region is the convex hull of its shapes; the thin ones, the
empty hanger and the scarf, are widened so a finger finds them. Each of a
pair, the shoes, the socks and the slippers, has its own region, and so
has each block. The things are drawn back to front, and their regions are
in the same order, so where a nearer thing stands over one behind it, the
teddy on the bed or the clock on the nightstand, a tap there is the nearer
one's.

Run it from anywhere, `python3 art/kids-room/basic.py`, after changing a
thing or where it stands; it needs nothing beyond Python. The shapes and
the hull are tools/stand.py's. The thumbnail is made from the picture
afterwards, as the README says.
"""
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from stand import Pile, f, hull, simplify, svg_comment  # noqa: E402

SCENE = "kids-room"

INK = "#2f3a44"
WHITE = "#fbf8f2"
WOOD_DARK, WOOD, WOOD_LIGHT = "#8a5a3b", "#b98250", "#d9a66b"
BED_DARK, BED, BED_LIGHT = "#7d5236", "#9a6a44", "#b58258"
# the nightstand and the dresser, painted the same soft yellow
PAINT_DARK, PAINT, PAINT_LIGHT = "#dcb75f", "#f2d58a", "#f8e3a8"
KNOB = "#a8743f"
METAL = "#9aa3aa"
HANGER = "#ecd3a4"
SKIN, CHEEK = "#f6d2b8", "#ef9f9a"
FLOOR_SHADOW = "#c9a276"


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
    p.add(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{f(width)}" '
          f'stroke-linecap="round" stroke-linejoin="round" />')
    if hull:
        p.pts += edge


def dome(p, x0, x1, base, height, fill, hull=True):
    """Half an ellipse standing on the line y = `base`, from x0 to x1."""
    rx, cx = (x1 - x0) / 2, (x0 + x1) / 2
    p.path(f"M{f(x0)} {f(base)}A{f(rx)} {f(height)} 0 0 1 {f(x1)} {f(base)}Z", fill=fill,
           pts=[(cx + rx * math.cos(t), base - height * math.sin(t))
                for t in (math.pi * k / 16 for k in range(17))] if hull else None)


def shadow(p, cx, cy, rx, ry):
    p.ellipse(cx, cy, rx, ry, FLOOR_SHADOW, hull=False)


def widen(p, by):
    """Every hull point again `by` further out each way, for a thin thing."""
    p.pts += [(x + dx, y + dy) for x, y in list(p.pts)
              for dx, dy in ((-by, 0), (by, 0), (0, -by), (0, by))]


# ── the wardrobe and what hangs in it ──

RAIL_Y = 188


def wardrobe(p):
    rect(p, 74, 756, 22, 26, WOOD_DARK)
    rect(p, 404, 756, 22, 26, WOOD_DARK)
    rect(p, 50, 124, 400, 640, WOOD)
    # inside: its back in shadow, the rail, and a drawer along the bottom
    rect(p, 68, 142, 364, 500, "#6f4b30", hull=False)
    rect(p, 68, 142, 364, 20, "#5e3f28", hull=False)
    rect(p, 68, 142, 18, 500, "#5e3f28", hull=False)
    rect(p, 68, RAIL_Y - 4, 364, 8, METAL, rx=4, hull=False)
    rect(p, 68, 654, 364, 92, WOOD_LIGHT, hull=False)
    rect(p, 68, 642, 364, 12, "#a8743f", hull=False)
    rect(p, 214, 694, 72, 12, WOOD_DARK, rx=6, hull=False)
    rect(p, 40, 106, 420, 22, WOOD_DARK, rx=4)
    # the doors, swung open towards us, their insides showing
    for hinge, edge, inset_h, inset_e in ((50, 8, 42, 16), (450, 492, 458, 484)):
        p.poly([(hinge, 128), (edge, 112), (edge, 782), (hinge, 762)], WOOD_LIGHT)
        p.poly([(inset_h, 150), (inset_e, 140), (inset_e, 754), (inset_h, 740)], "#e6b77c",
               hull=False)
        p.path(f"M{hinge} 128V762", stroke="#c4904f", width=4)


def hanger(p, cx, colour=HANGER):
    """A hanger on the rail: its hook over the rail, its arms below."""
    top = RAIL_Y + 26
    line(p, [(cx, top), (cx - 46, top + 32), (cx + 46, top + 32), (cx, top)], colour, 7)
    line(p, [(cx, top), (cx, RAIL_Y + 6)], METAL, 4)
    p.path(f"M{cx} {RAIL_Y + 6}Q{cx} {RAIL_Y - 10} {cx + 8} {RAIL_Y - 10}"
           f"Q{cx + 16} {RAIL_Y - 10} {cx + 16} {RAIL_Y}", stroke=METAL, width=4,
           pts=[(cx - 2, RAIL_Y - 12), (cx + 18, RAIL_Y - 12)])


def empty_hanger(p):
    hanger(p, 384)
    widen(p, 6)


def dress(p):
    cx = 130
    hanger(p, cx)
    pink, dark = "#e889a8", "#d46f91"
    p.poly([(cx - 16, 226), (cx - 46, 246), (cx - 58, 276), (cx - 40, 284), (cx - 30, 344),
            (cx - 60, 500), (cx + 60, 500), (cx + 30, 344), (cx + 40, 284), (cx + 58, 276),
            (cx + 46, 246), (cx + 16, 226), (cx, 236)], pink)
    # the white collar, the sash and the hem's band
    p.poly([(cx - 17, 226), (cx, 237), (cx + 17, 226), (cx + 22, 238), (cx, 252), (cx - 22, 238)],
           WHITE, hull=False)
    rect(p, cx - 32, 336, 64, 14, WHITE, rx=4, hull=False)
    p.poly([(cx - 58, 482), (cx + 58, 482), (cx + 60, 500), (cx - 60, 500)], dark, hull=False)
    for dx, dy in ((-30, 390), (8, 380), (34, 420), (-18, 440), (14, 456), (-40, 466), (40, 466)):
        p.circle(cx + dx, dy, 5, WHITE, hull=False)


def shirt(p):
    cx = 258
    hanger(p, cx)
    blue, dark = "#8cc0e0", "#72aad0"
    # the sleeves hang behind the body
    for s in (-1, 1):
        p.poly([(cx + s * 44, 246), (cx + s * 62, 262), (cx + s * 64, 392), (cx + s * 44, 394),
                (cx + s * 42, 290)], dark)
        rect(p, cx + (s * 64 if s < 0 else 44), 378, 20, 16, "#5f98c0", rx=3, hull=False)
    p.poly([(cx - 16, 226), (cx - 46, 246), (cx - 46, 404), (cx - 20, 412), (cx, 406),
            (cx + 20, 412), (cx + 46, 404), (cx + 46, 246), (cx + 16, 226)], blue)
    # the collar's two points, the placket and its buttons, a pocket
    p.poly([(cx - 18, 224), (cx, 240), (cx - 6, 256), (cx - 26, 240)], WHITE, hull=False)
    p.poly([(cx + 18, 224), (cx, 240), (cx + 6, 256), (cx + 26, 240)], WHITE, hull=False)
    p.path(f"M{cx} 244V406", stroke=dark, width=3)
    for by in (270, 304, 338, 372):
        p.circle(cx + 6, by, 3.5, WHITE, hull=False)
    rect(p, cx - 36, 282, 24, 26, dark, rx=3, hull=False)


# ── the pegs on the wall and what hangs on them ──

PEG_Y = 212


def jacket(p):
    cx = 836
    red, dark, light = "#cf4e3e", "#b23e30", "#e06b5a"
    for s in (-1, 1):
        p.poly([(cx + s * 46, 250), (cx + s * 66, 258), (cx + s * 78, 420), (cx + s * 52, 426),
                (cx + s * 46, 298)], dark)
        p.poly([(cx + s * 77, 404), (cx + s * 78, 420), (cx + s * 52, 426), (cx + s * 51, 410)],
               "#8f3126", hull=False)
    p.poly([(cx - 20, 222), (cx - 50, 246), (cx - 50, 440), (cx + 50, 440), (cx + 50, 246),
            (cx + 20, 222)], red)
    rect(p, cx - 50, 426, 100, 14, dark, hull=False)
    # the collar turned up round the loop it hangs by, the zip, two pockets
    p.poly([(cx - 22, 216), (cx, 236), (cx - 8, 262), (cx - 30, 236)], light, hull=False)
    p.poly([(cx + 22, 216), (cx, 236), (cx + 8, 262), (cx + 30, 236)], light, hull=False)
    p.path(f"M{cx} 238V426", stroke="#7d2a20", width=3)
    rect(p, cx - 4, 262, 8, 16, "#e0b050", rx=2, hull=False)
    p.path(f"M{cx - 42} 360L{cx - 16} 352M{cx + 42} 360L{cx + 16} 352", stroke="#7d2a20", width=4)


def hat(p):
    cx = 1000
    straw, dark, band = "#e7c66a", "#d4ad4c", "#cf4e3e"
    p.path(f"M{cx - 38} 262L{cx - 32} 214Q{cx} 196 {cx + 32} 214L{cx + 38} 262Z", fill=straw,
           pts=[(cx - 38, 262), (cx - 32, 214), (cx, 205), (cx + 32, 214), (cx + 38, 262)])
    p.path(f"M{cx - 30} 224Q{cx} 212 {cx + 30} 224", stroke=dark, width=3)
    rect(p, cx - 36, 242, 72, 14, band, hull=False)
    p.ellipse(cx, 264, 68, 13, straw)
    p.ellipse(cx, 262, 40, 5, dark, hull=False)


def scarf(p):
    cx = 1124
    blue, cream = "#4f86c6", "#f4f1ea"
    # two ends hanging either side of the peg, the left one longer
    tails = (((cx - 28, 226), (cx - 2, 226), (cx - 4, 424), (cx - 30, 424)),
             ((cx + 2, 226), (cx + 28, 226), (cx + 30, 384), (cx + 4, 384)))
    for (a, b, c, d), shade in zip(tails, ("#4379b8", blue)):
        p.poly([a, b, c, d], shade)
        for y in range(256, int(c[1]) - 10, 40):
            k0 = (y - a[1]) / (d[1] - a[1])
            k1 = (y + 14 - a[1]) / (d[1] - a[1])
            x0, x1 = a[0] + (d[0] - a[0]) * k0, b[0] + (c[0] - b[0]) * k0
            x0b, x1b = a[0] + (d[0] - a[0]) * k1, b[0] + (c[0] - b[0]) * k1
            p.poly([(x0, y), (x1, y), (x1b, y + 14), (x0b, y + 14)], cream, hull=False)
        fringe = "".join(f"M{f(d[0] + 4 + 6 * k)} {f(d[1])}V{f(d[1] + 12)}" for k in range(4))
        p.path(fringe, stroke=shade, width=3, pts=[(d[0], d[1] + 14), (c[0], c[1] + 14)])
    # the fold over the peg
    rect(p, cx - 30, 202, 60, 30, blue, rx=14)
    p.path(f"M{cx - 22} 214Q{cx} 206 {cx + 22} 214", stroke="#3d6fa8", width=3)
    widen(p, 10)


def pegs(lines):
    """The rail the pegs are on; no thing of its own, so drawn with the wall."""
    lines.append(svg_comment("a rail of pegs on the wall above the bed"))
    lines.append(f'\t<rect x="760" y="{PEG_Y - 20}" width="420" height="20" rx="4" fill="{WOOD}" />')
    lines.append(f'\t<rect x="760" y="{PEG_Y - 4}" width="420" height="4" fill="{WOOD_DARK}" />')
    for x in (836, 1000, 1124):
        lines.append(f'\t<circle cx="{x}" cy="{PEG_Y - 8}" r="9" fill="{WOOD_DARK}" />')


# ── the nightstand and the bed ──

def nightstand(p):
    rect(p, 528, 766, 14, 26, KNOB)
    rect(p, 638, 766, 14, 26, KNOB)
    rect(p, 520, 612, 140, 158, PAINT)
    rect(p, 534, 628, 112, 54, PAINT_LIGHT, rx=3, hull=False)
    p.circle(590, 655, 6, KNOB, hull=False)
    rect(p, 534, 696, 112, 60, PAINT_DARK, rx=3, hull=False)
    rect(p, 534, 696, 112, 10, "#c9a24a", hull=False)
    rect(p, 510, 600, 160, 16, PAINT_DARK, rx=3)


def alarm_clock(p):
    cx, cy = 590, 548
    red, dark = "#d8423a", "#b2342d"
    line(p, [(cx - 22, 580), (cx - 32, 598)], INK, 7)
    line(p, [(cx + 22, 580), (cx + 32, 598)], INK, 7)
    # the two bells, and the hammer between them
    line(p, [(cx, 506), (cx, 490)], INK, 4)
    rect(p, cx - 9, 484, 18, 7, INK, rx=3)
    for s in (-1, 1):
        p.ellipse(cx + s * 30, 512, 20, 17, "#7f8a93", rot=s * 30)
        p.ellipse(cx + s * 29, 510, 16, 13, "#c3cad0", rot=s * 30, hull=False)
        p.ellipse(cx + s * 26, 506, 6, 4, "#e6eaed", rot=s * 30, hull=False)
    p.circle(cx, cy, 40, red)
    p.circle(cx, cy, 31, WHITE, hull=False)
    for a in range(0, 360, 30):
        r0 = 24 if a % 90 else 21
        x0, y0 = cx + r0 * math.sin(math.radians(a)), cy - r0 * math.cos(math.radians(a))
        x1, y1 = cx + 28 * math.sin(math.radians(a)), cy - 28 * math.cos(math.radians(a))
        p.path(f"M{f(x0)} {f(y0)}L{f(x1)} {f(y1)}", stroke=INK, width=3 if a % 90 == 0 else 2)
    p.path(f"M{cx} {cy}V{cy - 20}M{cx} {cy}L{cx + 14} {cy + 6}", stroke=INK, width=4)
    p.path(f"M{cx} {cy}L{cx - 10} {cy + 16}", stroke=dark, width=2)
    p.circle(cx, cy, 4, dark, hull=False)


def bed(p):
    shadow(p, 950, 792, 290, 9)
    # the headboard, tall, at the left; the footboard, lower, at the right
    rect(p, 672, 444, 56, 348, BED_DARK, rx=12)
    rect(p, 682, 460, 36, 160, BED_LIGHT, rx=10, hull=False)
    rect(p, 1180, 520, 44, 272, BED_DARK, rx=12)
    rect(p, 1188, 536, 28, 80, BED_LIGHT, rx=8, hull=False)
    # the frame under the mattress, and the mattress
    rect(p, 726, 664, 456, 46, BED)
    rect(p, 726, 664, 456, 8, BED_LIGHT, hull=False)
    rect(p, 726, 604, 456, 64, "#f1ede4", rx=12)
    p.path("M740 636H1170", stroke="#e0d9cc", width=3)


def pillow(p):
    p.ellipse(800, 610, 64, 8, "#d6cfc2", hull=False)
    rect(p, 734, 554, 128, 58, WHITE, rx=26)
    p.path("M752 594Q798 606 846 594", stroke="#e4ded2", width=5)
    p.path("M760 566Q798 560 838 566", stroke="#ffffff", width=4)


def blanket(p):
    teal, light = "#4f9aa3", "#6db1b8"
    hem = [(1186 - k * (1186 - 840) / 12, 742 + (6 if k % 2 else 0)) for k in range(13)]
    p.poly([(842, 600), (852, 594), (1180, 594), (1188, 602), (1188, 742)] + hem[1:-1]
           + [(840, 742)], teal)
    # its squares, and the sheet turned down over its top
    for row, y in enumerate((610, 652, 694)):
        for col, x in enumerate(range(896, 1170, 46)):
            if (row + col) % 2 == 0:
                rect(p, x, y, 34, 34, light, rx=6, hull=False)
    rect(p, 840, 596, 40, 148, "#f4f1ea", rx=8, hull=False)
    p.path("M880 600V742", stroke="#dcd5c8", width=3)


def teddy_bear(p):
    cx = 960
    tan, light = "#b9824f", "#e2b98a"
    p.ellipse(cx - 42, 552, 15, 28, tan, rot=24)
    p.ellipse(cx + 42, 552, 15, 28, tan, rot=-24)
    p.ellipse(cx, 556, 42, 46, tan)
    p.ellipse(cx, 566, 25, 27, light, hull=False)
    for s in (-1, 1):
        p.ellipse(cx + s * 25, 590, 20, 16, tan)
        p.ellipse(cx + s * 25, 592, 11, 9, light, hull=False)
    # the head, its ears, its face, and a red bow at its neck
    for s in (-1, 1):
        p.circle(cx + s * 30, 462, 15, tan)
        p.circle(cx + s * 30, 462, 8, light, hull=False)
    p.circle(cx, 490, 37, tan)
    p.ellipse(cx, 504, 17, 13, light, hull=False)
    p.ellipse(cx, 498, 7, 5, INK, hull=False)
    p.path(f"M{cx} 503V510M{cx - 7} 512Q{cx} 516 {cx + 7} 512", stroke=INK, width=2.5)
    p.circle(cx - 14, 482, 4.5, INK, hull=False)
    p.circle(cx + 14, 482, 4.5, INK, hull=False)
    p.poly([(cx, 530), (cx - 22, 518), (cx - 22, 542)], "#d8323a", hull=False)
    p.poly([(cx, 530), (cx + 22, 518), (cx + 22, 542)], "#d8323a", hull=False)
    p.circle(cx, 530, 6, "#b02a30", hull=False)


def pajamas(p):
    lilac, light, dark = "#b9a6e2", "#d6cbf0", "#9b86cc"
    # the trousers folded below, the top folded over them
    rect(p, 1050, 566, 122, 32, lilac, rx=6)
    rect(p, 1050, 566, 122, 8, dark, rx=3, hull=False)
    for x in range(1062, 1170, 16):
        p.path(f"M{x} 576V596", stroke=light, width=5)
    rect(p, 1058, 528, 106, 42, lilac, rx=6)
    for x in range(1068, 1162, 16):
        p.path(f"M{x} 532V566", stroke=light, width=5)
    p.poly([(1092, 528), (1111, 528), (1104, 548)], WHITE, hull=False)
    p.poly([(1111, 528), (1130, 528), (1118, 548)], WHITE, hull=False)
    p.path("M1111 534V568", stroke=dark, width=2.5)
    p.circle(1115, 552, 3, dark, hull=False)
    p.circle(1115, 562, 3, dark, hull=False)


# ── the dresser and the doll ──

def dresser(p):
    rect(p, 1276, 768, 20, 24, KNOB)
    rect(p, 1474, 768, 20, 24, KNOB)
    rect(p, 1266, 528, 238, 242, PAINT)
    for y in (544, 618, 692):
        rect(p, 1280, y, 210, 64, PAINT_LIGHT, rx=4, hull=False)
        rect(p, 1280, y + 56, 210, 8, PAINT_DARK, hull=False)
        for x in (1340, 1430):
            p.circle(x, y + 30, 7, KNOB, hull=False)
    rect(p, 1254, 514, 262, 18, PAINT_DARK, rx=4)


def doll(p):
    cx = 1386
    frock, light = "#7d5ba6", "#9b7cc2"
    hair, bow = "#f2c84b", "#e26d8a"
    # her legs hanging down the dresser's front, behind her skirt
    for s in (-1, 1):
        rect(p, cx + s * 14 - 7, 512, 14, 44, SKIN, rx=6)
        p.ellipse(cx + s * 17, 558, 12, 7, "#c94f3d")
    # her pigtails, behind
    for s in (-1, 1):
        p.ellipse(cx + s * 32, 424, 10, 18, hair, rot=-s * 14)
        p.circle(cx + s * 27, 410, 6, bow, hull=False)
    p.circle(cx, 412, 31, hair)
    # her skirt spread on the top, its hem over the edge, and her bodice
    p.path(f"M{cx - 18} 464L{cx + 18} 464Q{cx + 40} 488 {cx + 50} 522Q{cx} 534 {cx - 50} 522"
           f"Q{cx - 40} 488 {cx - 18} 464Z", fill=frock,
           pts=[(cx - 18, 464), (cx + 18, 464), (cx + 36, 484), (cx + 50, 522), (cx, 528),
                (cx - 50, 522), (cx - 36, 484)])
    p.path(f"M{cx - 47} 514Q{cx} 526 {cx + 47} 514", stroke=light, width=6)
    rect(p, cx - 17, 440, 34, 30, frock, rx=6)
    p.poly([(cx - 14, 440), (cx, 452), (cx + 14, 440), (cx + 4, 456), (cx - 4, 456)], WHITE,
           hull=False)
    # her arms, her hands on her lap
    for s in (-1, 1):
        p.ellipse(cx + s * 24, 468, 7, 20, SKIN, rot=-s * 24)
        p.circle(cx + s * 30, 486, 6, SKIN)
    p.circle(cx, 418, 25, SKIN)
    p.path(f"M{cx - 25} 412Q{cx - 22} 388 {cx} 388Q{cx + 22} 388 {cx + 25} 412"
           f"Q{cx + 12} 398 {cx} 404Q{cx - 12} 398 {cx - 25} 412Z", fill=hair)
    p.circle(cx - 9, 418, 3.5, INK, hull=False)
    p.circle(cx + 9, 418, 3.5, INK, hull=False)
    p.circle(cx - 15, 428, 4.5, CHEEK, hull=False)
    p.circle(cx + 15, 428, 4.5, CHEEK, hull=False)
    p.path(f"M{cx - 6} 431Q{cx} 436 {cx + 6} 431", stroke="#c9584a", width=2.5)


# ── on the floor ──

def shoe(p, x, y):
    """A sneaker standing at y, its heel at x, its toe to the right."""
    blue = "#4a6fa5"
    shadow(p, x + 66, y, 66, 6)
    p.path(f"M{x + 4} {y - 12}L{x + 4} {y - 50}Q{x + 4} {y - 60} {x + 16} {y - 60}"
           f"L{x + 38} {y - 60}Q{x + 50} {y - 46} {x + 66} {y - 44}L{x + 96} {y - 36}"
           f"Q{x + 126} {y - 30} {x + 128} {y - 12}Z", fill=blue,
           pts=[(x + 4, y - 12), (x + 4, y - 60), (x + 38, y - 60), (x + 66, y - 44),
                (x + 96, y - 36), (x + 120, y - 28), (x + 128, y - 12)])
    p.ellipse(x + 22, y - 58, 16, 4, "#24364f", hull=False)
    p.path(f"M{x + 8} {y - 28}Q{x + 50} {y - 22} {x + 76} {y - 40}", stroke=WHITE, width=5)
    p.path(f"M{x + 54} {y - 50}L{x + 60} {y - 40}M{x + 66} {y - 47}L{x + 72} {y - 38}"
           f"M{x + 78} {y - 44}L{x + 84} {y - 35}", stroke=WHITE, width=3)
    rect(p, x, y - 14, 132, 14, "#f4f1ea", rx=7)
    p.path(f"M{x + 6} {y - 7}H{x + 126}", stroke="#d8d2c6", width=2)


def sock(p, x, y):
    """A sock lying flat, its cuff at the top, its foot to the right."""
    orange, dark = "#f0a03c", "#d9822a"
    rect(p, x, y + 6, 42, 80, orange)
    rect(p, x, y + 64, 92, 42, orange, rx=21)
    rect(p, x - 2, y, 46, 16, dark, rx=4)
    for k in (28, 48):
        rect(p, x, y + k, 42, 8, WHITE, hull=False)
    p.circle(x + 20, y + 86, 16, dark, hull=False)
    p.path(f"M{x + 74} {y + 66}Q{x + 92} {y + 70} {x + 92} {y + 85}Q{x + 92} {y + 100} "
           f"{x + 74} {y + 104}Z", fill=dark)


def slipper(p, x, y):
    """A slipper standing at y, its heel at x, its toe to the right."""
    pink, dark, lining = "#f2a7b8", "#de8aa0", "#fbe1e7"
    shadow(p, x + 66, y, 66, 6)
    rect(p, x + 4, y - 36, 62, 26, pink, rx=10)
    p.ellipse(x + 36, y - 35, 26, 5, lining, hull=False)
    dome(p, x + 46, x + 134, y - 12, 40, pink)
    p.path(f"M{x + 58} {y - 16}Q{x + 66} {y - 40} {x + 90} {y - 48}", stroke=dark, width=3)
    rect(p, x, y - 14, 136, 14, dark, rx=7)
    # a pom-pom on its toe
    p.circle(x + 98, y - 50, 14, WHITE)
    p.circle(x + 93, y - 55, 5, "#ffffff", hull=False)


def ball(p):
    cx, cy, r = 940, 928, 56
    shadow(p, cx + 6, cy + r - 2, 50, 9)
    p.circle(cx, cy, r, "#4f8ad0")
    p.ellipse(cx, cy, 38, r, WHITE, rot=-24, hull=False)
    p.ellipse(cx, cy, 16, r, "#e0503f", rot=-24, hull=False)
    p.ellipse(cx - 24, cy - 28, 9, 6, "#ffffff", rot=-30, hull=False)


def toy_car(p):
    yellow, dark = "#f2c230", "#d9a826"
    shadow(p, 1142, 984, 92, 7)
    p.path("M1086 926L1108 886Q1112 880 1120 880L1176 880Q1184 880 1190 886L1214 926Z",
           fill=yellow, pts=[(1086, 926), (1108, 884), (1120, 880), (1176, 880), (1190, 884),
                              (1214, 926)])
    p.poly([(1102, 922), (1118, 892), (1144, 892), (1144, 922)], "#a9d6ef", hull=False)
    p.poly([(1152, 922), (1152, 892), (1180, 892), (1196, 922)], "#a9d6ef", hull=False)
    rect(p, 1052, 920, 180, 42, yellow, rx=16)
    p.path("M1060 940H1224", stroke=dark, width=3)
    p.circle(1226, 934, 6, "#fff4c0", hull=False)
    p.circle(1058, 934, 5, "#e0503f", hull=False)
    for wx in (1092, 1192):
        p.circle(wx, 962, 22, "#3a3a3a")
        p.circle(wx, 962, 9, "#c0c6cc", hull=False)


DEPTH = 14


def block(p, x, y, s, face, top, side, mark):
    """A building block, its front face's corner at (x, y), its top and
    right side showing."""
    rect(p, x, y, s, s, face)
    p.poly([(x, y), (x + DEPTH, y - DEPTH), (x + s + DEPTH, y - DEPTH), (x + s, y)], top)
    p.poly([(x + s, y), (x + s + DEPTH, y - DEPTH), (x + s + DEPTH, y + s - DEPTH), (x + s, y + s)],
           side)
    rect(p, x + 12, y + 12, s - 24, s - 24, mark, rx=6, hull=False)
    rect(p, x + 20, y + 20, s - 40, s - 40, face, rx=4, hull=False)


# back to front, which is also the order of the regions
THINGS = [
    ("wardrobe", wardrobe, "the wardrobe, its doors open"),
    ("dress", dress, "a dress on its hanger"),
    ("shirt", shirt, "a shirt on its hanger"),
    ("hanger", empty_hanger, "a hanger, empty, on the rail"),
    ("jacket", jacket, "a jacket on the first peg"),
    ("hat", hat, "a hat on the second"),
    ("scarf", scarf, "a scarf over the third, its ends hanging"),
    ("nightstand", nightstand, "the nightstand by the bed's head"),
    ("alarm-clock", alarm_clock, "the alarm clock on it"),
    ("bed", bed, "the bed, side on, its headboard to the left"),
    ("pillow", pillow, "the pillow"),
    ("blanket", blanket, "the blanket, the sheet turned down over its top"),
    ("teddy-bear", teddy_bear, "a teddy bear sitting on the bed"),
    ("pajamas", pajamas, "pajamas folded at the bed's foot"),
    ("dresser", dresser, "the dresser"),
    ("doll", doll, "a doll sitting on it"),
    ("shoe", lambda p: shoe(p, 196, 944), "a shoe, the right one"),
    ("shoe", lambda p: shoe(p, 56, 962), "a shoe, the left one"),
    ("sock", lambda p: sock(p, 372, 864), "a sock"),
    ("sock", lambda p: sock(p, 448, 884), "a sock, the other"),
    ("slipper", lambda p: slipper(p, 560, 900), "a slipper by the bed"),
    ("slipper", lambda p: slipper(p, 708, 912), "a slipper, the other"),
    ("ball", ball, "a ball"),
    ("toy-car", toy_car, "a toy car"),
    ("building-block", lambda p: block(p, 1286, 912, 72, "#d8423a", "#e8695f", "#b2342d",
                                       "#f08a80"), "a building block, red"),
    ("building-block", lambda p: block(p, 1366, 912, 72, "#4f86c6", "#74a3d8", "#3d6fa8",
                                       "#8db6e2"), "a building block, blue"),
    ("building-block", lambda p: block(p, 1326, 834, 72, "#5fae6e", "#80c48d", "#4a9158",
                                       "#9fd4a9"), "a building block, green, on the other two"),
]


def room(lines):
    """The wall, its paper and rail, the skirting and the floor."""
    w = lines.append
    w(svg_comment("the wall, papered in dots above a rail and plain below it"))
    w('\t<rect width="1536" height="1024" fill="#dfe9f3" />')
    dots = "".join(f"M{x} {y}h0" for row, y in enumerate(range(40, 470, 56))
                   for x in range(40 + 32 * (row % 2), 1536, 64))
    w(f'\t<path d="{dots}" stroke="#cddbea" stroke-width="10" stroke-linecap="round" />')
    w('\t<rect y="478" width="1536" height="248" fill="#cfdeec" />')
    w('\t<rect y="470" width="1536" height="12" fill="#f5f3ee" />')
    w("")
    w(svg_comment("the skirting and the floorboards"))
    w('\t<rect y="744" width="1536" height="280" fill="#ddb98f" />')
    w('\t<path d="M0 796H1536M0 856H1536M0 926H1536M0 1004H1536" stroke="#c9a276" stroke-width="3" />')
    w('\t<path d="M300 744V796M980 744V796M140 796V856M760 796V856M1400 796V856M520 856V926'
      'M1180 856V926M260 926V1004M880 926V1004M1460 926V1004M620 1004V1024" '
      'stroke="#c9a276" stroke-width="3" />')
    w('\t<rect y="724" width="1536" height="20" fill="#f5f3ee" />')
    w('\t<rect y="740" width="1536" height="4" fill="#e2ddd2" />')


def main():
    svg_out = ROOT / f"public/scenes/{SCENE}/basic.svg"
    scene_file = ROOT / f"scenes/{SCENE}.json"
    svg_out.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    w = lines.append
    w('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1536 1024" width="1536" height="1024">')
    w(svg_comment("Ruya's kids' room, drawn by art/kids-room/basic.py: change the script and "
                  "run it again, rather than this file."))
    w("")
    room(lines)
    w("")
    pegs(lines)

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
        regions.append({"thing": thing, "d": d})
    w("</svg>")
    svg_out.write_text("\n".join(lines) + "\n")

    # the basic style's regions, in the scene file's own layout, one a line
    text = scene_file.read_text()
    block_re = re.compile(r'("basic": \{\n\t\t\t"picture": [^\n]*\n\t\t\t"regions": \[\n)(.*?)(\t\t\t\])',
                          re.S)
    if not block_re.search(text):
        sys.exit(f"no basic regions in {scene_file}")
    rows = ",\n".join(f'\t\t\t\t{{ "thing": "{r["thing"]}", "d": "{r["d"]}" }}' for r in regions)
    scene_file.write_text(block_re.sub(lambda m: m.group(1) + rows + "\n" + m.group(3), text, count=1))
    print(f"{svg_out.relative_to(ROOT)}: {svg_out.stat().st_size} bytes; {len(regions)} regions in "
          f"{scene_file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
