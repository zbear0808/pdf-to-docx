"""Figures for lesson "5.11" (lessons/5.11.yaml), Prisms practice.
Given ink prints on both copies; answer ink is red, key only.
A horizontal circle is an ellipse 0.3 times as tall as wide, back half dashed. Prisms are oblique (cabinet)
drawings: depth at 30 degrees and half length, hidden edges dashed. Depth labels use f.text.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.11
"""
import numpy as np

from lesson_builder.figures import Figure, figure

S = '5.11'
DEPTH = 0.5 * np.array((np.cos(np.radians(30)), np.sin(np.radians(30))))
T = 0.3
THIN = 0.8


def _pt(x, y, z):
    return np.array((x, y), float) + z * DEPTH


def _arc(c, rx, ry, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.c_[c[0] + rx * np.cos(t), c[1] + ry * np.sin(t)]


def _circle(f, c, r, hidden=True, full=False):
    c = np.asarray(c, float)
    f.poly(_arc(c, r, T * r, np.pi, 2 * np.pi), closed=False)
    if full:
        f.poly(_arc(c, r, T * r, 0, np.pi), closed=False)
    elif hidden:
        f.poly(_arc(c, r, T * r, 0, np.pi), closed=False, dashed=True, lw=THIN)


def _cyl(f, c, r, top):
    """Cylinder: bottom center c, top center `top` (oblique when top is not straight above c)."""
    c, top = np.asarray(c, float), np.asarray(top, float)
    _circle(f, c, r)
    _circle(f, top, r, full=True)
    f.seg(c + (-r, 0), top + (-r, 0))
    f.seg(c + (r, 0), top + (r, 0))


def _dash(f, a, b):
    f.seg(a, b, dashed=True, lw=THIN)


# ---------------------------------------------------------------- handout

@figure(f"{S}_warmup")
def warmup() -> Figure:
    """A: right cone, slant 17.3 in, radius 6.5 in. B: oblique cylinder, slanted side 12 mm at 50 degrees."""
    r, slant = 6.5, 17.3
    h = np.sqrt(slant ** 2 - r ** 2)
    assert round(h, 1) == 16.0
    f = Figure(width_in=2.9, height_in=1.55)
    c = np.array((0.0, 0.0))
    apex = c + (0, h)
    _circle(f, c, r)
    f.seg(c + (-r, 0), apex)
    f.seg(c + (r, 0), apex)
    _dash(f, c, apex)
    _dash(f, c, c + (r, 0))
    f.right_angle(c, apex, c + (r, 0), size=1.0)
    f.side_label(c + (-r, 0), apex, "17.3 in", center=c + (3, 3), size=9)
    f.label(c + (r / 2, -T * r), "6.5 in", direction=(0, -1), italic=False, size=9, offset_pt=5)
    f.text(c + (-r, h + 0.6), "A", size=11)
    rb, s, ang = 4.0, 12.0, np.radians(50)
    hb = s * np.sin(ang)
    assert round(hb, 1) == 9.2
    cb = np.array((14.0, 0.0))
    top = cb + (s * np.cos(ang), hb)
    _cyl(f, cb, rb, top)
    f.side_label(cb + (-rb, 0), top + (-rb, 0), "12 mm", center=top + (rb, -hb), size=9)
    v = cb + (rb, 0)
    _dash(f, v, v + (5.5, 0))
    f.arc(v, v + (5.5, 0), top + (rb, 0), r=1.8)
    f.angle_label(v, v + (5.5, 0), top + (rb, 0), r"$50^\circ$", dist=3.6, size=9)
    f.text(cb + (-rb, h + 0.6), "B", size=11)
    return f


@figure(f"{S}_diag")
def diag() -> Figure:
    """Problem 1: right cylinder, radius 5 cm; the 15 cm diagonal goes from a top edge to the opposite bottom edge."""
    r, d = 5.0, 15.0
    h = np.sqrt(d ** 2 - (2 * r) ** 2)
    assert np.isclose(h ** 2, 125)
    f = Figure(width_in=1.25, height_in=1.55)
    _cyl(f, (0, 0), r, (0, h))
    _dash(f, (0, h), (r, h))
    f.label((r / 2, h + T * r), "5 cm", direction=(0, 1), italic=False, size=9, offset_pt=5)
    _dash(f, (-r, 0), (r, 0))
    f.seg((-r, h), (r, 0), lw=1.2)
    f.label((1.6, h * 0.42), "15 cm", direction=(1, 0.6), italic=False, size=9, offset_pt=5)
    f.right_angle((-r, 0), (-r, h), (r, 0), size=0.9)
    return f


@figure(f"{S}_oblique")
def oblique() -> Figure:
    """Problem 2: oblique cylinder, radius 5, slanted side 10 at 40 degrees; dashed height."""
    r, s, ang = 5.0, 10.0, np.radians(40)
    h = s * np.sin(ang)
    assert round(h, 2) == 6.43
    top = np.array((s * np.cos(ang), h))
    f = Figure(width_in=2.0, height_in=1.2)
    _cyl(f, (0, 0), r, top)
    _dash(f, top, top + (r, 0))
    f.label(top + (r / 2, T * r), "5", direction=(0, 1), italic=False, size=10, offset_pt=4)
    v = np.array((r, 0))
    tr = top + (r, 0)
    foot = np.array((tr[0], 0.0))
    _dash(f, v, foot)
    _dash(f, tr, foot)
    f.right_angle(foot, tr, v, size=0.6)
    lb = np.array((-r, 0.0))
    f.label(lb + 0.5 * (tr - v), "10", direction=(-0.8, 0.6), italic=False, size=10, offset_pt=6)
    f.arc(v, foot, tr, r=1.5)
    f.angle_label(v, foot, tr, r"$40^\circ$", dist=3.4, size=9)
    return f


@figure(f"{S}_circ")
def circ() -> Figure:
    """Problem 3: oblique cylinder, circumference 4 m, height 2 m (r = 2 / pi)."""
    r, h, off = 2 / np.pi, 2.0, 0.9
    assert np.isclose(2 * np.pi * r, 4)
    top = np.array((-off, h))
    f = Figure(width_in=1.15, height_in=1.15)
    _cyl(f, (0, 0), r, top)
    tl = top + (-r, 0)
    a = np.array((tl[0], 0.0))
    _dash(f, tl, a)
    _dash(f, a, (-r, 0))
    f.right_angle(a, tl, (-r, 0), size=0.13)
    f.label(a + (0, h / 2), "2 m", direction=(-1, 0), italic=False, size=9, offset_pt=5)
    f.label((0, -T * r), "$C = 4$ m", direction=(0, -1), italic=False, size=9, offset_pt=6)
    return f


CHEVRON = [(0, 57), (35, 57), (31, 28.5), (35, 0), (0, 0), (-4, 28.5)]


@figure(f"{S}_cayan")
def cayan() -> Figure:
    """Problem 4: Cayan Tower floor plan, a chevron of two parallelograms (35 m by 28.5 m each) with a
    circular core of diameter 17 m."""
    assert 2 * 35 * 28.5 == 57 * 35 == 1995
    f = Figure(width_in=1.6, height_in=2.0)
    f.poly(CHEVRON)
    c = np.array((14.0, 28.5))
    f.poly(_arc(c, 8.5, 8.5, 0, 2 * np.pi, 90))
    _dash(f, c - (8.5, 0), c + (8.5, 0))
    f.label(c - (0, 0.5), "17 m", direction=(0, -1), italic=False, size=8, offset_pt=5)
    f.label((17.5, 57), "35 m", direction=(0, 1), italic=False, size=9, offset_pt=5)
    f.seg((41, 0), (41, 57), lw=0.6)
    f.seg((39.5, 0), (42.5, 0), lw=0.6)
    f.seg((39.5, 57), (42.5, 57), lw=0.6)
    f.label((41, 28.5), "57 m", direction=(1, 0), italic=False, size=9, offset_pt=8)
    return f


@figure(f"{S}_hole")
def hole() -> Figure:
    """Problem 5 (IL cool-down): cylinder radius 4 cm, height 10 cm, square hole with 4 cm sides."""
    r, h, s = 4.0, 10.0, 4.0
    assert round(np.pi * r ** 2 * h - s * s * h, 1) == 342.7
    f = Figure(width_in=1.45, height_in=1.95)
    _cyl(f, (0, 0), r, (0, h))
    q = s / np.sqrt(2)
    sq = [(-q, h), (0, h + T * q), (q, h), (0, h - T * q)]
    f.poly(sq)
    for x, y in (sq[0], sq[3], sq[2]):
        _dash(f, (x, y), (x, y - h))
    _dash(f, (0, 0), (-r, 0))
    f.label((-r / 2, -T * r), "$r = 4$ cm", direction=(0, -1), italic=False, size=9, offset_pt=5)
    f.side_label((r, 0), (r, h), "10 cm", center=(0, h / 2), size=9)
    return f


# ---------------------------------------------------------------- practice

@figure(f"{S}_p1")
def p1() -> Figure:
    """Practice 1: triangular prism; front base A, B, C with the right angle at C, AB = 5, AC = 4; edge CF = 8
    (drawn at half length). Back vertices D, E, F; F is hidden."""
    C, B, A = _pt(0, 0, 0), _pt(3, 0, 0), _pt(0, 4, 0)
    F, E, D = _pt(0, 0, 8), _pt(3, 0, 8), _pt(0, 4, 8)
    assert np.isclose(np.linalg.norm(A - B), 5) and np.isclose(np.linalg.norm(A - C), 4)
    f = Figure(width_in=1.7, height_in=1.5)
    f.poly([A, B, C])
    for a, b in ((A, D), (B, E), (D, E)):
        f.seg(a, b)
    for a, b in ((C, F), (F, E), (F, D)):
        _dash(f, a, b)
    f.right_angle(C, A, B, size=0.35)
    f.dots([A, B, C, D, E, F], size=8)
    f.label_poly([A, B, C], "ABC", overrides={"A": (-1, 0.3), "B": (0.3, -1), "C": (-1, -0.5)})
    f.label(D, "D", direction=(0, 1))
    f.label(E, "E", direction=(1, 0))
    f.label(F, "F", direction=(0.4, 1))
    f.side_label(A, B, "5", center=_pt(3, 4, 0), size=10)
    f.side_label(C, A, "4", center=B, size=10)
    f.text((B + E) / 2 + (0.45, -0.5), "8", size=10)
    return f


@figure(f"{S}_p2")
def p2() -> Figure:
    """Practice 2: oblique cylinder, radius 2; A on the bottom edge, B on the top edge, AB = 6 sqrt 2 at 45 degrees."""
    r = 2.0
    A, B = np.array((r, 0.0)), np.array((r + 6.0, 6.0))
    assert np.isclose(np.linalg.norm(B - A), 6 * np.sqrt(2))
    f = Figure(width_in=1.5, height_in=1.15)
    _cyl(f, (0, 0), r, B - (r, 0))
    _dash(f, (0, 0), (-r, 0))
    f.label((-r / 2, -T * r), "2", direction=(0, -1), italic=False, size=10, offset_pt=4)
    _dash(f, A, A + (3.5, 0))
    f.arc(A, A + (3.5, 0), B, r=1.2)
    f.angle_label(A, A + (3.5, 0), B, r"$45^\circ$", dist=2.6, size=9)
    f.dots([A, B], size=8)
    f.label(A, "A", direction=(0.3, -1))
    f.label(B, "B", direction=(1, 0.3))
    return f


@figure(f"{S}_p4")
def p4() -> Figure:
    """Practice 4: a 6 by 6 by 10 block with a cylindrical hole (radius 2) through it, front to back.
    Front face true shape; depth 10 drawn at half length; the back of the hole dashed."""
    s, L, r = 6.0, 10.0, 2.0
    assert round(s * s * L - np.pi * r * r * L, 1) == 234.3
    f = Figure(width_in=1.7, height_in=1.35)
    c = {(i, j, k): _pt(i * s, j * s, k * L) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    hidden = (0, 0, 1)
    for a in c:
        for b in c:
            if a < b and sum(p != q for p, q in zip(a, b)) == 1:
                if hidden in (a, b):
                    _dash(f, c[a], c[b])
                else:
                    f.seg(c[a], c[b])
    m = np.array((s / 2, s / 2))
    f.poly(_arc(m, r, r, 0, 2 * np.pi, 90))
    _dash(f, m, m + (r, 0))
    f.label(m + (r / 2, 0), "2", direction=(0, -1), italic=False, size=9, offset_pt=5)
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "6", center=m, size=10)
    f.side_label(c[(0, 0, 0)], c[(0, 1, 0)], "6", center=m, size=10)
    f.text((c[(1, 0, 0)] + c[(1, 0, 1)]) / 2 + (0.8, -0.4), "10", size=10)
    return f
