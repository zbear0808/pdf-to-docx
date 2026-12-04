"""Figures for lesson "5.14" (lessons/5.14.yaml), Working with pyramids.
Drawn with lesson_builder.figures.solids (cabinet view, hidden edges dashed; round solids as ellipses).
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.14
"""
import numpy as np

from lesson_builder.figures import Figure, figure
from lesson_builder.figures import solids as so

S = '5.14'
V = so.CABINET
FS = 10


def vol_pyr(B, h):
    return B * h / 3


# Warm-up: pyramid 5 by 4, h 6; A prism 5 by 4 by 2; B triangular pyramid, legs 6 and 4, h 10 (1 unit = 0.2).
assert vol_pyr(5 * 4, 6) == 40 and 5 * 4 * 2 == 40 and vol_pyr(0.5 * 6 * 4, 10) == 40
U = 0.2


@figure(f"{S}_warmup")
def warmup() -> Figure:
    FS = 11  # prints at about 8.6 pt at fig_w 2.6
    f = Figure(width_in=3.6, height_in=2.2)
    p = so.pyramid(f, [(0, 0), (5 * U, 0), (5 * U, 4 * U), (0, 4 * U)], 6 * U)
    so.height_marker(f, p["foot"], p["apex"], "6", x=-0.25, size=FS)
    f.side_label(p["base"][0], p["base"][1], "5", center=p["foot"], size=FS)
    so.depth_label(f, p["base"][1], p["base"][2], "4", center=p["foot"], size=FS)
    f.text(p["apex"] + (0, 0.3), "Pyramid", size=FS)
    b = so.box(f, 5 * U, 4 * U, 2 * U, at=(2.0, 0, 0))
    c = b["corner"]
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "5", center=c[(0, 0, 1)], size=FS)
    f.side_label(c[(0, 0, 0)], c[(0, 0, 1)], "2", center=c[(1, 0, 0)], size=FS)
    so.depth_label(f, c[(1, 0, 0)], c[(1, 1, 0)], "4", center=c[(0, 0, 0)], size=FS)
    f.text(c[(0, 1, 1)] + (0.25, 0.35), "A", size=11)
    t = so.pyramid(f, [(0, 0), (6 * U, 0), (0, 4 * U)], 10 * U, at=(3.9, 0, 0))
    base = t["base"]
    f.right_angle(base[0], base[1], base[2], size=0.2)
    f.side_label(base[0], base[1], "6", center=t["foot"], size=FS)
    so.depth_label(f, base[0], base[2], "4", center=t["foot"], size=FS)
    so.height_marker(f, t["foot"], t["apex"], "10", x=base[1][0] + 0.3, side=1, size=FS)
    f.text(t["apex"] + (0, 0.3), "B", size=11)
    return f


# Problems 1-2: a cone with radius r and height h.
assert np.isclose(16 * 3 / 9, 16 / 3) and np.isclose(np.sqrt(16 * 3 / 3), 4)


@figure(f"{S}_cone")
def cone_fig() -> Figure:
    f = Figure(width_in=1.3, height_in=2.1)
    c = so.cone(f, (0, 0), r=0.8, h=1.6)
    so.radius_marker(f, c["base"], c["bottom_rim_right"], "r", side=(0, 1), italic=True, size=FS + 1)
    so.height_marker(f, c["base"], c["apex"], "h", side=-1, italic=True, size=FS + 1)
    return f


# Problem 4: a pyramid with base area B and height h (letters only).
@figure(f"{S}_ice")
def ice() -> Figure:
    f = Figure(width_in=1.3, height_in=1.5)
    p = so.pyramid(f, [(0, 0), (1.4, 0), (1.4, 1.2), (0, 1.2)], 1.4)
    so.height_marker(f, p["foot"], p["apex"], "h", x=-0.25, italic=True, size=FS + 1)
    f.text(p["foot"] + (0.3, -0.12), "$B$", size=FS + 1)
    return f


# Practice 2 (IL PP 3, four of six, target changed to 60): A prism 4 by 5 by 3; B rectangular pyramid 4 by 2, h 5;
# C cone B = 15, h 12; D cylinder r 2, h 15/pi. Volume 60: A, C, D.
assert 4 * 5 * 3 == 60 and not np.isclose(vol_pyr(8, 5), 60) and vol_pyr(15, 12) == 60
assert np.isclose(np.pi * 4 * 15 / np.pi, 60)
W = 0.22


@figure(f"{S}_p2")
def p2() -> Figure:
    f = Figure(width_in=3.6, height_in=1.9)
    b = so.box(f, 4 * W, 5 * W, 3 * W)
    c = b["corner"]
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "4", center=c[(0, 0, 1)], size=FS)
    f.side_label(c[(0, 0, 0)], c[(0, 0, 1)], "3", center=c[(1, 0, 0)], size=FS)
    so.depth_label(f, c[(1, 0, 0)], c[(1, 1, 0)], "5", center=c[(0, 0, 0)], size=FS)
    p = so.pyramid(f, [(0, 0), (4 * W, 0), (4 * W, 2 * W), (0, 2 * W)], 5 * W, at=(2.3, 0, 0))
    so.height_marker(f, p["foot"], p["apex"], "5", x=p["base"][0][0] - 0.2, size=FS)
    f.side_label(p["base"][0], p["base"][1], "4", center=p["foot"], size=FS)
    so.depth_label(f, p["base"][1], p["base"][2], "2", center=p["foot"], size=FS)
    r = 0.5
    k = so.cone(f, (4.8, 0.15), r=r, h=12 * W)
    so.height_marker(f, k["base"], k["apex"], "12", x=k["base"][0] - r - 0.25, side=-1, size=FS)
    f.text(k["base"] + (0, -0.38), "$B = 15$", size=FS)
    y = so.cylinder(f, (6.1, 0.15), r=2 * W, h=15 / np.pi * W)
    so.radius_marker(f, y["base"], y["bottom_rim_right"], "2", size=FS)
    so.height_marker(f, y["bottom_right"], y["top_right"], r"$15/\pi$", x=y["top_right"][0] + 0.2,
                     side=1, altitude=False, size=FS)
    for pt, s in ((c[(0, 0, 1)] + (0.1, 0.55), "A"), (p["apex"] + (0, 0.25), "B"),
                  (k["apex"] + (0, 0.25), "C"), (y["top"] + (0, 0.45), "D")):
        f.text(pt, s, size=11)
    return f


# Practice 4 (IL PP 7) cut in the fix round: repeats 5.11 practice.
