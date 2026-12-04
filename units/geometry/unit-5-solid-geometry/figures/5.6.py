"""Figures for lesson "5.6" (lessons/5.6.yaml), Scaling solids.
Solids are oblique (cabinet) drawings: front face true shape, depth at 30 degrees and half length, hidden
edges dashed. Depth labels use f.text (not side_label), since the depth is drawn at half length. Opaque stacks of cubes are drawn back to front with white faces (painter's order).
Loop: uv run lesson-builder figs <unit> -l "5.6" (0 errors, no label warnings).
"""
import numpy as np

from lesson_builder.figures import Figure, P, figure

S = '5.6'
DEPTH = 0.5 * np.array((np.cos(np.radians(30)), np.sin(np.radians(30))))


def _pt(x, y, z):
    """3-D point (x right, y up, z back) to the drawing plane."""
    return np.array((x, y), float) + z * DEPTH


def _box(f, x0, y0, w, h, d, lw=None):
    """Wire box: front face at z = 0, lower-left corner (x0, y0); hidden edges dashed."""
    c = {(i, j, k): _pt(x0 + i * w, y0 + j * h, k * d) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    hidden = (0, 0, 1)
    edges = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)),
             ((0, 1, 1), (1, 1, 1)), ((1, 0, 1), (1, 1, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1)),
             ((1, 0, 0), (1, 0, 1)), ((0, 0, 1), (1, 0, 1)), ((0, 0, 1), (0, 1, 1)), ((0, 0, 0), (0, 0, 1))]
    for a, b in edges:
        f.seg(c[a], c[b], lw=lw, dashed=hidden in (a, b))
    return c


def _cubes(f, cells):
    """Opaque unit cubes at integer (x, y, z) cells, drawn back to front, bottom to top, left to right."""
    from matplotlib.patches import Polygon

    faces = []
    for x, y, z in sorted(cells, key=lambda t: (-t[2], t[0], t[1])):
        faces.append([_pt(x + 1, y, z), _pt(x + 1, y, z + 1), _pt(x + 1, y + 1, z + 1), _pt(x + 1, y + 1, z)])
        faces.append([_pt(x, y + 1, z), _pt(x + 1, y + 1, z), _pt(x + 1, y + 1, z + 1), _pt(x, y + 1, z + 1)])
        faces.append([_pt(x, y, z), _pt(x + 1, y, z), _pt(x + 1, y + 1, z), _pt(x, y + 1, z)])
    pts = np.vstack(faces)

    def draw(ax, c):
        for n, face in enumerate(faces):
            ax.add_patch(Polygon(face, closed=True, facecolor="white", edgecolor=c, lw=1.0, zorder=3 + n * 1e-3))
    f.custom(draw, extent=[pts.min(axis=0), pts.max(axis=0)])


# Warm-up: four cubes (edges 1 m, 2 m, 4 m, 1/2 cm), not drawn to scale.
CUBES = [("A", "1 m", 0.8), ("B", "2 m", 1.1), ("C", "4 m", 1.5), ("D", r"$\frac{1}{2}$ cm", 0.6)]


@figure(f"{S}_warmup")
def warmup() -> Figure:
    f = Figure(width_in=3.6, height_in=1.6, to_scale=False)
    x = 0.0
    for name, edge, s in CUBES:
        _box(f, x, 0, s, s, s)
        f.side_label(_pt(x, 0, 0), _pt(x + s, 0, 0), edge, center=_pt(x + s / 2, s, 0))
        f.text(_pt(x + s / 2, s, s) + (0, 0.3), name, size=11)
        x += s * (1 + DEPTH[0]) + 0.45
    return f


# Problem 1: a 2 by 2 by 2 cube made of unit cubes.
CELLS2 = [(i, j, k) for i in range(2) for j in range(2) for k in range(2)]
assert len(CELLS2) == 8


@figure(f"{S}_cube2")
def cube2() -> Figure:
    f = Figure(width_in=1.6, height_in=1.6)
    _cubes(f, CELLS2)
    f.side_label(_pt(0, 0, 0), _pt(2, 0, 0), "2", center=_pt(1, 2, 0))
    f.side_label(_pt(0, 0, 0), _pt(0, 2, 0), "2", center=_pt(1, 1, 0))
    return f


# Problem 3: a 5 by 3 by 4 rectangular prism (V = 60, SA = 94).
assert 3 * 4 * 5 == 60 and 2 * (3 * 4 + 3 * 5 + 4 * 5) == 94
assert 9 * 12 * 15 == 1620 and 2 * (9 * 12 + 9 * 15 + 12 * 15) == 846


@figure(f"{S}_prism")
def prism() -> Figure:
    f = Figure(width_in=2.2, height_in=1.5)
    c = _box(f, 0, 0, 5, 3, 4)
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "5", center=c[(0, 1, 0)])
    f.side_label(c[(0, 0, 0)], c[(0, 1, 0)], "3", center=c[(1, 0, 0)])
    f.text((c[(1, 0, 0)] + c[(1, 0, 1)]) / 2 + (0.55, -0.15), "4")
    return f


# Problem 4: a stepped solid filled with unit cubes (heights 3, 2, 1; two deep).
CELLS4 = [(i, j, k) for i, hgt in enumerate((3, 2, 1)) for j in range(hgt) for k in range(2)]
assert len(CELLS4) == 12


@figure(f"{S}_blocks")
def blocks() -> Figure:
    f = Figure(width_in=1.3, height_in=1.1)
    _cubes(f, CELLS4)
    return f


# Problem 6: triangular prism, right-triangle base with legs 3 and 4, length 6 (SA 84, V 36).
assert 0.5 * 3 * 4 * 6 == 36 and 2 * 6 + (3 + 4 + 5) * 6 == 84
assert 84 * 4 ** 2 == 1344 and 36 * 4 ** 3 == 2304


@figure(f"{S}_triprism")
def triprism() -> Figure:
    f = Figure(width_in=1.3, height_in=0.9)
    O, X, Y = _pt(0, 0, 0), _pt(4, 0, 0), _pt(0, 3, 0)
    O2, X2, Y2 = _pt(0, 0, 6), _pt(4, 0, 6), _pt(0, 3, 6)
    f.poly([O, X, Y])
    f.seg(X, X2)
    f.seg(Y, Y2)
    f.seg(X2, Y2)
    for a, b in ((O, O2), (O2, X2), (O2, Y2)):
        f.seg(a, b, dashed=True)
    f.right_angle(O, X, Y, size=0.4)
    return f
