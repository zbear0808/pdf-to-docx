import textwrap

import numpy as np
import pytest

from lesson_builder.figures import Figure, render_all
from lesson_builder.figures import coordinate as co
from lesson_builder.figures import stats as st

FIGS = '''
import numpy as np
from lesson_builder.figures import Figure, figure
from lesson_builder.figures import coordinate as co

@figure("drum")
def drum():
    f = Figure(3.0, 2.2)
    co.axes(f, 0, 15000, 0, 16, xstep=1000, ystep=2, xlabels_every=5, ylabels_every=2, arrows=False,
            xfmt=",", xtitle="volume $V$ (cubic feet)", ytitle="scale factor $k$", origin=True, xmajor=5000)
    co.plot_fn(f, lambda v: np.cbrt(v / 3.4), 0, 15000, n=300)
    co.read_off(f, 6000, fn=lambda v: np.cbrt(v / 3.4))
    return f
'''


@pytest.fixture(scope="module")
def drum(tmp_path_factory):
    d = tmp_path_factory.mktemp("scales")
    p = d / "figures.py"
    p.write_text(textwrap.dedent(FIGS), encoding="utf-8")
    return render_all(p, d / "out")["drum"]


def test_unequal_axes_render_without_lint(drum):
    assert drum["meta"]["lint"] == [], drum["meta"]["lint"]
    texts = {d["text"] for d in drum["meta"]["labels"]}
    assert {"5,000", "10,000", "15,000", "4", "16", "0"} <= {t.replace("{,}", ",").strip("$") for t in texts}
    assert drum["key"] is not None


def test_unequal_axes_scale_and_frame():
    f = Figure(3.0, 2.2)
    sc = co.axes(f, 0, 15000, 0, 16, xstep=1000, ystep=2, arrows=False)
    assert f.coord_scale is sc and not sc.uniform
    assert np.allclose(sc.pt(15000, 16), (15, 8))           # one tick = one drawing unit on each axis
    assert co.read_off(f, 6000, fn=lambda v: np.cbrt(v / 3.4)) == pytest.approx((6000, np.cbrt(6000 / 3.4)))
    with pytest.raises(AssertionError):
        co.read_off(f, 20000, 3)
    assert co.slope_triangle(f, (0, 0), (5000, 10)) == pytest.approx(0.002)
    assert f._sides == []                                    # run and rise in different units: no scale lint
    sc2 = co.axes(Figure(2, 2), 0, 100, 0, 1, xstep=10, ystep=0.1, sx=0.05, sy=4)
    assert np.allclose(sc2.pt(100, 1), (5, 4))


def test_same_step_keeps_identity():
    f = Figure(2, 2)
    sc = co.axes(f, -3, 3, -3, 3, step=2)
    assert sc == co.Scale() and sc.uniform
    assert st.Scale is co.Scale


def test_fmt_thousands():
    assert co.fmt(15000, thousands=True) == "$15{,}000$"
    assert co.fmt(-2500.5, thousands=True) == "$-2{,}500.5$"
    assert co.fmt(15000) == "$15000$"
