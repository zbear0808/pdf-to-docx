"""Figures for lesson "5.9" (lessons/5.9.yaml). Given ink prints on both copies; answer ink is red, key only.
Solids are oblique line drawings with hidden edges dashed. Loop:
uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.9
"""
import numpy as np

from lesson_builder.figures import Figure, figure

S = '5.9'

DEPTH = np.array([np.cos(np.radians(40)), np.sin(np.radians(40))])
HID = 0.8          # line width for hidden (dashed) edges
AXIS = 2.2         # line width for a rotation axis


def ellipse(c, rx, ry, t0=0.0, t1=2 * np.pi, n=80):
    t = np.linspace(t0, t1, n)
    return np.c_[c[0] + rx * np.cos(t), c[1] + ry * np.sin(t)]


def vcyl(f: Figure, c, r, h, tilt=0.3, layer="given", back=True):
    """Upright cylinder, bottom center c: full top ellipse, bottom front half solid, back half dashed
    (back=False leaves the hidden back half out, for flat solids where it would cross the top face)."""
    c = np.asarray(c, float)
    ry = tilt * r
    f.poly(ellipse(c + (0, h), r, ry), layer=layer)
    f.poly(ellipse(c, r, ry, np.pi, 2 * np.pi), closed=False, layer=layer)
    if back:
        f.poly(ellipse(c, r, ry, 0, np.pi), closed=False, layer=layer, dashed=True, lw=HID)
    f.seg(c + (-r, 0), c + (-r, h), layer=layer)
    f.seg(c + (r, 0), c + (r, h), layer=layer)


def vring(f: Figure, c, R, r, h, tilt=0.3, layer="given", back=True):
    """Upright hollow cylinder (a ring), bottom center c: outer radius R, hole radius r, height h."""
    c = np.asarray(c, float)
    vcyl(f, c, R, h, tilt, layer, back)
    f.poly(ellipse(c + (0, h), r, tilt * r), layer=layer)
    f.seg(c + (-r, h), c + (-r, 0), layer=layer, dashed=True, lw=HID)
    f.seg(c + (r, h), c + (r, 0), layer=layer, dashed=True, lw=HID)
    f.poly(ellipse(c, r, tilt * r, np.pi, 2 * np.pi), closed=False, layer=layer, dashed=True, lw=HID)


def htube(f: Figure, c, R, r, L, tilt=0.32, layer="given"):
    """Cylinder lying on its side: back end centered at c, front end at c + (L, 0), outer radius R, hole
    radius r (r = 0 for a solid cylinder). Front end in full; the back end's right half and the hole dashed."""
    c = np.asarray(c, float)
    front = c + (L, 0)
    f.poly(ellipse(front, tilt * R, R), layer=layer)
    f.poly(ellipse(c, tilt * R, R, np.pi / 2, 3 * np.pi / 2), closed=False, layer=layer)
    f.poly(ellipse(c, tilt * R, R, -np.pi / 2, np.pi / 2), closed=False, layer=layer, dashed=True, lw=HID)
    f.seg(c + (0, R), front + (0, R), layer=layer)
    f.seg(c + (0, -R), front + (0, -R), layer=layer)
    if r > 0:
        f.poly(ellipse(front, tilt * r, r), layer=layer)
        f.seg(c + (0, r), front + (0, r), layer=layer, dashed=True, lw=HID)
        f.seg(c + (0, -r), front + (0, -r), layer=layer, dashed=True, lw=HID)
    return front


def box(f: Figure, o, w, h, d, layer="given"):
    """Oblique box: front face w by h at o, depth d along DEPTH; the three hidden edges dashed."""
    o = np.asarray(o, float)
    dv = DEPTH * d
    a, b, cc, e = o, o + (w, 0), o + (w, h), o + (0, h)
    f.poly([a, b, cc, e], layer=layer)
    f.poly([e, e + dv, cc + dv, cc], closed=False, layer=layer)
    f.poly([cc + dv, b + dv, b], closed=False, layer=layer)
    for p, q in ((a, a + dv), (a + dv, b + dv), (a + dv, e + dv)):
        f.seg(p, q, layer=layer, dashed=True, lw=HID)
    return a, b, cc, e, dv


