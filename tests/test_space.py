"""White-space checks (space.py): stacked figures, short one-cell practice rows, two-cell row balance, page fill."""
import json
import shutil
from pathlib import Path

from PIL import Image
from typer.testing import CliRunner

from lesson_builder import cli
from lesson_builder import spec as S
from lesson_builder.pagefill import PageFill
from lesson_builder.render import Figures, render_lesson
from lesson_builder.space import break_items, layout_issues, page_space_issues, spec_space_issues
from lesson_builder.spec import LessonSpec

FIXTURE = Path(__file__).parent / "fixtures" / "kitchen_sink"


def _png(path: Path, w_in: float, h_in: float) -> dict:
    Image.new("RGB", (int(w_in * 300), int(h_in * 300)), "white").save(path)
    return {"student": path, "key": None, "meta": {"width_in": w_in}}


def _doc(items=None, practice=None) -> LessonSpec:
    data = {"id": "t", "title": "t", "sections": [{"kind": "plain", "items": items or []}]}
    if practice:
        data["practice"] = {"title": "Practice", "rows": practice}
    return LessonSpec(**data)


def _item(n, fig=None, **kw):
    it = {"n": n, "prompt": "Find the length of the side marked x.", "answer": "4", "work": 0.6}
    if fig:
        it["figure"] = fig
    return {**it, **kw}


def test_stacked_figure_with_five_inches_free_is_an_error(tmp_path):
    figs = {"tri": _png(tmp_path / "tri.png", 2.3, 1.5)}
    issues = spec_space_issues(None, _doc([_item("1", "tri", layout="stacked")]), figs)
    assert len(issues) == 1 and issues[0].startswith("ERROR") and "5.0 in free" in issues[0]
    assert "layout: side" in issues[0]


def test_layout_ok_waives_the_check(tmp_path):
    figs = {"tri": _png(tmp_path / "tri.png", 2.3, 1.5)}
    doc = _doc([_item("1", "tri", layout="stacked", layout_ok="the parts need the width")],
               practice=[{"cells": [_item("1", "tri", layout_ok="stands alone on purpose")]}])
    assert spec_space_issues(None, doc, figs) == []


def test_wide_or_short_stacked_figures_warn_or_pass(tmp_path):
    figs = {"wide": _png(tmp_path / "w.png", 3.9, 1.8), "flat": _png(tmp_path / "f.png", 2.4, 0.5),
            "big": _png(tmp_path / "b.png", 4.6, 2.0)}
    issues = spec_space_issues(None, _doc([_item("1", "wide", layout="stacked"), _item("2", "flat", layout="stacked"),
                                           _item("3", "big", layout="stacked"), _item("4", "wide")]), figs)
    assert [i[:5] for i in issues] == ["WARN ", "WARN "]      # 3.4 in free; 4.9 in free but only 0.5 in tall
    assert "item 1" in issues[0] and "item 2" in issues[1]    # 2.7 in free and layout: side are fine


def test_one_cell_practice_row_with_figure(tmp_path):
    figs = {"tri": _png(tmp_path / "tri.png", 2.2, 2.1)}
    assert spec_space_issues(None, _doc(practice=[{"cells": [_item("1", "tri")]}]), figs) == []   # side
    issues = spec_space_issues(None, _doc(practice=[{"cells": [_item("1", "tri", layout="stacked")]}]), figs)
    assert len(issues) == 1 and issues[0].startswith("ERROR") and "practice item 1" in issues[0]
    assert "use layout: side" in issues[0].lower()


def test_one_cell_practice_row_puts_the_figure_beside_the_text(tmp_path):
    from docx import Document
    from docx.oxml.ns import qn

    from lesson_builder.render import render_practice
    from lesson_builder.space import measure

    figs = {"tri": _png(tmp_path / "tri.png", 2.2, 2.1)}

    class U:
        dir = tmp_path
        def footer(self, *a, **k):
            return "f"

    def pictures(layout):
        doc = _doc(practice=[{"cells": [_item("1", "tri", layout=layout)]},
                             {"cells": [_item("2", "tri"), _item("3", "tri")]}])
        out = render_practice(U(), doc, False, Figures(U(), figs), tmp_path / f"{layout}.docx")
        body = Document(out).element.body
        # how many tables hold each picture: 1 = a grid cell, 2 = a nested text | figure table in a grid cell
        return [len(list(d.iterancestors(qn("w:tbl")))) for d in body.iter(qn("w:drawing"))]

    assert pictures("side") == [2, 1, 1]       # the one-cell row nests text | figure; two-cell rows stack
    assert pictures("stacked") == [1, 1, 1]
    side = measure(S.Item(**_item("1", "tri")), "practice", "practice item 1", 0, 0, 0, 1, 7.3, 10.5, (2.2, 2.1))
    assert not side.stacked and side.free_beside == 0


