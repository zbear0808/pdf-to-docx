"""Figures for lesson "5.12" (lessons/5.12.yaml), Prisms and pyramids.
Given ink prints on both copies; answer ink is red, key only.
Flat-faced solids use lesson_builder.figures.solids (oblique view, hidden edges from face normals, dashed).
Round solids: ellipses 0.3 times as tall as wide, back halves dashed; oblique cones and cylinders are local.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.12
"""
import numpy as np

from lesson_builder.figures import Figure, figure
from lesson_builder.figures import solids as so

S = '5.12'
T = so.T
THIN = 0.8


def _arc(c, rx, ry, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.c_[c[0] + rx * np.cos(t), c[1] + ry * np.sin(t)]


def _ocone(f, c, r, apex):
    """Cone with base center c (page), radius r, apex anywhere above the rim: sides tangent to the ellipse,
    the front arc between the tangent points solid, the back arc dashed."""
    c, apex = np.asarray(c, float), np.asarray(apex, float)
    a, b = r, T * r
    p = (apex - c) / (a, b)
    d = np.linalg.norm(p)
    assert d > 1.05, "apex too close to the base"
    th, dt = np.arctan2(p[1], p[0]), np.arccos(1 / d)
    t1, t2 = th + dt, th - dt + 2 * np.pi
    for t in (t1, t2):
        f.seg(c + (a * np.cos(t), b * np.sin(t)), apex)
    f.poly(_arc(c, a, b, t1, t2), closed=False)
    f.poly(_arc(c, a, b, t2, t1 + 2 * np.pi), closed=False, dashed=True, lw=THIN)
    return apex


def _ocyl(f, c, r, top):
    c, top = np.asarray(c, float), np.asarray(top, float)
    f.poly(_arc(c, r, T * r, np.pi, 2 * np.pi), closed=False)
    f.poly(_arc(c, r, T * r, 0, np.pi), closed=False, dashed=True, lw=THIN)
    f.poly(_arc(top, r, T * r, 0, 2 * np.pi, 90))
    f.seg(c + (-r, 0), top + (-r, 0))
    f.seg(c + (r, 0), top + (r, 0))


def _oprism(f, base, h, shift, at):
    """Oblique prism: convex floor `base` (x right, y back) at 3-D point `at`, top slid `shift` in x."""
    B = np.asarray(base, float)
    n = len(B)
    o = np.asarray(at, float)
    bot = [o + (x, y, 0) for x, y in B]
    top = [o + (x + shift, y, h) for x, y in B]
    faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    return so.polyhedron(f, np.array(bot + top), faces)


def _tag(f, x, y, s):
    f.text((x, y), s, size=11)


SQ = [(0, 0), (1.8, 0), (1.8, 1.8), (0, 1.8)]
TRI = [(0, 0), (1.8, 0), (0.6, 1.5)]


# ---------------------------------------------------------------- handout

@figure(f"{S}_warmup")
def warmup() -> Figure:
    """A: right square pyramid; B: right triangular prism (triangles front and back); C: right cone."""
    f = Figure(width_in=2.6, height_in=1.1)
    so.pyramid(f, SQ, 2.6, at=(0, 0, 0))
    so.prism(f, TRI, 2.0, axis="back", at=(3.2, 0, 0))
    so.cone(f, (7.6, 0.2), 1.0, 2.6)
    for x, s in ((1.2, "A"), (4.3, "B"), (7.6, "C")):
        _tag(f, x, 3.4, s)
    return f


@figure(f"{S}_cards")
def cards() -> Figure:
    """Problems 1-2: A right triangular prism, B oblique cylinder, C right square pyramid, D oblique cone,
    E oblique rectangular prism, F right cone."""
    f = Figure(width_in=5.6, height_in=1.0)
    so.prism(f, TRI, 2.0, axis="back", at=(0, 0, 0))
    _ocyl(f, (4.4, 0.25), 0.8, (5.3, 2.4))
    so.pyramid(f, SQ, 2.5, at=(7.0, 0, 0))
    _ocone(f, (11.2, 0.25), 0.85, (12.5, 2.6))
    _oprism(f, [(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], 2.2, 0.9, (14.2, 0, 0))
    so.cone(f, (18.6, 0.25), 0.85, 2.5)
    for x, s in ((1.0, "A"), (4.85, "B"), (8.2, "C"), (11.6, "D"), (15.4, "E"), (18.6, "F")):
        _tag(f, x, 3.4, s)
    return f


@figure(f"{S}_cube")
def cube() -> Figure:
    """Problem 3: left, the 3-inch cube with the three pyramids inside it (shared apex V at the top front-left
    corner; the pyramid edges through the inside dashed). Right, the three pyramids pulled apart, each in its
    place: base on the bottom, on the right face, and on the back face, all with apex V."""
    s = 3.0
    assert 3 * (s * s * s / 3) == s ** 3
    q = so.CABINET.pt
    V = (0, 0, s)
    bases = [[(0, 0, 0), (s, 0, 0), (s, s, 0), (0, s, 0)],
             [(s, 0, 0), (s, s, 0), (s, s, s), (s, 0, s)],
             [(0, s, 0), (s, s, 0), (s, s, s), (0, s, s)]]
    f = Figure(width_in=3.3, height_in=1.05)
    so.box(f, s, s, s)
    f.seg(q(V), q((s, 0, 0)))
    f.seg(q(V), q((s, s, s)))
    for p in ((s, s, 0), (0, s, 0)):
        f.seg(q(V), q(p), dashed=True, lw=THIN)
    f.side_label(q((0, 0, 0)), q((s, 0, 0)), "3 in", center=q((0, 0, s)), size=9)
    f.side_label(q((0, 0, 0)), q((0, 0, s)), "3 in", center=q((s, 0, 0)), size=9)
    for i, base in enumerate(bases):
        dx = 5.6 + i * 4.6
        verts = [np.array(p) + (dx, 0, 0) for p in base] + [np.array(V) + (dx, 0, 0)]
        faces = [[0, 1, 2, 3], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]
        so.polyhedron(f, verts, faces)
    f.text((4.95, 1.9), "=", size=12)
    return f


@figure(f"{S}_notes")
def notes() -> Figure:
    """QuickNotes: right cone, oblique cone, right square pyramid; apex labeled; dashed heights at right angles."""
    f = Figure(width_in=2.3, height_in=0.95)
    c1 = np.array((0.0, 0.0))
    so.cone(f, c1, 1.0, 2.4)
    f.seg(c1, c1 + (0, 2.4), dashed=True, lw=THIN)
    f.right_angle(c1, c1 + (0, 1), c1 + (1, 0), size=0.22)
    f.label(c1 + (0, 2.4), "apex", direction=(0, 1), italic=False, size=9, offset_pt=4)
    c2 = np.array((2.8, 0.0))
    ap = _ocone(f, c2, 1.0, c2 + (2.3, 2.4))
    foot = np.array((ap[0], 0.0))
    f.seg(ap, foot, dashed=True, lw=THIN)
    f.right_angle(foot, ap, c2, size=0.22)
    p = so.pyramid(f, SQ, 2.4, at=(6.4, 0, 0))
    f.seg(p["foot"], p["apex"], dashed=True, lw=THIN)
    f.text((1.0 + 0.0, -0.75), "right", size=9)
    f.text((c2[0] + 0.9, -0.75), "oblique", size=9)
    f.text((p["foot"][0], -0.75), "right", size=9)
    return f


# ---------------------------------------------------------------- practice

PENT = [(np.cos(t), np.sin(t)) for t in np.radians(np.arange(5) * 72 - 90)]


@figure(f"{S}_p1")
def p1() -> Figure:
    """Practice 1: A oblique pentagonal pyramid, B right triangular prism lying on a rectangular face, C oblique cone."""
    f = Figure(width_in=3.4, height_in=1.15)
    so.pyramid(f, [(1.6 * x + 1.6, 1.6 * y + 1.6) for x, y in PENT], 3.2, apex=(-0.6, 0.8), at=(0, 0, 0))
    so.prism(f, [(0, 0), (1.6, 0), (0.8, 1.3)], 2.6, axis="right", at=(4.6, 0, 0))
    _ocone(f, (10.2, 0.3), 1.0, (8.6, 2.8))
    for x, s in ((1.4, "A"), (6.2, "B"), (9.7, "C")):
        _tag(f, x, 4.2, s)
    return f


@figure(f"{S}_p3")
def p3() -> Figure:
    """Practice 3: A cone whose height lands inside the base but off center (oblique); B square pyramid whose
    height lands at the center of the base (right). Base centers dotted."""
    r, h = 1.2, 2.4
    c = np.array((0.0, 0.0))
    ap = _ocone(f := Figure(width_in=1.9, height_in=1.05), c, r, c + (0.55 * r, h))
    foot = np.array((ap[0], 0.0))
    assert abs(foot[0] - c[0]) < r
    f.seg(ap, foot, dashed=True, lw=THIN)
    f.right_angle(foot, ap, foot + (1, 0), size=0.2)
    f.dots([c], size=6)
    p = so.pyramid(f, SQ, 2.4, at=(2.4, 0, 0))
    f.seg(p["foot"], p["apex"], dashed=True, lw=THIN)
    f.dots([p["foot"]], size=6)
    _tag(f, -0.3, 3.1, "A")
    _tag(f, 3.4, 3.1, "B")
    return f


@figure(f"{S}_p4")
def p4() -> Figure:
    """Practice 4: triangular prism, right angle at C, AB = 10, AC = 6 (so BC = 8), edge length h = 5
    (drawn at half length)."""
    q = so.CABINET.pt
    C, B, A = q((0, 0, 0)), q((8, 0, 0)), q((0, 0, 6))
    F, E, D = q((0, 5, 0)), q((8, 5, 0)), q((0, 5, 6))
    assert 0.5 * 8 * 6 * 5 == 120 and np.isclose(np.linalg.norm(A - B), 10)
    f = Figure(width_in=2.1, height_in=1.6)
    so.prism(f, [(0, 0), (8, 0), (0, 6)], 5, axis="back")
    f.right_angle(C, A, B, size=0.6)
    f.dots([A, B, C, D, E, F], size=8)
    f.label_poly([A, B, C], "ABC", overrides={"A": (-1, 0.3), "B": (0.3, -1), "C": (-1, -0.5)})
    f.label(D, "D", direction=(0, 1))
    f.label(E, "E", direction=(1, 0))
    f.label(F, "F", direction=(0.4, 1))
    f.side_label(A, B, "10", center=C, size=10)
    f.side_label(C, A, "6", center=B, size=10)
    f.text((B + E) / 2 + (0.7, -0.6), "$h$", size=10)
    return f
