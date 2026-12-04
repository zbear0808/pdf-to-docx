"""Figures for lesson "5.10" (lessons/5.10.yaml), Cross-sections and volume.
Given ink prints on both copies; answer ink is red, key only.
Prisms are oblique (cabinet) drawings: front face true shape, depth at 30 degrees and half length, hidden
edges dashed. A horizontal circle is an ellipse 0.3 times as tall as wide, back half dashed.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.10
"""
import numpy as np

from lesson_builder.figures import Figure, figure

S = '5.10'
DEPTH = 0.5 * np.array((np.cos(np.radians(30)), np.sin(np.radians(30))))
T = 0.3
THIN = 0.8


def _pt(x, y, z):
    """3-D point (x right, y up, z back) to the drawing plane."""
    return np.array((x, y), float) + z * DEPTH


def _arc(c, rx, ry, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.c_[c[0] + rx * np.cos(t), c[1] + ry * np.sin(t)]


def _circle(f, c, r, layer="given", hidden=True, full=False):
    """Horizontal circle at center c: front half solid; back half dashed (or solid when full=True)."""
    c = np.asarray(c, float)
    f.poly(_arc(c, r, T * r, np.pi, 2 * np.pi), closed=False, layer=layer)
    if full:
        f.poly(_arc(c, r, T * r, 0, np.pi), closed=False, layer=layer)
    elif hidden:
        f.poly(_arc(c, r, T * r, 0, np.pi), closed=False, layer=layer, dashed=True, lw=THIN)


def _cyl(f, c, r, top, layer="given"):
    """Cylinder: bottom center c, top center `top` (oblique when top is not straight above c)."""
    c, top = np.asarray(c, float), np.asarray(top, float)
    _circle(f, c, r, layer)
    _circle(f, top, r, layer, full=True)
    f.seg(c + (-r, 0), top + (-r, 0), layer=layer)
    f.seg(c + (r, 0), top + (r, 0), layer=layer)


def _cone(f, c, r, apex, layer="given"):
    c, apex = np.asarray(c, float), np.asarray(apex, float)
    _circle(f, c, r, layer)
    f.seg(c + (-r, 0), apex, layer=layer)
    f.seg(c + (r, 0), apex, layer=layer)


def _prism(f, x0, w, h, d, shift=0.0, layer="given"):
    """Box w (right) by h (up) by d (back), front-lower-left corner at (x0, 0); the top face is slid
    `shift` to the right (oblique when shift != 0). Edges at the back-lower-left corner are dashed."""
    c = {(i, j, k): _pt(x0 + i * w + j * shift, j * h, k * d) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    hidden = (0, 0, 1)
    for a in c:
        for b in c:
            if a < b and sum(p != q for p, q in zip(a, b)) == 1:
                f.seg(c[a], c[b], layer=layer, dashed=hidden in (a, b), lw=THIN if hidden in (a, b) else None)
    return c


# ---------------------------------------------------------------- handout

@figure(f"{S}_coins")
def coins() -> Figure:
    """Warm-up: 10 coins in a straight stack (A) and the same 10 coins slid over (B)."""
    n, r, t, dx = 10, 0.5, 0.12, 0.09
    f = Figure(width_in=1.7, height_in=1.25)
    for x0, step, name in ((0.0, 0.0, "A"), (1.6, dx, "B")):
        for i in range(n):
            c = np.array((x0 + i * step, i * t))
            f.poly(_arc(c, r, T * r, np.pi, 2 * np.pi), closed=False, lw=THIN)
            f.seg(c + (-r, 0), c + (-r, t), lw=THIN)
            f.seg(c + (r, 0), c + (r, t), lw=THIN)
        top = np.array((x0 + (n - 1) * step, n * t))
        f.poly(_arc(top, r, T * r, 0, 2 * np.pi), lw=THIN)
        f.text((x0 + (n - 1) * step / 2, n * t + 0.45), name, size=11)
    assert np.isclose(n * t, n * t)  # same coins, same height
    return f


@figure(f"{S}_shift")
def shift() -> Figure:
    """Problem 1: right prism and oblique prism (same base, same height), one plane cuts both at y = 1."""
    w, h, d, s, y = 2.0, 2.4, 1.6, 1.1, 1.0
    f = Figure(width_in=2.5, height_in=1.35)
    _prism(f, 0, w, h, d)
    _prism(f, 3.2, w, h, d, shift=s)
    for x0, sh in ((0.0, 0.0), (3.2, s)):
        dx = sh * y / h
        sec = [_pt(x0 + dx, y, 0), _pt(x0 + dx + w, y, 0), _pt(x0 + dx + w, y, d), _pt(x0 + dx, y, d)]
        f.poly(sec, fill="0.8", lw=1.3)
    plane = [_pt(-0.6, y, -0.3), _pt(3.2 + w + s + 0.6, y, -0.3), _pt(3.2 + w + s + 0.6, y, d + 0.3),
             _pt(-0.6, y, d + 0.3)]
    f.poly(plane, lw=0.5)
    for x0 in (0.0, 3.2):
        f.text(_pt(x0 + w / 2, 0, d / 2) + (0, 0.02), "$B$", size=9)
    f.label(_pt(0, h / 2, 0), "h", direction=(-1, 0), size=10, offset_pt=5)
    top = _pt(3.2 + s + w, h, 0)
    foot = np.array((top[0], 0.0))
    f.seg(top, foot, dashed=True, lw=THIN)
    f.right_angle(foot, top, _pt(3.2 + w, 0, 0), size=0.2)
    f.label((top + foot) / 2 + (0, -0.5), "h", direction=(1, 0), size=10, offset_pt=5)
    return f


@figure(f"{S}_pair1")
def pair1() -> Figure:
    """Problem 2: cylinder with base area 12 and height 6; prism 4 by 3 by 6."""
    r = np.sqrt(12 / np.pi)
    assert np.isclose(np.pi * r ** 2, 12) and 4 * 3 == 12
    f = Figure(width_in=2.2, height_in=1.65)
    _cyl(f, (0, 0), r, (0, 6))
    f.side_label((-r, 0), (-r, 6), "6", center=(0, 3), size=10)
    f.text((0, 6 + T * r + 0.8), "$B = 12$", size=10)
    c = _prism(f, 4.4, 4, 6, 3)
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "4", center=c[(0, 1, 0)], size=10)
    f.side_label(c[(0, 0, 0)], c[(0, 1, 0)], "6", center=c[(1, 0, 0)], size=10)
    f.text((c[(1, 0, 0)] + c[(1, 0, 1)]) / 2 + (0.6, -0.3), "3", size=10)
    return f


@figure(f"{S}_pair2")
def pair2() -> Figure:
    """Problem 3: oblique cylinder (radius 3, slanted side 10, height 7) and right cylinder (radius 3, height 10)."""
    r, slant, h = 3.0, 10.0, 7.0
    off = np.sqrt(slant ** 2 - h ** 2)
    assert np.isclose(off ** 2 + h ** 2, 100)
    top = np.array((-off, h))
    f = Figure(width_in=2.5, height_in=1.35)
    _cyl(f, (0, 0), r, top)
    f.seg(top, top + (r, 0), dashed=True, lw=THIN)
    f.label(top + (r / 2, T * r), "3", direction=(0, 1), italic=False, size=10, offset_pt=4)
    f.side_label((r, 0), top + (r, 0), "10", center=(-4, h / 2), size=10)
    foot = np.array((top[0] - r, 0))
    f.seg(top + (-r, 0), foot, dashed=True, lw=THIN)
    f.seg(foot, (-r, 0), dashed=True, lw=THIN)
    f.right_angle(foot, top + (-r, 0), (-r, 0), size=0.7)
    f.side_label(foot, top + (-r, 0), "7", center=(0, h / 2), size=10)
    c2 = np.array((9.5, 0))
    _cyl(f, c2, r, c2 + (0, 10))
    f.seg(c2 + (0, 10), c2 + (r, 10), dashed=True, lw=THIN)
    f.label(c2 + (r / 2, 10 + T * r), "3", direction=(0, 1), italic=False, size=10, offset_pt=4)
    f.side_label(c2 + (r, 0), c2 + (r, 10), "10", center=c2 + (0, 5), size=10)
    return f


@figure(f"{S}_pair3")
def pair3() -> Figure:
    """Problem 4: cylinder and cone, each radius 2 and height 6."""
    f = Figure(width_in=1.7, height_in=1.45)
    _cyl(f, (0, 0), 2, (0, 6))
    f.seg((0, 0), (2, 0), dashed=True, lw=THIN)
    f.label((1, 0), "2", direction=(0, -1), italic=False, size=10, offset_pt=7)
    f.side_label((-2, 0), (-2, 6), "6", center=(0, 3), size=10)
    c = np.array((6.0, 0))
    _cone(f, c, 2, c + (0, 6))
    f.seg(c, c + (0, 6), dashed=True, lw=THIN)
    f.seg(c, c + (2, 0), dashed=True, lw=THIN)
    f.right_angle(c, c + (0, 1), c + (1, 0), size=0.45)
    f.label(c + (1, 0), "2", direction=(0, -1), italic=False, size=10, offset_pt=7)
    f.label(c + (0, 1.4), "6", direction=(-1, 0), italic=False, size=10, offset_pt=5)
    return f


@figure(f"{S}_cooldown_key")
def cooldown_key() -> Figure:
    """Problem 5 sample answer (key only): right prism 3 by 2 by 4 and an oblique prism, same base, height 4."""
    assert 3 * 2 * 4 == 24
    f = Figure(width_in=2.2, height_in=1.3)
    c = _prism(f, 0, 3, 4, 2, layer="answer")
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "3", center=c[(0, 1, 0)], size=10, layer="answer")
    f.side_label(c[(0, 0, 0)], c[(0, 1, 0)], "4", center=c[(1, 0, 0)], size=10, layer="answer")
    f.text((c[(1, 0, 0)] + c[(1, 0, 1)]) / 2 + (0.5, -0.25), "2", size=10, layer="answer")
    c2 = _prism(f, 4.6, 3, 4, 2, shift=1.5, layer="answer")
    foot = c2[(0, 1, 0)] - (0, 4)
    f.seg(c2[(0, 1, 0)], foot, layer="answer", dashed=True, lw=THIN)
    f.label((c2[(0, 1, 0)] + foot) / 2, "4", direction=(-1, 0), italic=False, size=10, offset_pt=5, layer="answer")
    f.side_label(c2[(0, 0, 0)], c2[(1, 0, 0)], "3", center=c2[(0, 1, 0)], size=10, layer="answer")
    return f


