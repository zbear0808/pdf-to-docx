"""Figures for lesson "5.7" (lessons/5.7.yaml). Given ink prints on both copies; answer ink is red, key only.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.7
"""
import numpy as np

from lesson_builder.figures import Figure, figure
from lesson_builder.figures.coordinate import num_label

S = '5.7'

DEPTH = np.array([np.cos(np.radians(40)), np.sin(np.radians(40))]) * 0.5   # oblique depth per unit edge


def cube(f: Figure, o, s, layer="given"):
    """Oblique cube with front face [o, o + s]^2; the three hidden edges at the back-bottom-left are dashed.
    Returns the front-bottom edge (a, b) and the front-right edge for labels."""
    o = np.asarray(o, float)
    d = DEPTH * s
    a, b, c, e = o, o + (s, 0), o + (s, s), o + (0, s)          # front: bottom-left, bottom-right, top-right, top-left
    a2, b2, c2, e2 = a + d, b + d, c + d, e + d
    f.poly([a, b, c, e], layer=layer)
    f.poly([e, e2, c2, c], closed=False, layer=layer)
    f.poly([c2, b2, b], closed=False, layer=layer)
    for p, q in ((a, a2), (a2, b2), (a2, e2)):
        f.seg(p, q, layer=layer, dashed=True, lw=0.8)
    return (a, b), (b, c)


@figure(f"{S}_warmup")
def warmup() -> Figure:
    """A 1-unit cube and a cube with edge k (drawn at 2.2): the warm-up's dilation."""
    f = Figure(width_in=1.9, height_in=1.25)
    (a, b), _ = cube(f, (0, 0), 0.6)
    f.side_label(a, b, "1", center=(0.3, 1.0), offset_pt=8, size=11)
    (a2, b2), (r1, r2) = cube(f, (1.2, 0), 1.6)
    f.side_label(a2, b2, "k", center=(2.0, 2.0), offset_pt=8, italic=True, size=11)
    assert np.isclose(np.linalg.norm(b - a), 0.6) and np.isclose(np.linalg.norm(b2 - a2), 1.6)
    return f


# Graph of k = cube root of V. Data units: X = V / 2 (V from 0 to 28), Y = 4k (k from 0 to 3.5),
# so one grid square is 2 cubic feet across and 0.25 up.
VX, KY = 0.5, 4.0


def gpt(v, k):
    return np.array([v * VX, k * KY])


@figure(f"{S}_graph")
def graph() -> Figure:
    f = Figure(width_in=2.5, height_in=2.6)
    f.grid(0, 14, 0, 14, 1, lw=0.25)
    f.seg((0, 0), (14.6, 0), lw=1.0)
    f.seg((0, 0), (0, 14.6), lw=1.0)
    for v in range(4, 29, 4):
        num_label(f, gpt(v, 0), f"${v}$", (0, -10), size=9)
    for k in (0.5, 1, 1.5, 2, 2.5, 3, 3.5):
        num_label(f, gpt(0, k), f"${k:g}$", (-11, 0), size=9)
    num_label(f, (0, 0), "$0$", (-6, -8), size=9)
    f.text(gpt(14, 0) + (0, -3.0), "volume $V$ (cubic feet)", size=9, fixed=True)
    f.text(gpt(0, 3.5) + (1.6, 1.4), "scale factor $k$", size=9, fixed=True)
    vs = np.linspace(0, 28, 300)
    curve = np.array([gpt(v, np.cbrt(v)) for v in vs])
    assert np.isclose(np.cbrt(8), 2) and np.isclose(np.cbrt(27), 3)
    f.poly(curve, closed=False, lw=1.4)
    for v in (4, 8, 20, 24):
        k = float(np.cbrt(v))
        p = gpt(v, k)
        f.seg(gpt(v, 0), p, layer="answer", dashed=True, lw=0.8)
        f.seg(gpt(0, k), p, layer="answer", dashed=True, lw=0.8)
        f.dots([p], layer="answer", size=10)
    assert abs((np.cbrt(8) - np.cbrt(4)) - 0.41) < 0.01 and abs((np.cbrt(24) - np.cbrt(20)) - 0.17) < 0.01
    return f
