"""Figures for lesson "5.17" (lessons/5.17.yaml). Given ink prints on both copies; answer ink is red, key only.
Solids use lesson_builder.figures.solids (oblique view, hidden edges dashed). Loop:
uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.17
"""
import numpy as np

from lesson_builder.figures import Figure, figure
from lesson_builder.figures import solids as so

S = '5.17'


# ---------------------------------------------------------------- handout

@figure(f"{S}_pillow")
def pillow() -> Figure:
    """Problem 1: pillow, 0.66 m wide, 0.51 m deep, 0.07 m tall (drawn 4 units per meter); 0.059 kg."""
    v = 0.66 * 0.51 * 0.07
    assert round(v, 4) == 0.0236 and round(0.059 / v, 1) == 2.5
    s = 4.0
    f = Figure(width_in=1.9, height_in=0.9)
    b = so.box(f, 0.66 * s, 0.51 * s, 0.07 * s)
    c = b["corner"]
    mid = (c[(0, 0, 0)] + c[(1, 1, 1)]) / 2
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "0.66 m", center=mid, size=9, offset_pt=7)
    so.height_marker(f, c[(0, 0, 0)], c[(0, 0, 1)], "0.07 m", x=-0.25, side=-1, altitude=False, size=9)
    so.depth_label(f, c[(1, 0, 0)], c[(1, 1, 0)], "0.51 m", center=mid, size=9, offset_pt=8)
    return f


@figure(f"{S}_anchor")
def anchor() -> Figure:
    """Problem 2: steel anchor, a square pyramid with base edges 0.2 m and height 0.28 m (8 units per meter)."""
    v = 0.2 ** 2 * 0.28 / 3
    assert round(v, 5) == 0.00373 and round(30 / v) == 8036
    s = 8.0
    f = Figure(width_in=1.5, height_in=1.35)
    e = 0.2 * s
    p = so.pyramid(f, [(0, 0), (e, 0), (e, e), (0, e)], 0.28 * s)
    so.height_marker(f, p["foot"], p["apex"], "0.28 m", x=-0.35, side=-1, size=9)
    bs = p["base"]
    mid = p["foot"]
    f.side_label(bs[0], bs[1], "0.2 m", center=mid + (0, 1), size=9, offset_pt=7)
    so.depth_label(f, bs[1], bs[2], "0.2 m", center=mid, size=9, offset_pt=16)
    return f


@figure(f"{S}_lime")
def lime() -> Figure:
    """Problem 4: the lime, a sphere with radius 2.5 cm and mass 90 g."""
    v = 4 / 3 * np.pi * 2.5 ** 3
    assert round(v, 1) == 65.4 and 90 / v > 1
    f = Figure(width_in=1.0, height_in=1.15)
    sp = so.sphere(f, (0, 0), 1.0)
    f.seg(sp["center"], sp["center"] + (0, 1.0), lw=0.9)
    f.dots([sp["center"]], size=8)
    f.text((0, -1.45), "radius 2.5 cm", size=9, fixed=True)
    return f


# ---------------------------------------------------------------- practice

@figure(f"{S}_p1")
def p1() -> Figure:
    """Practice 1: washer, outer diameter 3/4 in, inner diameter 1/4 in, 1/4 in thick (4 units per inch)."""
    R, r, h = 0.375, 0.125, 0.25
    v = np.pi * (R ** 2 - r ** 2) * h
    assert round(v, 4) == 0.0982 and round(5 * 0.285 * v, 2) == 0.14
    s = 4.0
    R, r, h = R * s, r * s, h * s
    t = 0.3
    f = Figure(width_in=1.5, height_in=1.3)
    so.cylinder(f, (0, 0), R, h, t=t)
    top = np.array((0.0, h))
    f.poly(np.c_[r * np.cos(np.linspace(0, 2 * np.pi, 120)), h + r * t * np.sin(np.linspace(0, 2 * np.pi, 120))])
    f.seg((-r, h), (-r, 0.0), dashed=True, lw=0.8)
    f.seg((r, h), (r, 0.0), dashed=True, lw=0.8)
    f.seg(top - (R, 0), top + (R, 0), dashed=True, lw=0.8)
    so.dim(f, (-R, h + R * t + 0.35), (R, h + R * t + 0.35), r"$\frac{3}{4}$ in", side=(0, 1), size=9)
    so.dim(f, (-r, -R * t - 0.35), (r, -R * t - 0.35), r"$\frac{1}{4}$ in", side=(0, -1), size=9)
    for x in (-r, r):
        f.seg((x, -R * t - 0.35), (x, -0.02), lw=0.5, dashed=True)
    so.dim(f, (R + 0.3, 0), (R + 0.3, h), r"$\frac{1}{4}$ in", side=(1, 0), size=9)
    return f
