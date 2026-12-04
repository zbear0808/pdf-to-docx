"""Figures for lesson "5.15" (lessons/5.15.yaml), Putting all the solids together.
Drawn with lesson_builder.figures.solids (cabinet view, hidden edges dashed; round solids as ellipses).
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.15
"""
import numpy as np

from lesson_builder.figures import Figure, P, figure
from lesson_builder.figures import solids as so

S = '5.15'
FS = 10


# Warm-up: A triangular prism (legs 8 and 3, height 10): 120. B cone r 5, h 6: 50 pi.
# C cylinder r 5, h 8: 200 pi. D rectangular pyramid 3 by 4, h 6: 24.
assert 0.5 * 8 * 3 * 10 == 120 and np.isclose(np.pi * 25 * 6 / 3, 50 * np.pi) and 3 * 4 * 6 / 3 == 24


@figure(f"{S}_warmup")
def warmup() -> Figure:
    f = Figure(width_in=3.8, height_in=2.0)
    u = 0.14
    # A lies on a rectangular face: the right-triangle end is the front face (true shape), length 10 goes back.
    a = so.prism(f, [(0, 0), (8 * u, 0), (0, 3 * u)], 10 * u, axis="back")
    b0, b1, b2 = a["bottom"]
    f.right_angle(b0, b1, b2, size=0.15)
    f.side_label(b0, b1, "8", center=b2, size=FS)
    f.side_label(b0, b2, "3", center=b1, size=FS)
    m10 = (b1 + a["top"][1]) / 2
    f.text(m10 + (0.32, -0.26), "10", size=FS, fixed=True)
    f.text(a["top"][2] + (0, 0.3), "A", size=11)
    v = 0.15
    c = so.cone(f, (3.1, 0), r=5 * v, h=6 * v)
    so.radius_marker(f, c["base"], c["bottom_rim_right"], "5", side=(0, -1), size=FS)
    so.height_marker(f, c["base"], c["apex"], "6", x=c["base"][0] + 5 * v + 0.2, side=1, size=FS)
    f.text(c["apex"] + (0, 0.3), "B", size=11)
    y = so.cylinder(f, (6.0, 0), r=5 * v, h=8 * v)
    so.radius_marker(f, y["base"], y["bottom_rim_right"], "5", size=FS)
    so.height_marker(f, y["bottom_right"], y["top_right"], "8", x=y["top_right"][0] + 0.2, side=1,
                     altitude=False, size=FS)
    f.text(y["top"] + (0, 0.45), "C", size=11)
    p = so.pyramid(f, [(0, 0), (3 * v, 0), (3 * v, 4 * v), (0, 4 * v)], 6 * v, at=(8.6, 0, 0))
    so.height_marker(f, p["foot"], p["apex"], "6", x=max(q[0] for q in p["base"]) + 0.2, side=1, size=FS)
    f.side_label(p["base"][0], p["base"][1], "3", center=p["foot"], size=FS)
    so.depth_label(f, p["base"][1], p["base"][2], "4", center=p["foot"], size=FS)
    f.text(p["apex"] + (0, 0.3), "D", size=11)
    return f


# Problem 1: cone with height 7 and slant 8: r = sqrt(15), V = 35 pi.
R1 = np.sqrt(8 ** 2 - 7 ** 2)
assert np.isclose(R1 ** 2, 15) and np.isclose(np.pi * R1 ** 2 * 7 / 3, 35 * np.pi)


@figure(f"{S}_cone")
def cone_fig() -> Figure:
    f = Figure(width_in=1.2, height_in=1.9)
    s = 0.2
    c = so.cone(f, (0, 0), r=R1 * s, h=7 * s)
    so.height_marker(f, c["base"], c["apex"], "7", x=-R1 * s - 0.2, side=-1, size=FS)
    f.seg(c["base"], c["bottom_rim_right"], dashed=True, lw=so.THIN)
    f.right_angle(c["base"], c["apex"], c["bottom_rim_right"], size=0.1)
    f.side_label(c["bottom_right"], c["apex"], "8", center=c["base"], size=FS)
    return f


# Problem 2: oblique prism. Front face: bottom 7.5, slanted side over a 3 m offset at 65 degrees; depth 4.5.
H2 = 3 * np.tan(np.radians(65))
assert np.isclose(H2, 6.4335, atol=1e-3) and np.isclose(7.5 * 4.5 * H2, 217.13, atol=0.01)


@figure(f"{S}_oblique")
def oblique() -> Figure:
    f = Figure(width_in=2.4, height_in=1.8)
    s = 0.2
    base = [(3 * s, 0), (10.5 * s, 0), (7.5 * s, H2 * s), (0, H2 * s)]
    so.prism(f, base, 4.5 * s, axis="back")
    O, X, T = np.array((0.0, 0.0)), np.array((3 * s, 0.0)), np.array((0.0, H2 * s))
    f.seg(T, O, dashed=True, lw=so.THIN)
    f.seg(O, X, dashed=True, lw=so.THIN)
    f.right_angle(O, X, T, size=0.1)
    f.side_label(O, X, "3 m", center=(0.3, 1), size=FS)
    f.side_label(X, (10.5 * s, 0), "7.5 m", center=(1.4, 1), size=FS)
    back = so.CABINET.pt((10.5 * s, 4.5 * s, 0))
    so.depth_label(f, (10.5 * s, 0), back, "4.5 m", center=(1.4, 0.6), size=FS)
    f.arc(X, O, T, r=0.18)
    f.angle_label(X, T, O, r"$65^\circ$", dist=0.42, size=9)
    return f