def rot_grid(f: Figure, x0, x1, y0, y1, rect, axis, layer="given"):
    """Grid with a thick rotation axis ('v' at x = 0 or 'h' at y = 0) and a shaded figure (polygon)."""
    f.grid(x0, x1, y0, y1, 1, lw=0.3, layer=layer)
    f.poly(rect, fill="0.85", layer=layer, lw=1.3)
    if axis == "v":
        f.seg((0, y0), (0, y1), lw=AXIS, layer=layer)
    else:
        f.seg((x0, 0), (x1, 0), lw=AXIS, layer=layer)


# ---------------------------------------------------------------- handout

@figure(f"{S}_containers")
def containers() -> Figure:
    """Cylinder (diameter 6 cm, height 10 cm) and prism (4 pi cm by 9 cm base, 10 cm tall). 1 cm = 0.1."""
    s = 0.1
    r, h = 3 * s, 10 * s
    w, d = 4 * np.pi * s, 9 * s
    assert np.isclose(np.pi * 3 ** 2, 9 * np.pi) and np.isclose(4 * np.pi * 9, 36 * np.pi)
    f = Figure(width_in=2.7, height_in=1.35)
    vcyl(f, (0, 0), r, h)
    f.seg((-r, h), (r, h), dashed=True, lw=HID)
    f.label((0, h + 0.3 * r), "6 cm", direction=(0, 1), italic=False, size=10, offset_pt=7)
    f.label((-r, h / 2), "10 cm", direction=(-1, 0), italic=False, size=10, offset_pt=17)
    a, b, cc, e, dv = box(f, (1.35, 0), w, h, d * 0.5)
    f.label((a + b) / 2, r"$4\pi$ cm", direction=(0, -1), italic=False, size=10, offset_pt=8)
    f.label((a + e) / 2, "10 cm", direction=(-1, 0), italic=False, size=10, offset_pt=17, )
    f.label((b + b + dv) / 2, "9 cm", direction=(1, -0.5), italic=False, size=10, offset_pt=13)
    return f


# Figure A: L-shape against the axis; Figure B: a 2-by-6 rectangle 3 units from the axis.
FIG_A = [(0, 0), (5, 0), (5, 3), (2, 3), (2, 6), (0, 6)]
FIG_B = [(3, 0), (5, 0), (5, 6), (3, 6)]


@figure(f"{S}_figA")
def fig_a() -> Figure:
    # stacked cylinders: radius 5 height 3 under radius 2 height 3
    assert np.isclose(np.pi * 25 * 3 + np.pi * 4 * 3, 87 * np.pi)
    f = Figure(width_in=1.3, height_in=1.2)
    rot_grid(f, -1, 7, -1, 7, FIG_A, "v")
    f.text((-0.5, 7.6), "A", size=11)
    return f


@figure(f"{S}_figB")
def fig_b() -> Figure:
    # hollow cylinder: outer radius 5, hole radius 3, height 6
    assert np.isclose(np.pi * (25 - 9) * 6, 96 * np.pi)
    f = Figure(width_in=1.3, height_in=1.2)
    rot_grid(f, -1, 7, -1, 7, FIG_B, "v")
    f.text((-0.5, 7.6), "B", size=11)
    return f


@figure(f"{S}_notes")
def notes() -> Figure:
    """IL summary: a 5 by 3 rectangle 1 unit above a horizontal axis makes a tube: outer 4, hole 1, length 5."""
    s = 0.4
    R, r, L = 4 * s, 1 * s, 5 * s
    assert np.isclose(np.pi * 16 * 5 - np.pi * 1 * 5, 75 * np.pi)
    f = Figure(width_in=1.7, height_in=1.5)
    front = htube(f, (0, 0), R, r, L)
    f.seg(front, front + (0, -R), dashed=True, lw=HID)
    f.seg(front, front + (0, r), dashed=True, lw=HID)
    f.label((L / 2, R), "5", direction=(0, 1), italic=False, size=10, offset_pt=7)
    f.label(front + (0, -R / 2), "4", direction=(1, 0), italic=False, size=10, offset_pt=17)
    f.label(front + (0, r / 2), "1", direction=(1, 0.4), italic=False, size=10, offset_pt=8)
    return f


# ---------------------------------------------------------------- practice

