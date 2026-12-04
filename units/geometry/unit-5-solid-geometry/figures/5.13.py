"""Figures for lesson "5.13" (lessons/5.13.yaml), Building a volume formula for a pyramid.
Solids are cabinet drawings like 5.6 (x right, y up, z back; depth drawn at 30 degrees and half length).
A convex solid's edge is solid when it touches a face turned toward the viewer, dashed otherwise. Circles are
ellipses T times as tall as wide (5.1), back halves dashed. Depth and height labels use f.text (depth is drawn
at half length). Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.13
"""
import numpy as np

from lesson_builder.figures import Figure, P, figure
from lesson_builder.figures import solids as so

S = '5.13'
DEPTH = 0.5 * np.array((np.cos(np.radians(30)), np.sin(np.radians(30))))
VIEW = np.array((-DEPTH[0], -DEPTH[1], 1.0))   # projection direction (into the page)
T = 0.3                                          # ellipse height / width for a flat circle
THIN = 0.9                                       # hidden-line weight


def pt(x, y, z=0.0):
    """3-D point to the drawing plane."""
    return np.array((x, y), float) + z * DEPTH


def solid(f, verts, faces, layer="given"):
    """Convex polyhedron. verts: 3-D points; faces: index tuples. Returns the projected points."""
    V = np.asarray(verts, float)
    c = V.mean(axis=0)
    edges: dict = {}
    for fc in faces:
        a, b, d = V[fc[0]], V[fc[1]], V[fc[2]]
        n = np.cross(b - a, d - a)
        if np.dot(n, V[list(fc)].mean(axis=0) - c) < 0:
            n = -n
        front = np.dot(n, VIEW) < -1e-9
        for i in range(len(fc)):
            e = tuple(sorted((fc[i], fc[(i + 1) % len(fc)])))
            edges[e] = edges.get(e, False) or front
    Q = [pt(*v) for v in V]
    for (i, j), vis in edges.items():
        f.seg(Q[i], Q[j], layer=layer, dashed=not vis, lw=None if vis else THIN)
    return Q


def pyramid(f, base, apex, layer="given"):
    """Pyramid on a horizontal base (list of 3-D points, in order) with a 3-D apex."""
    verts = list(base) + [apex]
    n = len(base)
    faces = [tuple(range(n))] + [(i, (i + 1) % n, n) for i in range(n)]
    return solid(f, verts, faces, layer)


def section(f, base, apex, k, layer="given"):
    """Cross-section of a pyramid: the base dilated from the apex by k; edges on hidden faces dashed."""
    base, apex = np.asarray(base, float), np.asarray(apex, float)
    sec = apex + k * (base - apex)
    c = np.vstack([base, apex[None]]).mean(axis=0)
    for i in range(len(base)):
        j = (i + 1) % len(base)
        nrm = np.cross(base[j] - base[i], apex - base[i])
        if np.dot(nrm, (base[i] + base[j] + apex) / 3 - c) < 0:
            nrm = -nrm
        vis = np.dot(nrm, VIEW) < 0
        f.seg(pt(*sec[i]), pt(*sec[j]), layer=layer, dashed=not vis, lw=None if vis else THIN)
    return sec