# Problem 3: right triangular prism, legs 55 (front, unlabeled) and 48 (back), hypotenuse 73, height 31.
assert 48 ** 2 + 55 ** 2 == 73 ** 2 and 0.5 * 48 * 55 * 31 == 40920


@figure(f"{S}_triprism")
def triprism() -> Figure:
    f = Figure(width_in=1.9, height_in=1.6)
    s = 0.025
    a = so.prism(f, [(0, 0), (55 * s, 0), (0, 48 * s)], 31 * s)
    b0, b1, b2 = a["bottom"]
    t0, t1, t2 = a["top"]
    f.right_angle(t0, t1, t2, size=0.09)
    so.depth_label(f, t0, t2, "48 cm", center=t1, size=FS)
    so.depth_label(f, t1, t2, "73 cm", center=b0, size=FS)
    f.side_label(b1, t1, "31 cm", center=b0, size=FS)
    return f


# Problem 4: figure rotated around the vertical axis: cylinder r 2, h 5 (y 1 to 6) and cone r 2, h 3 (y 6 to 9).
SPIN = P((0, 1), (2, 1), (2, 6), (0, 9))
assert np.isclose(np.pi * 4 * 5 + np.pi * 4 * 3 / 3, 24 * np.pi)


@figure(f"{S}_spin")
def spin() -> Figure:
    f = Figure(width_in=2.6, height_in=2.0)
    f.grid(-3, 4, 0, 10)
    f.poly(SPIN, lw=1.6)
    f.seg((0, 0), (0, 10), lw=2.6)
    cy = so.cylinder(f, (8.5, 1), r=2, h=5, layer="answer")
    so.cone(f, (8.5, 6), r=2, h=3, layer="answer")
    so.radius_marker(f, cy["base"], cy["bottom_rim_right"], "2", layer="answer", size=FS)
    so.height_marker(f, cy["bottom_right"], cy["top_right"], "5", x=11.0, side=1, altitude=False,
                     layer="answer", size=FS)
    so.height_marker(f, (10.5, 6), (8.5, 9), "3", x=11.0, side=1, altitude=False, layer="answer", size=FS)
    return f


# In-class (IL cool-down): A cone r 2.5, h 10 (65.4); B square prism 5 by 5, h 2.5 (62.5).
assert np.isclose(np.pi * 2.5 ** 2 * 10 / 3, 65.45, atol=0.01) and 5 * 5 * 2.5 == 62.5


@figure(f"{S}_seeds")
def seeds() -> Figure:
    f = Figure(width_in=2.2, height_in=1.7)
    s = 0.14
    c = so.cone(f, (0, 0), r=2.5 * s, h=10 * s)
    so.radius_marker(f, c["base"], c["bottom_rim_right"], "2.5", side=(0, -1), size=FS)
    so.height_marker(f, c["base"], c["apex"], "10", x=-2.5 * s - 0.2, side=-1, size=FS)
    f.text(c["apex"] + (0, 0.25), "A", size=11)
    b = so.box(f, 5 * s, 5 * s, 2.5 * s, at=(1.3, 0, 0))
    k = b["corner"]
    f.side_label(k[(0, 0, 0)], k[(1, 0, 0)], "5", center=k[(0, 0, 1)], size=FS)
    f.side_label(k[(0, 0, 0)], k[(0, 0, 1)], "2.5", center=k[(1, 0, 0)], size=FS)
    so.depth_label(f, k[(1, 0, 0)], k[(1, 1, 0)], "5", center=k[(0, 0, 0)], size=FS)
    f.text(k[(0, 1, 1)] + (0.2, 0.3), "B", size=11)
    return f


# Practice 1 (IL PP 1): right cone, diameter 10, V = 100 pi: h = 12, apex to edge 13.
assert np.isclose(100 * 3 / 25, 12) and 5 ** 2 + 12 ** 2 == 13 ** 2


@figure(f"{S}_p1")
def p1() -> Figure:
    f = Figure(width_in=1.1, height_in=1.6)
    c = so.cone(f, (0, 0), r=0.6, h=1.3)
    f.seg(c["base"] - (0.6, 0), c["bottom_rim_right"], dashed=True, lw=so.THIN)
    f.side_label(c["base"] - (0.6, 0), c["bottom_rim_right"], "10", center=c["apex"], size=FS)
    return f


# Practice 2 (IL PP 2): square pyramid, side 10, apex to the middle of a base edge 13: h = 12, V = 400.
assert 5 ** 2 + 12 ** 2 == 13 ** 2 and 100 * 12 / 3 == 400


@figure(f"{S}_p2")
def p2() -> Figure:
    f = Figure(width_in=1.7, height_in=1.9)
    p = so.pyramid(f, [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], 1.8)
    m = (p["base"][0] + p["base"][1]) / 2
    f.seg(p["apex"], m, lw=so.THIN)
    f.dots([m], size=8)
    f.ticks(p["base"][0], m, n=1, size=0.05)
    f.ticks(m, p["base"][1], n=1, size=0.05)
    f.side_label(p["base"][0], p["base"][1], "10", center=p["apex"], size=FS)
    so.depth_label(f, m, p["apex"], "13", center=p["base"][0], offset_pt=6, size=FS)
    return f
