"""Coordinate-plane figures: numbered axes, points, lines, function graphs, read-off lines, slope triangles.

A Figure keeps one drawing scale, so data goes through a `Scale` (drawing X = (x - x0) * sx, Y = (y - y0) * sy).
With one `step` the scale is the identity: drawing coordinates are the math coordinates and slopes look right.
With different `xstep` / `ystep` (0-15,000 by 0-16) each axis gets its own scale. `axes()` returns the
Scale and stores it (`f.coord_scale`) with the window (`f.coord_window`, data units); the other helpers
take data coordinates and map them, so call `axes()` first. For other marks use `sc.pt(x, y)` / `sc.pts(xs, ys)`.
Every helper takes `layer` ("given" black, "answer" red).
"""
from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from matplotlib.patches import FancyArrowPatch

from .core import Figure

AXIS_LW = 1.0
NUM_SIZE = 9


@dataclass(frozen=True)
class Scale:
    """Data -> drawing coordinates: X = (x - x0) * sx, Y = (y - y0) * sy."""
    x0: float = 0.0
    y0: float = 0.0
    sx: float = 1.0
    sy: float = 1.0

    def pt(self, x, y) -> np.ndarray:
        return np.array([(x - self.x0) * self.sx, (y - self.y0) * self.sy], float)

    def pts(self, xs, ys) -> np.ndarray:
        return np.c_[(np.asarray(xs, float) - self.x0) * self.sx, (np.asarray(ys, float) - self.y0) * self.sy]

    @property
    def uniform(self) -> bool:
        return bool(np.isclose(self.sx, self.sy))


def fmt(v: float, thousands=False) -> str:
    """A tick number as mathtext: `$-3$` (true minus sign), `$2.5$`, no trailing `.0`; thousands=True groups
    digits: `$15{,}000$`."""
    v = float(v)
    whole = abs(v - round(v)) < 1e-9
    if thousands:
        s = (f"{int(round(v)):,}" if whole else f"{v:,.6g}").replace(",", "{,}")
    else:
        s = f"{int(round(v))}" if whole else f"{v:.6g}"
    return f"${s}$"


def _plain_len(s: str) -> int:
    return len(s.replace("{,}", ",").replace("$", "").replace("\\", ""))


def _formatter(spec):
    """None -> fmt, "," -> fmt with thousands, a callable -> itself (returns the label string)."""
    if spec is None:
        return fmt
    if spec == ",":
        return lambda v: fmt(v, thousands=True)
    assert callable(spec), 'axes: xfmt / yfmt is None, ",", or a function'
    return spec


def _arrow(ax, a, b, c, lw=AXIS_LW, both=True, dashed=False):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>" if both else "-|>", mutation_scale=9, color=c, lw=lw,
                                 ls=(0, (4, 2.5)) if dashed else "-", shrinkA=0, shrinkB=0, zorder=2,
                                 clip_on=False))


def num_label(f: Figure, pt, value, off_pt, layer="given", size=NUM_SIZE, fixed=True):
    """A number label `off_pt` points from pt. fixed=True keeps that spot; otherwise label placement may turn
    it a little to clear other ink (the tick numbers next to the origin)."""
    s = value if isinstance(value, str) else fmt(value)
    f._annotate(pt, s, np.asarray(off_pt, float), layer, size, "side", fixed=fixed)


def _window(f: Figure):
    w = getattr(f, "coord_window", None)
    assert w is not None, "call coordinate.axes(f, ...) before plotting"
    return w


def _scale(f: Figure) -> Scale:
    _window(f)
    return f.coord_scale


