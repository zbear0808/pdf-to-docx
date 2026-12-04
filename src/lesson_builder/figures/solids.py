"""Solid geometry figures: line drawings of prisms, pyramids, cylinders, cones, frustums, spheres, slices,
cutting planes, cube stacks, and height/radius markers. Black on the given layer; every helper takes `layer`.

Two drawing conventions, as in the Unit 5 lessons:

Flat-faced solids (`prism`, `box`, `pyramid`, `pyramid_frustum`, `polyhedron`, `cubes`) use an oblique
(cabinet) view: 3-D points (x right, y back, z up) go to the page as (x + y*dx, z + y*dy), where
(dx, dy) = k*(cos angle, sin angle). Faces parallel to the page keep their true shape; depth is drawn at k
times its length. Hidden edges are computed from the face normals (convex solids), never hard-coded, and
drawn dashed. Label a depth edge with `depth_label` (a numeric `side_label` on a shortened edge trips the
to-scale check).

Round solids (`cylinder`, `cone`, `frustum`, `sphere`) are drawn on the page in 2-D: a horizontal circle of
radius r is an ellipse r wide and r*t tall (t = T = 0.3, a view from a little above), heights are true
lengths, the front of a rim is solid and its back dashed. Cone and frustum sides are the true tangent lines
to the rim ellipses, so a rim's visible arc is a little more than half.

Each helper returns a dict of useful page points (apex, centers, base vertices, ...) for labels and marks.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from matplotlib.patches import Polygon

from .core import Figure

T = 0.3          # ellipse height / width of a horizontal circle seen from a little above
THIN = 0.9       # hidden edges, axes, planes, marker lines
LEADER = 0.5     # leader lines from a dimension line to the solid (thin: not label obstacles)
MARK_SIZE = 11
_HIDDEN = ("dashed", "solid", "none")


# ---------------------------------------------------------------- oblique view
@dataclass(frozen=True)
class Oblique:
    """Oblique projection: depth (y) drawn at `angle` degrees from the x axis, shortened to k times its length.
    k = 0.5 is a cabinet view, k = 1 a cavalier view. Angles in (90, 180) draw depth up and to the left;
    negative angles draw it downward (the bottom shows instead of the top)."""
    angle: float = 35.0
    k: float = 0.5

    def __post_init__(self):
        a = abs(self.angle)
        assert 0 < self.k <= 1, f"Oblique: k must be in (0, 1], not {self.k}"
        assert 5 <= a <= 175 and abs(a - 90) >= 5, \
            f"Oblique: angle {self.angle} draws depth flat or straight up; use 5-85 or 95-175 degrees"

    @property
    def depth(self) -> np.ndarray:
        t = np.radians(self.angle)
        return self.k * np.array((np.cos(t), np.sin(t)))

    @property
    def eye(self) -> np.ndarray:
        """Unit 3-D vector toward the viewer: a face is visible when its outward normal points this way."""
        dx, dy = self.depth
        v = np.array((dx, -1.0, dy))
        return v / np.linalg.norm(v)

    def pt(self, p) -> np.ndarray:
        x, y, z = np.asarray(p, float)
        dx, dy = self.depth
        return np.array((x + y * dx, z + y * dy))

    def pts(self, ps) -> np.ndarray:
        ps = np.atleast_2d(np.asarray(ps, float))
        assert ps.shape[1] == 3, f"Oblique.pts needs 3-D points (x, y, z), got shape {ps.shape}"
        dx, dy = self.depth
        return np.c_[ps[:, 0] + ps[:, 1] * dx, ps[:, 2] + ps[:, 1] * dy]


CABINET = Oblique()


def _edge(f, a, b, visible, hidden, layer, lw):
    if visible or hidden == "solid":
        f.seg(a, b, layer=layer, lw=lw)
    elif hidden == "dashed":
        f.seg(a, b, layer=layer, lw=THIN, dashed=True)


def _newell(pts3) -> np.ndarray:
    n = np.zeros(3)
    for p, q in zip(pts3, np.roll(pts3, -1, axis=0)):
        n += np.array(((p[1] - q[1]) * (p[2] + q[2]), (p[2] - q[2]) * (p[0] + q[0]), (p[0] - q[0]) * (p[1] + q[1])))
    return n


def polyhedron(f: Figure, verts, faces, view: Oblique = CABINET, layer="given", lw=None, hidden="dashed") -> dict:
    """Convex polyhedron from 3-D `verts` and `faces` (lists of vertex indices, any winding). An edge is hidden
    when both of its faces point away from the viewer; hidden="dashed" (default) | "solid" | "none".
    Returns {verts3, pts (page points, one per vertex), faces, front (one bool per face), normals,
    edges [(i, j, visible)], hidden_edges [(i, j)], view}."""
    assert hidden in _HIDDEN, f"hidden must be one of {_HIDDEN}, not {hidden!r}"
    V = np.asarray(verts, float)
    assert V.ndim == 2 and V.shape[1] == 3 and len(V) >= 4, "polyhedron needs at least 4 3-D vertices"
    c = V.mean(axis=0)
    scale = float(np.ptp(V, axis=0).max())
    normals, front = [], []
    eye = view.eye
    for face in faces:
        assert len(face) >= 3, f"face {face} has fewer than 3 vertices"
        fp = V[list(face)]
        n = _newell(fp)
        assert np.linalg.norm(n) > 1e-12 * scale ** 2, f"face {face} has no area"
        n = n / np.linalg.norm(n)
        assert np.allclose((fp - fp[0]) @ n, 0, atol=1e-7 * scale), f"face {face} is not flat"
        if np.dot(n, fp.mean(axis=0) - c) < 0:
            n = -n
        assert np.all((V - fp[0]) @ n <= 1e-7 * scale), f"solid is not convex at face {face}"
        normals.append(n)
        front.append(bool(np.dot(n, eye) > 1e-9))
    owners: dict[tuple[int, int], list[int]] = {}
    for fi, face in enumerate(faces):
        for a, b in zip(face, list(face[1:]) + [face[0]]):
            owners.setdefault((min(a, b), max(a, b)), []).append(fi)
    bad = [e for e, o in owners.items() if len(o) != 2]
    assert not bad, f"edges {bad} don't belong to exactly two faces (the faces don't close up the solid)"
    pts = view.pts(V)
    edges = []
    for (i, j) in sorted(owners):
        vis = any(front[k] for k in owners[(i, j)])
        _edge(f, pts[i], pts[j], vis, hidden, layer, lw)
        edges.append((i, j, vis))
    return {"verts3": V, "pts": pts, "faces": [list(fc) for fc in faces], "front": front, "normals": normals,
            "edges": edges, "hidden_edges": [(i, j) for i, j, v in edges if not v], "view": view}


def _convex2(base, what) -> np.ndarray:
    B = np.asarray(base, float)
    assert B.ndim == 2 and B.shape[1] == 2 and len(B) >= 3, f"{what}: base needs 3 or more 2-D points"
    e = np.roll(B, -1, axis=0) - B
    cr = e[:, 0] * np.roll(e, -1, axis=0)[:, 1] - e[:, 1] * np.roll(e, -1, axis=0)[:, 0]
    span = float(np.ptp(B, axis=0).max())
    assert span > 0 and np.all(np.abs(cr) > 1e-9 * span ** 2), f"{what}: base has repeated or collinear points"
    assert np.all(cr > 0) or np.all(cr < 0), f"{what}: base must be a convex polygon"
    return B


_AXES = {"up": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),      # base (u, v) -> (u, v, 0); extrude in z
         "back": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),    # base in the front plane (u, 0, v); extrude in y
         "right": ((0, 1, 0), (0, 0, 1), (1, 0, 0))}   # base in a side plane (0, u, v); extrude in x


def _plane_map(axis, at):
    assert axis in _AXES, f"axis must be one of {sorted(_AXES)}, not {axis!r}"
    eu, ev, ew = (np.array(a, float) for a in _AXES[axis])
    o = np.asarray(at, float)
    assert o.shape == (3,), "at must be a 3-D point (x, y, z)"
    def to3(uv):
        uv = np.atleast_2d(np.asarray(uv, float))
        return o + uv[:, :1] * eu + uv[:, 1:2] * ev
    return to3, ew


def _area_centroid(B) -> np.ndarray:
    x, y = B[:, 0], B[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    a = cr.sum() / 2
    return np.array(((x + x1) @ cr, (y + y1) @ cr)) / (6 * a)


def prism(f: Figure, base, h, axis="up", at=(0, 0, 0), view: Oblique = CABINET, layer="given", lw=None,
          hidden="dashed") -> dict:
    """Right prism on a convex `base` polygon (2-D, in the base plane) extruded h. axis="up": base on the floor
    (u right, v back), extruded up; "back": base in the front plane (u right, v up), extruded back (front face
    true shape); "right": base in a side plane (u back, v up), extruded right. Returns the polyhedron dict plus
    bottom / top (page points of the two bases, base order), bottom3 / top3, center_bottom, center_top."""
    assert h > 0, f"prism: h must be positive, not {h}"
    B = _convex2(base, "prism")
    to3, ew = _plane_map(axis, at)
    b3 = to3(B)
    t3 = b3 + h * ew
    n = len(B)
    faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    out = polyhedron(f, np.vstack([b3, t3]), faces, view, layer, lw, hidden)
    c3 = to3(_area_centroid(B)[None])[0]
    out.update(bottom=out["pts"][:n], top=out["pts"][n:], bottom3=b3, top3=t3, center_bottom=view.pt(c3),
               center_top=view.pt(c3 + h * ew), h=h)
    return out


def box(f: Figure, w, d, h, at=(0, 0, 0), view: Oblique = CABINET, layer="given", lw=None, hidden="dashed") -> dict:
    """Rectangular prism w (right) by d (back) by h (up) with its front-left-bottom corner at `at`. Returns the
    prism dict plus corner {(i, j, k): page point} for i, j, k in (0, 1) (x, y, z ends)."""
    assert w > 0 and d > 0, f"box: w and d must be positive, not {w}, {d}"
    out = prism(f, [(0, 0), (w, 0), (w, d), (0, d)], h, "up", at, view, layer, lw, hidden)
    keys = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    out["corner"] = dict(zip(keys, out["pts"]))
    return out


def pyramid(f: Figure, base, h, apex=None, axis="up", at=(0, 0, 0), view: Oblique = CABINET, layer="given", lw=None,
            hidden="dashed") -> dict:
    """Pyramid on a convex `base` (2-D in the base plane, as in `prism`) with its apex h above the point `apex`
    of the base plane (default: the base's centroid). Returns the polyhedron dict plus apex, apex3, base
    (page points), base3, foot (page point under the apex: the foot of the height), foot3."""
    assert h > 0, f"pyramid: h must be positive, not {h}"
    B = _convex2(base, "pyramid")
    to3, ew = _plane_map(axis, at)
    b3 = to3(B)
    foot3 = to3((_area_centroid(B) if apex is None else np.asarray(apex, float))[None])[0]
    a3 = foot3 + h * ew
    n = len(B)
    faces = [list(range(n))] + [[i, (i + 1) % n, n] for i in range(n)]
    out = polyhedron(f, np.vstack([b3, a3]), faces, view, layer, lw, hidden)
    out.update(apex=out["pts"][n], apex3=a3, base=out["pts"][:n], base3=b3, foot=view.pt(foot3), foot3=foot3, h=h)
    return out


def pyramid_frustum(f: Figure, base, h, k, apex=None, axis="up", at=(0, 0, 0), view: Oblique = CABINET,
                    layer="given", lw=None, hidden="dashed") -> dict:
    """A pyramid cut parallel to its base: the top is the base dilated by k (0 < k < 1) toward the apex, h above
    the base. Returns the prism-style dict (bottom, top, bottom3, top3, center_bottom, center_top) plus apex3
    and apex (page point of the cut-off apex, h / (1 - k) above the base)."""
    assert 0 < k < 1, f"pyramid_frustum: k must be between 0 and 1, not {k}"
    assert h > 0, f"pyramid_frustum: h must be positive, not {h}"
    B = _convex2(base, "pyramid_frustum")
    to3, ew = _plane_map(axis, at)
    b3 = to3(B)
    foot3 = to3((_area_centroid(B) if apex is None else np.asarray(apex, float))[None])[0]
    a3 = foot3 + h / (1 - k) * ew
    t3 = a3 + k * (b3 - a3)
    assert np.allclose((t3 - b3) @ ew, h)
    n = len(B)
    faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    out = polyhedron(f, np.vstack([b3, t3]), faces, view, layer, lw, hidden)
    out.update(bottom=out["pts"][:n], top=out["pts"][n:], bottom3=b3, top3=t3, center_bottom=view.pt(foot3),
               center_top=view.pt(foot3 + h * ew), apex3=a3, apex=view.pt(a3), h=h, k=k)
    return out


def _plane(z, point, normal):
    if z is not None:
        assert point is None and normal is None, "give z or point/normal, not both"
        return np.array((0.0, 0.0, float(z))), np.array((0.0, 0.0, 1.0))
    assert point is not None and normal is not None, "give z (a horizontal plane) or point and normal"
    n = np.asarray(normal, float)
    assert np.linalg.norm(n) > 0, "normal must not be zero"
    return np.asarray(point, float), n / np.linalg.norm(n)


def section(f: Figure, solid: dict, z=None, point=None, normal=None, layer="given", lw=None, hidden="dashed") -> dict:
    """Cross-section of a polyhedron dict (prism, box, pyramid, ...) by the plane z = const (3-D z, `at`
    included) or by the plane through `point` with `normal`. Each side of the section lies on a face of the
    solid and is dashed when that face is hidden. Returns {pts3 (in order around the section), pts (page)}."""
    assert hidden in _HIDDEN, f"hidden must be one of {_HIDDEN}, not {hidden!r}"
    p0, n = _plane(z, point, normal)
    V, view = solid["verts3"], solid["view"]
    scale = float(np.ptp(V, axis=0).max())
    tol = 1e-9 * scale
    segs: dict = {}
    allp = []
    for face, fr in zip(solid["faces"], solid["front"]):
        d = (V[face] - p0) @ n
        if np.all(np.abs(d) <= tol):
            continue  # the face lies in the plane: its edges are already drawn
        hits = []
        for a, b, da, db in zip(face, face[1:] + face[:1], d, np.roll(d, -1)):
            if abs(da) <= tol:
                hits.append(V[a])
            elif da * db < 0 and abs(db) > tol:
                hits.append(V[a] + (V[b] - V[a]) * da / (da - db))
        uniq = []
        for p in hits:
            if not any(np.allclose(p, q, atol=1e-7 * scale) for q in uniq):
                uniq.append(p)
        if len(uniq) == 2:
            key = tuple(sorted(tuple(np.round(p / scale, 7)) for p in uniq))
            vis, _ = segs.get(key, (False, None))
            segs[key] = (vis or fr, uniq)
            allp += uniq
    assert len(segs) >= 3, "section: the plane misses the solid (or only touches an edge or a vertex)"
    pts = []
    for p in allp:
        if not any(np.allclose(p, q, atol=1e-7 * scale) for q in pts):
            pts.append(p)
    pts = np.array(pts)
    c = pts.mean(axis=0)
    u = pts[0] - c
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    order = np.argsort(np.arctan2((pts - c) @ v, (pts - c) @ u))
    pts = pts[order]
    for vis, (a, b) in sorted(segs.values(), key=lambda s: tuple(np.round(np.r_[s[1][0], s[1][1]], 9))):
        _edge(f, view.pt(a), view.pt(b), vis, hidden, layer, lw)
    return {"pts3": pts, "pts": view.pts(pts)}


def cutting_plane(f: Figure, solid: dict, z=None, point=None, normal=None, margin=0.3, layer="given",
                  lw=THIN) -> dict:
    """Parallelogram for a cutting plane (z = const, or through `point` with `normal`) that reaches `margin`
    (3-D units) past a polyhedron dict on every side. Returns {corners3, pts (page corners)}."""
    p0, n = _plane(z, point, normal)
    if abs(n[2]) > 0.9:
        u = np.array((1.0, 0.0, 0.0)) - n[0] * n
    else:
        u = np.cross((0.0, 0.0, 1.0), n)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    V = solid["verts3"]
    cu, cv = (V - p0) @ u, (V - p0) @ v
    corners3 = np.array([p0 + a * u + b * v for a, b in
                         ((cu.min() - margin, cv.min() - margin), (cu.max() + margin, cv.min() - margin),
                          (cu.max() + margin, cv.max() + margin), (cu.min() - margin, cv.max() + margin))])
    pts = solid["view"].pts(corners3)
    f.poly(pts, layer=layer, lw=lw)
    return {"corners3": corners3, "pts": pts}


def plane(f: Figure, corners, view: Oblique | None = None, layer="given", lw=THIN) -> np.ndarray:
    """Plane drawn as a parallelogram: 4 corners, or 3 (the fourth completes the parallelogram). 3-D corners
    need `view`; 2-D corners are page points. Returns the page corners."""
    c = np.asarray(corners, float)
    assert len(c) in (3, 4), "plane needs 3 or 4 corners"
    if len(c) == 3:
        c = np.vstack([c, c[0] + c[2] - c[1]])
    if c.shape[1] == 3:
        assert view is not None, "3-D plane corners need view=Oblique(...)"
        c = view.pts(c)
    assert c.shape[1] == 2
    f.poly(c, layer=layer, lw=lw)
    return c


def cubes(f: Figure, cells, view: Oblique = CABINET, at=(0, 0, 0), size=1.0, layer="given", lw=1.0) -> dict:
    """Opaque stack of cubes (white faces) at integer cells (x right, y back, z up), drawn back to front.
    Faces shared by two cubes are not drawn. Returns {count, faces (number drawn), extent [(x0, y0), (x1, y1)],
    corner(x, y, z) -> page point of a lattice corner}."""
    cells = sorted({tuple(int(v) for v in c) for c in cells})
    assert cells, "cubes: no cells"
    assert size > 0
    o = np.asarray(at, float)
    occ = set(cells)
    sx = 1 if view.depth[0] > 0 else -1
    sz = 1 if view.depth[1] > 0 else -1

    def P(x, y, z):
        return view.pt(o + size * np.array((x, y, z), float))

    faces = []
    for x, y, z in sorted(cells, key=lambda c: (-c[1], sx * c[0], sz * c[2])):
        xs = x + 1 if sx > 0 else x
        zs = z + 1 if sz > 0 else z
        if (x + sx, y, z) not in occ:
            faces.append([P(xs, y, z), P(xs, y + 1, z), P(xs, y + 1, z + 1), P(xs, y, z + 1)])
        if (x, y, z + sz) not in occ:
            faces.append([P(x, y, zs), P(x + 1, y, zs), P(x + 1, y + 1, zs), P(x, y + 1, zs)])
        if (x, y - 1, z) not in occ:
            faces.append([P(x, y, z), P(x + 1, y, z), P(x + 1, y, z + 1), P(x, y, z + 1)])
    pts = np.vstack(faces)
    ext = [pts.min(axis=0), pts.max(axis=0)]

    def draw(ax, c):
        for i, face in enumerate(faces):
            ax.add_patch(Polygon(face, closed=True, facecolor="white", edgecolor=c, lw=lw,
                                 joinstyle="round", zorder=1 + i * 1e-5, clip_on=False))
    f.custom(draw, layer=layer, extent=ext)
    return {"count": len(cells), "faces": len(faces), "extent": ext, "corner": P}


# ---------------------------------------------------------------- round solids (page coordinates)
def _arc(c, a, b, t0, t1, n=60) -> np.ndarray:
    t = np.linspace(t0, t1, n)
    return np.c_[c[0] + a * np.cos(t), c[1] + b * np.sin(t)]


def _rim(f, c, a, b, ts, back, layer, lw):
    """Horizontal rim ellipse whose visible arc runs from pi - ts through the front to 2 pi + ts."""
    if ts >= np.pi / 2:
        f.poly(_arc(c, a, b, 0, 2 * np.pi, 120), closed=False, layer=layer, lw=lw)
        return
    if ts > -np.pi / 2:
        f.poly(_arc(c, a, b, np.pi - ts, 2 * np.pi + ts), closed=False, layer=layer, lw=lw)
    if back == "solid":
        f.poly(_arc(c, a, b, ts, np.pi - ts), closed=False, layer=layer, lw=lw)
    elif back == "dashed":
        f.poly(_arc(c, a, b, ts, np.pi - ts), closed=False, layer=layer, lw=THIN, dashed=True)


def ellipse(f: Figure, center, a, b, front="bottom", back="dashed", layer="given", lw=None) -> dict:
    """Ellipse with half-axes a (across) and b (up). The `front` half ("bottom" for a horizontal circle seen
    from above, "right" / "left" / "top" for others) is solid; the back half is back="dashed" | "solid" |
    "none". Returns {center, left, right, top, bottom}."""
    assert a > 0 and b > 0, f"ellipse: a and b must be positive, not {a}, {b}"
    assert back in _HIDDEN, f"back must be one of {_HIDDEN}, not {back!r}"
    starts = {"bottom": np.pi, "top": 0.0, "right": -np.pi / 2, "left": np.pi / 2}
    assert front in starts, f"front must be one of {sorted(starts)}, not {front!r}"
    c = np.asarray(center, float)
    t0 = starts[front]
    f.poly(_arc(c, a, b, t0, t0 + np.pi), closed=False, layer=layer, lw=lw)
    if back != "none":
        f.poly(_arc(c, a, b, t0 + np.pi, t0 + 2 * np.pi), closed=False, layer=layer,
               lw=THIN if back == "dashed" else lw, dashed=back == "dashed")
    return {"center": c, "left": c - (a, 0), "right": c + (a, 0), "top": c + (0, b), "bottom": c - (0, b)}


def _round(f, kind, base, r1, r2, h, t, back, layer, lw) -> dict:
    assert r1 >= 0 and r2 >= 0 and max(r1, r2) > 0, f"{kind}: radii must be >= 0 and not both 0"
    assert h > 0, f"{kind}: h must be positive, not {h}"
    assert 0 < t < 1, f"{kind}: t (ellipse height / width) must be between 0 and 1, not {t}"
    assert back in _HIDDEN, f"back must be one of {_HIDDEN}, not {back!r}"
    s = t * (r1 - r2) / h       # sin of the rim parameter where the side lines touch the rims
    assert abs(s) < 0.95, (f"{kind}: the {'apex' if 0 in (r1, r2) else 'side'} is too short for the rim "
                           f"ellipse (h must be more than {abs(r1 - r2) * t / 0.95:.3g}); raise h or lower t")
    ts = float(np.arcsin(s))
    c0 = np.asarray(base, float)
    c1 = c0 + (0, h)
    if r1 > 0:
        _rim(f, c0, r1, r1 * t, ts, back, layer, lw)
    if r2 > 0:
        f.poly(_arc(c1, r2, r2 * t, 0, 2 * np.pi, 120), closed=False, layer=layer, lw=lw)
    side = []
    for sgn in (-1, 1):
        p = c0 + (sgn * r1 * np.cos(ts), r1 * t * s)
        q = c1 + (sgn * r2 * np.cos(ts), r2 * t * s)
        f.seg(p, q, layer=layer, lw=lw)
        side.append((p, q))
    out = {"kind": "round", "base": c0, "top": c1, "r_bottom": r1, "r_top": r2, "h": h, "t": t, "ts": ts,
           "bottom_left": side[0][0], "bottom_right": side[1][0], "top_left": side[0][1], "top_right": side[1][1],
           "bottom_front": c0 - (0, r1 * t), "top_front": c1 - (0, r2 * t),
           "bottom_rim_right": c0 + (r1, 0), "top_rim_right": c1 + (r2, 0)}
    if r2 == 0:
        out["apex"] = c1
    if r1 == 0:
        out["apex"] = c0
    return out


def cylinder(f: Figure, base=(0, 0), r=1.0, h=2.0, t=T, back="dashed", layer="given", lw=None) -> dict:
    """Upright cylinder: bottom center `base` (page point), radius r, height h. The bottom rim's back is
    dashed. Returns {base, top (centers), r_bottom, r_top, h, bottom_left/right, top_left/right (ends of the
    sides), bottom_front, top_front, bottom_rim_right, top_rim_right, ...}."""
    assert r > 0
    return _round(f, "cylinder", base, r, r, h, t, back, layer, lw)


def cone(f: Figure, base=(0, 0), r=1.0, h=2.0, t=T, back="dashed", layer="given", lw=None) -> dict:
    """Upright cone: base center `base`, radius r, apex h above. The sides are tangent to the base ellipse.
    Returns the cylinder keys plus apex."""
    assert r > 0
    return _round(f, "cone", base, r, 0.0, h, t, back, layer, lw)


def frustum(f: Figure, base=(0, 0), r_bottom=1.0, r_top=0.5, h=1.5, t=T, back="dashed", layer="given",
            lw=None) -> dict:
    """Round frustum (a cone with its top cut off parallel to the base; r_top > r_bottom draws a cup).
    Returns the cylinder keys."""
    assert r_bottom > 0 and r_top > 0, "frustum: both radii must be positive (use cone for a point)"
    return _round(f, "frustum", base, r_bottom, r_top, h, t, back, layer, lw)


def sphere(f: Figure, center=(0, 0), r=1.0, t=T, equator=True, back="dashed", layer="given", lw=None) -> dict:
    """Sphere: outline circle and (equator=True) the equator ellipse, front solid, back dashed.
    Returns {kind, center, r, t, top, bottom, left, right, front (front point of the equator)}."""
    assert r > 0, f"sphere: r must be positive, not {r}"
    assert 0 < t < 1
    c = np.asarray(center, float)
    f.poly(_arc(c, r, r, 0, 2 * np.pi, 160), closed=False, layer=layer, lw=lw)
    if equator:
        ellipse(f, c, r, r * t, "bottom", back, layer, lw)
    return {"kind": "sphere", "center": c, "r": r, "t": t, "top": c + (0, r), "bottom": c - (0, r),
            "left": c - (r, 0), "right": c + (r, 0), "front": c - (0, r * t)}


def round_slice(f: Figure, solid: dict, z, back="dashed", layer="given", lw=None) -> dict:
    """Horizontal cross-section of a cylinder / cone / frustum dict at height z above the base (0 <= z <= h),
    or of a sphere dict at z above the center (-r < z < r). The part of the rim behind the solid is dashed.
    Returns {center, r (true radius), left, right, front}."""
    assert back in _HIDDEN
    if solid["kind"] == "sphere":
        R, t = solid["r"], solid["t"]
        assert abs(z) < R, f"round_slice: z = {z} misses the sphere (radius {R})"
        r = float(np.sqrt(R * R - z * z))
        c = solid["center"] + (0, z * np.sqrt(1 - t * t))   # true view from above, so the rim stays inside
        s = z * t / (r * np.sqrt(1 - t * t))
        ts = float(np.arcsin(np.clip(s, -1, 1)))
    else:
        h = solid["h"]
        assert 0 <= z <= h, f"round_slice: z = {z} is outside the solid (0 to {h})"
        r = solid["r_bottom"] + (solid["r_top"] - solid["r_bottom"]) * z / h
        assert r > 0, "round_slice: the slice at the apex is a point"
        t, ts = solid["t"], solid["ts"]
        c = solid["base"] + (0, z)
    _rim(f, c, r, r * t, ts, back, layer, lw)
    return {"center": c, "r": r, "left": c - (r, 0), "right": c + (r, 0), "front": c - (0, r * t)}


def round_plane(f: Figure, solid: dict, z, margin=0.35, layer="given", lw=THIN) -> np.ndarray:
    """Horizontal cutting plane (a parallelogram) through a round solid at the height used by `round_slice`.
    It reaches `margin` past the widest part of the solid. Returns the page corners."""
    if solid["kind"] == "sphere":
        R, c = solid["r"], solid["center"] + (0, z * np.sqrt(1 - solid["t"] ** 2))
    else:
        R, c = max(solid["r_bottom"], solid["r_top"]), solid["base"] + (0, z)
    t = solid["t"]
    d = (R + margin) * t * 1.15
    s = d
    w = R + margin + s / 2
    corners = np.array([(c[0] - w, c[1] - d), (c[0] + w - s, c[1] - d), (c[0] + w, c[1] + d), (c[0] - w + s, c[1] + d)])
    f.poly(corners, layer=layer, lw=lw)
    return corners


# ---------------------------------------------------------------- markers
def _side_dir(side) -> np.ndarray:
    v = np.asarray(side, float)
    assert v.shape == (2,) and np.linalg.norm(v) > 0, "side must be a 2-D direction such as (-1, 0)"
    return v / np.linalg.norm(v)


def depth_label(f: Figure, a, b, text, center, layer="given", offset_pt=10, size=None, italic=False) -> np.ndarray:
    """Label beside an edge drawn shortened (oblique depth), placed like side_label (away from `center`) but
    not counted in the to-scale check. Returns the edge midpoint."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = (a + b) / 2
    nrm = np.array((-(b - a)[1], (b - a)[0]))
    nrm /= np.linalg.norm(nrm)
    if np.dot(nrm, m - np.asarray(center, float)) < 0:
        nrm = -nrm
    f._annotate(m, f"${text}$" if italic else text, nrm * offset_pt, layer, size or MARK_SIZE, "side")
    return m


def dim(f: Figure, a, b, text, side=(-1, 0), layer="given", size=MARK_SIZE, italic=False, tick=None) -> np.ndarray:
    """Dimension line from a to b (page points) with end ticks, labeled on `side` (a page direction).
    Numeric labels join the to-scale check like side_label. Returns the midpoint."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    assert L > 0, "dim: a and b are the same point"
    u = (b - a) / L
    nrm = np.array((-u[1], u[0]))
    w = tick if tick is not None else 0.05 * L
    f.seg(a, b, layer=layer, lw=THIN)
    for p in (a, b):
        f.seg(p - w * nrm, p + w * nrm, layer=layer, lw=THIN)
    m = (a + b) / 2
    f.side_label(a, b, text, center=m - _side_dir(side), layer=layer, size=size, italic=italic)
    return m


def height_marker(f: Figure, bottom, top, text, x=None, side=-1, altitude=True, layer="given", size=MARK_SIZE,
                  italic=False) -> dict:
    """Height of a solid from page point `bottom` (foot of the height, e.g. a base center) up to `top` (apex
    or top center). altitude=True draws the height as a thin dashed line. With x=None the label sits beside
    that line on `side` (-1 left, 1 right); with x given a dimension line at page x carries the label, with
    thin leader lines to the two ends. Returns {mid, a, b} (a, b: ends of the labeled line)."""
    bottom, top = np.asarray(bottom, float), np.asarray(top, float)
    assert top[1] > bottom[1], "height_marker: top must be above bottom"
    assert side in (-1, 1), "side must be -1 (left) or 1 (right)"
    if altitude:
        f.seg(bottom, top, layer=layer, lw=THIN, dashed=True)
    if x is None:
        m = (bottom + top) / 2
        f.side_label(bottom, top, text, center=m - (side, 0), layer=layer, size=size, italic=italic)
        return {"mid": m, "a": bottom, "b": top}
    a, b = np.array((x, bottom[1])), np.array((x, top[1]))
    m = dim(f, a, b, text, side=(side, 0), layer=layer, size=size, italic=italic)
    for p, q in ((bottom, a), (top, b)):
        if abs(p[0] - q[0]) > 1e-9:
            f.seg(p, q, layer=layer, lw=LEADER, dashed=True)
    return {"mid": m, "a": a, "b": b}


def radius_marker(f: Figure, center, rim, text, side=(0, 1), dot=True, layer="given", size=MARK_SIZE,
                  italic=False) -> np.ndarray:
    """Radius from `center` to `rim` (page points; use a solid's base and bottom_rim_right, which is true
    length), a dot at the center, and a label on `side`. Returns the midpoint."""
    c, p = np.asarray(center, float), np.asarray(rim, float)
    assert np.linalg.norm(p - c) > 0, "radius_marker: center and rim are the same point"
    f.seg(c, p, layer=layer, lw=THIN)
    if dot:
        f.dots([c], layer=layer, size=10)
    m = (c + p) / 2
    f.side_label(c, p, text, center=m - _side_dir(side), layer=layer, size=size, italic=italic)
    return m


__all__ = ["CABINET", "LEADER", "Oblique", "T", "THIN", "box", "cone", "cubes", "cutting_plane", "cylinder",
           "depth_label", "dim", "ellipse", "frustum", "height_marker", "plane", "polyhedron", "prism", "pyramid",
           "pyramid_frustum", "radius_marker", "round_plane", "round_slice", "section", "sphere"]