@figure(f"{S}_p1")
def p1() -> Figure:
    """A 6 by 3 rectangle on a horizontal axis; key: the cylinder it makes (radius 3, length 6)."""
    assert np.isclose(np.pi * 3 ** 2 * 6, 54 * np.pi)
    f = Figure(width_in=3.3, height_in=0.9)
    rot_grid(f, 0, 12, -1, 4, [(3, 0), (9, 0), (9, 3), (3, 3)], "h")
    c = np.array([14.5, 1.5])
    front = htube(f, c, 3, 0, 6, layer="answer")
    f.seg(front, front + (0, 3), layer="answer", dashed=True, lw=HID)
    f.label(front + (0, 1.5), "3", direction=(1, 0), italic=False, size=11, offset_pt=10, layer="answer")
    f.label(c + (3, 3), "6", direction=(0, 1), italic=False, size=11, offset_pt=8, layer="answer")
    return f


# Practice 2 panels: (name, axis, rectangle). Inner radius = gap to the axis, ring width = side across.
PANELS = [
    ("A", "h", (1, 1, 7, 3)),       # inner 1, outer 3, length 6 -> solid 3
    ("B", "v", (1, 0, 7, 2)),       # inner 1, outer 7, height 2 -> solid 2
    ("C", "v", (2, 0, 6, 2)),       # inner 2, outer 6, height 2 -> solid 4
    ("D", "h", (0, 2, 4, 4)),       # inner 2, outer 4, length 4 -> solid 1
]
# solids 1-4: (kind, outer R, hole r, length or height, labels in the source)
SOLIDS = [("h", 4, 2, 4), ("v", 7, 1, 2), ("h", 3, 1, 6), ("v", 6, 2, 2)]
MATCH = {"A": 3, "B": 2, "C": 4, "D": 1}


def _solid_of(axis, x0, y0, x1, y1):
    if axis == "h":
        return ("h", y1, y0, x1 - x0)
    return ("v", x1, x0, y1 - y0)


for nm, ax_, rc in PANELS:
    assert _solid_of(ax_, *rc) == SOLIDS[MATCH[nm] - 1], nm


@figure(f"{S}_p2")
def p2() -> Figure:
    """Top row: figures A-D on grids with a thick axis. Bottom row: solids 1-4 (each drawn to its own scale)."""
    f = Figure(width_in=5.6, height_in=2.3)
    gap = 10.5
    for i, (nm, ax_, (x0, y0, x1, y1)) in enumerate(PANELS):
        ox = i * gap
        rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if ax_ == "h":
            pts = [(x + ox, y) for x, y in rect]
            f.grid(ox, ox + 8, -1, 5, 1, lw=0.3)
            f.poly(pts, fill="0.85", lw=1.3)
            f.seg((ox, 0), (ox + 8, 0), lw=AXIS)
        else:
            pts = [(x + ox + 1, y) for x, y in rect]
            f.grid(ox, ox + 8, -1, 5, 1, lw=0.3)
            f.poly(pts, fill="0.85", lw=1.3)
            f.seg((ox + 1, -1), (ox + 1, 5), lw=AXIS)
        f.text((ox + 4, 6.0), nm, size=11, fixed=True)
    base = -13.2
    for i, (kind, R, r, L) in enumerate(SOLIDS):
        ox = i * gap + 4
        f.text((ox, -4.6), f"Solid {i + 1}", size=10, fixed=True)
        if kind == "h":
            sc = 0.8
            c = np.array([ox - L * sc / 2, base + 2.9])
            front = htube(f, c, R * sc, r * sc, L * sc)
            f.seg(front, front + (0, R * sc), dashed=True, lw=HID)
            f.label(c + (L * sc / 2, R * sc), str(L), direction=(0, 1), italic=False, size=10, offset_pt=6)
            f.label(front + (0, (r + R) * sc / 2), str(R - r), direction=(1, 0), italic=False, size=10, offset_pt=9)
            f.label(front + (0, r * sc / 2), str(r), direction=(1, 0), italic=False, size=10, offset_pt=9)
        else:
            sc = 4.2 / R
            c = np.array([ox, base + 1.0])
            vring(f, c, R * sc, r * sc, L * 0.9, tilt=0.5, back=False)
            top = c + (0, L * 0.9)
            f.seg(top, top + (R * sc, 0), dashed=True, lw=HID)
            f.seg(top, top - (r * sc, 0), dashed=True, lw=HID)
            f.label(top + ((r + R) * sc / 2, 0), str(R - r), direction=(0, 1), italic=False, size=9, offset_pt=7)
            f.label(top + (-r * sc, 0), str(r), direction=(-1, 0), italic=False, size=10, offset_pt=6)
            f.label(c + (R * sc, L * 0.45), str(L), direction=(1, 0), italic=False, size=10, offset_pt=7)
    return f