def axes(f: Figure, x0, x1, y0, y1, step=1, labels_every=1, grid=True, arrows=True, layer="given",
         names=("x", "y"), size=NUM_SIZE, *, xstep=None, ystep=None, xlabels_every=None, ylabels_every=None,
         xgrid=None, ygrid=None, xmajor=None, ymajor=None, sx=None, sy=None, xfmt=None, yfmt=None,
         xtitle=None, ytitle=None, origin=False) -> Scale:
    """x and y axes over [x0, x1] x [y0, y1] (data units) with a tick every `step` and a number on each
    multiple of labels_every * step (0 is not numbered; origin=True prints one 0 at the corner). The axes
    cross at 0 when 0 is in the window, else at the low edge. Arrows extend each axis half a step past the
    window. names=None skips the x/y letters.

    Per axis: xstep / ystep (tick steps, default `step`), xlabels_every / ylabels_every (default labels_every),
    xgrid / ygrid (light grid step, default the tick step), xmajor / ymajor (darker grid lines every that much),
    xfmt / yfmt (None, "," for 15,000, or a function value -> label), xtitle / ytitle (axis titles under the
    x numbers and over the y axis; each replaces that axis's name letter). Drawing scale: one step for both
    axes keeps the identity (1 data unit = 1 drawing unit); different steps make one tick = one drawing unit
    on each axis (square cells). sx / sy (drawing units per data unit) override that.
    Returns the Scale (also `f.coord_scale`)."""
    xs_, ys_ = xstep or step, ystep or step
    assert x1 > x0 and y1 > y0 and xs_ > 0 and ys_ > 0, "axes: need x0 < x1, y0 < y1, steps > 0"
    same = np.isclose(xs_, ys_)
    sc = Scale(0.0, 0.0, sx or (1.0 if same else 1.0 / xs_), sy or (1.0 if same else 1.0 / ys_))
    f.coord_window = (x0, x1, y0, y1)
    f.coord_scale = sc
    xle = xlabels_every or labels_every
    yle = ylabels_every or labels_every
    fx, fy = _formatter(xfmt), _formatter(yfmt)
    if grid:
        gx, gy = xgrid or xs_, ygrid or ys_
        major_x = (lambda x: xmajor and np.isclose(x / xmajor, round(x / xmajor)))
        major_y = (lambda y: ymajor and np.isclose(y / ymajor, round(y / ymajor)))
        for x in np.arange(x0, x1 + 1e-9 * gx, gx):
            f.seg(sc.pt(x, y0), sc.pt(x, y1), lw=0.5 if major_x(x) else 0.3, layer=layer)
        for y in np.arange(y0, y1 + 1e-9 * gy, gy):
            f.seg(sc.pt(x0, y), sc.pt(x1, y), lw=0.5 if major_y(y) else 0.3, layer=layer)
    ay = 0.0 if y0 <= 0 <= y1 else y0
    ax_ = 0.0 if x0 <= 0 <= x1 else x0
    f.coord_axes = (ax_, ay)
    ex, ey = (0.5 * xs_, 0.5 * ys_) if arrows else (0.0, 0.0)
    xs = np.arange(np.ceil(x0 / xs_) * xs_, x1 + 1e-9 * xs_, xs_)
    ys = np.arange(np.ceil(y0 / ys_) * ys_, y1 + 1e-9 * ys_, ys_)
    X = sc.pts(xs, np.full(len(xs), ay))
    Y = sc.pts(np.full(len(ys), ax_), ys)
    ends = (((sc.pt(x0 - ex, ay)), sc.pt(x1 + ex, ay)), (sc.pt(ax_, y0 - ey), sc.pt(ax_, y1 + ey)))

    def draw(ax, c):
        for a, b in ends:
            if arrows:
                _arrow(ax, tuple(a), tuple(b), c)
            else:
                ax.plot(*zip(a, b), color=c, lw=AXIS_LW, clip_on=False)
        ax.plot(X[:, 0], X[:, 1], ls="none", marker="|", ms=5, mew=AXIS_LW, color=c, clip_on=False)
        ax.plot(Y[:, 0], Y[:, 1], ls="none", marker="_", ms=5, mew=AXIS_LW, color=c, clip_on=False)
    f.custom(draw, layer=layer, extent=[sc.pt(x0 - ex, y0 - ey), sc.pt(x1 + ex, y1 + ey)])
    for x, p in zip(xs, X):
        if abs(x) > 1e-9 and round(x / xs_) % xle == 0:
            num_label(f, p, fx(x), (0, -(size + 2)), layer, size)
    for y, p in zip(ys, Y):
        if abs(y) > 1e-9 and round(y / ys_) % yle == 0:
            s = fy(y)
            # the -1 next to the origin may turn a little to clear the x axis's -1
            num_label(f, p, s, (-(5 + 0.28 * size * _plain_len(s)), 0), layer, size,
                      fixed=not np.isclose(y, ay - ys_))
    if origin:
        num_label(f, sc.pt(ax_, ay), fx(0), (-(size * 0.6 + 2), -(size + 2)), layer, size)
    if xtitle:
        num_label(f, sc.pt((x0 + x1) / 2, ay), xtitle, (0, -(2 * size + 7)), layer, size + 1)
    if ytitle:
        num_label(f, sc.pt(ax_, y1 + ey), ytitle, (0, size + 6), layer, size + 1)
    if names:
        if names[0] and not xtitle:
            f.label(sc.pt(x1 + ex, ay), names[0], layer=layer, direction=(1, 0), offset_pt=9, size=size + 2,
                    fixed=True)
        if names[1] and not ytitle:
            f.label(sc.pt(ax_, y1 + ey), names[1], layer=layer, direction=(0, 1), offset_pt=9, size=size + 2,
                    fixed=True)
    return sc


def plot_points(f: Figure, pts, names=None, layer="given", directions=None, coords=False):
    """Dots at pts (each inside the axes window), with optional names ("A" or ["A", None]) and, with
    coords=True, the coordinates after the name: A(2, -1). directions: one label direction per point."""
    pts = np.atleast_2d(np.asarray(pts, float))
    x0, x1, y0, y1 = _window(f)
    assert np.all((pts[:, 0] >= x0 - 1e-9) & (pts[:, 0] <= x1 + 1e-9) & (pts[:, 1] >= y0 - 1e-9)
                  & (pts[:, 1] <= y1 + 1e-9)), f"plot_points: point outside the window {(x0, x1, y0, y1)}"
    sc = f.coord_scale
    D = sc.pts(pts[:, 0], pts[:, 1])
    f.dots(D, layer=layer, size=18)
    names = list(names) if names is not None else [None] * len(pts)
    assert len(names) == len(pts), "plot_points: one name per point"
    for i, (p, P_, nm) in enumerate(zip(pts, D, names)):
        if nm is None and not coords:
            continue
        t = nm or ""
        if coords:
            t += f"({{{fmt(p[0])[1:-1]}}},\\,{{{fmt(p[1])[1:-1]}}})"
        d = directions[i] if directions is not None else (0.7, 1)
        f.label(P_, t, layer=layer, direction=d, offset_pt=9, size=11)