@figure(f"{S}_notes")
def notes() -> Figure:
    """QuickNotes: a stack of paper as a right prism and the same stack slid over; height h at a right angle."""
    w, h, d, s, n = 2.0, 1.6, 1.4, 0.9, 6
    f = Figure(width_in=1.8, height_in=0.85)
    _prism(f, 0, w, h, d)
    c = _prism(f, 3.0, w, h, d, shift=s)
    for i in range(1, n):
        y = h * i / n
        f.seg(_pt(0, y, 0), _pt(w, y, 0), lw=0.4)
        f.seg(_pt(3.0 + s * y / h, y, 0), _pt(3.0 + w + s * y / h, y, 0), lw=0.4)
    top = c[(1, 1, 0)]
    foot = np.array((top[0], 0))
    f.seg(top, foot, dashed=True, lw=THIN)
    f.right_angle(foot, top, c[(1, 0, 0)], size=0.18)
    f.label((top + foot) / 2, "h", direction=(1, 0), size=10, offset_pt=5)
    return f


# ---------------------------------------------------------------- practice

VASE = [(0.0, 0.55), (0.4, 0.8), (1.0, 0.98), (1.6, 1.0), (2.2, 0.9), (2.7, 0.75), (3.0, 0.82)]


@figure(f"{S}_vase")
def vase() -> Figure:
    """Practice 1: a vase whose base is its narrowest cross-section (so its volume is more than Bh)."""
    ys = np.linspace(0, 3.0, 61)
    rs = np.interp(ys, [p[0] for p in VASE], [p[1] for p in VASE])
    assert (rs[1:] > rs[0]).all()
    f = Figure(width_in=1.0, height_in=1.3)
    f.poly(np.c_[-rs, ys], closed=False)
    f.poly(np.c_[rs, ys], closed=False)
    _circle(f, (0, 0), rs[0])
    _circle(f, (0, 3.0), rs[-1], full=True)
    f.text((0, -0.55), "$B$", size=10)
    f.seg((1.35, 0), (1.35, 3.0), dashed=True, lw=THIN)
    f.label((1.35, 1.5), "h", direction=(1, 0), size=10, offset_pt=5)
    return f


