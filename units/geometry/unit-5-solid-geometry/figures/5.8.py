"""Figures for lesson "5.8" (lessons/5.8.yaml). Given ink prints on both copies; answer ink is red, key only.
Loop: uv run lesson-builder figs units/geometry/unit-5-solid-geometry -l 5.8
"""
import numpy as np

from lesson_builder.figures import Figure, figure

S = '5.8'

DEPTH = np.array([np.cos(np.radians(40)), np.sin(np.radians(40))])


def ellipse(c, rx, ry, t0=0.0, t1=2 * np.pi, n=80):
    t = np.linspace(t0, t1, n)
    return np.c_[c[0] + rx * np.cos(t), c[1] + ry * np.sin(t)]


def ellipse_front_back(f: Figure, c, rx, ry, layer="given", back_dashed=True):
    """Horizontal ellipse: the front (lower) half solid, the back (upper) half dashed or solid."""
    f.poly(ellipse(c, rx, ry, np.pi, 2 * np.pi), closed=False, layer=layer)
    f.poly(ellipse(c, rx, ry, 0, np.pi), closed=False, layer=layer, dashed=back_dashed, lw=0.8 if back_dashed else None)


@figure(f"{S}_warmup")
def warmup() -> Figure:
    """Cone dilated from its apex: the small base (36 pi) and the large base (729 pi), radius ratio 4.5."""
    apex = np.array([0.0, 3.6])
    R, r = 1.44, 0.32
    small_c = apex - (0, 0.8)
    assert np.isclose(R / r, 4.5) and np.isclose((R / r) ** 2, 729 / 36)
    assert np.isclose(3.6 / 0.8, R / r)          # the small base is the dilation of the large one from the apex
    f = Figure(width_in=2.1, height_in=1.9)
    f.seg(apex, (-R, 0))
    f.seg(apex, (R, 0))
    ellipse_front_back(f, (0, 0), R, 0.25 * R)
    ellipse_front_back(f, small_c, r, 0.25 * r)
    f.arrow((-1.3, 2.95), small_c - (r + 0.05, 0), layer="given", dashed=False)
    f.text((-1.9, 3.0), r"$36\pi$ cm$^2$", size=10)
    f.arrow((-1.6, 0.9), (-0.9, 0.1), layer="given", dashed=False)
    f.text((-1.9, 1.05), r"$729\pi$ cm$^2$", size=10)
    return f


def box(f: Figure, o, w, h, d, layer="given"):
    """Oblique box: front face w by h at o, depth d drawn along DEPTH. Hidden edges dashed."""
    o = np.asarray(o, float)
    dv = DEPTH * d
    a, b, c, e = o, o + (w, 0), o + (w, h), o + (0, h)
    f.poly([a, b, c, e], layer=layer)
    f.poly([e, e + dv, c + dv, c], closed=False, layer=layer)
    f.poly([c + dv, b + dv, b], closed=False, layer=layer)
    for p, q in ((a, a + dv), (a + dv, b + dv), (a + dv, e + dv)):
        f.seg(p, q, layer=layer, dashed=True, lw=0.8)
    return a, b, c, e, dv


@figure(f"{S}_tank")
def tank() -> Figure:
    """The 5-gallon tank: 14 in long, 10 in tall, 10 in deep (depth drawn at half length)."""
    f = Figure(width_in=2.0, height_in=1.45)
    a, b, c, e, dv = box(f, (0, 0), 1.4, 1.0, 0.5)
    f.side_label(a, b, "14 in", center=(0.7, 0.5), size=10, offset_pt=8)
    f.side_label(a, e, "10 in", center=(0.7, 0.5), size=10, offset_pt=8)
    f.label((b + b + dv) / 2, "10 in", direction=(1, -0.6), italic=False, size=10, offset_pt=12)
    return f


@figure(f"{S}_can")
def can() -> Figure:
    """The original juice can: a cylinder; labels point to the metal outside and the juice inside."""
    r, h = 0.5, 1.3
    f = Figure(width_in=2.3, height_in=1.35)
    f.poly(ellipse((0, h), r, 0.3 * r))
    ellipse_front_back(f, (0, 0), r, 0.3 * r)
    f.seg((-r, 0), (-r, h))
    f.seg((r, 0), (r, h))
    f.arrow((1.0, 1.0), (r - 0.06, 0.95), layer="given", dashed=False)
    f.text((1.75, 1.0), "metal: 4 cents", size=10)
    f.arrow((1.0, 0.35), (0.05, 0.45), layer="given", dashed=False)
    f.text((1.75, 0.35), "juice: 27 cents", size=10)
    return f