def test_two_cell_rows_are_not_flagged(tmp_path):
    figs = {"tri": _png(tmp_path / "tri.png", 2.2, 2.1)}
    doc = _doc(practice=[{"cells": [_item("1", "tri"), _item("2", "tri")]},
                         {"cells": [_item("3"), _item("4")]}])
    assert spec_space_issues(None, doc, figs) == []


def test_short_one_cell_rows_next_to_each_other(tmp_path):
    doc = _doc(practice=[{"cells": [_item("1", work=0.4)]}, {"cells": [_item("2", work=0.4)]},
                         {"heading": "SBA review", "cells": [_item("3", work=0.4)]}])
    issues = spec_space_issues(None, doc, {})
    assert len(issues) == 1 and issues[0].startswith("WARN") and "practice item 1 and item 2" in issues[0]


def _layout(tmp_path, short=2.4, tall=5.3, tall_blank=0.2, **extra) -> Path:
    p = tmp_path / "layout.json"
    cell = dict(doc="practice", block=0, row=0, cols=2, col_w=3.65, stacked=True, text_h=0.4, fig_w=2.0,
                fig_h=1.0, body_h=0.5, free_beside=1.65, layout_ok=None, drawing=False)
    rows = [{**cell, "label": "practice item 1", "col": 0, "total_h": short, "blank_h": 0.2, **extra},
            {**cell, "label": "practice item 2", "col": 1, "total_h": tall, "blank_h": tall_blank}]
    p.write_text(json.dumps({"practice": rows}), encoding="utf-8")
    return p


def test_layout_leftover_in_a_two_cell_row(tmp_path):
    issues = layout_issues(_layout(tmp_path), "t")                       # 2.9 in left under item 1
    assert len(issues) == 1 and issues[0].startswith("ERROR") and "practice item 1" in issues[0]
    assert "2.9 in unused" in issues[0] and "practice practice" not in issues[0]
    assert layout_issues(_layout(tmp_path, short=3.5), "t")[0].startswith("WARN")    # 1.8 in
    assert layout_issues(_layout(tmp_path, short=4.5), "t") == []                    # 0.8 in
    assert layout_issues(_layout(tmp_path, tall_blank=3.0), "t") == []    # the tall cell is tall from its own workspace
    assert layout_issues(_layout(tmp_path, layout_ok="sketch space"), "t") == []
    assert layout_issues(_layout(tmp_path, drawing=True), "t")[0].startswith("WARN")
    assert layout_issues(tmp_path / "missing.json", "t") == []


def _rep(*slacks, items=None):
    return [PageFill(page=i + 1, slack=s, items=(items or {}).get(i + 1, [])) for i, s in enumerate(slacks)]


def test_page_with_lots_of_room_at_the_bottom():
    issues = page_space_issues("t", "handout", _rep(4.2, 0.3, 1.0))
    assert issues == ["WARN  t handout p1: 4.2 in empty at the bottom of the page"]
    assert page_space_issues("t", "handout", _rep(4.2, 0.3, 1.0), skip_pages={1}) == []
    assert page_space_issues("t", "handout", _rep(2.0, 6.0)) == []      # the last page may be short


def test_last_page_barely_used():
    issues = page_space_issues("t", "handout", _rep(0.5, 0.4, 8.2))
    assert len(issues) == 1 and "18% used" in issues[0] and "could merge" in issues[0]


def test_practice_that_fits_on_one_page_is_an_error():
    issues = page_space_issues("t", "practice", _rep(4.0, 6.6), practice=True)    # 6.0 + 3.4 = 9.4 in
    assert any(i.startswith("ERROR") and "should fit on one page" in i for i in issues)
    assert not any(i.startswith("ERROR") for i in page_space_issues("t", "practice", _rep(4.0, 4.0), practice=True))


