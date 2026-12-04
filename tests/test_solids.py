import textwrap

import numpy as np
import pytest
from PIL import Image

from lesson_builder.figures import Figure, render_all
from lesson_builder.figures import solids as so

FIGS = '''
import numpy as np
from lesson_builder.figures import Figure, figure
from lesson_builder.figures import solids as so

@figure("box")
def box():
    f = Figure(2.2, 1.5)
    b = so.box(f, 5, 4, 3)
    c = b["corner"]
    f.side_label(c[(0, 0, 0)], c[(1, 0, 0)], "5", center=c[(0, 0, 1)])
    f.side_label(c[(0, 0, 0)], c[(0, 0, 1)], "3", center=c[(1, 0, 0)])
    so.depth_label(f, c[(1, 0, 0)], c[(1, 1, 0)], "4", center=c[(0, 0, 0)])
    return f

@figure("triprism")
def triprism():
    f = Figure(1.6, 1.2)
    p = so.prism(f, [(0, 0), (4, 0), (0, 3)], 6, axis="back")
    f.right_angle(p["bottom"][0], p["bottom"][1], p["bottom"][2], size=0.4)
    return f

@figure("hexprism")
def hexprism():
    f = Figure(1.6, 1.6)
    t = np.radians(np.arange(6) * 60)
    so.prism(f, np.c_[np.cos(t), np.sin(t)] + 1, 2.0)
    return f

@figure("pyramid")
def pyramid():
    f = Figure(1.8, 2.0)
    p = so.pyramid(f, [(0, 0), (8, 0), (8, 8), (0, 8)], 12)
    s = so.section(f, p, z=6, layer="answer")
    f.dots([p["apex"]])
    f.label(p["apex"], "P", direction=(0, 1))
    so.height_marker(f, p["foot"], p["apex"], "12 cm", x=p["base"][0][0] - 1.0)
    f.side_label(p["base"][0], p["base"][1], "8 cm", center=p["apex"], size=11)
    return f

@figure("frustums")
def frustums():
    f = Figure(3.0, 1.4)
    so.pyramid_frustum(f, [(0, 0), (2, 0), (2, 2), (0, 2)], 1.2, 0.5)
    so.frustum(f, (4.5, 0), 1.0, 0.55, 1.6)
    so.frustum(f, (7.2, 0), 0.6, 1.0, 1.6)
    return f

@figure("round")
def round_():
    f = Figure(3.4, 1.5)
    c = so.cylinder(f, (0, 0), 0.8, 2.0)
    so.round_plane(f, c, 1.0)
    so.round_slice(f, c, 1.0, layer="answer")
    k = so.cone(f, (2.6, 0), 0.9, 2.2)
    so.height_marker(f, k["base"], k["apex"], "$h$", side=1)
    so.radius_marker(f, k["base"], k["bottom_rim_right"], "$r$", side=(0, -1))
    s = so.sphere(f, (5.2, 1.0), 1.0)
    so.round_slice(f, s, 0.5, layer="answer")
    return f

@figure("cut")
def cut():
    f = Figure(1.8, 1.6)
    b = so.box(f, 2, 1.4, 1.1)
    so.cutting_plane(f, b, point=(1, 0, 0), normal=(1, 0, 0))
    so.section(f, b, point=(1, 0, 0), normal=(1, 0, 0), layer="answer")
    return f

@figure("stack")
def stack():
    f = Figure(1.4, 1.2)
    so.cubes(f, [(i, k, j) for i, hgt in enumerate((3, 2, 1)) for j in range(hgt) for k in range(2)])
    return f

@figure("ellipses")
def ellipses():
    f = Figure(2.0, 1.0)
    so.ellipse(f, (0, 0), 1, 0.3)
    so.ellipse(f, (3, 0), 0.3, 1, front="right", back="none")
    so.plane(f, [(-1, 1.5), (1, 1.5), (1.4, 2.0)])
    return f
'''


