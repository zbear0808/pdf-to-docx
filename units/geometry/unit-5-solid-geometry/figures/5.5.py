"""Figures for lesson "5.5" (lessons/5.5.yaml), Scaling and unscaling.
Given ink (layer="given") prints on the student copy and the key; answer ink (layer="answer") is red, key only.
Loop: uv run lesson-builder figs <unit> -l "5.5" (0 errors, no label warnings).
"""
import numpy as np

from lesson_builder.figures import Figure, P, dist, figure
from lesson_builder.figures.stats import Scale, chart_axes

S = '5.5'


def _grid(f, sc, x1, y1, dx, dy):
    for x in np.arange(0, x1 + 1e-9, dx):
        f.seg(sc.pt(x, 0), sc.pt(x, y1), lw=0.3)
    for y in np.arange(0, y1 + 1e-9, dy):
        f.seg(sc.pt(0, y), sc.pt(x1, y), lw=0.3)


def _curve(f, sc, fn, x0, x1, layer="given", lw=1.4):
    xs = np.linspace(x0, x1, 200)
    pts = sc.pts(xs, fn(xs))

    def draw(ax, c):
        ax.plot(pts[:, 0], pts[:, 1], color=c, lw=lw)
    f.custom(draw, layer=layer, extent=[pts.min(axis=0), pts.max(axis=0)])


# Problem 3: plot area (x) vs scale factor (y) for a painting of area 1; read x = 12.
TABLE = [(1, 1), (2, np.sqrt(2)), (4, 2), (9, 3), (16, 4), (25, 5)]
assert all(np.isclose(y * y, x) for x, y in TABLE)
assert round(np.sqrt(12), 1) == 3.5


@figure(f"{S}_graph")
def graph() -> Figure:
    sc = Scale(sx=0.1, sy=0.3)
    f = Figure(width_in=3.9, height_in=2.6)
    _grid(f, sc, 25, 5, 1, 0.5)
    chart_axes(f, (0, 25, 5), (0, 5, 1), sc, xlabel="area (sq ft)", ylabel="scale factor")
    f.dots([sc.pt(1, 1)], size=12)
    f.dots([sc.pt(x, y) for x, y in TABLE[1:]], layer="answer", size=12)
    _curve(f, sc, np.sqrt, 0, 25, layer="answer")
    y12 = np.sqrt(12)
    f.seg(sc.pt(12, 0), sc.pt(12, y12), layer="answer", dashed=True)
    f.seg(sc.pt(12, y12), sc.pt(0, y12), layer="answer", dashed=True)
    return f


# QuickNotes: y = sqrt(x), 0-16.
@figure(f"{S}_notes")
def notes() -> Figure:
    sc = Scale(sx=0.1, sy=0.3)
    f = Figure(width_in=2.4, height_in=1.95)
    _grid(f, sc, 16, 4, 2, 1)
    chart_axes(f, (0, 16, 4), (0, 4, 1), sc, xlabel="area (sq units)", ylabel="scale factor", size=8)
    _curve(f, sc, np.sqrt, 0, 16)
    f.dots([sc.pt(x, np.sqrt(x)) for x in (1, 4, 9, 16)], size=10)
    return f


# Practice 3: triangle with area 6 and perimeter 12, four graphs.
PANELS = {
    "A": ((0, 70, 20), (0, 3, 1), lambda x: np.sqrt(x / 6), (0, 70)),     # area x, scale factor y
    "B": ((0, 70, 20), (0, 6, 2), lambda x: x / 12, (0, 70)),             # perimeter x, scale factor y
    "C": ((0, 6, 2), (0, 70, 20), lambda x: 12 * x, (0, 70 / 12)),        # scale factor x, perimeter y
    "D": ((0, 3, 1), (0, 60, 20), lambda x: 6 * x ** 2, (0, np.sqrt(10))),  # scale factor x, area y
}
assert np.isclose(PANELS["A"][2](54), 3) and np.isclose(PANELS["D"][2](3), 54)
assert np.isclose(PANELS["B"][2](24), 2) and np.isclose(PANELS["C"][2](2), 24)


@figure(f"{S}_p3")
def p3() -> Figure:
    f = Figure(width_in=3.3, height_in=2.6)
    w, h = 1.1, 0.75
    spots = {"A": (0.0, 1.35), "B": (1.75, 1.35), "C": (0.0, 0.0), "D": (1.75, 0.0)}
    for name, (xa, ya, fn, (lo, hi)) in PANELS.items():
        ox, oy = spots[name]
        sx, sy = w / xa[1], h / ya[1]
        sc = Scale(x0=-ox / sx, y0=-oy / sy, sx=sx, sy=sy)
        chart_axes(f, xa, ya, sc, size=8)
        _curve(f, sc, fn, lo, hi, lw=1.2)
        f.text(sc.pt(xa[1] * 0.5, ya[1] * 1.22), f"Graph {name}", size=9)
    return f


# Practice 5 (Unit 4 review): right angle C, AC = 28, CB = 45, AB = 53.
TC, TA, TB = P((0, 0), (0, 28), (45, 0))
assert np.isclose(dist(TA, TB), 53)


@figure(f"{S}_p5")
def p5() -> Figure:
    f = Figure(width_in=2.6, height_in=1.6)
    f.poly([TA, TB, TC])
    f.dots([TA, TB, TC])
    f.right_angle(TC, TA, TB, size=3)
    f.arc(TA, TC, TB, r=6)
    f.side_label(TC, TA, "28", center=TB)
    f.side_label(TC, TB, "45", center=TA)
    f.side_label(TA, TB, "53", center=TC)
    f.label_poly([TA, TB, TC], "ABC")
    return f