def plot_line(f: Figure, m, b, x0=None, x1=None, layer="given", dashed=False, arrows=True):
    """The line y = m x + b from x0 to x1 (default: the axes window), cut to the window's y range, with
    arrowheads at both ends. For a vertical line use `f.seg((c, y0), (c, y1))`."""
    wx0, wx1, wy0, wy1 = _window(f)
    x0, x1 = wx0 if x0 is None else x0, wx1 if x1 is None else x1
    assert x1 > x0, "plot_line: x0 < x1"
    if abs(m) > 1e-12:  # cut to the y window
        xa, xb = sorted(((wy0 - b) / m, (wy1 - b) / m))
        x0, x1 = max(x0, xa), min(x1, xb)
    assert x1 > x0 and wy0 - 1e-9 <= m * (x0 + x1) / 2 + b <= wy1 + 1e-9, f"plot_line: y = {m}x + {b} misses the window"
    sc = f.coord_scale
    a, c = tuple(sc.pt(x0, m * x0 + b)), tuple(sc.pt(x1, m * x1 + b))
    if not arrows:
        f.seg(a, c, layer=layer, dashed=dashed)
        return
    f.custom(lambda ax, col: _arrow(ax, a, c, col, lw=1.3, dashed=dashed), layer=layer, extent=[a, c])


def plot_fn(f: Figure, fn, x0=None, x1=None, n=200, layer="given", dashed=False, lw=1.3):
    """Graph of y = fn(x) on [x0, x1] (default: the axes window) from n samples (data units). Parts outside
    the window's y range, and non-finite values, are left out (the curve breaks there)."""
    wx0, wx1, wy0, wy1 = _window(f)
    x0, x1 = wx0 if x0 is None else x0, wx1 if x1 is None else x1
    xs = np.linspace(x0, x1, n)
    with np.errstate(all="ignore"):
        ys = np.array([fn(x) for x in xs], float)
    ys[~np.isfinite(ys) | (ys < wy0 - 1e-9) | (ys > wy1 + 1e-9)] = np.nan
    ok = np.isfinite(ys)
    assert ok.any(), "plot_fn: the graph misses the window"
    sc = f.coord_scale
    ext = [sc.pt(xs[ok].min(), np.nanmin(ys)), sc.pt(xs[ok].max(), np.nanmax(ys))]
    D = sc.pts(xs, ys)
    f.custom(lambda ax, c: ax.plot(D[:, 0], D[:, 1], color=c, lw=lw, ls="--" if dashed else "-", clip_on=False),
             layer=layer, extent=ext)


def read_off(f: Figure, x, y=None, fn=None, layer="answer", to="xy", dot=True, dashed=True, lw=0.8):
    """Dashed read-off lines from the point (x, y) (data units) straight down/up to the x axis and across to
    the y axis (to="x" or "y" for one), with a dot at the point. y=None uses y = fn(x). Returns (x, y)."""
    sc = _scale(f)
    if y is None:
        assert fn is not None, "read_off: give y or fn"
        y = float(fn(x))
    x0, x1, y0, y1 = f.coord_window
    assert x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9, "read_off: point outside the window"
    ax_, ay = f.coord_axes
    p = sc.pt(x, y)
    if "x" in to and not np.isclose(y, ay):
        f.seg(sc.pt(x, ay), p, layer=layer, dashed=dashed, lw=lw)
    if "y" in to and not np.isclose(x, ax_):
        f.seg(sc.pt(ax_, y), p, layer=layer, dashed=dashed, lw=lw)
    if dot:
        f.dots([p], layer=layer, size=12)
    return float(x), float(y)


def slope_triangle(f: Figure, p, q, layer="given", labels=True, dashed=True, size=10):
    """Run then rise from p to q (dashed legs), labelled with the signed run and rise. Returns the slope."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    run, rise = q - p
    assert abs(run) > 1e-12, "slope_triangle: vertical segment has no slope"
    sc = _scale(f)
    P_, C_, Q_ = sc.pt(*p), sc.pt(q[0], p[1]), sc.pt(*q)
    f.seg(P_, C_, layer=layer, dashed=dashed)
    if abs(rise) > 1e-12:
        f.seg(C_, Q_, layer=layer, dashed=dashed)
    if labels:
        n = len(f._sides)
        f.side_label(P_, C_, fmt(run), center=Q_, layer=layer, size=size, offset_pt=8)
        if abs(rise) > 1e-12:
            f.side_label(C_, Q_, fmt(rise), center=P_, layer=layer, size=size, offset_pt=8)
        if not sc.uniform:  # run and rise are in different units: not a to-scale pair
            del f._sides[n:]
    return rise / run