def _colour(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    return int(((a.max(-1) - a.min(-1)) > 60).sum())


def _red(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    return int(((a[..., 0] - a[..., 1] > 80) & (a[..., 0] - a[..., 2] > 80)).sum())


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    d = tmp_path_factory.mktemp("solids")
    p = d / "figures.py"
    p.write_text(textwrap.dedent(FIGS), encoding="utf-8")
    return render_all(p, d / "out")


def test_solids_render_black_with_no_lint(rendered):
    assert len(rendered) == 9
    for name, r in rendered.items():
        assert _colour(r["student"]) == 0, name
        assert r["meta"]["lint"] == [], (name, r["meta"]["lint"])
        assert r["meta"]["scale_lint"] == [], (name, r["meta"]["scale_lint"])
        if r["key"]:
            assert _red(r["key"]) > 30, name
    assert {"pyramid", "round", "cut"} == {n for n, r in rendered.items() if r["key"]}
    assert {"5", "3", "4"} <= {d["text"] for d in rendered["box"]["meta"]["labels"]}


def _dashed_lines(f):
    fig, ax = f._new_axes("key")
    try:
        for op in f._ops:
            if op.kind != "label":
                op.draw(ax)
        return [ln for ln in ax.lines if ln.get_linestyle() == "--"]
    finally:
        import matplotlib.pyplot as plt
        plt.close(fig)


def test_box_hidden_edges_from_default_view():
    f = Figure(2, 2)
    b = so.box(f, 3, 2, 1)
    assert len(b["edges"]) == 12
    corner = {k: i for i, k in enumerate(b["corner"])}
    back_left_bottom = corner[(0, 1, 0)]
    assert len(b["hidden_edges"]) == 3 and all(back_left_bottom in e for e in b["hidden_edges"])
    assert len(_dashed_lines(f)) == 3
    assert np.allclose(b["corner"][(1, 1, 1)], (3 + 2 * so.CABINET.depth[0], 1 + 2 * so.CABINET.depth[1]))
    # depth to the upper left: the back-right-bottom corner is the hidden one
    g = Figure(2, 2)
    b2 = so.box(g, 3, 2, 1, view=so.Oblique(145, 0.5))
    hid = {k: i for i, k in enumerate(b2["corner"])}[(1, 1, 0)]
    assert len(b2["hidden_edges"]) == 3 and all(hid in e for e in b2["hidden_edges"])
    # hidden="none" leaves hidden edges out
    h = Figure(2, 2)
    so.box(h, 1, 1, 1, hidden="none")
    assert _dashed_lines(h) == []


def test_pyramid_and_prism_return_points():
    f = Figure(2, 2)
    p = so.pyramid(f, [(0, 0), (4, 0), (4, 4), (0, 4)], 6)
    assert np.allclose(p["apex3"], (2, 2, 6)) and np.allclose(p["foot3"], (2, 2, 0))
    assert np.allclose(p["apex"], so.CABINET.pt((2, 2, 6)))
    assert len(p["hidden_edges"]) == 3                         # back-left corner: 2 base edges + 1 lateral
    s = so.section(Figure(2, 2), p, z=3)
    assert len(s["pts3"]) == 4 and np.allclose(s["pts3"][:, 2], 3)
    side = np.linalg.norm(s["pts3"][0] - s["pts3"][1])
    assert np.isclose(side, 2)                                 # halfway up: k = 1/2
    tri = so.prism(Figure(2, 2), [(0, 0), (4, 0), (0, 3)], 6, axis="back")
    assert np.allclose(tri["bottom3"][2], (0, 0, 3)) and np.allclose(tri["top3"][2], (0, 6, 3))
    assert len(tri["edges"]) == 9
    pf = so.pyramid_frustum(Figure(2, 2), [(0, 0), (2, 0), (2, 2), (0, 2)], 1, 0.5)
    assert np.allclose(pf["top3"][0], (0.5, 0.5, 1)) and np.allclose(pf["apex3"], (1, 1, 2))


def test_round_solids_math():
    f = Figure(2, 2)
    c = so.cylinder(f, (0, 0), 1, 2)
    assert np.allclose(c["bottom_left"], (-1, 0)) and np.allclose(c["top_right"], (1, 2))
    k = so.cone(f, (0, 0), 1, 2, t=0.3)
    apex, p = k["apex"], k["bottom_right"]
    # the side touches the base ellipse x^2 + (y / 0.3)^2 = 1: its direction is along the tangent there
    tangent = np.array((-p[1] / 0.3 ** 2, p[0]))
    d = apex - p
    assert np.isclose(d[0] * tangent[1] - d[1] * tangent[0], 0, atol=1e-9) and p[1] > 0
    fr = so.frustum(f, (0, 0), 1, 0.5, 1)
    assert np.isclose(fr["top_right"][0] / fr["bottom_right"][0], 0.5)
    sl = so.round_slice(f, k, 1.0)
    assert np.isclose(sl["r"], 0.5) and np.allclose(sl["center"], (0, 1))
    s = so.sphere(f, (0, 0), 2)
    ss = so.round_slice(f, s, 1.9)
    assert ss["center"][1] + ss["r"] * 0.3 <= 2 + 1e-9      # a high slice stays inside the outline
    with pytest.raises(AssertionError):
        so.cone(f, (0, 0), 2, 0.5)                          # apex inside the base ellipse
    with pytest.raises(AssertionError):
        so.round_slice(f, c, 3)


def test_bad_inputs_and_cubes():
    f = Figure(2, 2)
    with pytest.raises(AssertionError):
        so.prism(f, [(0, 0), (2, 0), (1, 0.2), (2, 2), (0, 2)], 1)   # not convex
    with pytest.raises(AssertionError):
        so.prism(f, [(0, 0), (1, 0), (2, 0)], 1)                     # collinear
    with pytest.raises(AssertionError):
        so.box(f, 1, 1, 0)
    with pytest.raises(AssertionError):
        so.Oblique(90, 0.5)
    with pytest.raises(AssertionError):
        so.section(f, so.box(Figure(2, 2), 1, 1, 1), z=5)
    with pytest.raises(AssertionError):
        so.ellipse(f, (0, 0), 1, 1, front="back")
    cs = so.cubes(Figure(2, 2), [(i, j, k) for i in range(2) for j in range(2) for k in range(2)])
    assert cs["count"] == 8 and cs["faces"] == 12                    # 4 visible faces on each of 3 sides
    assert np.allclose(cs["corner"](2, 0, 0), (2, 0))