ZIG = [(0.0, 0.0), (2.5, 1.5), (5.0, 0.0), (7.5, 1.5), (10.0, 0.0)]


@figure(f"{S}_zigzag")
def zigzag() -> Figure:
    """Practice 2: zigzag vase; every horizontal cross-section is a 6 by 3 rectangle; height 10."""
    w, d = 6.0, 3.0
    f = Figure(width_in=1.25, height_in=1.55)
    left = [_pt(x, y, 0) for y, x in ZIG]
    right = [_pt(x + w, y, 0) for y, x in ZIG]
    back = [_pt(x + w, y, d) for y, x in ZIG]
    f.poly(left, closed=False)
    f.poly(right, closed=False)
    f.poly(back, closed=False)
    for a, b in zip(right, back):
        f.seg(a, b)
    f.seg(left[0], right[0])
    top = [_pt(0, 10, 0), _pt(w, 10, 0), _pt(w, 10, d), _pt(0, 10, d)]
    f.poly(top)
    f.seg(_pt(0, 0, 0), _pt(0, 0, d), dashed=True, lw=THIN)
    f.seg(_pt(0, 0, d), _pt(w, 0, d), dashed=True, lw=THIN)
    f.side_label(top[0], top[1], "6 in", center=_pt(w / 2, 9, 0), size=9)
    f.text((top[1] + top[2]) / 2 + (0.9, -0.1), "3 in", size=9)
    f.seg((-1.0, 0), (-1.0, 10), dashed=True, lw=THIN)
    f.label((-1.0, 5), "10 in", direction=(-1, 0), italic=False, size=9, offset_pt=12)
    return f
