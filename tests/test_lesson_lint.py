"""Label placement, figure lint, print-size and box checks, prime rendering, guide joins."""
import numpy as np

from lesson_builder import docbuilder as db
from lesson_builder.check import _box_issues, check_figures, check_guide_text
from lesson_builder.figures import P, render_all
from lesson_builder.figures.core import Figure, math_fix
from lesson_builder.render import _join
from lesson_builder.spec import LessonSpec


def test_math_fix_primes():
    assert math_fix("$A'B'$") == "$A\u2032B\u2032$"
    assert math_fix(r"$C^{\prime}$ and Lin's") == "$C\u2032$ and Lin's"


def test_colliding_label_moves_and_clear_label_stays():
    f = Figure(2.0, 1.2)
    a, b = P(0, 0), P(4, 0)
    f.seg(a, b)
    f.dots([a, b])
    f.label(a + (2, 0), "M", direction=(1, 0), offset_pt=0)     # dead on the segment: must move
    f.label(b, "B", direction=(1, 0))                          # clear: keeps its spot
    assert f.place() == []
    m, bl = f.labels
    assert m.choice != 0 and bl.choice == 0


def test_unfixable_label_is_reported():
    f = Figure(1.0, 1.0)
    for k in range(-3, 4):  # a cage of thick lines leaves no room
        f.seg((k * 0.06, -1), (k * 0.06, 1), lw=2)
        f.seg((-1, k * 0.06), (1, k * 0.06), lw=2)
    f.text((0, 0), "100°")
    assert any("touches" in m for m in f.place())


def test_fixed_label_is_not_moved():
    f = Figure(2.0, 1.2)
    f.seg(P(0, 0), P(4, 0))
    f.label(P(2, 0), "M", offset_pt=0, fixed=True)
    f.place()
    assert f.labels[0].choice == 0 and f.lint


def test_render_all_meta_and_print_size(tmp_path):
    src = tmp_path / "figs.py"
    src.write_text(
        "from lesson_builder.figures import Figure, figure, P\n"
        "@figure('tri')\n"
        "def tri():\n"
        "    f = Figure(3.0, 2.0)\n"
        "    t = P((0, 0), (4, 0), (1, 3))\n"
        "    f.poly(t); f.dots(t); f.label_poly(t, 'ABC')\n"
        "    return f\n", encoding="utf-8")
    res = render_all(src, tmp_path / "out")
    meta = res["tri"]["meta"]
    assert meta["min_text_pt"] == 13 and meta["width_in"] > 1 and meta["lint"] == []
    lesson = LessonSpec(id="t", title="t", sections=[{"kind": "plain", "items": [
        {"n": "1", "prompt": "p", "figure": "tri", "fig_w": meta["width_in"] / 2, "answer": "x"}]}])
    issues = check_figures(lesson, res)
    assert any(i.startswith("ERROR") and "6.5 pt" in i for i in issues)


def test_box_width_minimum():
    lesson = LessonSpec(id="t", title="t", sections=[{"kind": "plain", "items": [
        {"n": "1", "prompt": "p", "fill": [["x =", "3"]], "box_w": 0.8},
        {"n": "2", "prompt": "p", "frame": [["a", "b", "c", 0.7]]}]}])
    items = [it for _, it in lesson.items()]
    assert _box_issues(items[0], "1") and _box_issues(items[1], "2")


def test_guide_join_and_punctuation():
    assert _join(["Half as long.", "Next"]) == "Half as long. Next"
    assert _join(["**half as long.**", "Next"]) == "**half as long.** Next"
    assert _join(["6", "8"]) == "6; 8"
    assert check_guide_text("x = 3.; y", "t") and check_guide_text("is **4**units", "t")
    assert not check_guide_text("is **4** units. **Next**, go", "t")


def test_prime_is_superscript_in_fractions():
    xml = db.latex_to_omml_inner(r"\frac{A'D'}{AD}", 11)
    assert xml.count("<m:sSup>") == 2 and "′" in xml
    assert db.latex_to_omml_inner(r"C^{\prime}", 11).count("<m:sSup>") == 1
    big = db.latex_to_omml_inner(r"\dfrac{A'D'}{AD}", 11)
    assert "<m:sSup>" not in big and 'w:val="29"' in big   # full size (11 x 1.35 pt = 29 half-points)
    assert "<m:sSup>" not in db.latex_to_omml_inner(r"\overline{K'L'}", 11)


def test_prime_under_a_bar_is_text_font():
    # the math font's plain prime prints low like a comma in OnlyOffice PDFs; under a bar it is a text-font run
    xml = db.latex_to_omml_inner(r"\overline{K'L'}", 11)
    assert xml.count("<m:nor/>") == 2 and f'w:ascii="{db.FONT}"' in xml and "<m:sSup>" not in xml
    assert "<m:nor/>" in db.latex_to_omml_inner(r"\dfrac{A'D'}{AD}", 11)
    assert "<m:nor/>" not in db.latex_to_omml_inner(r"A'B'", 11)   # outside a bar: superscript primes


def test_choice_rows_share_a_baseline():
    h = db.Handout()
    cell = h.doc.add_table(rows=1, cols=1).rows[0].cells[0]
    h._choices(cell, ["$\\frac{1}{4}$", "2", "$\\frac{5}{4}$", "4"], 4)
    assert not cell.tables and len([p for p in cell.paragraphs if "[A]" in p.text]) == 1
    assert np.all([("[B]" in p.text) == ("[A]" in p.text) for p in cell.paragraphs if p.text])


