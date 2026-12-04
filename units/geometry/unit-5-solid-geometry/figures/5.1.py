"""Figures for lesson "5.1" (lessons/5.1.yaml), Solids of rotation.
Given ink (layer="given") prints on the student copy and the key; answer ink (layer="answer") is red, key only.
Solids are line drawings: a circle seen at a slant is an ellipse T times as tall as it is wide, and hidden
back halves are dashed. Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.1
"""
import numpy as np

from lesson_builder.figures import Figure, P, angle_deg, dist, figure

S = '5.1'
T = 0.3          # ellipse height / width for a circle seen from a little above
THIN = 0.9       # axis and hidden-edge weight


def arc(cx, cy, a, b, t0, t1, n=60):
    t = np.linspace(t0, t1, n)
    return np.column_stack([cx + a * np.cos(t), cy + b * np.sin(t)])


def flat_circle(f, cx, cy, r, layer="given", hidden=True):
    """Horizontal circle (vertical axis): front half solid, back half dashed when hidden."""
    f.poly(arc(cx, cy, r, r * T, np.pi, 2 * np.pi), closed=False, layer=layer)
    f.poly(arc(cx, cy, r, r * T, 0, np.pi), closed=False, layer=layer, dashed=hidden,
           lw=THIN if hidden else None)


def end_circle(f, cx, cy, r, layer="given", hidden=False):
    """Vertical circle (horizontal axis) seen from a little to the right: right half solid."""
    f.poly(arc(cx, cy, r * T, r, -np.pi / 2, np.pi / 2), closed=False, layer=layer)
    f.poly(arc(cx, cy, r * T, r, np.pi / 2, 3 * np.pi / 2), closed=False, layer=layer, dashed=hidden,
           lw=THIN if hidden else None)


def cylinder(f, cx, y0, r, h, layer="given"):
    flat_circle(f, cx, y0, r, layer)
    flat_circle(f, cx, y0 + h, r, layer, hidden=False)
    f.seg((cx - r, y0), (cx - r, y0 + h), layer=layer)
    f.seg((cx + r, y0), (cx + r, y0 + h), layer=layer)


def cone(f, cx, y0, r, h, layer="given"):
    flat_circle(f, cx, y0, r, layer)
    f.seg((cx - r, y0), (cx, y0 + h), layer=layer)
    f.seg((cx + r, y0), (cx, y0 + h), layer=layer)


def axis_v(f, x, y0, y1, layer="given"):
    f.seg((x, y0), (x, y1), layer=layer, dashed=True, lw=THIN)


def axis_h(f, y, x0, x1, layer="given"):
    f.seg((x0, y), (x1, y), layer=layer, dashed=True, lw=THIN)


@figure(f"{S}_warmup")
def warmup() -> Figure:
    """Four solids in a row: A cylinder, B cone, C sphere, D rectangular prism."""
    f = Figure(width_in=3.3, height_in=1.25)
    cylinder(f, 0.0, 0.0, 0.6, 1.3)
    cone(f, 1.8, 0.0, 0.65, 1.4)
    c = (3.6, 0.65)
    f.poly(arc(*c, 0.65, 0.65, 0, 2 * np.pi), closed=False)
    flat_circle(f, *c, 0.65)
    # rectangular prism: front face, back face shifted up and right; hidden edges dashed
    x0, w, h, d = 4.75, 1.0, 1.0, np.array((0.35, 0.3))
    fr = P((x0, 0), (x0 + w, 0), (x0 + w, h), (x0, h))
    bk = fr + d
    f.poly(fr)
    f.poly([bk[1], bk[2], bk[3]], closed=False)
    for i in (1, 2, 3):
        f.seg(fr[i], bk[i])
    f.seg(fr[0], bk[0], dashed=True, lw=THIN)
    f.seg(bk[0], bk[1], dashed=True, lw=THIN)
    f.seg(bk[0], bk[3], dashed=True, lw=THIN)
    for x, s in ((0.0, "A"), (1.8, "B"), (3.6, "C"), (x0 + 0.6, "D")):
        f.text((x, -0.45), s)
    return f


@figure(f"{S}_cone")
def cone_fig() -> Figure:
    """Problem 1: right triangle with its vertical leg on the axis. Answer: the cone it traces."""
    O, R, top = P((0, 0), (2, 0), (0, 3))
    assert np.isclose(angle_deg(O, R, top), 90)
    f = Figure(width_in=1.5, height_in=1.6)
    axis_v(f, 0, -0.7, 3.6)
    f.poly([O, R, top])
    f.right_angle(O, R, top, size=0.25)
    f.seg((-2, 0), top, layer="answer")
    flat_circle(f, 0, 0, 2, layer="answer")
    return f


