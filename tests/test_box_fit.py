"""Fill and frame boxes beside a figure fit their text column (docbuilder.fit_fill / fit_frame), check_spec
ERRORs when they can't, and the DOCX output check (check.box_overflow) catches a box that runs past its cell."""
import textwrap
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from PIL import Image

from lesson_builder import docbuilder as db
from lesson_builder import render as R
from lesson_builder.check import box_overflow, check_spec
from lesson_builder.spec import UnitSpec, load_lesson


def _unit(tmp_path: Path) -> UnitSpec:
    u = UnitSpec(course="Geometry", unit="9", unit_title="Test unit", lessons=[])
    u.dir = tmp_path
    Image.new("RGB", (900, 600), "white").save(tmp_path / "fig.png")   # 3.0 in wide at 300 dpi
    return u


def _lesson(tmp_path: Path, practice_item: str, handout_item: str = ""):
    body = textwrap.dedent("""\
        id: '9.1'
        title: Test lesson
        notes_title: Notes
        framing: Why.
        sections:
          - kind: together
            items:
        """) + textwrap.indent(textwrap.dedent(handout_item or """\
        - n: 1
          prompt: 'Plain.'
          answer: 'ok'
        """), "      ") + "practice:\n  title: Practice\n  rows:\n    - cells:\n" + \
        textwrap.indent(textwrap.dedent(practice_item), "        ")
    p = tmp_path / "doc.yaml"
    p.write_text(body, encoding="utf-8")
    return load_lesson(p)


FOUR = """\
- n: 1
  prompt: 'Find each length.'
  figure: fig.png
  fig_w: {w}
  fill: [['$a =$', '12'], ['$b =$', '5'], ['$c =$', '13'], ['$d =$', '7']]
  fill_cols: 4
  box_w: {box}
"""

MATCH = """\
- n: 3
  prompt: 'Match each figure with the solid it makes when it is rotated around the thick axis.'
  figure: fig.png
  fig_w: 5.4
  fill: [['A:', 'Solid 3'], ['B:', 'Solid 2'], ['C:', 'Solid 4'], ['D:', 'Solid 1']]
  fill_cols: 1
  box_w: 0.9
"""


def _box_cells(path: Path):
    """(width of each bordered box cell, right edge of the box in its fill table) for every fill row."""
    out = []
    for tbl in Document(str(path)).element.body.iter(qn("w:tbl")):
        row = tbl.find(qn("w:tr"))
        cells = row.findall(qn("w:tc")) if row is not None else []
        x = 0
        for c in cells:
            w = int(c.find(qn("w:tcPr")).find(qn("w:tcW")).get(qn("w:w"))) / 1440
            x += w
            if c.find(qn("w:tcPr")).find(qn("w:tcBorders")) is not None:
                out.append((w, x))
    return out


def test_fit_fill_shrinks_to_the_column():
    cols, lw, bw, gap, ok = db.fit_fill(3.82, 0.5, 1.3, 4)   # 4 boxes beside a 3 in figure
    assert ok and cols == 1 and bw == 1.3
    cols, lw, bw, gap, ok = db.fit_fill(1.42, 0.33, 0.9, 1)   # 5.9 practice item 3 (fig_w 5.4)
    assert ok and bw == 0.9 and lw + bw + gap <= 1.42 + 0.01
    cols, lw, bw, gap, ok = db.fit_fill(1.4, 1.0, 1.3, 1)      # long label: wraps, box shrinks
    assert ok and 0.9 <= bw < 1.3 and lw + bw + gap <= 1.41
    assert not db.fit_fill(0.4, 0.3, 0.9, 1)[4]


def test_fit_frame_shrinks_to_the_column():
    lw, bw, tail, ok = db.fit_frame(1.7, 1.4, 1.1, 0.5, 0.3)
    assert ok and 0.9 <= bw < 1.1 and lw + bw + tail <= 1.71
    lw, bw, tail, ok = db.fit_frame(2.0, 0.05, 1.1, 0.3, 0.05)   # no before-text: it doesn't grow
    assert ok and lw == 0.05 and bw == 1.1


def test_four_box_fill_beside_a_3in_figure_fits(tmp_path):
    u = _unit(tmp_path)
    l = _lesson(tmp_path, FOUR.format(w=3.0, box=1.3), handout_item=FOUR.format(w=3.0, box=1.3))
    assert not [i for i in check_spec(u, l, {}) if i.startswith("ERROR") and "fill" in i]
    for key in (False, True):
        for out in (R.render_practice(u, l, key, R.Figures(u, {}), tmp_path / f"p{key}.docx"),
                    R.render_handout(u, l, key, R.Figures(u, {}), tmp_path / f"h{key}.docx")):
            assert box_overflow(out, "t") == []
            boxes = _box_cells(out)
            assert len([b for b in boxes if abs(b[0] - 1.3) < 0.01]) >= 4


def test_regression_5_9_match_boxes_print_whole(tmp_path):
    """Unit 5 lesson 5.9 practice item 3: four 0.9 in boxes in the 1.7 in column beside a 5.4 in figure. The
    old clamp kept a 0.6 in label + 0.9 in box + 0.25 in spacer (1.75 in in 1.42 in), and Word cut the boxes'
    right border off."""
    u = _unit(tmp_path)
    l = _lesson(tmp_path, MATCH)
    issues = check_spec(u, l, {})
    assert not [i for i in issues if "fill row" in i]
    out = R.render_practice(u, l, False, R.Figures(u, {}), tmp_path / "p.docx")
    assert box_overflow(out, "t") == []
    text_w = 7.3 - 40 / 1440 - 5.4 - 0.15
    boxes = [b for b in _box_cells(out) if abs(b[0] - 0.9) < 0.01]
    assert len(boxes) == 4 and all(0.3 + right <= text_w + 0.01 for _, right in boxes)


def test_box_that_cannot_fit_is_an_error(tmp_path):
    u = _unit(tmp_path)
    l = _lesson(tmp_path, FOUR.format(w=6.0, box=1.3))
    errs = [i for i in check_spec(u, l, {}) if i.startswith("ERROR") and "fill row" in i]
    assert errs and "practice item 1" in errs[0] and "smaller fig_w" in errs[0] and "layout: stacked" in errs[0]
    l = _lesson(tmp_path, FOUR.format(w=4.0, box=3.5))   # fits only as a narrower box: WARN
    assert any(i.startswith("WARN") and "box_w 3.5" in i for i in check_spec(u, l, {}))


def test_box_overflow_flags_a_box_past_its_cell(tmp_path):
    h = db.Handout()
    t = h._table(1, 1, [2.0])
    cell = t.rows[0].cells[0]
    db.cell_margins(cell, 0, 0, 0, 0)
    inner = cell.add_table(rows=1, cols=1)
    db.table_borders(inner, sz=6, inside=False)
    db.set_widths(inner, [2.5])
    db.first_par(inner.rows[0].cells[0]).add_run("x")
    out = h.save(tmp_path / "o.docx")
    issues = box_overflow(out, "t")
    assert len(issues) == 1 and "0.50 in past the column" in issues[0]
