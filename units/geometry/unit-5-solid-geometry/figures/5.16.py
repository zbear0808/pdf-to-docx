"""Figures for lesson "5.16" (lessons/5.16.yaml). Given ink prints on both copies; answer ink is red, key only.
Solids use lesson_builder.figures.solids (oblique view, hidden edges dashed). Loop:
uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.16
"""
import numpy as np

from lesson_builder.figures import Figure, figure
from lesson_builder.figures import solids as so

S = '5.16'
AXIS = 2.2


def sa(w, d, h):
    return 2 * (w * d + w * h + d * h)


def labeled_box(f: Figure, w, d, h, at, labels, size=10):
    """Box w (right) by d (back) by h (up); labels = (width, height, depth) texts on the front-bottom,
    front-left and bottom-right depth edges."""
    b = so.box(f, w, d, h, at=at)
    c = b["corner"]
    mid = (c[(0, 0, 0)] + c[(1, 1, 1)]) / 2
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], labels[0], center=mid, size=size, offset_pt=7)
    f.side_label(c[(0, 0, 0)], c[(0, 0, 1)], labels[1], center=mid, size=size, offset_pt=8)
    so.depth_label(f, c[(1, 0, 0)], c[(1, 1, 0)], labels[2], center=mid, size=size, offset_pt=8)
    return b


# ---------------------------------------------------------------- handout

@figure(f"{S}_box")
def box_wu() -> Figure:
    """Warm-up: a 5 by 2 by 3 cm box: volume 30, surface area 62."""
    assert 5 * 2 * 3 == 30 and sa(5, 2, 3) == 62
    f = Figure(width_in=1.7, height_in=1.15)
    labeled_box(f, 5, 2, 3, (0, 0, 0), ("5 cm", "3 cm", "2 cm"))
    return f


@figure(f"{S}_animals")
def animals() -> Figure:
    """Problem 3: elephant as a sphere (radius 4.5 ft) and snake as a cylinder lying down (3 ft long, radius
    0.1 ft). The two are drawn at different scales, so their labels are plain text (no to-scale check)."""
    ve, se = 4 / 3 * np.pi * 4.5 ** 3, 4 * np.pi * 4.5 ** 2
    vs, ss = np.pi * 0.1 ** 2 * 3, 2 * np.pi * 0.1 ** 2 + 2 * np.pi * 0.1 * 3
    assert round(ve, 1) == 381.7 and round(se, 1) == 254.5
    assert round(vs, 3) == 0.094 and round(ss, 2) == 1.95
    assert round(se / ve, 2) == 0.67 and round(ss / vs, 1) == 20.7
    f = Figure(width_in=1.9, height_in=1.6)
    sp = so.sphere(f, (0, 0), 1.0)
    f.seg(sp["center"], sp["center"] + (0, 1.0), lw=0.9)
    f.dots([sp["center"]], size=8)
    f.text((0, -1.4), "elephant", size=9, fixed=True)
    f.text((0, -1.85), "radius 4.5 ft", size=9, fixed=True)
    R, L, x0, y0 = 0.07, 0.67, 2.0, 0.0
    so.ellipse(f, (x0, y0), R * 0.35, R, front="left", back="dashed")
    so.ellipse(f, (x0 + L, y0), R * 0.35, R, front="right", back="solid")
    f.seg((x0, y0 + R), (x0 + L, y0 + R))
    f.seg((x0, y0 - R), (x0 + L, y0 - R))
    f.text((x0 + L / 2, -1.4), "snake", size=9, fixed=True)
    f.text((x0 + L / 2, -1.85), "3 ft long", size=9, fixed=True)
    f.text((x0 + L / 2, -2.3), "radius 0.1 ft", size=9, fixed=True)
    return f


# Cool-down prisms: (name, width, depth, height); all volume 216. Drawn 1 unit = 1 unit.
COOL = [("A", 6, 6, 6), ("B", 4, 4, 13.5), ("C", 1, 16, 13.5)]


@figure(f"{S}_cool")
def cool() -> Figure:
    for _, w, d, h in COOL:
        assert np.isclose(w * d * h, 216)
    assert [sa(w, d, h) for _, w, d, h in COOL] == [216, 248, 491]
    f = Figure(width_in=3.2, height_in=2.3)
    x = 0.0
    for nm, w, d, h in COOL:
        labeled_box(f, w, d, h, (x, 0, 0), (str(w), f"{h:g}", str(d)), size=10)
        f.text((x + w / 2, 20.0), nm, size=11, fixed=True)
        x += w + d * so.CABINET.depth[0] + 3.2
    return f


# ---------------------------------------------------------------- practice

@figure(f"{S}_p1")
def p1() -> Figure:
    """Practice 1: cube, tall prism, sphere, cylinder (same volume in the problem; picture only)."""
    f = Figure(width_in=3.4, height_in=1.15)
    so.box(f, 1.5, 1.5, 1.5, at=(0, 0, 0))
    so.box(f, 0.8, 0.8, 2.3, at=(2.6, 0, 0))
    so.sphere(f, (5.2, 0.9), 0.9)
    so.cylinder(f, (7.5, 0.0), 0.65, 2.2)
    for x, nm in ((1.05, "A"), (3.2, "B"), (5.2, "C"), (7.5, "D")):
        f.text((x, 2.85), nm, size=10, fixed=True)
    return f


# Practice 4: pentagon against a vertical axis: a 2 by 2 square on top of a right triangle (legs 2 across, 3 up).
P4 = [(0, 0), (2, 3), (2, 5), (0, 5)]


@figure(f"{S}_p4")
def p4() -> Figure:
    v_cyl = np.pi * 2 ** 2 * 2
    v_cone = np.pi * 2 ** 2 * 3 / 3
    assert np.isclose(v_cyl + v_cone, 12 * np.pi) and round(12 * np.pi, 1) == 37.7
    f = Figure(width_in=1.25, height_in=1.25)
    f.grid(-3, 4, -1, 6, 1, lw=0.3)
    f.poly(P4, fill="0.85", lw=1.3)
    f.seg((0, -1), (0, 6), lw=AXIS)
    return f
