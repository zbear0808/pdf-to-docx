"""Figures for lesson "5.4" (lessons/5.4.yaml), Scaling and area.
Given ink (layer="given") prints on the student copy and the key; answer ink (layer="answer") is red, key only.
Loop: uv run lesson-builder figs <unit> -l "5.4" (0 errors, no label warnings).
"""
import numpy as np

from lesson_builder.figures import Figure, P, angle_deg, assert_dilation, dist, figure

S = '5.4'


def _area(pts) -> float:
    x, y = np.asarray(pts, float).T
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


# Warm-up and Problem 1: rectangle ABCD (5 by 2), dilated from A by 2.
A, B, C, D = P((0, 0), (5, 0), (5, 2), (0, 2))
B2, C2, D2 = P((10, 0), (10, 4), (0, 4))
assert_dilation(A, [B, C, D], [B2, C2, D2], 2)
assert np.isclose(_area([A, B, C, D]), 10) and np.isclose(_area([A, B2, C2, D2]), 40)


@figure(f"{S}_warmup")
def warmup() -> Figure:
    f = Figure(width_in=2.7, height_in=1.25)
    f.grid(0, 10, 0, 4)
    f.poly([A, B2, C2, D2])
    f.poly([A, B, C, D], lw=1.8)
    f.dots([A, B, C, D, B2, C2, D2])
    f.label(A, "A", direction=(-1, -1))
    f.label(B, "B", direction=(0, -1))
    f.label(C, "C", direction=(1, -1))
    f.label(D, "D", direction=(-1, 0))
    f.label(B2, "B'", direction=(1, -1))
    f.label(C2, "C'", direction=(1, 1))
    f.label(D2, "D'", direction=(-1, 1))
    # Problem 1 key: the image splits into 4 copies of ABCD.
    f.seg(P(5, 2), P(5, 4), layer="answer", dashed=True)
    f.seg(P(5, 2), P(10, 2), layer="answer", dashed=True)
    return f


# Problem 4: a shape covered by rectangles (vertical strips that fit inside an ellipse).
EA, EB = 2.2, 1.3


@figure(f"{S}_blob")
def blob() -> Figure:
    t = np.linspace(0, 2 * np.pi, 200)
    ell = np.c_[EA * np.cos(t), EB * np.sin(t)]
    f = Figure(width_in=1.7, height_in=1.05)
    f.poly(ell, lw=1.4)
    w = 0.4
    for x0 in np.arange(-EA + w, EA - w + 1e-9, w):
        far = max(abs(x0), abs(x0 + w))
        h = EB * np.sqrt(max(0.0, 1 - (far / EA) ** 2))
        if h < 0.05:
            continue
        rect = P((x0, -h), (x0 + w, -h), (x0 + w, h), (x0, h))
        assert all((p[0] / EA) ** 2 + (p[1] / EB) ** 2 <= 1 + 1e-9 for p in rect)
        f.poly(rect, lw=0.8, fill="0.85")
    return f


# QuickNotes: a 5 by 4 rectangle dilated by 3 holds 9 copies (area 20 each, 180 in all).
@figure(f"{S}_notes")
def notes() -> Figure:
    f = Figure(width_in=1.7, height_in=1.36)
    f.poly(P((0, 0), (15, 0), (15, 12), (0, 12)))
    for x in (5, 10):
        f.seg(P(x, 0), P(x, 12), lw=0.8)
    for y in (4, 8):
        f.seg(P(0, y), P(15, y), lw=0.8)
    for i in range(3):
        for j in range(3):
            f.text(P(2.5 + 5 * i, 2 + 4 * j), "20", size=10)
    for i in range(3):
        f.side_label(P(5 * i, 0), P(5 * i + 5, 0), "5", center=P(7.5, 6), size=10)
        f.side_label(P(0, 4 * i), P(0, 4 * i + 4), "4", center=P(7.5, 6), size=10)
    assert np.isclose(15 * 12, 9 * 20)
    return f


# Practice 2: triangle ABC dilated from A by 3; the image splits into 9 copies.
TA, TB, TC = P((0, 0), (1.6, 0), (0.5, 1.1))
TB3, TC3 = 3 * TB, 3 * TC
assert_dilation(TA, [TB, TC], [TB3, TC3], 3)


@figure(f"{S}_p2")
def p2() -> Figure:
    f = Figure(width_in=1.9, height_in=1.35)
    f.poly([TA, TB, TC], fill="0.8", lw=1.2)
    f.poly([TA, TB3, TC3])
    small = []
    for i in range(3):
        for j in range(3 - i):
            o = i * TB + j * TC
            small.append([o, o + TB, o + TC])
            if i + j <= 1:
                small.append([o + TB, o + TB + TC, o + TC])
    assert len(small) == 9 and all(np.isclose(_area(t), _area([TA, TB, TC])) for t in small)
    for t in (1, 2):
        f.seg(t * TB, t * TC, lw=0.8)
        f.seg(t * TC, t * TC + (3 - t) * TB, lw=0.8)
        f.seg(t * TB, t * TB + (3 - t) * TC, lw=0.8)
    f.dots([TA, TB, TC, TB3, TC3])
    f.label(TA, "A", direction=(-1, -1))
    f.label(TB, "B", direction=(0, -1))
    f.label(TC, "C", direction=(-1, 0.3))
    f.label(TB3, "B'", direction=(1, -1))
    f.label(TC3, "C'", direction=(0, 1))
    return f


# Practice 5 (Unit 4 review): right triangle, right angle C, angle B = 56, CA = 8, BC = x.
RC, RA = P((0, 0), (8, 0))
RB = np.array((0.0, 8 / np.tan(np.radians(56))))
assert np.isclose(angle_deg(RB, RC, RA), 56) and np.isclose(dist(RC, RA), 8)


@figure(f"{S}_p5")
def p5() -> Figure:
    f = Figure(width_in=1.7, height_in=1.25)
    f.poly([RA, RB, RC])
    f.dots([RA, RB, RC])
    f.right_angle(RC, RA, RB, size=0.6)
    f.arc(RB, RC, RA, r=1.2)
    f.angle_label(RB, RC, RA, r"$56^\circ$")
    f.side_label(RC, RA, "8", center=RB)
    f.side_label(RB, RC, "$x$", center=RA)
    f.label_poly([RA, RB, RC], "ABC")
    return f
