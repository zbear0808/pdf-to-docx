"""Figures for lesson "5.3" (lessons/5.3.yaml), Creating cross-sections by dilating.
Given ink (layer="given") prints on the student copy and the key; answer ink (layer="answer") is red, key only.
Flat-faced solids use an oblique view (`proj`): depth goes up and to the right at 35 degrees, shortened to half;
hidden edges dashed. A horizontal circle is an ellipse T times as tall as wide, back half dashed.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.3
"""
import numpy as np

from lesson_builder.figures import Figure, P, angle_deg, assert_dilation, dilate, dilation_task, dist, figure

S = '5.3'
T = 0.3
THIN = 0.9
DEPTH = 0.5 * np.array((np.cos(np.radians(35)), np.sin(np.radians(35))))


def proj(p, at=(0.0, 0.0)):
    x, y, z = p
    return np.array((at[0] + x + y * DEPTH[0], at[1] + z + y * DEPTH[1]))


def arc(cx, cy, a, b, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.column_stack([cx + a * np.cos(t), cy + b * np.sin(t)])


def flat_circle(f, cx, cy, r, layer="given", hidden=True):
    f.poly(arc(cx, cy, r, r * T, np.pi, 2 * np.pi), closed=False, layer=layer)
    f.poly(arc(cx, cy, r, r * T, 0, np.pi), closed=False, layer=layer, dashed=hidden,
           lw=THIN if hidden else None)


def square_3d(s, z=0.0, c=None):
    """Corners of an s by s horizontal square at height z: front-left, front-right, back-right, back-left."""
    c = np.array((s / 2, s / 2)) if c is None else np.asarray(c, float)
    h = s / 2
    return np.array([(c[0] - h, c[1] - h, z), (c[0] + h, c[1] - h, z), (c[0] + h, c[1] + h, z),
                     (c[0] - h, c[1] + h, z)])


def square_face(f, sq, layer="given"):
    """Draw a horizontal square; the two edges at the back-left corner are hidden."""
    q = [proj(p) for p in sq]
    f.seg(q[0], q[1], layer=layer)
    f.seg(q[1], q[2], layer=layer)
    f.seg(q[2], q[3], layer=layer, dashed=True, lw=THIN)
    f.seg(q[3], q[0], layer=layer, dashed=True, lw=THIN)


def pyramid(f, s, h):
    base = square_3d(s)
    apex = np.array((s / 2, s / 2, h))
    square_face(f, base)
    for i, p in enumerate(base):
        f.seg(proj(p), proj(apex), dashed=(i == 3), lw=THIN if i == 3 else None)
    return base, apex


def dim(f, a, b, text, side, layer="given"):
    """Vertical dimension line from a to b with end ticks and a label on `side` (-1 left, 1 right)."""
    f.seg(a, b, lw=THIN, layer=layer)
    w = 0.025 * dist(a, b) + 0.1
    for p in (a, b):
        f.seg(p - (w, 0), p + (w, 0), lw=THIN, layer=layer)
    f.label((a + b) / 2, text, direction=(side, 0), italic=False, size=11, layer=layer)


def section_3d(base, apex, k):
    sec = dilate(base[:, [0, 1]], k, apex[:2])
    z = apex[2] * (1 - k)
    return np.column_stack([sec, np.full(4, z)])


@figure(f"{S}_warmup")
def warmup() -> Figure:
    """Warm-up: dilate BCD from P with scale factor 1/2 on a grid. Answer: B'(1,3), C'(3,3), D'(3,1)."""
    f, info = dilation_task(P((2, 6), (6, 6), (6, 2)), 0.5, (0, 0), "BCD", grid=(0, 7, 0, 7), width_in=2.0,
                            center_dir=(-1, -1))
    assert np.allclose(info["image_pts"], [(1, 3), (3, 3), (3, 1)])
    return f


@figure(f"{S}_pyr")
def pyr() -> Figure:
    """Problems 1-2: square pyramid, base 8 cm, height 12 cm, top P. The cross-section 6 cm below P is the
    base dilated from P with k = 1/2 (sides 4 cm)."""
    s, h = 8.0, 12.0
    f = Figure(width_in=1.75, height_in=1.95)
    base, apex = pyramid(f, s, h)
    sec = section_3d(base, apex, 0.5)
    assert_dilation(apex[:2], base[:, :2], sec[:, :2], 0.5)
    assert np.isclose(dist(sec[0], sec[1]), 4) and np.isclose(sec[0][2], 6)
    square_face(f, sec)
    top, mid, bot = proj(apex), proj((4, 4, 6)), proj((4, 4, 0))
    f.seg(top, bot, dashed=True, lw=THIN)
    f.dots([top])
    f.label(top, "P", direction=(0, 1))
    f.side_label(proj(base[0]), proj(base[1]), "8 cm", center=top, size=11)
    xl = proj(base[0])[0] - 1.0
    dim(f, np.array((xl, bot[1])), np.array((xl, top[1])), "12 cm", -1)
    f.seg(top, (xl, top[1]), dashed=True, lw=0.5)
    f.seg(bot, (xl, bot[1]), dashed=True, lw=0.5)
    xr = proj(base[2])[0] + 1.0
    dim(f, np.array((xr, mid[1])), np.array((xr, top[1])), "6 cm", 1)
    f.seg(top, (xr, top[1]), dashed=True, lw=0.5)
    f.seg(mid, (xr, mid[1]), dashed=True, lw=0.5)
    return f


@figure(f"{S}_cone")
def cone() -> Figure:
    """Problem 3: circle of radius 6 cm on the desk, P 9 cm above its center. Answer: the cone, and the
    cross-section with k = 2/3 (radius 4 cm, 6 cm below P)."""
    r, h, k = 6.0, 9.0, 2 / 3
    f = Figure(width_in=1.75, height_in=1.55)
    flat_circle(f, 0, 0, r, hidden=False)
    f.seg((0, 0), (r, 0), lw=THIN)
    f.seg((0, 0), (0, h), dashed=True, lw=THIN)
    f.dots([(0, 0), (0, h)])
    f.label((0, h), "P", direction=(0, 1))
    f.side_label((0, 0), (r, 0), "6 cm", center=(0, h), size=11)
    xl = -r - 1.2
    dim(f, np.array((xl, 0)), np.array((xl, h)), "9 cm", -1)
    f.seg((xl, h), (0, h), dashed=True, lw=0.5)
    f.seg((xl, 0), (-r, 0), dashed=True, lw=0.5)
    assert np.isclose(k * r, 4) and np.isclose(k * h, 6)
    f.seg((-r, 0), (0, h), layer="answer")
    f.seg((r, 0), (0, h), layer="answer")
    flat_circle(f, 0, h - k * h, k * r, layer="answer")
    return f


@figure(f"{S}_khufu")
def khufu() -> Figure:
    """Problem 4: Khufu, base 231 m, height 144 m, cross-section 96 m above the ground (k = 48/144 = 1/3,
    sides 77 m). Answer: the 48 m from the top to the cross-section."""
    s, h, z = 231.0, 144.0, 96.0
    k = (h - z) / h
    f = Figure(width_in=2.7, height_in=1.9)
    base, apex = pyramid(f, s, h)
    sec = section_3d(base, apex, k)
    assert np.isclose(sec[0][2], z) and np.isclose(dist(sec[0], sec[1]), 77)
    square_face(f, sec)
    c0, c1, top = proj((s / 2, s / 2, 0)), proj((s / 2, s / 2, z)), proj(apex)
    f.seg(c0, top, dashed=True, lw=THIN)
    f.side_label(proj(base[0]), proj(base[1]), "231 m", center=top, size=11)
    xl = proj(base[0])[0] - 25
    dim(f, np.array((xl, c0[1])), np.array((xl, top[1])), "144 m", -1)
    f.seg((xl, top[1]), top, dashed=True, lw=0.5)
    f.seg((xl, c0[1]), c0, dashed=True, lw=0.5)
    xr = proj(base[2])[0] + 25
    dim(f, np.array((xr, c0[1])), np.array((xr, c1[1])), "96 m", 1)
    f.seg(c1, (xr, c1[1]), dashed=True, lw=0.5)
    f.seg(c0, (xr, c0[1]), dashed=True, lw=0.5)
    dim(f, np.array((xr, c1[1])), np.array((xr, top[1])), "48 m", 1, layer="answer")
    return f


@figure(f"{S}_p1")
def p1() -> Figure:
    """Practice 1: a parallelogram dilated from a center above the plane. A: k = 1/2, B: 3/4, C: 1/4."""
    base = P((0, 0), (2.4, 0), (3.2, 1.0), (0.8, 1.0))
    O = np.array((3.9, 2.4))
    f = Figure(width_in=4.2, height_in=1.15)
    for i, (k, s) in enumerate(((0.5, "A"), (0.75, "B"), (0.25, "C"))):
        dx = np.array((i * 4.6, 0))
        img = dilate(base, k, O)
        assert_dilation(O, base, img, k)
        f.poly(base + dx)
        f.poly(img + dx)
        for p in base:
            f.seg(O + dx, p + dx, dashed=True, lw=0.6)
        f.dots([O + dx])
        f.text((1.6 + dx[0], 2.55), s, size=12)
    return f


@figure(f"{S}_p3")
def p3() -> Figure:
    """Practice 3: frustum, bottom 1 by 1, top 1/2 by 1/2. The top is the bottom dilated by 1/2 from the
    point above, so the cross-sections have scale factors from 1/2 to 1."""
    h = 0.8
    bot = square_3d(1.0)
    top = square_3d(0.5, z=h, c=(0.5, 0.5))
    apex = np.array((0.5, 0.5, 2 * h))
    assert np.allclose(section_3d(bot, apex, 0.5), top)
    f = Figure(width_in=1.7, height_in=1.4)
    square_face(f, bot)
    q = [proj(p) for p in top]
    f.poly(q)
    for i in range(4):
        hidden = i == 3
        f.seg(proj(bot[i]), proj(top[i]), dashed=hidden, lw=THIN if hidden else None)
    f.side_label(proj(bot[0]), proj(bot[1]), "1", center=proj(top[0]), size=11)
    f.side_label(q[2], q[3], r"$\frac{1}{2}$", center=q[0], size=11)
    return f


@figure(f"{S}_p4")
def p4() -> Figure:
    """Practice 4: cube with two opposite edges drawn thick. Answer: the rectangle through them."""
    e = 2.0
    pts = {(x, y, z): proj((x, y, z)) for x in (0, e) for y in (0, e) for z in (0, e)}
    hid = (0, e, 0)
    f = Figure(width_in=1.15, height_in=1.15)
    for a in pts:
        for b in pts:
            if a < b and sum(i != j for i, j in zip(a, b)) == 1:
                hidden = hid in (a, b)
                f.seg(pts[a], pts[b], dashed=hidden, lw=THIN if hidden else None)
    e1 = ((0, 0, e), (e, 0, e))
    e2 = ((0, e, 0), (e, e, 0))
    assert np.allclose(np.subtract(e1[1], e1[0]), np.subtract(e2[1], e2[0]))
    f.seg(pts[e1[0]], pts[e1[1]], lw=3.0)
    f.seg(pts[e2[0]], pts[e2[1]], lw=3.0, dashed=True)
    f.poly([pts[e2[0]], pts[e1[0]], pts[e1[1]], pts[e2[1]]], closed=False, layer="answer")
    f.seg(pts[e2[0]], pts[e2[1]], layer="answer", dashed=True, lw=THIN)
    return f


@figure(f"{S}_p5")
def p5() -> Figure:
    """Practice 5 (SBA review): tent rope 4 m from the stake to the top of the pole, 20 degrees with the ground."""
    S0 = np.array((0.0, 0.0))
    foot = np.array((4 * np.cos(np.radians(20)), 0.0))
    top = np.array((foot[0], 4 * np.sin(np.radians(20))))
    assert np.isclose(angle_deg(S0, foot, top), 20) and np.isclose(dist(S0, top), 4)
    f = Figure(width_in=3.2, height_in=1.3)
    f.seg((-0.4, 0), (foot[0] + 0.5, 0))
    f.seg(foot, top, lw=2.2)
    f.seg(S0, top)
    f.right_angle(foot, S0, top, size=0.22)
    f.side_label(S0, top, "4 m", center=foot, size=11)
    f.side_label(foot, top, "$h$", center=S0, size=11)
    f.arc(S0, foot, top, r=1.1)
    f.text((1.7, 0.28), r"$20^\circ$", size=11, fixed=True)
    return f
