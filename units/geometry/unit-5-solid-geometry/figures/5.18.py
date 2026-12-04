"""Figures for lesson "5.18" (lessons/5.18.yaml). Given ink prints on both copies; answer ink is red, key only.
Graphs use their own x and y scales (data units = grid squares). Loop:
uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.18
"""
import numpy as np

from lesson_builder.figures import Figure, figure
from lesson_builder.figures import solids as so
from lesson_builder.figures.coordinate import num_label

S = '5.18'


def graph(f: Figure, nx, ny, xper, yper, xlab_every, ylab_every, xname, yname, size=8.5, name_dy=2.2):
    """Grid nx by ny squares; one square is xper across and yper up. Numbers every xlab_every / ylab_every
    squares; the x-axis name sits name_dy squares under the axis. Returns a map from real units to data units."""
    f.grid(0, nx, 0, ny, 1, lw=0.25)
    f.seg((0, 0), (nx + 0.5, 0), lw=1.0)
    f.seg((0, 0), (0, ny + 0.5), lw=1.0)
    for i in range(xlab_every, nx + 1, xlab_every):
        num_label(f, (i, 0), f"{i * xper:,g}", (0, -(size + 2)), size=size)
    for j in range(ylab_every, ny + 1, ylab_every):
        num_label(f, (0, j), f"{j * yper:g}", (-(size + 6), 0), size=size)
    num_label(f, (0, 0), "0", (-7, -9), size=size)
    f.text((nx / 2, -name_dy), xname, size=size, fixed=True)
    f.text((nx * 0.22, ny + 1.1), yname, size=size, fixed=True)
    return lambda x, y: np.array((x / xper, y / yper))


def curve(f: Figure, g, fn, x1, layer="given", n=300):
    xs = np.linspace(0, x1, n)
    f.poly(np.array([g(x, fn(x)) for x in xs]), closed=False, lw=1.4, layer=layer)


# ---------------------------------------------------------------- handout

@figure(f"{S}_drum")
def drum() -> Figure:
    """Warm-up: the drum, a cylinder lying on its side: diameter 2 ft, width 13 in (about 1.08 ft)."""
    v = np.pi * 1 ** 2 * 13 / 12
    assert round(v, 1) == 3.4
    R, L, t = 1.0, 13 / 12, 0.35
    f = Figure(width_in=1.3, height_in=1.25)
    so.ellipse(f, (0, 0), R * t, R, front="left", back="dashed")
    so.ellipse(f, (L, 0), R * t, R, front="right", back="solid")
    f.seg((0, R), (L, R))
    f.seg((0, -R), (L, -R))
    so.dim(f, (L + R * t + 0.25, -R), (L + R * t + 0.25, R), "2 ft", side=(1, 0), size=9)
    so.dim(f, (0, -R - 0.3), (L, -R - 0.3), "1.08 ft", side=(0, -1), size=9)
    return f


# Drum balloon: k = cube root of (V / 3.4). One square: 1,000 cubic feet across, 2 up.
def k_drum(v):
    return np.cbrt(v / 3.4)


@figure(f"{S}_graph")
def graph_drum() -> Figure:
    assert round(float(k_drum(1000)), 1) == 6.7
    assert round(float(k_drum(6000)), 1) == 12.1 and round(float(k_drum(12000)), 1) == 15.2
    assert np.isclose(k_drum(3400), 10)
    f = Figure(width_in=2.8, height_in=1.9)
    g = graph(f, 15, 8, 1000, 2, 5, 2, "volume $V$ (cubic feet)", "scale factor $k$", name_dy=3.0)
    curve(f, g, k_drum, 15000)
    return f


# Logo: k = square root of (A / 5). One square: 30 square feet across, 1 up.
def k_logo(a):
    return np.sqrt(a / 5)


@figure(f"{S}_logo")
def logo() -> Figure:
    assert round(float(k_logo(240)), 1) == 6.9 and round(1.25 * float(k_logo(240)), 1) == 8.7
    f = Figure(width_in=2.3, height_in=2.5)
    g = graph(f, 10, 10, 30, 1, 3, 2, "area $A$ (square feet)", "scale factor $k$", name_dy=2.4)
    curve(f, g, k_logo, 300)
    return f


# ---------------------------------------------------------------- practice

def k_ball(v):
    return np.cbrt(v / 14.14)


@figure(f"{S}_p1")
def p1() -> Figure:
    """Beach ball: k = cube root of (V / 14.14). One square: 500 cubic feet across, 1 up."""
    assert round(float(k_ball(5000)), 1) == 7.1 and round(1.5 * float(k_ball(5000)), 1) == 10.6
    f = Figure(width_in=2.5, height_in=1.95)
    g = graph(f, 12, 8, 500, 1, 4, 2, "volume $V$ (cubic feet)", "scale factor $k$", name_dy=3.2)
    curve(f, g, k_ball, 6000)
    return f


@figure(f"{S}_p2")
def p2() -> Figure:
    """Parallelogram with area 1: scale factor y for image area x is y = sqrt(x). Key: the curve."""
    assert [np.sqrt(x) for x in (1, 4, 9)] == [1, 2, 3]
    f = Figure(width_in=2.3, height_in=2.2)
    g = graph(f, 10, 8, 1, 0.5, 2, 2, "area $x$ (square cm)", "scale factor $y$", name_dy=2.6)
    curve(f, g, np.sqrt, 10, layer="answer")
    f.dots([g(1, 1), g(4, 2), g(9, 3)], layer="answer", size=10)
    return f