def test_break_items():
    doc = LessonSpec(id="t", title="t", sections=[
        {"kind": "plain", "items": [{"n": "1", "prompt": "a", "answer": "x"},
                                    {"n": "2", "prompt": "b", "answer": "x", "page_break_after": True},
                                    {"n": "3", "prompt": "c", "answer": "x"}]},
        {"kind": "plain", "page_break_before": True, "items": [{"n": "4", "prompt": "d", "answer": "x"}]}],
        practice={"title": "P", "rows": [{"cells": [{"n": "1", "prompt": "a", "answer": "x"}]},
                                         {"page_break_before": True, "cells": [{"n": "2", "prompt": "b", "answer": "x"}]}]})
    assert break_items(doc, "handout") == {"2", "3"}
    assert break_items(doc, "practice") == {"1"}


def test_render_writes_layout_json_and_spec_only(tmp_path):
    d = tmp_path / "ks"
    shutil.copytree(FIXTURE, d, ignore=shutil.ignore_patterns("__pycache__", "_temp", "output"))
    unit = S.load_unit(d)
    figs = cli._figures(unit)
    lesson = next(l for l in unit.lesson_specs() if l.stem == "ks")
    render_lesson(unit, lesson, Figures(unit, cli._figs_for(figs, lesson)))
    data = json.loads((d / "_temp" / "specs" / "ks" / "layout.json").read_text(encoding="utf-8"))
    assert {"handout", "practice"} <= set(data)
    cells = [p for p in data["practice"] if p["cols"] == 2]
    assert cells and all(p["col_w"] == 3.65 and p["total_h"] > 0 for p in cells)
    res = CliRunner().invoke(cli.app, ["check", str(d), "--spec-only"])
    assert res.exit_code == 0, res.output


def test_one_cell_side_figure_room_and_last_row_keep(tmp_path):
    from docx import Document
    from docx.oxml.ns import qn

    from lesson_builder.check import figure_uses
    from lesson_builder.render import render_practice

    figs = {"tri": _png(tmp_path / "tri.png", 2.2, 2.1)}
    doc = _doc(practice=[{"cells": [_item("1", "tri")]}, {"cells": [_item("2", "tri"), _item("3", "tri")]},
                         {"heading": "SBA review", "cells": [_item("4")]}])
    doc.practice.selected = "auto"
    rooms = {u.label: (u.room, u.side) for u in figure_uses(doc, figs) if u.copy == "student"}
    assert rooms["practice item 1"] == (7.3 - 1.15, True) and rooms["practice item 2"][1] is False

    class U:
        dir = tmp_path
        def footer(self, *a, **k):
            return "f"

    out = render_practice(U(), doc, False, Figures(U(), figs), tmp_path / "p.docx")
    grids = [t for t in Document(out).tables if len(t.rows[0].cells) <= 2 and t.rows[0].cells[0].text.strip()
             .startswith(("1.", "2.", "4."))]
    last = grids[-1]._tbl
    assert not list(last.iter(qn("w:keepNext")))   # the heading row can't drag the answers table along


def test_draw_box_prints_at_its_yaml_height(tmp_path):
    from docx import Document
    from docx.oxml.ns import qn

    from lesson_builder.render import DRAW_MIN_H, render_handout

    class U:
        dir = tmp_path
        def footer(self, *a, **k):
            return "f"

    def heights(h):
        doc = _doc([{"n": "1", "prompt": "Sketch the triangle.", "steps": ["Sketch it."], "answer": "5.4",
                     "draw": {"height": h, "steps_w": 3.6}}])
        out = render_handout(U(), doc, False, Figures(U(), {}), tmp_path / f"d{h}.docx")
        return [int(t.get(qn("w:val"))) / 1440 for t in Document(out).element.body.iter(qn("w:trHeight"))
                if t.get(qn("w:hRule")) == "exact"]

    assert 1.5 in heights(1.5)                 # was raised to a 2.2 in floor
    assert DRAW_MIN_H in heights(0.5)          # a sketch keeps a real minimum