def ell(cx, cy, r, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.column_stack([cx + r * np.cos(t), cy + r * T * np.sin(t)])


def flat_circle(f, cx, cy, r, layer="given", hidden=True):
    f.poly(ell(cx, cy, r, np.pi, 2 * np.pi), closed=False, layer=layer)
    f.poly(ell(cx, cy, r, 0, np.pi), closed=False, layer=layer, dashed=hidden, lw=THIN if hidden else None)


def cone(f, cx, cy, r, h, layer="given"):
    """Right cone, base center (cx, cy): sides tangent to the base ellipse; back of the base dashed."""
    t1 = np.arcsin(r * T / h)
    t2 = np.pi - t1
    apex = np.array((cx, cy + h))
    f.poly(ell(cx, cy, r, t2, 2 * np.pi + t1), closed=False, layer=layer)
    f.poly(ell(cx, cy, r, t1, t2), closed=False, layer=layer, dashed=True, lw=THIN)
    for t in (t1, t2):
        f.seg(apex, (cx + r * np.cos(t), cy + r * T * np.sin(t)), layer=layer)
    return apex


def height_line(f, top, foot, layer="given"):
    """Dashed height from a top point straight down to the base, with a right-angle mark."""
    f.seg(top, foot, layer=layer, dashed=True, lw=THIN)
    f.right_angle(foot, top, foot + np.array((1.0, 0.0)), size=0.13, layer=layer)


def side_height(f, top, base_y, x, text, layer="given"):
    """Height drawn beside the solid (IL style): dashed across from the top point, then down to the base
    level, right-angle mark at the bottom, label on the outer side."""
    top = np.asarray(top, float)
    a, b = np.array((x, top[1])), np.array((x, base_y))
    toward = np.sign(top[0] - x) or 1.0
    f.seg(top, a, layer=layer, dashed=True, lw=THIN)
    f.seg(a, b, layer=layer, dashed=True, lw=THIN)
    f.right_angle(b, a, b + np.array((toward, 0.0)), size=0.13, layer=layer)
    f.side_label(a, b, text, center=(x + toward, (top[1] + base_y) / 2), layer=layer, size=10)


def rect_base(x0, z0, w, d):
    return [(x0, 0, z0), (x0 + w, 0, z0), (x0 + w, 0, z0 + d), (x0, 0, z0 + d)]


# Warm-up: A rectangular pyramid 20 by 32, height 25 (drawn 1 unit = 10 cm); B cone r 7, h 10 (1 unit = 6.67 ft).
assert 20 * 32 * 25 == 16000 and round(np.pi * 7 ** 2 * 10, 1) == 1539.4


@figure(f"{S}_warmup")
def warmup() -> Figure:
    f = Figure(width_in=2.7, height_in=2.2)
    w, d, h = 2.0, 3.2, 2.5
    base = rect_base(0, 0, w, d)
    apex3 = (w / 2, h, d / 2)
    pyramid(f, base, apex3)
    side_height(f, pt(*apex3), 0.0, -0.35, "25 cm")
    f.side_label(pt(0, 0), pt(w, 0), "20 cm", center=pt(1, 1), size=10)
    f.label(pt(w, 0, d / 2), "32 cm", direction=(1, -0.6), italic=False, size=10)
    f.text((-0.9, 2.9), "A", size=11)
    cx, r, hc = 5.2, 1.05, 1.5
    top = cone(f, cx, 0.3, r, hc)
    f.seg((cx, 0.3), (cx + r, 0.3), dashed=True, lw=THIN)
    f.side_label((cx, 0.3), (cx + r, 0.3), "7 ft", center=(cx + 0.5, 1.0), size=10)
    side_height(f, top, 0.3, cx + r + 0.35, "10 ft")
    f.text((cx - 1.2, 2.9), "B", size=11)
    return f


# Problems 1-2: triangular pyramid, square pyramid, cone; same height, base area 10; cross-section at k = 0.5.
assert 10 * 0.5 ** 2 == 2.5
H6 = 2.4
TRI = [(0, 0, 0), (2.0, 0, 0), (-0.2, 0, 2.4)]
SQ = rect_base(3.0, 0, 1.6, 1.6)


@figure(f"{S}_xsec")
def xsec() -> Figure:
    f = Figure(width_in=3.4, height_in=2.0)
    tri_apex = (0.6, H6, 0.8)
    pyramid(f, TRI, tri_apex)
    section(f, TRI, tri_apex, 0.5)
    sq_apex = (3.8, H6, 0.8)
    pyramid(f, SQ, sq_apex)
    section(f, SQ, sq_apex, 0.5)
    cx, r = 6.6, 0.85
    cone(f, cx, 0.2, r, H6)
    flat_circle(f, cx, 0.2 + H6 / 2, r / 2)
    for x in (1.1, 3.95, cx):
        f.text((x, -0.45), "$B = 10$", size=10)
    return f


# Problem 3: triangular prism ABC-DEF, right angle at B; D over A, E over B, F over C.
# P1 = CDEF (base DEF), P2 = BCDE (base BDE, apex C), P3 = ABCD (base ABC, apex D; or base ABD, apex C).
HP = 1.6
PA, PB, PC = (0, 0, 1.9), (0, 0, 0), (1.7, 0, 0)
PD, PE, PF = (0, HP, 1.9), (0, HP, 0), (1.7, HP, 0)
assert np.dot(np.subtract(PA, PB), np.subtract(PC, PB)) == 0 and np.dot(np.subtract(PE, PB), np.subtract(PC, PB)) == 0
PIECES = [("P1", "CDEF"), ("P2", "BCDE"), ("P3", "ABCD")]
XYZ = dict(A=PA, B=PB, C=PC, D=PD, E=PE, F=PF)


def tetra(f, names, dx):
    verts = [np.add(XYZ[n], (dx, 0, 0)) for n in names]
    Q = solid(f, verts, [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
    ctr = np.mean(Q, axis=0)
    for q, n in zip(Q, names):
        f.label(q, n, direction=q - ctr, offset_pt=8, size=10)
    return ctr


@figure(f"{S}_split")
def split() -> Figure:
    f = Figure(width_in=4.6, height_in=1.35)
    names = "ABCDEF"
    verts = [XYZ[n] for n in names]
    Q = solid(f, verts, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 5, 3)])
    ctr = np.mean(Q, axis=0)
    for q, n in zip(Q, names):
        f.label(q, n, direction=q - ctr, offset_pt=8, size=10)
    f.right_angle(pt(*PB), pt(*PC), pt(*PA), size=0.16)
    f.text(pt(0.85, -0.55), "prism", size=10)
    for i, (pn, nm) in enumerate(PIECES):
        dx = 3.3 + 2.6 * i
        tetra(f, nm, dx)
        f.text(pt(dx + 0.85, -0.55), pn, size=10)
    return f


# In-class (IL cool-down): rectangular pyramid 10 by 12, height 8 (1 unit = 6.67 cm): 1/3 * 120 * 8 = 320.
assert 10 * 12 * 8 / 3 == 320


@figure(f"{S}_cool")
def cool() -> Figure:
    f = Figure(width_in=1.7, height_in=1.6)
    w, d, h = 1.5, 1.8, 1.2
    apex3 = (w / 2, h, d / 2)
    pyramid(f, rect_base(0, 0, w, d), apex3)
    side_height(f, pt(*apex3), 0.0, -0.3, "8 cm")
    f.side_label(pt(0, 0), pt(w, 0), "10 cm", center=pt(0.7, 1), size=10)
    f.label(pt(w, 0, d / 2), "12 cm", direction=(1, -0.6), italic=False, size=10)
    return f


# Practice 3: triangular pyramid and square pyramid, each height 4 and base area 8: V = 32/3.
@figure(f"{S}_p3")
def p3() -> Figure:
    f = Figure(width_in=2.0, height_in=1.25)
    h = 2.0
    tri_apex = (0.9, h, 0.85)
    pyramid(f, TRI, tri_apex)
    sq = rect_base(2.7, 0, 1.4, 1.4)
    sq_apex = (3.4, h, 0.7)
    pyramid(f, sq, sq_apex)
    for x in (1.0, 3.55):
        f.text((x, -0.45), "$B = 8$", size=10)
    return f


# Practice 4 (IL PP 7): zigzag vase, cross-sections 12 by 6, height 20 (1 unit = 10 cm).
# Inside with 1 cm walls and bottom: 10 * 4 * 19 = 760.
assert 12 * 6 * 20 == 1440 and (12 - 2) * (6 - 2) * (20 - 1) == 760
ZX = [0, 0.35, 0, 0.35, 0]
ZY = [0, 0.5, 1.0, 1.5, 2.0]


@figure(f"{S}_p4")
def p4() -> Figure:
    f = Figure(width_in=1.5, height_in=2.3)
    w, d = 1.2, 0.6
    left = [pt(x, y) for x, y in zip(ZX, ZY)]
    right = [pt(x + w, y) for x, y in zip(ZX, ZY)]
    f.poly(left + right[::-1])
    back_r = [pt(x + w, y, d) for x, y in zip(ZX, ZY)]
    back_l = [pt(x, y, d) for x, y in zip(ZX, ZY)]
    f.poly(back_r, closed=False)
    f.poly(back_l, closed=False, dashed=True, lw=THIN)
    f.seg(back_l[-1], back_r[-1])
    f.seg(back_l[0], back_r[0], dashed=True, lw=THIN)
    f.seg(left[-1], back_l[-1])
    for a, b in zip(right, back_r):
        f.seg(a, b, lw=THIN)
    f.seg(left[0], back_l[0], dashed=True, lw=THIN)
    f.side_label(left[0], right[0], "12 cm", center=pt(0.6, 1), size=10)
    so.dim(f, (-0.3, 0.0), (-0.3, 2.0), "20 cm", side=(-1, 0), size=10)
    so.depth_label(f, right[-1], back_r[-1], "6 cm", center=pt(0.6, 1.0), size=10)
    return f


# Practice 5 (IL PP 6): 6 by 2 rectangle 1 unit above a horizontal axis: tube, radii 1 and 3, length 6.
assert np.isclose(np.pi * (3 ** 2 - 1 ** 2) * 6, 48 * np.pi)


@figure(f"{S}_p5")
def p5() -> Figure:
    f = Figure(width_in=2.0, height_in=1.0)
    f.grid(0, 12, -1, 5)
    f.poly(P((3, 1), (9, 1), (9, 3), (3, 3)), lw=1.6)
    f.seg((0, 0), (12, 0), lw=2.6)
    return f
