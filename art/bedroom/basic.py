#!/usr/bin/env python3
"""Ruya's bedroom, drawn: writes public/scenes/bedroom/basic.svg and the
basic style's regions in scenes/bedroom.json.

A grown-ups' bedroom, the wall papered in broad sage stripes. In the
middle the double bed, facing us: its headboard against the wall, tall,
upholstered in navy and channelled, scalloped along its top; two pillows
in front of it, the comforter over the bed, its foot hanging over the end,
a belt and a tie dropped on it. A nightstand stands each side of it, a
lamp on each: on the left one a wallet lies in front of the lamp and the
phone stands in its stand; on the right one, a flip alarm clock, and the
glasses in front of the lamp. On the left the dressing table, its mirror
on the wall over it, a pearl necklace hung over the mirror's corner; on
the table, left to right, a bottle of perfume, the jewelry box and a
watch; a stool pulled up to it. On the right the walk-in closet: its
doorway, its door swung open flat against the wall, the bathrobe on a hook
on the door and the suitcase standing below it. What is in the closet,
folded clothes on a shelf, clothes on a rail and shoes, has no name here:
the closet is to be a scene of its own. A purse sits on the floor at the
left, a pair of slippers in front of the bed. Nothing else in the room
would want a name, so no window, rug or picture: only the skirting and the
floorboards.

Each thing's region is the convex hull of its shapes; the thin ones, the
necklace, the tie and the belt, and the small ones, the phone, the glasses
and the watch, are widened so a finger finds them. Each nightstand, lamp,
pillow and slipper has its own region. The bed's region takes in its
headboard, and the bed's name is shown on its base; the closet's takes in
its door, and its name is shown over its doorway. The things are drawn
back to front, and their regions are in the same order, so where a nearer
thing stands over one behind it, the wallet in front of the lamp, the
bathrobe on the closet's door, a tap there is the nearer one's.

Run it from anywhere, `python3 art/bedroom/basic.py`, after changing a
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
from stand import Pile, f, hull, quad, simplify, svg_comment  # noqa: E402

SCENE = "bedroom"

INK = "#2f3a44"
WHITE = "#fbf8f2"
WOOD_DARK, WOOD, WOOD_LIGHT = "#8a5a3b", "#b98250", "#d9a66b"
BRASS, BRASS_DARK = "#d4a94a", "#b38a34"
# the headboard and the bed's base, upholstered alike
NAVY_DARK, NAVY, NAVY_LIGHT = "#2f4562", "#3e5878", "#56749a"
TERRA_DARK, TERRA, TERRA_LIGHT = "#b8644a", "#d27c5c", "#e5a084"
SHEET, SHEET_SHADE = "#f1ece3", "#dcd5c8"
LEATHER, LEATHER_DARK = "#7a4a2e", "#5e3820"
METAL = "#9aa3aa"
WALL, WALL_STRIPE = "#d3dec8", "#c8d5bc"
FLOOR, FLOOR_LINE, FLOOR_SHADOW = "#d6bd9a", "#c1a47f", "#bb9e78"

# the top of each nightstand and of the dressing table, where things stand
STAND_TOP, TABLE_TOP = 596, 548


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


def along(pts, step):
    """Points every `step` units along the polyline `pts`, its ends
    included."""
    out, left = [pts[0]], step
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        t = 0.0
        while seg - t >= left:
            t += left
            out.append((x0 + (x1 - x0) * t / seg, y0 + (y1 - y0) * t / seg))
            left = step
        left -= seg - t
    if math.dist(out[-1], pts[-1]) > step / 3:
        out.append(pts[-1])
    return out


def cubic(p0, p1, p2, p3, n=60):
    """Points along a cubic Bézier curve, its ends included."""
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d
                  for a, b, c, d in zip(p0, p1, p2, p3))
            for t in (k / n for k in range(n + 1))]


def clip(a, b, x0, y0, x1, y1):
    """The part of the segment a–b inside the box, or None."""
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for q, r in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if q == 0:
            if r < 0:
                return None
            continue
        t = r / q
        if q < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
    if t0 >= t1:
        return None
    return ((a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1))


# ── the dressing table and what is on it ──

def dressing_table(p):
    for xl, xr in ((38, 60), (286, 308)):
        p.poly([(xl, 620), (xr, 620), (xr - 5, 778), (xl + 5, 778)], WOOD_DARK)
    rect(p, 28, 562, 290, 62, WOOD)
    for x in (40, 180):
        rect(p, x, 572, 126, 42, WOOD_LIGHT, rx=3, hull=False)
        p.circle(x + 63, 593, 6, BRASS, hull=False)
    rect(p, 20, TABLE_TOP, 306, 16, WOOD_DARK, rx=4)


MIRROR = (106, 214, 272, 536)


def mirror(p):
    x0, y0, x1, y1 = MIRROR
    glass, glint = "#cfe3ea", "#e7f2f5"
    rect(p, x0, y0, x1 - x0, y1 - y0, BRASS, rx=16)
    rect(p, x0 + 6, y0 + 6, x1 - x0 - 12, y1 - y0 - 12, BRASS_DARK, rx=12, hull=False)
    rect(p, x0 + 14, y0 + 14, x1 - x0 - 28, y1 - y0 - 28, glass, rx=6, hull=False)
    # two light streaks across the glass
    p.poly([(x0 + 14, y0 + 150), (x0 + 120, y0 + 14), (x0 + 150, y0 + 14), (x0 + 14, y0 + 188)],
           glint, hull=False)
    p.poly([(x0 + 14, y0 + 226), (x0 + 150, y0 + 52), (x0 + 150, y0 + 70), (x0 + 14, y0 + 244)],
           glint, hull=False)


def necklace(p):
    """A string of pearls over the mirror's top right corner, its pendant
    hanging at the bottom of the loop."""
    x1, y0 = MIRROR[2], MIRROR[1]
    beads = along(cubic((x1 - 46, y0 - 2), (x1 - 44, y0 + 120), (x1 + 6, y0 + 130),
                        (x1 + 2, y0 + 34)), 11)
    for x, y in beads:
        p.circle(x, y, 6.5, "#9a9286")
    for x, y in beads:
        p.circle(x, y, 5, WHITE, hull=False)
        p.circle(x - 1.5, y - 1.5, 1.6, "#ffffff", hull=False)
    bx, by = max(beads, key=lambda b: b[1])
    rect(p, bx - 3, by + 4, 6, 7, BRASS)
    p.path(f"M{f(bx)} {f(by + 10)}Q{f(bx + 11)} {f(by + 22)} {f(bx)} {f(by + 32)}"
           f"Q{f(bx - 11)} {f(by + 22)} {f(bx)} {f(by + 10)}Z", fill="#c8323f",
           pts=[(bx, by + 10), (bx + 7, by + 20), (bx, by + 32), (bx - 7, by + 20)])
    p.circle(bx - 2, by + 19, 2.4, "#ef8a90", hull=False)
    widen(p, 4)


def perfume(p):
    cx, base = 54, TABLE_TOP
    glass, juice, gleam = "#f6c6d2", "#ea8ea8", "#fde8ee"
    # the atomizer's bulb on its tube, and its tassel
    p.path(f"M{cx} {base - 70}Q{cx + 18} {base - 84} {cx + 34} {base - 72}", stroke=INK, width=3)
    p.circle(cx + 36, base - 66, 11, "#c8323f")
    p.path(f"M{cx + 36} {base - 56}V{base - 40}", stroke=BRASS, width=3)
    rect(p, cx + 32, base - 42, 8, 12, BRASS, rx=3)
    # the bottle, cut square, the scent in it
    p.poly([(cx - 22, base - 56), (cx - 15, base - 63), (cx + 15, base - 63), (cx + 22, base - 56),
            (cx + 22, base - 7), (cx + 15, base), (cx - 15, base), (cx - 22, base - 7)], glass)
    p.poly([(cx - 22, base - 36), (cx + 22, base - 36), (cx + 22, base - 7), (cx + 15, base),
            (cx - 15, base), (cx - 22, base - 7)], juice, hull=False)
    rect(p, cx - 15, base - 56, 6, 44, gleam, rx=3, hull=False)
    rect(p, cx - 7, base - 76, 14, 14, BRASS)
    rect(p, cx - 12, base - 96, 24, 22, BRASS_DARK, rx=6)
    rect(p, cx - 6, base - 92, 5, 14, BRASS, rx=2, hull=False)


def jewelry_box(p):
    x0, x1 = 112, 214
    cx = (x0 + x1) / 2
    plum, dark, light = "#7d4f86", "#653f6d", "#9a6ba4"
    for x in (x0 + 6, x1 - 18):
        rect(p, x, TABLE_TOP - 8, 12, 8, BRASS)
    rect(p, x0, TABLE_TOP - 44, x1 - x0, 37, plum)
    rect(p, x0 + 10, TABLE_TOP - 36, x1 - x0 - 20, 22, dark, rx=3, hull=False)
    # the lid, rounded over the top, banded in brass
    p.path(f"M{x0 - 4} {TABLE_TOP - 44}V{TABLE_TOP - 54}Q{x0 - 4} {TABLE_TOP - 70} {x0 + 14} "
           f"{TABLE_TOP - 70}H{x1 - 14}Q{x1 + 4} {TABLE_TOP - 70} {x1 + 4} {TABLE_TOP - 54}"
           f"V{TABLE_TOP - 44}Z", fill=light,
           pts=[(x0 - 4, TABLE_TOP - 44), (x0 - 4, TABLE_TOP - 60), (x0 + 4, TABLE_TOP - 68),
                (x0 + 14, TABLE_TOP - 70), (x1 - 14, TABLE_TOP - 70), (x1 - 4, TABLE_TOP - 68),
                (x1 + 4, TABLE_TOP - 60), (x1 + 4, TABLE_TOP - 44)])
    rect(p, x0 - 4, TABLE_TOP - 47, x1 - x0 + 8, 6, BRASS, hull=False)
    rect(p, cx - 8, TABLE_TOP - 52, 16, 18, BRASS, rx=3, hull=False)
    p.circle(cx, TABLE_TOP - 43, 3, BRASS_DARK, hull=False)


def watch(p):
    cx, cy = 274, TABLE_TOP - 22
    # its strap, either side of the case: the buckle on one end, holes in
    # the other
    rect(p, cx - 52, cy - 10, 34, 20, LEATHER, rx=8)
    rect(p, cx + 18, cy - 10, 34, 20, LEATHER, rx=8)
    p.path(f"M{cx - 46} {cy - 9}V{cy + 9}", stroke=METAL, width=4)
    for x in (cx + 30, cx + 40):
        p.circle(x, cy, 2.2, LEATHER_DARK, hull=False)
    # it lies on its side, the buckle's end of the strap at the left, so
    # its twelve is at the left too and its crown, at three, on top
    rect(p, cx - 24, cy - 12, 48, 24, BRASS_DARK, rx=6)
    rect(p, cx - 6, cy - 29, 12, 9, BRASS_DARK, rx=2)
    p.path(f"M{cx - 3} {cy - 27}V{cy - 22}M{cx} {cy - 27}V{cy - 22}M{cx + 3} {cy - 27}V{cy - 22}",
           stroke=LEATHER_DARK, width=1.2)
    p.circle(cx, cy, 22, BRASS)
    p.circle(cx, cy, 17, WHITE, hull=False)
    for a in range(0, 360, 90):
        x0, y0 = cx + 12 * math.sin(math.radians(a)), cy - 12 * math.cos(math.radians(a))
        x1, y1 = cx + 15 * math.sin(math.radians(a)), cy - 15 * math.cos(math.radians(a))
        p.path(f"M{f(x0)} {f(y0)}L{f(x1)} {f(y1)}", stroke=INK, width=2.5)
    # its hands at 11:14, as the alarm clock's, turned a quarter
    # anticlockwise with its twelve
    hour, minute = math.radians((11 + 14 / 60) * 30 - 90), math.radians(14 * 6 - 90)
    p.path(f"M{cx} {cy}L{f(cx + 8 * math.sin(hour))} {f(cy - 8 * math.cos(hour))}"
           f"M{cx} {cy}L{f(cx + 12 * math.sin(minute))} {f(cy - 12 * math.cos(minute))}",
           stroke=INK, width=3)
    p.circle(cx, cy, 2.5, INK, hull=False)
    widen(p, 3)


def stool(p):
    """A round stool pulled up to the dressing table, its seat upholstered
    in navy like the bed, on four splayed legs."""
    cx, seat = 166, 668
    shadow(p, cx, 806, 76, 7)
    # the two legs behind, shorter, then the two in front, capped in brass
    for s in (-1, 1):
        x0, x1 = cx + s * 30, cx + s * 40
        p.poly([(x0 - 5, seat + 30), (x0 + 5, seat + 30), (x1 + 3, 790), (x1 - 3, 790)], WOOD_DARK)
    for s in (-1, 1):
        x0, x1 = cx + s * 48, cx + s * 60
        p.poly([(x0 - 7, seat + 34), (x0 + 7, seat + 34), (x1 + 5, 798), (x1 - 5, 798)], WOOD)
        rect(p, x1 - 6, 796, 12, 8, BRASS, rx=2)
    # the seat: its round side, the band at its foot, its top, and the
    # button its top is tufted to
    rect(p, cx - 66, seat, 132, 42, NAVY, rx=14)
    rect(p, cx - 66, seat + 30, 132, 12, NAVY_DARK, rx=6, hull=False)
    p.ellipse(cx, seat, 66, 16, NAVY_LIGHT)
    p.path(f"M{cx - 64} {seat + 4}Q{cx} {seat + 24} {cx + 64} {seat + 4}", stroke=NAVY_DARK, width=3)
    p.circle(cx, seat, 3.5, NAVY_DARK, hull=False)


# ── the walk-in closet, and the bathrobe on its door ──

LEAF_X0, LEAF_X1 = 1204, 1352   # its door, swung open flat against the wall
DOOR_X0, DOOR_X1 = 1368, 1516   # its doorway
DOOR_TOP, SILL, CASING = 220, 756, 14
TRIM, TRIM_SHADE = "#f5f3ee", "#e2ddd2"
ROBE_X, HOOK_Y = 1282, 304


def walk_in_closet(p):
    """The doorway into the closet, and its door. What is inside, a shelf
    of folded clothes, clothes on a rail and shoes on its floor, is drawn
    but not named: the closet is to be a scene of its own."""
    x0, x1 = DOOR_X0, DOOR_X1
    back, shade = "#ece3d3", "#d9ccb6"
    # its door, open against the wall: two panels, the knob at its free
    # edge, the hinges by the doorway, and the hook the bathrobe hangs on
    rect(p, LEAF_X0, DOOR_TOP, LEAF_X1 - LEAF_X0, SILL - DOOR_TOP, TRIM)
    for y0, y1 in ((DOOR_TOP + 22, 474), (496, SILL - 22)):
        rect(p, LEAF_X0 + 18, y0, LEAF_X1 - LEAF_X0 - 34, y1 - y0, TRIM_SHADE, rx=3, hull=False)
        rect(p, LEAF_X0 + 24, y0 + 6, LEAF_X1 - LEAF_X0 - 46, y1 - y0 - 12, TRIM, rx=2, hull=False)
    for y in (DOOR_TOP + 40, SILL - 70):
        rect(p, LEAF_X1 - 6, y, 8, 30, METAL, rx=2, hull=False)
    rect(p, LEAF_X0 + 5, 468, 12, 38, BRASS_DARK, rx=4, hull=False)
    p.circle(LEAF_X0 + 11, 487, 7, BRASS, hull=False)
    p.path(f"M{ROBE_X} {HOOK_Y - 16}V{HOOK_Y - 2}Q{ROBE_X} {HOOK_Y + 10} {ROBE_X + 10} {HOOK_Y + 2}",
           stroke=BRASS_DARK, width=6)
    p.circle(ROBE_X, HOOK_Y - 16, 7, BRASS, hull=False)
    # inside: the back wall, in shadow under the lintel and by the jamb; its
    # skirting, and the floor going in
    rect(p, x0, DOOR_TOP, x1 - x0, SILL - DOOR_TOP, back)
    rect(p, x0, DOOR_TOP, x1 - x0, 16, shade, hull=False)
    rect(p, x0, DOOR_TOP, 10, 696 - DOOR_TOP, shade, hull=False)
    rect(p, x0, 696, x1 - x0, 8, TRIM, hull=False)
    rect(p, x0, 704, x1 - x0, SILL - 704, FLOOR, hull=False)
    p.path(f"M{x0} 730H{x1}", stroke=FLOOR_LINE, width=3)
    # a shelf, folded clothes on it
    for sx, folds in ((x0 + 16, ("#f1ece3", "#e5a084", "#9cc3e0")), (x0 + 58, ("#c8d5bc", "#56749a")),
                      (x0 + 100, ("#7d4f86", "#fbf8f2", "#d27c5c"))):
        for k, colour in enumerate(folds):
            rect(p, sx, 284 - 12 * (k + 1), 34, 12, colour, rx=3, hull=False)
    rect(p, x0, 284, x1 - x0, 8, WOOD, hull=False)
    # the rail, and clothes on hangers: a shirt, a dress, a jacket, a coat
    rect(p, x0, 320, x1 - x0, 6, METAL, rx=3, hull=False)
    for cx, colour, seam, length, flare in ((x0 + 22, "#fbf8f2", SHEET_SHADE, 130, 2),
                                            (x0 + 53, TERRA, TERRA_DARK, 232, 10),
                                            (x0 + 87, NAVY, NAVY_DARK, 150, 3),
                                            (x0 + 121, "#c9b28c", "#a8916c", 262, 6)):
        p.path(f"M{cx} 334V326Q{cx} 314 {cx + 6} 320", stroke=INK, width=2)
        p.poly([(cx - 6, 334), (cx + 6, 334), (cx + 15, 340), (cx + 15 + flare, 340 + length),
                (cx - 15 - flare, 340 + length), (cx - 15, 340)], colour, hull=False)
        p.path(f"M{cx} 338V{340 + length - 4}", stroke=seam, width=2)
    # shoes on its floor, two pairs
    for sx, colour in ((x0 + 14, "#c4444c"), (x0 + 42, "#c4444c"), (x0 + 84, LEATHER),
                       (x0 + 112, LEATHER)):
        dome(p, sx, sx + 26, 742, 13, colour, hull=False)
        rect(p, sx - 2, 740, 30, 6, INK, rx=3, hull=False)
    # the doorway's casing round it all
    rect(p, x0 - CASING, DOOR_TOP - CASING, x1 - x0 + 2 * CASING, CASING, TRIM)
    for x in (x0 - CASING, x1):
        rect(p, x, DOOR_TOP - CASING, CASING, SILL - DOOR_TOP + CASING, TRIM)
    p.path(f"M{x0 - 1} {DOOR_TOP}V{SILL}M{x1 + 1} {DOOR_TOP}V{SILL}M{x0} {DOOR_TOP - 1}H{x1}",
           stroke=TRIM_SHADE, width=2)


def bathrobe(p):
    """The bathrobe, on its hook on the closet's door, narrower than the
    door so the door shows round it."""
    cx, top, k = ROBE_X, HOOK_Y + 8, 0.76
    blue, dark, light, inside = "#9cc3e0", "#82acd0", "#c6def0", "#6f97bd"

    def x(dx):
        return cx + dx * k

    def pt(dx, dy):
        return (x(dx), top + dy)

    # the loop it hangs by
    p.path(f"M{cx - 7} {top + 10}Q{cx - 7} {top - 14} {cx} {top - 14}Q{cx + 7} {top - 14} "
           f"{cx + 7} {top + 10}", stroke=dark, width=4, pts=[(cx - 9, top - 16), (cx + 9, top - 16)])
    # the sleeves, hanging behind
    for s in (-1, 1):
        p.poly([pt(s * 50, 18), pt(s * 74, 34), pt(s * 84, 292), pt(s * 58, 298), pt(s * 54, 70)], dark)
        p.poly([pt(s * 83, 272), pt(s * 84, 292), pt(s * 58, 298), pt(s * 57, 278)], light, hull=False)
    p.poly([pt(-16, 0), pt(-58, 20), pt(-66, 392), pt(66, 392), pt(58, 20), pt(16, 0)], blue)
    # the inside of its back, showing at the neck; the shawl collar over it
    p.poly([pt(-16, 0), pt(16, 0), pt(4, 150), pt(-4, 150)], inside, hull=False)
    p.poly([pt(-16, 0), pt(-34, 8), pt(-2, 166), pt(6, 152)], light, hull=False)
    p.poly([pt(16, 0), pt(34, 8), pt(8, 168), pt(-4, 150)], light, hull=False)
    # where its right side wraps over the left, the hem's band, two pockets
    p.path(f"M{f(x(6))} {top + 166}L{f(x(16))} {top + 392}", stroke=dark, width=4)
    rect(p, x(-66), top + 378, 132 * k, 14, light, hull=False)
    for dx in (-52, 16):
        rect(p, x(dx), top + 236, 36 * k, 44, dark, rx=4, hull=False)
        rect(p, x(dx), top + 236, 36 * k, 8, light, rx=3, hull=False)
    # the sash, tied in front, its ends hanging
    rect(p, x(-58), top + 160, 116 * k, 16, light, hull=False)
    p.poly([pt(2, 170), pt(14, 170), pt(4, 250), pt(-8, 248)], light, hull=False)
    p.poly([pt(10, 170), pt(22, 170), pt(30, 232), pt(18, 234)], light, hull=False)
    p.circle(x(9), top + 170, 10, light, hull=False)
    p.path(f"M{f(x(2))} {top + 166}Q{f(x(9))} {top + 176} {f(x(16))} {top + 166}", stroke=dark,
           width=2.5)


# ── the nightstands, the lamps and what is on them ──

def nightstand(p, x0):
    for x in (x0 + 14, x0 + 152):
        rect(p, x, 762, 14, 18, WOOD_DARK)
    rect(p, x0, 610, 180, 154, WOOD)
    for y in (622, 692):
        rect(p, x0 + 12, y, 156, 60, WOOD_LIGHT, rx=3, hull=False)
        rect(p, x0 + 70, y + 26, 40, 8, BRASS, rx=4, hull=False)
    rect(p, x0 - 8, STAND_TOP, 196, 16, WOOD_DARK, rx=4)


def lamp(p, cx):
    base, foot, gleam = "#e3b04b", "#c9963a", "#efc874"
    shade, rim = "#f7eedb", "#e6d8bb"
    rect(p, cx - 22, STAND_TOP - 16, 44, 16, foot, rx=5)
    p.ellipse(cx, STAND_TOP - 52, 30, 34, base)
    p.ellipse(cx - 12, STAND_TOP - 60, 6, 15, gleam, hull=False)
    rect(p, cx - 6, STAND_TOP - 106, 12, 22, BRASS)
    p.poly([(cx - 40, 408), (cx + 40, 408), (cx + 62, 494), (cx - 62, 494)], shade)
    p.poly([(cx - 60, 486), (cx + 60, 486), (cx + 62, 494), (cx - 62, 494)], rim, hull=False)
    p.circle(cx, 403, 5, BRASS)


def wallet(p):
    x, y = 352, STAND_TOP - 40
    # a banknote showing at its top
    rect(p, x + 12, y - 12, 56, 20, "#9cc58a", rx=2)
    rect(p, x + 20, y - 7, 40, 10, "#83b070", rx=2, hull=False)
    rect(p, x, y, 84, 40, LEATHER, rx=8)
    p.path(f"M{x + 6} {y + 7}H{x + 78}", stroke="#a8744f", width=2)
    p.path(f"M{x + 6} {y + 33}H{x + 60}", stroke="#a8744f", width=2)
    # its tab and snap
    rect(p, x + 58, y + 10, 32, 20, LEATHER_DARK, rx=7)
    p.circle(x + 80, y + 20, 4, BRASS, hull=False)


def phone(p):
    x, y = 460, STAND_TOP - 96
    screen, glow = "#5f8db8", "#79a5cd"
    rect(p, x, y, 46, 88, INK, rx=9)
    rect(p, x + 4, y + 11, 38, 66, screen, rx=3, hull=False)
    p.poly([(x + 4, y + 50), (x + 42, y + 30), (x + 42, y + 77), (x + 4, y + 77)], glow, hull=False)
    p.circle(x + 23, y + 6, 2, "#59636c", hull=False)
    # the little stand it charges in
    rect(p, x - 6, STAND_TOP - 14, 58, 14, "#59636c", rx=4)
    widen(p, 2)


def alarm_clock(p):
    """A flip clock at 11:14, as the realistic picture's is: four cards in its
    window, each split across the middle where it turns; the alarm's
    button on top."""
    x0, x1 = 994, 1082
    top, bottom = STAND_TOP - 54, STAND_TOP - 6
    case, edge, window, grey = "#f7f4ee", "#d9d3c7", "#3a3f45", "#59636c"
    card, card_top, split = "#2b2f34", "#363b41", "#15181b"
    rect(p, x0 + 30, top - 6, 28, 8, grey, rx=3)
    for x in (x0 + 10, x1 - 22):
        rect(p, x, bottom, 12, 6, grey, rx=2)
    rect(p, x0, top, x1 - x0, bottom - top, edge, rx=10)
    rect(p, x0 + 2, top + 2, x1 - x0 - 4, bottom - top - 7, case, rx=9, hull=False)
    rect(p, x0 + 7, top + 8, x1 - x0 - 14, 32, window, rx=4, hull=False)
    y0, y1 = top + 15, top + 33
    for x, digit in zip((x0 + 9, x0 + 25, x0 + 49, x0 + 65), "1114"):
        rect(p, x, top + 10, 14, 28, card, rx=2, hull=False)
        rect(p, x, top + 10, 14, 14, card_top, rx=2, hull=False)
        stroke = {"1": f"M{f(x + 4.5)} {y0 + 3}L{f(x + 8)} {y0}V{y1}",
                  "4": f"M{f(x + 9)} {y1}V{y0}L{f(x + 3.5)} {y1 - 6}H{f(x + 11)}"}[digit]
        p.path(stroke, stroke=WHITE, width=2.2)
        p.path(f"M{x} {top + 24}H{x + 14}", stroke=split, width=1.5)
    for y in (top + 19, top + 29):
        p.circle(x0 + 44, y, 1.8, WHITE, hull=False)


def glasses(p):
    """A pair of glasses, standing on the nightstand in front of the lamp."""
    cy = STAND_TOP - 24
    lens, glint = "#d5ebf2", "#f2f9fb"
    l, r = 1112, 1158
    line(p, [(l - 20, cy - 6), (l - 27, STAND_TOP - 2)], INK, 5)
    line(p, [(r + 20, cy - 6), (r + 27, STAND_TOP - 2)], INK, 5)
    for cx in (l, r):
        p.circle(cx, cy, 20, INK)
        p.circle(cx, cy, 15, lens, hull=False)
        p.path(f"M{cx - 8} {cy - 4}Q{cx - 6} {cy - 10} {cx} {cy - 11}", stroke=glint, width=3)
    p.path(f"M{l + 17} {cy - 6}Q{l + 23} {cy - 13} {l + 29} {cy - 6}", stroke=INK, width=5)
    widen(p, 2)


# ── the bed ──

BED_X0, BED_X1 = 540, 980
HEAD_TOP, HEAD_BOTTOM = 360, 636


def bed(p):
    shadow(p, 760, 918, 236, 9)
    for x in (566, 938):
        rect(p, x, 896, 16, 22, WOOD_DARK)
    rect(p, 546, 844, 428, 58, NAVY, rx=10)
    rect(p, 552, 852, 416, 5, NAVY_LIGHT, rx=2, hull=False)
    # the mattress in its sheet: the comforter covers all of it but its head
    rect(p, 548, HEAD_BOTTOM - 4, 424, 216, SHEET)
    # the headboard, drawn next, is the bed's too
    p.pts += [(BED_X0, HEAD_TOP - 28), (BED_X1, HEAD_TOP - 28)]


def headboard(p):
    n = 8
    w = (BED_X1 - BED_X0) / n
    d = (f"M{BED_X0} {HEAD_BOTTOM}V{HEAD_TOP}"
         + "".join(f"A{f(w / 2)} {f(w / 2)} 0 0 1 {f(BED_X0 + (k + 1) * w)} {HEAD_TOP}"
                   for k in range(n))
         + f"V{HEAD_BOTTOM}Z")
    pts = [(BED_X0, HEAD_BOTTOM), (BED_X1, HEAD_BOTTOM)]
    for k in range(n):
        c = BED_X0 + (k + 0.5) * w
        pts += [(c + w / 2 * math.cos(t), HEAD_TOP - w / 2 * math.sin(t))
                for t in (math.pi * j / 8 for j in range(9))]
    p.path(d, fill=NAVY, pts=pts)
    # each channel's light top, and the seams between them
    for k in range(n):
        c = BED_X0 + (k + 0.5) * w
        p.path(f"M{f(c - w / 2 + 9)} {HEAD_TOP}A{f(w / 2 - 9)} {f(w / 2 - 9)} 0 0 1 "
               f"{f(c + w / 2 - 9)} {HEAD_TOP}", stroke=NAVY_LIGHT, width=5)
    seams = "".join(f"M{f(BED_X0 + k * w)} {HEAD_TOP}V{HEAD_BOTTOM}" for k in range(1, n))
    p.path(seams, stroke=NAVY_DARK, width=5)


def pillow(p, x0):
    p.ellipse(x0 + 92, 646, 86, 8, SHEET_SHADE, hull=False)
    rect(p, x0, 554, 184, 92, WHITE, rx=34)
    p.path(f"M{x0 + 20} 626Q{x0 + 92} 642 {x0 + 164} 626", stroke="#e4ded2", width=5)
    p.path(f"M{x0 + 30} 568Q{x0 + 92} 561 {x0 + 154} 568", stroke="#ffffff", width=4)


COVER_TOP, FOLD, HEM = 650, 762, 852


def comforter(p):
    x0, x1 = 542, 978
    # its top, over the mattress, quilted in diamonds
    rect(p, x0, COVER_TOP, x1 - x0, FOLD - COVER_TOP + 4, TERRA)
    box = (x0 + 4, COVER_TOP + 24, x1 - 4, FOLD - 6)
    segs = []
    for c in range(x0 - 240, x1 + 240, 60):
        for s in (-1, 1):
            seg = clip((c, box[1]), (c + s * 220, box[1] + 110), *box)
            if seg:
                segs.append(seg)
    p.path("".join(f"M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}" for a, b in segs),
           stroke=TERRA_LIGHT, width=2.5)
    # its foot, hanging over the end of the bed, soft at the hem
    hem = [(x1 + 4 - k * (x1 - x0 + 8) / 10, HEM + (6 if k % 2 else 0)) for k in range(11)]
    p.poly([(x0 - 4, FOLD), (x1 + 4, FOLD)] + hem + [(x0 - 4, FOLD)], TERRA_DARK)
    folds = "".join(f"M{x} {FOLD + 14}V{HEM - 6}" for x in range(596, 940, 54))
    p.path(folds, stroke="#a95a42", width=3)
    rect(p, x0 - 4, FOLD - 8, x1 - x0 + 8, 16, TERRA, rx=8, hull=False)
    # the sheet turned down over its top
    rect(p, x0, COVER_TOP - 2, x1 - x0, 26, SHEET, rx=6)
    p.path(f"M{x0 + 8} {COVER_TOP + 19}H{x1 - 8}", stroke=SHEET_SHADE, width=3)


def belt(p):
    """A belt dropped on the comforter in a loose U, its buckle up at the
    left, the holes near its tip at the right."""
    stitch = "#9a6a44"
    curve = cubic((604, 712), (602, 766), (694, 768), (694, 706), n=40)
    d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in curve)
    line(p, curve, LEATHER, 22)
    # stitched along both edges: a dashed band, the strap laid over it
    p.add(f'<path d="{d}" fill="none" stroke="{stitch}" stroke-width="16" stroke-dasharray="5 4" />')
    p.add(f'<path d="{d}" fill="none" stroke="{LEATHER}" stroke-width="13" />')
    for x, y in curve[-14:-2:5]:
        p.circle(x, y, 2.8, LEATHER_DARK, hull=False)
    # the buckle: its frame, upright at the strap's end, and the prong
    cx, top = 604, 678
    p.add(f'<rect x="{cx - 16}" y="{top}" width="32" height="34" rx="8" fill="none" '
          f'stroke="{METAL}" stroke-width="6" />')
    p.pts += [(cx - 19, top - 3), (cx + 19, top - 3), (cx + 19, top + 37), (cx - 19, top + 37)]
    rect(p, cx - 2, top + 4, 4, 30, "#c3cad0", rx=2, hull=False)
    widen(p, 3)


def tie(p):
    """A tie laid on the comforter, untied and a little aslant: its narrow
    end at the left, its blade at the right, striped across."""
    navy, stripe = "#2f4a6e", "#e0b04a"
    ox, oy, a, length = 744, 698, math.radians(9), 200

    def at(u, v):
        return (ox + u * math.cos(a) - v * math.sin(a), oy + u * math.sin(a) + v * math.cos(a))

    def half(u):
        """Its half-width `u` along it: narrow to its middle, then widening."""
        return 6 + 2 * u / 96 if u < 96 else 8 + 14 * (u - 96) / (length - 96)

    p.poly([at(-10, 0), at(0, -6), at(96, -8), at(length, -22), at(length + 24, 0),
            at(length, 22), at(96, 8), at(0, 6)], navy)
    for u in range(14, length - 20, 26):
        p.poly([at(u, -half(u)), at(u + 9, -half(u + 9)), at(u + 21, half(u + 21)),
                at(u + 12, half(u + 12))], stripe, hull=False)
    widen(p, 4)


# ── on the floor ──

def suitcase(p):
    x0, x1, y0, y1 = 1208, 1348, 774, 958
    teal, dark, light = "#3f8f8c", "#327674", "#5aa8a4"
    shadow(p, (x0 + x1) / 2, y1 + 18, 84, 8)
    for wx in (x0 + 22, x1 - 22):
        p.circle(wx, y1 + 6, 11, "#3a3a3a")
        p.circle(wx, y1 + 6, 4, "#c0c6cc", hull=False)
    # the handle, pulled up
    for x in (x0 + 46, x0 + 86):
        rect(p, x, y0 - 60, 8, 64, METAL)
    rect(p, x0 + 38, y0 - 70, 64, 16, INK, rx=7)
    rect(p, x0, y0, x1 - x0, y1 - y0, teal, rx=18)
    rect(p, x0 + 8, y0 + 8, 10, y1 - y0 - 16, light, rx=5, hull=False)
    for x in (x0 + 34, x0 + 70, x0 + 106):
        rect(p, x - 4, y0 + 16, 8, y1 - y0 - 32, dark, rx=4, hull=False)
    for x, y in ((x0, y0), (x1 - 22, y0), (x0, y1 - 22), (x1 - 22, y1 - 22)):
        rect(p, x, y, 22, 22, dark, rx=8, hull=False)


def purse(p):
    cx, base = 300, 962
    red, dark = "#c4444c", "#a3353d"
    shadow(p, cx, base, 84, 7)
    p.path(f"M{cx - 44} {base - 84}Q{cx} {base - 176} {cx + 44} {base - 84}", stroke=dark, width=9,
           pts=[(x, y - 5) for x, y in quad((cx - 44, base - 84), (cx, base - 176), (cx + 44, base - 84))])
    p.poly([(cx - 62, base - 86), (cx + 62, base - 86), (cx + 76, base), (cx - 76, base)], red)
    p.path(f"M{cx - 70} {base - 12}H{cx + 70}", stroke=dark, width=3)
    p.poly([(cx - 62, base - 86), (cx + 62, base - 86), (cx + 60, base - 50), (cx, base - 34),
            (cx - 60, base - 50)], dark, hull=False)
    rect(p, cx - 9, base - 46, 18, 14, BRASS, rx=3, hull=False)


def slipper(p, x, y):
    """A slipper, open at the heel, standing at y: its heel at x, its toe to
    the right; felt, lined with fleece."""
    felt, dark, fleece = "#8f8579", "#6f665b", "#ece4d6"
    shadow(p, x + 70, y, 72, 6)
    rect(p, x + 4, y - 22, 72, 12, fleece, rx=6)
    # its toe, highest at the opening, sloping down to the tip
    toe = (cubic((x + 46, y - 12), (x + 48, y - 42), (x + 60, y - 54), (x + 82, y - 54), 12)
           + cubic((x + 82, y - 54), (x + 112, y - 54), (x + 140, y - 38), (x + 138, y - 12), 12))
    p.poly(toe, felt)
    p.path(f"M{x + 49} {y - 14}C{x + 51} {y - 40} {x + 62} {y - 52} {x + 82} {y - 53}", stroke=fleece,
           width=7)
    p.path(f"M{x + 92} {y - 50}Q{x + 118} {y - 44} {x + 126} {y - 20}", stroke=dark, width=2.5)
    rect(p, x, y - 14, 140, 14, dark, rx=7)


# back to front, which is also the order of the regions; a fourth item is
# the point the name is shown at, where the region's middle would not do
THINGS = [
    ("walk-in-closet", walk_in_closet, "the walk-in closet at the right: its doorway, and its door "
     "open against the wall", (1442, 460)),
    ("dressing-table", dressing_table, "the dressing table, at the left"),
    ("mirror", mirror, "its mirror, on the wall over it"),
    ("necklace", necklace, "a pearl necklace, hung over the mirror's corner"),
    ("perfume", perfume, "a bottle of perfume on the dressing table"),
    ("jewelry-box", jewelry_box, "the jewelry box"),
    ("watch", watch, "a watch"),
    ("stool", stool, "a stool, pulled up to the dressing table"),
    ("bathrobe", bathrobe, "the bathrobe, on a hook on the closet's door"),
    ("nightstand", lambda p: nightstand(p, 340), "the nightstand left of the bed"),
    ("lamp", lambda p: lamp(p, 394), "its lamp"),
    ("wallet", wallet, "a wallet, in front of the lamp"),
    ("phone", phone, "a phone, standing in its stand"),
    ("nightstand", lambda p: nightstand(p, 1000), "the nightstand right of the bed"),
    ("lamp", lambda p: lamp(p, 1134), "its lamp"),
    ("alarm-clock", alarm_clock, "a flip alarm clock, beside it"),
    ("glasses", glasses, "a pair of glasses, in front of the lamp"),
    ("bed", bed, "the bed, facing us: its base and its mattress", (760, 878)),
    ("headboard", headboard, "its headboard, upholstered, channelled, scalloped along the top"),
    ("pillow", lambda p: pillow(p, 566), "a pillow"),
    ("pillow", lambda p: pillow(p, 770), "a pillow, the other"),
    ("comforter", comforter, "the comforter, the sheet turned down over its top"),
    ("belt", belt, "a belt, dropped on the comforter"),
    ("tie", tie, "a tie, laid on the comforter"),
    ("suitcase", suitcase, "the suitcase, standing below the bathrobe"),
    ("purse", purse, "a purse on the floor"),
    ("slipper", lambda p: slipper(p, 594, 992), "a slipper, in front of the bed"),
    ("slipper", lambda p: slipper(p, 744, 1004), "a slipper, the other"),
]


def room(lines):
    """The ceiling, the wall and its stripes, the skirting and the floor."""
    w = lines.append
    w(svg_comment("the wall, papered in broad sage stripes, and the ceiling over it"))
    w(f'\t<rect width="1536" height="1024" fill="{WALL}" />')
    stripes = "".join(f"M{x} 48h48V740h-48Z" for x in range(24, 1536, 96))
    w(f'\t<path d="{stripes}" fill="{WALL_STRIPE}" />')
    w('\t<rect width="1536" height="40" fill="#f4f1ea" />')
    w('\t<rect y="36" width="1536" height="14" fill="#e9e3d7" />')
    w('\t<rect y="48" width="1536" height="3" fill="#d8d0c0" />')
    w("")
    w(svg_comment("the skirting and the floorboards"))
    w(f'\t<rect y="756" width="1536" height="268" fill="{FLOOR}" />')
    w(f'\t<path d="M0 806H1536M0 864H1536M0 930H1536M0 1004H1536" stroke="{FLOOR_LINE}" '
      'stroke-width="3" />')
    w('\t<path d="M220 756V806M860 756V806M1300 756V806M80 806V864M640 806V864M1180 806V864'
      'M420 864V930M1000 864V930M1420 864V930M160 930V1004M760 930V1004M1260 930V1004'
      f'M540 1004V1024M1100 1004V1024" stroke="{FLOOR_LINE}" stroke-width="3" />')
    w('\t<rect y="730" width="1536" height="26" fill="#f5f3ee" />')
    w('\t<rect y="752" width="1536" height="4" fill="#e2ddd2" />')


def main():
    svg_out = ROOT / f"public/scenes/{SCENE}/basic.svg"
    scene_file = ROOT / f"scenes/{SCENE}.json"
    svg_out.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    w = lines.append
    w('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1536 1024" width="1536" height="1024">')
    w(svg_comment("Ruya's bedroom, drawn by art/bedroom/basic.py: change the script and "
                  "run it again, rather than this file."))
    w("")
    room(lines)

    regions = []
    for thing, draw, comment, *at in THINGS:
        p = Pile()
        draw(p)
        w("")
        w(svg_comment(comment))
        for el in p.els:
            w("\t" + el)
        ring = simplify(hull(p.pts))
        d = "M" + "L".join(f"{x} {y}" for x, y in ring) + "Z"
        regions.append({"thing": thing, "d": d, "at": at[0] if at else None})
    w("</svg>")
    svg_out.write_text("\n".join(lines) + "\n")

    # the basic style's regions, in the scene file's own layout, one a line
    text = scene_file.read_text()
    block_re = re.compile(r'("basic": \{\n\t\t\t"picture": [^\n]*\n\t\t\t"regions": \[\n)(.*?)(\t\t\t\])',
                          re.S)
    if not block_re.search(text):
        sys.exit(f"no basic regions in {scene_file}")

    def row(r):
        at = f', "at": [{r["at"][0]}, {r["at"][1]}]' if r["at"] else ""
        return f'\t\t\t\t{{ "thing": "{r["thing"]}", "d": "{r["d"]}"{at} }}'

    rows = ",\n".join(row(r) for r in regions)
    scene_file.write_text(block_re.sub(lambda m: m.group(1) + rows + "\n" + m.group(3), text, count=1))
    print(f"{svg_out.relative_to(ROOT)}: {svg_out.stat().st_size} bytes; {len(regions)} regions in "
          f"{scene_file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