@figure(f"{S}_tube")
def tube() -> Figure:
    """Problem 2: rectangle 1 unit from the axis. Answer: a tube (cylinder with a hole), r = 1 to 2."""
    f = Figure(width_in=1.5, height_in=1.6)
    axis_v(f, 0, -0.7, 3.6)
    f.poly(P((1, 0), (2, 0), (2, 3), (1, 3)))
    assert 1 - 0 > 0    # gap between the axis and the rectangle: the solid has a hole
    for x in (-2, 2):
        f.seg((x, 0), (x, 3), layer="answer")
    for x in (-1, 1):
        f.seg((x, 0), (x, 3), layer="answer", dashed=True, lw=THIN)
    flat_circle(f, 0, 3, 2, layer="answer", hidden=False)
    flat_circle(f, 0, 3, 1, layer="answer", hidden=False)
    flat_circle(f, 0, 0, 2, layer="answer")
    f.poly(arc(0, 0, 1, T, 0, 2 * np.pi), closed=False, layer="answer", dashed=True, lw=THIN)
    return f


def bagel(f, cx, cy, R, r):
    """Torus seen from a little above: outer outline and the hole."""
    f.poly(arc(cx, cy, R + r, (R + r) * 0.5, 0, 2 * np.pi), closed=False)
    f.poly(arc(cx, cy + 0.12, R - r * 0.4, 0.22, np.pi * 1.1, np.pi * 1.9, 30), closed=False)
    f.poly(arc(cx, cy - 0.08, R - r * 0.6, 0.16, np.pi * 0.2, np.pi * 0.8, 30), closed=False)


@figure(f"{S}_profiles")
def profiles() -> Figure:
    """Problem 3: a two-tier cake and a bagel, each beside a box with a dashed axis.
    Answer: the shape on one side of the axis (a step shape; a circle away from the axis)."""
    f = Figure(width_in=2.8, height_in=3.0)
    # cake: bottom tier r 1.2, h 0.8; top tier r 0.7, h 0.7
    r1, h1, r2, h2 = 1.2, 0.8, 0.7, 0.7
    assert r2 < r1
    cylinder(f, 0, 3.0, r1, h1)
    f.poly(arc(0, 3.0 + h1, r2, r2 * T, np.pi, 2 * np.pi), closed=False)
    f.seg((-r2, 3.0 + h1), (-r2, 3.0 + h1 + h2))
    f.seg((r2, 3.0 + h1), (r2, 3.0 + h1 + h2))
    flat_circle(f, 0, 3.0 + h1 + h2, r2, hidden=False)
    f.text((0, 2.45), "cake", size=11)
    # bagel: tube radius 0.45, 0.9 from the center
    R, r = 0.8, 0.45
    assert R - r > 0 and R + r < 4.45 - 3.1 - 0.05   # clears the axis and the box edge
    bagel(f, 0, 0.75, R, r)
    f.text((0, -0.25), "bagel", size=11)
    ax = 3.1
    for y0 in (2.8, 0.0):
        f.poly(P((1.75, y0), (4.45, y0), (4.45, y0 + 1.9), (1.75, y0 + 1.9)), lw=0.8)
        axis_v(f, ax, y0, y0 + 1.9)
    f.poly(P((ax, 3.0), (ax + r1, 3.0), (ax + r1, 3.0 + h1), (ax + r2, 3.0 + h1),
             (ax + r2, 3.0 + h1 + h2), (ax, 3.0 + h1 + h2)), layer="answer")
    f.poly(arc(ax + R, 0.95, r, r, 0, 2 * np.pi), closed=False, layer="answer")
    return f


@figure(f"{S}_telescope")
def telescope() -> Figure:
    """Problem 4: telescope of three tubes. Answer (in the space below): a horizontal axis and the step shape."""
    tubes = [(0.0, 2.0, 0.55), (2.0, 3.4, 0.42), (3.4, 4.4, 0.3)]
    assert all(a[2] > b[2] for a, b in zip(tubes, tubes[1:]))
    f = Figure(width_in=3.0, height_in=2.4)
    for x0, x1, r in tubes:
        f.seg((x0, r), (x1, r))
        f.seg((x0, -r), (x1, -r))
        end_circle(f, x1, 0, r)
    end_circle(f, 0.0, 0, 0.55)
    y = -2.9
    axis_h(f, y, -0.4, 4.9, layer="answer")
    pts = [(0.0, y)]
    for x0, x1, r in tubes:
        pts += [(x0, y + r), (x1, y + r)]
    pts.append((4.4, y))
    f.poly(P(*pts), layer="answer")
    return f