# ---- figure checks that fail the build (label collisions, printed size, fit, figure-file mistakes)
def _figs(tmp_path, body: str) -> dict:
    src = tmp_path / "figs.py"
    src.write_text("from lesson_builder.figures import Figure, figure, P, translate\n" + body, encoding="utf-8")
    return render_all(src, tmp_path / "out")


def _doc(items=None, practice=None) -> LessonSpec:
    data = {"id": "t", "title": "t", "sections": [{"kind": "plain", "items": items or []}]}
    if practice:
        data["practice"] = {"title": "Practice", "rows": practice}
    return LessonSpec(**data)


def test_label_on_a_line_is_an_error_even_when_fixed(tmp_path):
    res = _figs(tmp_path, "@figure('tri')\ndef tri():\n    f = Figure(2.4, 1.8)\n    t = P((0, 0), (3, 0), (0, 4))\n"
                "    f.poly(t)\n    f.side_label(t[0], t[1], '3', t.mean(0), offset_pt=0, fixed=True)\n    return f\n")
    issues = check_figures(_doc([{"n": "1", "prompt": "p", "figure": "tri", "answer": "x"}]), res)
    assert any(i.startswith("ERROR") and "touches a line" in i and "fixed=True" in i for i in issues)


def test_union_key_copy_text_size(tmp_path):
    res = _figs(tmp_path, "@figure('u')\ndef u():\n    f = Figure(1.4, 1.4, key_frame='union')\n"
                "    t = P((0, 0), (3, 0), (0, 4))\n    f.poly(t)\n    f.label_poly(t, 'ABC')\n"
                "    f.poly(translate(t, (8, 0)), layer='answer')\n    return f\n")
    meta = res["u"]["meta"]
    w = meta["width_in"]   # student copy prints at its drawn size (13 pt); the wider key is shrunk to fit it
    issues = check_figures(_doc([{"n": "1", "prompt": "p", "figure": "u", "fig_w": w, "answer": "x"}]), res)
    assert [i for i in issues if i.startswith("ERROR")] == [i for i in issues if "(key copy)" in i] != []


def test_figure_wider_than_its_cell(tmp_path):
    res = _figs(tmp_path, "@figure('wide')\ndef wide():\n    f = Figure(4.5, 1.0)\n    f.seg(P(0, 0), P(9, 0))\n"
                "    f.label(P(0, 0), 'A')\n    return f\n")
    cell = {"n": "1", "prompt": "p", "figure": "wide", "answer": "x"}
    issues = check_figures(_doc(practice=[{"cells": [cell, {**cell, "n": "2", "figure": None}]}]), res)
    assert any(i.startswith("ERROR t practice item 1") and "fits there" in i for i in issues)
    assert not check_figures(_doc([{**cell, "layout": "stacked"}]), res)   # a full-width row has room


def test_custom_text_counts_for_print_size(tmp_path):
    res = _figs(tmp_path, "@figure('c')\ndef c():\n    f = Figure(2.0, 1.0)\n    f.seg(P(0, 0), P(4, 0))\n"
                "    f.custom(lambda ax, col: ax.text(2, 1, 'note', fontsize=5, color=col), extent=[(0, 0), (4, 1)])\n"
                "    return f\n")
    assert res["c"]["meta"]["min_text_pt"] == 5


def test_scale_lint_groups_shapes_and_respects_to_scale():
    f = Figure(3.0, 2.0)
    t = P((0, 0), (6, 0), (0, 4))
    for a, b, s in ((0, 1, "3"), (0, 2, "4"), (1, 2, "5")):
        f.side_label(t[a], t[b], s, t.mean(0))
    assert len(f.scale_lint()) == 1 and "3, 4, 5" in f.scale_lint()[0]
    f.to_scale = False
    assert f.scale_lint() == []
    g = Figure(3.0, 2.0)   # two similar triangles drawn at different scales: each one is to scale
    for k, x0 in ((1, 0), (2, 10)):
        s = P((x0, 0), (x0 + 3 * k, 0), (x0, 4 * k))
        g.side_label(s[0], s[1], "3", s.mean(0))
        g.side_label(s[0], s[2], "4", s.mean(0))
    g.angle_label(P(0, 0), P(1, 0), P(0, 1), "$90^\\circ$")
    g.angle_label(P(0, 0), P(1, 0), P(1, 1), "30°")
    assert g.scale_lint() == ["angle label 30° is drawn at 45°"]


def test_figure_file_mistakes_name_the_file_and_line(tmp_path):
    import pytest

    from lesson_builder.figures.core import FigureError, source_issues
    src = tmp_path / "figures" / "doc.py"
    src.parent.mkdir()
    src.write_text("from lesson_builder.figures import P\nO = P((0, 0))\nQ = P((11, 5))[0]\nT = P((0, 0), (1, 1))\n",
                   encoding="utf-8")
    assert source_issues(src) == ["figures/doc.py:2: 'O = P((0, 0))' makes a 1x2 array (a list of one point), not a "
                                  "point. Write P(0, 0)"]
    src.write_text("from lesson_builder.figures import Figure, figure, P\n@figure('bad')\ndef bad():\n"
                   "    f = Figure(1, 1)\n    f.poly(P((0, 0), (1, 0), (0, 1)), layer='key')\n    return f\n",
                   encoding="utf-8")
    with pytest.raises(FigureError, match=r"figures/doc.py:5 \(figure bad\): ValueError: layer 'key'.*given.*answer"):
        render_all(src, tmp_path / "out")
