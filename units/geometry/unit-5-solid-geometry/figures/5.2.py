"""Figures for lesson "5.2" (lessons/5.2.yaml), Slicing solids.
Given ink (layer="given") prints on the student copy and the key; answer ink (layer="answer") is red, key only.
Round solids: a horizontal circle is an ellipse T times as tall as wide, back half dashed. Flat-faced solids
use an oblique view (`proj`): depth goes up and to the right at 35 degrees, shortened to half; hidden edges dashed.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.2
"""
import numpy as np

from lesson_builder.figures import Figure, P, angle_deg, dist, figure

S = '5.2'
T = 0.3
THIN = 0.9
DEPTH = 0.5 * np.array((np.cos(np.radians(35)), np.sin(np.radians(35))))


def proj(x, y, z, at=(0.0, 0.0)):
    return np.array((at[0] + x + y * DEPTH[0], at[1] + z + y * DEPTH[1]))


def arc(cx, cy, a, b, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.column_stack([cx + a * np.cos(t), cy + b * np.sin(t)])


def flat_circle(f, cx, cy, r, layer="given", hidden=True):
    f.poly(arc(cx, cy, r, r * T, np.pi, 2 * np.pi), closed=False, layer=layer)
    f.poly(arc(cx, cy, r, r * T, 0, np.pi), closed=False, layer=layer, dashed=hidden,
           lw=THIN if hidden else None)


def cylinder(f, cx, y0, r, h, layer="given"):
    flat_circle(f, cx, y0, r, layer)
    flat_circle(f, cx, y0 + h, r, layer, hidden=False)
    f.seg((cx - r, y0), (cx - r, y0 + h), layer=layer)
    f.seg((cx + r, y0), (cx + r, y0 + h), layer=layer)


def box(f, w, d, h, at):
    """Box w (right) by d (depth) by h (up); the back-left-bottom corner's edges are hidden."""
    c = {k: proj(*k, at=at) for k in [(x, y, z) for x in (0, w) for y in (0, d) for z in (0, h)]}
    hid = (0, d, 0)
    for a in c:
        for b in c:
            if a < b and sum(i != j for i, j in zip(a, b)) == 1:
                hidden = hid in (a, b)
                f.seg(c[a], c[b], dashed=hidden, lw=THIN if hidden else None)


def plane(f, corners, at):
    f.poly([proj(*p, at=at) for p in corners], lw=THIN)


@figure(f"{S}_warmup")
def warmup() -> Figure:
    """Warm-up: cylinder A cut straight across (horizontal plane), cylinder B cut top to bottom through the middle."""
    f = Figure(width_in=2.2, height_in=1.45)
    r, h = 0.8, 2.0
    for cx in (0.0, 3.0):
        cylinder(f, cx, 0, r, h)
    m = 1.0
    pa = P((-1.3, m - 0.38), (0.95, m - 0.38), (1.3, m + 0.38), (-0.95, m + 0.38))
    f.poly([pa[3], pa[0], pa[1], pa[2]], closed=False, lw=THIN)
    f.seg(pa[2], (r, m + 0.38), lw=THIN)
    f.seg((-r, m + 0.38), pa[3], lw=THIN)
    f.seg((-r, m + 0.38), (r, m + 0.38), dashed=True, lw=0.6)
    f.poly(P((2.55, -0.5), (3.45, 0.2), (3.45, 2.5), (2.55, 1.8)), lw=THIN)
    f.text((0, -0.75), "A", size=12)
    f.text((3.0, -0.75), "B", size=12)
    return f


@figure(f"{S}_slant")
def slant() -> Figure:
    """Problem 1: slanted plane (45 degrees) through a cylinder, missing the top and bottom.
    Answer: the cut on the cylinder and the true shape, an oval 1.27 by 0.9, to the right."""
    r, h, zc = 0.9, 2.6, 1.3
    tilt = np.radians(35)
    assert zc - r * np.tan(tilt) > 0 and zc + r * np.tan(tilt) < h
    f = Figure(width_in=2.0, height_in=1.65)
    cylinder(f, 0, 0, r, h)
    xs = np.array((-1.15, 1.15))
    z = zc + xs * np.tan(tilt)
    band = 0.2
    assert z[0] - band > r * T and z[1] + band < h - r * T   # the drawn plane clears both rims
    f.poly(P((xs[0], z[0] - band), (xs[1], z[1] - band), (xs[1], z[1] + band), (xs[0], z[0] + band)), lw=THIN)
    t = np.linspace(0, 2 * np.pi, 80)
    cut = np.column_stack([r * np.cos(t), zc + r * np.cos(t) * np.tan(tilt) + r * T * np.sin(t)])
    f.poly(cut, layer="answer")
    f.poly(arc(3.0, zc, r / np.cos(tilt), r, 0, 2 * np.pi), closed=False, layer="answer")
    return f


@figure(f"{S}_box")
def box_fig() -> Figure:
    """Problem 2: the same box three times with a horizontal plane (a), a vertical plane (b), and a plane
    cutting off the top front right corner (c). Answer (under each): rectangle, rectangle, triangle."""
    w, d, h = 2.0, 1.4, 1.1
    f = Figure(width_in=4.3, height_in=1.85)
    ats = [(0, 0), (3.3, 0), (6.6, 0)]
    for at, s in zip(ats, "abc"):
        box(f, w, d, h, at)
        f.text((at[0] - 0.35, h + 0.55), s, size=12)
    plane(f, [(-0.4, -0.3, h / 2), (w + 0.4, -0.3, h / 2), (w + 0.4, d + 0.3, h / 2), (-0.4, d + 0.3, h / 2)], ats[0])
    plane(f, [(1.0, -0.3, -0.3), (1.0, d + 0.3, -0.3), (1.0, d + 0.3, h + 0.3), (1.0, -0.3, h + 0.3)], ats[1])
    tri = np.array([(w - 0.8, 0, h), (w, 0, h - 0.7), (w, 0.8, h)])
    big = tri.mean(axis=0) + 1.7 * (tri - tri.mean(axis=0))
    plane(f, big, ats[2])
    y = -1.95
    f.poly(P((0, y), (w, y), (w, y + d), (0, y + d)), layer="answer")
    f.poly(P((3.9, y), (3.9 + d, y), (3.9 + d, y + h), (3.9, y + h)), layer="answer")
    s12, s13 = dist(tri[0], tri[1]), dist(tri[0], tri[2])
    assert np.isclose(s12, dist(tri[2], tri[1]))
    apex = np.sqrt(s12 ** 2 - (s13 / 2) ** 2)
    f.poly(P((7.0, y), (7.0 + s13, y), (7.0 + s13 / 2, y + apex)), layer="answer")
    return f


@figure(f"{S}_stacks")
def stacks() -> Figure:
    """Problem 3: parallel slices laid out in order. Row a: triangles of one shape growing (a triangular
    pyramid). Row b: circles growing, then shrinking (a sphere)."""
    f = Figure(width_in=3.0, height_in=1.35)
    x = 0.4
    base = P((0, 0), (1, 0), (0.5, np.sqrt(3) / 2))
    for k in (0.3, 0.45, 0.6, 0.75, 0.9, 1.05):
        f.poly(base * k + (x, 1.25))
        x += k + 0.2
    radii = [0.15, 0.3, 0.42, 0.48, 0.42, 0.3, 0.15]
    assert radii == radii[::-1]
    x = 0.4
    for r in radii:
        f.poly(arc(x + r, 0.5, r, r, 0, 2 * np.pi), closed=False)
        x += 2 * r + 0.15
    f.text((0.0, 1.55), "a", size=12)
    f.text((0.0, 0.5), "b", size=12)
    return f


@figure(f"{S}_pyramid")
def pyramid() -> Figure:
    """Problem 4: square pyramid. Answer (to the right): a. square, b. triangle, c. a quadrilateral."""
    s, h = 3.0, 2.5
    base = [(0, 0, 0), (s, 0, 0), (s, s, 0), (0, s, 0)]
    top = (s / 2, s / 2, h)
    b2 = [proj(*p) for p in base]
    a2 = proj(*top)
    f = Figure(width_in=4.0, height_in=1.6)
    f.seg(b2[0], b2[1])
    f.seg(b2[1], b2[2])
    f.seg(b2[2], b2[3], dashed=True, lw=THIN)
    f.seg(b2[3], b2[0], dashed=True, lw=THIN)
    for i in (0, 1, 2):
        f.seg(b2[i], a2)
    f.seg(b2[3], a2, dashed=True, lw=THIN)
    x0 = 4.6
    f.poly(P((x0, 0.6), (x0 + 1.0, 0.6), (x0 + 1.0, 1.6), (x0, 1.6)), layer="answer")
    f.poly(P((x0 + 1.5, 0.3), (x0 + 3.0, 0.3), (x0 + 2.25, 0.3 + h * 0.6)), layer="answer")
    f.poly(P((x0 + 3.5, 0.3), (x0 + 5.0, 0.5), (x0 + 4.6, 1.6), (x0 + 3.8, 1.4)), layer="answer")
    for dx, lab in ((0.5, "a"), (2.25, "b"), (4.25, "c")):
        f.text((x0 + dx, -0.15), lab, size=12)
    return f


@figure(f"{S}_p2")
def p2() -> Figure:
    """Practice 2: upright cone. Answer (to the right): a. a curved shape with a flat bottom (vertical plane
    not through the top), b. a circle, c. an oval."""
    r, h = 1.2, 2.4
    f = Figure(width_in=3.3, height_in=1.3)
    flat_circle(f, 0, 0, r)
    f.seg((-r, 0), (0, h))
    f.seg((r, 0), (0, h))
    dd = 0.6
    xm = np.sqrt(r ** 2 - dd ** 2)
    xs = np.linspace(-xm, xm, 61)
    zs = h * (1 - np.sqrt(xs ** 2 + dd ** 2) / r)
    assert np.isclose(zs.max(), h / 2) and abs(zs[0]) < 1e-9
    x0 = 2.6
    f.poly(np.column_stack([x0 + xm + xs, zs]), layer="answer")
    f.poly(arc(x0 + 3.2, 0.8, 0.7, 0.7, 0, 2 * np.pi), closed=False, layer="answer")
    f.poly(arc(x0 + 5.4, 0.8, 0.95, 0.6, 0, 2 * np.pi), closed=False, layer="answer")
    for dx, lab in ((xm, "a"), (3.2, "b"), (5.4, "c")):
        f.text((x0 + dx, -0.4), lab, size=12)
    return f


def wave(y):
    return 0.8 + 0.3 * np.sin(np.pi * y / 1.1)


@figure(f"{S}_p4")
def p4() -> Figure:
    """Practice 4 (review of 5.1): wavy curve right of a dashed vertical axis. Answer: the solid."""
    ys = np.linspace(0, 3, 80)
    assert wave(ys).min() > 0
    f = Figure(width_in=1.5, height_in=1.6)
    f.seg((0, -0.4), (0, 3.4), dashed=True, lw=THIN)
    f.poly(np.column_stack([wave(ys), ys]), closed=False)
    f.poly(np.column_stack([-wave(ys), ys]), closed=False, layer="answer")
    flat_circle(f, 0, 0, wave(0), layer="answer")
    flat_circle(f, 0, 3, wave(3), layer="answer", hidden=False)
    return f


@figure(f"{S}_p5")
def p5() -> Figure:
    """Practice 5 (SBA review): ABCD with right angles at B and C, AB = 8, BC = 10, angle D = 70 degrees.
    E on CD makes ABCE a rectangle (AE dashed)."""
    A, B, C = P((0, 8), (0, 0), (10, 0))
    D = np.array((10, 8 + 10 / np.tan(np.radians(70))))
    E = np.array((10.0, 8.0))
    assert np.isclose(angle_deg(D, A, C), 70)
    f = Figure(width_in=1.6, height_in=1.6)
    f.poly([A, B, C, D])
    f.seg(A, E, dashed=True, lw=THIN)
    f.dots([A, B, C, D, E])
    f.label_poly([A, B, C, D], "ABCD")
    f.label(E, "E", direction=(1, 0))
    f.right_angle(B, A, C, size=0.9)
    f.right_angle(C, B, D, size=0.9)
    f.side_label(A, B, "8", center=C)
    f.side_label(B, C, "10", center=A)
    f.angle_label(D, A, C, r"$70^\circ$")
    return f