@figure(f"{S}_p1")
def p1() -> Figure:
    """Practice 1: a curve above a horizontal axis. Answer: the curve, its mirror image, and end circles."""
    big = arc(1.0, 0.55, 0.9, 0.9, np.pi, 0)
    hook = arc(2.25, 0.55, 0.35, 0.35, np.pi, 2 * np.pi, 30)
    curve = np.vstack([big, hook])
    assert curve[:, 1].min() > 0
    f = Figure(width_in=1.9, height_in=2.1)
    f.poly(curve, closed=False)
    f.seg((-0.4, 0), (3.0, 0), lw=THIN)
    f.poly(curve * [1, -1], closed=False, layer="answer")
    end_circle(f, 0.1, 0, 0.55, layer="answer", hidden=True)
    end_circle(f, 2.6, 0, 0.55, layer="answer", hidden=True)
    end_circle(f, 1.0, 0, 1.45, layer="answer", hidden=True)
    return f


def barrel_x(y):
    return 1.0 + 0.3 * np.sin(np.pi * y / 3)


@figure(f"{S}_p2")
def p2() -> Figure:
    """Practice 2: barrel. Answer (to the right): a vertical axis and the right half of the outline."""
    ys = np.linspace(0, 3, 50)
    assert barrel_x(1.5) > barrel_x(0)
    f = Figure(width_in=1.8, height_in=1.5)
    f.poly(np.column_stack([barrel_x(ys), ys]), closed=False)
    f.poly(np.column_stack([-barrel_x(ys), ys]), closed=False)
    flat_circle(f, 0, 0, 1.0)
    flat_circle(f, 0, 3, 1.0, hidden=False)
    for yb in (0.8, 2.2):
        f.poly(arc(0, yb, barrel_x(yb), barrel_x(yb) * T, np.pi, 2 * np.pi), closed=False, lw=THIN)
    ax = 2.4
    axis_v(f, ax, -0.4, 3.4, layer="answer")
    f.poly(np.column_stack([ax + barrel_x(ys), ys]), closed=False, layer="answer")
    f.seg((ax, 0), (ax + 1, 0), layer="answer")
    f.seg((ax, 3), (ax + 1, 3), layer="answer")
    return f


@figure(f"{S}_p3")
def p3() -> Figure:
    """Practice 3: three shapes on dashed vertical axes, labeled 1, 2, 3 (triangle, rectangle, semicircle)."""
    f = Figure(width_in=2.4, height_in=1.25)
    for x in (0, 2.0, 4.0):
        axis_v(f, x, -0.2, 2.6)
    f.poly(P((0, 0.2), (0.9, 0.2), (0, 2.3)))
    f.poly(P((2.0, 0.5), (2.8, 0.5), (2.8, 2.0), (2.0, 2.0)))
    f.poly(arc(4.0, 1.2, 0.9, 0.9, -np.pi / 2, np.pi / 2), closed=False)
    for x, s in ((0, "1"), (2.0, "2"), (4.0, "3")):
        f.text((x + 0.45, -0.55), s, size=12)
    return f


@figure(f"{S}_p4")
def p4() -> Figure:
    """Practice 4: a 4 in by 2 in rectangle."""
    A, B, C, D = P((0, 0), (4, 0), (4, 2), (0, 2))
    assert np.isclose(dist(A, B), 4) and np.isclose(dist(B, C), 2)
    f = Figure(width_in=1.5, height_in=0.9)
    f.poly([A, B, C, D])
    f.side_label(A, B, "4 in", center=(2, 1))
    f.side_label(B, C, "2 in", center=(2, 1))
    return f


@figure(f"{S}_p5")
def p5() -> Figure:
    """Practice 5 (SBA review): right triangle ABC, right angle at C, AB = 6, AC = 4.9, angle B = 55 degrees."""
    A, B = P((0, 0), (6, 0))
    t = np.radians(125)
    C = B + 6 * np.cos(np.radians(55)) * np.array((np.cos(t), np.sin(t)))
    assert np.isclose(angle_deg(C, A, B), 90) and abs(dist(A, C) - 4.9) < 0.05
    f = Figure(width_in=2.0, height_in=1.3)
    f.poly([A, B, C])
    f.dots([A, B, C])
    f.label_poly([A, B, C], "ABC")
    f.right_angle(C, A, B, size=0.35)
    f.side_label(A, B, "6", center=C)
    f.side_label(A, C, "4.9", center=B)
    f.angle_label(B, A, C, r"$55^\circ$")
    return f
