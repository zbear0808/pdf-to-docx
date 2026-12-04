"""White-space checks. Three layers:

A. spec_space_issues (from check_spec, no Word): a figure printed under its text (layout: stacked, on a
   full-width item or a one-cell practice row) with lots of free width beside it, and short one-cell practice
   rows next to each other.
B. layout_issues (from the output checks): the builder writes each item's estimated placement to
   _temp/specs/<stem>/layout.json; a two-cell row whose shorter cell leaves a lot of height unused.
C. page_space_issues (from the output checks): page-fill of the built student PDFs.

An item with `layout_ok: "<reason>"` is skipped by A and B.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image

PAGE_W = 7.3          # text width (docbuilder.Handout)
SIDE_GAP = 0.15       # between a side figure and the text (docbuilder.problem)
INDENT = 0.3          # numbered item text indent
CELL_PAD_V = 0.125    # practice grid cell top + bottom margins (80 + 100 twips)
LINE = 1.22           # Calibri single line height, in em
DPI = 300             # figures and assets print at 300 dpi when no width is set

SIDE_WARN = 3.0       # in of free width beside a stacked figure: WARN
SIDE_ERROR = 4.0      # ... ERROR when the figure is also tall enough and the text fits beside it
MIN_FIG_H = 0.8       # in; a shorter figure next to text saves little
BESIDE_SLACK = 1.0    # the text "fits beside" when it is at most this much taller than the figure
SHORT_ROW = 1.5       # in; a one-cell practice row shorter than this next to another one-cell row: pair them
ROW_WARN = 1.5        # in left unused in the shorter cell of a two-cell row: WARN
ROW_ERROR = 2.5       # ... ERROR
PAGE_EMPTY = 2.5      # in empty at the bottom of a page that is not the last: WARN
LAST_USED = 0.25      # last page less than this fraction used: WARN (could merge)
PAGE_BODY = 10.0      # in of content height on a page (11 in less 0.5 in margins)
ONE_PAGE = 9.5        # practice: two pages whose content adds up to this or less should be one page


# ----------------------------------------------------------------------------- estimates
def _lines_h(lines, width: float, size: float) -> float:
    from .docbuilder import TALL_MATH, _measure_rich
    total = 0.0
    for t in lines:
        t = str(t)
        if not t.strip():
            continue
        n = max(1, math.ceil(_measure_rich(t, size) * 1.05 / max(width, 0.5)))
        total += n * size * (1.8 if TALL_MATH.search(t) else LINE) / 72 + 2 / 72
    return total


def _choices_h(choices, cols: int, width: float, size: float) -> float:
    if not choices:
        return 0.0
    if cols <= 1:
        return sum(_lines_h([c], width - 0.4, size) + 3 / 72 for c in choices)
    rows = [choices[i:i + cols] for i in range(0, len(choices), cols)]
    return sum(max(_lines_h([c], width / cols - 0.4, size) for c in r) + 3 / 72 for r in rows)


def text_h(it, width: float, size: float) -> float:
    """Prompt, steps and choices of an item at this text width."""
    from .render import _prompt_lines
    return _lines_h(_prompt_lines(it), width, size) + _choices_h(it.choices, it.choice_cols, width, size)


def body_h(it, width: float, size: float, scale: float = 1.0) -> tuple[float, float]:
    """(height, blank workspace) of what goes under the prompt: fill/frame rows, box, proof, table, columns,
    parts, and the answer workspace (grown to the key's answer, as docbuilder.answer does)."""
    from .docbuilder import answer_height
    from .render import _answer_lines, _rubric_lines, _work
    h = blank = 0.0
    if getattr(it, "choices", None) and not hasattr(it, "steps"):   # a part's choices
        h += _choices_h(it.choices, it.choice_cols, width, size)
    if it.fill:
        h += math.ceil(len(it.fill) / max(1, it.fill_cols or 1)) * 0.46
    if it.frame:
        h += len(it.frame) * 0.42
    if it.proof:
        h += (len(it.proof.rows) + 1) * max(it.proof.height, 0.38) + 0.2 * bool(it.proof.given or it.proof.prove)
    if getattr(it, "table", None):
        h += it.table.height + 0.35
    if getattr(it, "columns", None):
        h += it.columns.height + 0.3
    answer = _answer_lines(it) + _rubric_lines(it)
    if getattr(it, "box", None):
        b = max(it.box * scale, answer_height(answer, width - 0.15, 10))
        h, blank = h + b + 0.06, blank + b
        answer = []
    w = _work(it) * scale
    if answer or w:
        used = max(w, answer_height(answer, width, size - 0.5))
        h, blank = h + used, blank + w
    for p in getattr(it, "parts", []):
        h += _lines_h([f"{p.label} {p.prompt}"], width - 0.25, size)
        ph, pb = body_h(p, width, size, scale)
        h, blank = h + ph, blank + pb
    return h, blank


def image_size(path, width: float | None) -> tuple[float, float] | None:
    """Printed (width, height) in inches: `width`, else the PNG's own width at 300 dpi."""
    try:
        with Image.open(path) as im:
            w = width or im.width / DPI
            return w, w * im.height / im.width
    except (OSError, ValueError):
        return None


def figure_size(ref: str | None, width: float | None, figures: dict, unit_dir: Path | None):
    if not ref:
        return None
    r = figures.get(ref)
    if r and r.get("student"):
        return image_size(r["student"], width)
    if unit_dir and (unit_dir / ref).is_file():
        return image_size(unit_dir / ref, width)
    return None


@dataclass
class Placement:
    """One item as the builder lays it out (estimated; inches)."""
    doc: str                  # handout | practice
    label: str                # "practice item 5"
    block: int                # practice: grid block; handout: section index
    row: int
    col: int
    cols: int                 # cells in the row (1 = full width)
    col_w: float
    stacked: bool             # the figure prints under the text
    text_h: float
    fig_w: float
    fig_h: float
    body_h: float             # fill/frame/box/parts/answer workspace
    blank_h: float            # the part of body_h that is blank workspace (work, box)
    total_h: float
    free_beside: float        # width beside a stacked figure that nothing uses
    layout_ok: str | None = None
    drawing: bool = False     # the prompt asks students to draw or sketch (blank room may be the drawing space)


def measure(it, doc: str, label: str, block: int, row: int, col: int, cols: int, col_w: float, size: float,
            fig: tuple[float, float] | None, scale: float = 1.0) -> Placement:
    in_cell = doc == "practice" or col_w < PAGE_W - 0.01
    full = col_w >= PAGE_W - 0.01   # a full-width item or a one-cell practice row: `layout` decides
    stacked = bool(fig) and (it.layout == "stacked" if full else True)
    fw, fh = fig or (0.0, 0.0)
    ind = INDENT if it.n else 0.0
    tw = col_w - ind - (0 if stacked or not fig else fw + SIDE_GAP)
    t = text_h(it, tw, size)
    b, blank = body_h(it, tw, size, scale)
    if stacked:
        total = t + fh + 6 / 72 + b
    else:
        total = max(t + b, fh)
    if in_cell:
        total += CELL_PAD_V
    from .check import DRAW, _texts
    drawing = any(DRAW.search(str(x)) for p in [it] + list(it.parts) for x in _texts(p))
    return Placement(doc, label, block, row, col, cols, round(col_w, 3), stacked, round(t, 3), round(fw, 3),
                     round(fh, 3), round(b, 3), round(blank, 3), round(total, 3),
                     round(col_w - fw, 3) if stacked else 0.0, it.layout_ok, drawing)


# ----------------------------------------------------------------------------- A: spec level
def _label(it, practice: bool) -> str:
    return f"{'practice ' if practice else ''}item {it.n or '(unnumbered)'}"


def _stacked_issue(where: str, it, p: Placement, size: float, practice: bool) -> str | None:
    if p.free_beside < SIDE_WARN or not p.stacked:
        return None
    side_w = PAGE_W - p.fig_w - SIDE_GAP - (INDENT if it.n else 0)
    beside = text_h(it, side_w, size)
    fits = beside <= p.fig_h + BESIDE_SLACK
    error = p.free_beside >= SIDE_ERROR and p.fig_h >= MIN_FIG_H and fits
    fix = "use layout: side" + (" (or pair it with another item in a two-cell row)" if practice else "")
    return (f"{'ERROR' if error else 'WARN '} {where} {p.label}: figure ({p.fig_w:.1f} x {p.fig_h:.1f} in) prints "
            f"under the text with {p.free_beside:.1f} in free beside it"
            + (f"; the text ({beside:.1f} in tall at {side_w:.1f} in wide) fits beside it" if fits else "")
            + f". {fix.capitalize()}, or set layout_ok: \"<reason>\"")


def spec_space_issues(unit, lesson, figures: dict | None) -> list[str]:
    figures = figures or {}
    udir = unit.dir if unit is not None else None
    where = lesson.id
    out = []
    for si, s in enumerate(lesson.sections):
        if s.columns == 2:
            continue
        for k, it in enumerate(s.items):
            if it.layout != "stacked" or it.layout_ok or it.draw:
                continue
            fig = figure_size(it.figure, it.width, figures, udir)
            if not fig:
                continue
            p = measure(it, "handout", _label(it, False), si, k, 0, 1, PAGE_W, 11, fig)
            if msg := _stacked_issue(where, it, p, 11, False):
                out.append(msg)
    pr = lesson.practice
    if not pr:
        return out
    size = pr.font_size
    singles = {}
    for ri, row in enumerate(pr.rows):
        if len(row.cells) != 1:
            continue
        it = row.cells[0]
        fig = figure_size(it.figure, it.width, figures, udir)
        p = measure(it, "practice", _label(it, True), 0, ri, 0, 1, PAGE_W, size, fig)
        singles[ri] = (it, p)
        if fig and it.layout == "stacked" and not it.layout_ok and (msg := _stacked_issue(where, it, p, size, True)):
            out.append(msg)
    for ri, (it, p) in singles.items():
        nb = ri + 1
        if nb not in singles or pr.rows[nb].heading or pr.rows[nb].page_break_before:
            continue
        it2, p2 = singles[nb]
        if it.layout_ok or it2.layout_ok:
            continue
        if min(p.total_h, p2.total_h) < SHORT_ROW:
            out.append(f"WARN  {where} {p.label} and {p2.label.removeprefix('practice ')}: one-cell rows next to "
                       f"each other (about {p.total_h:.1f} and {p2.total_h:.1f} in tall, full width); pair them in "
                       f"one two-cell row, or set layout_ok: \"<reason>\"")
    return out


# ----------------------------------------------------------------------------- B: built layout
def layout_path(unit, lesson) -> Path:
    return unit.dir / "_temp" / "specs" / lesson.stem / "layout.json"


def write_layout(path: Path, placements: dict[str, list[Placement]]):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({k: [asdict(p) for p in v] for k, v in placements.items()}, indent=1,
                               ensure_ascii=False) + "\n", encoding="utf-8")


def layout_issues(path: Path, where: str) -> list[str]:
    """Two-cell rows: the shorter cell's unused height, when the taller cell's height is content (not its own
    blank workspace)."""
    if not Path(path).is_file():
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for doc, rows in data.items():
        groups: dict = {}
        for p in rows:
            if p.get("cols", 1) == 2:
                groups.setdefault((p["block"], p["row"]), []).append(p)
        for cells in groups.values():
            if len(cells) != 2 or any(c.get("layout_ok") for c in cells):
                continue
            short, tall = sorted(cells, key=lambda c: c["total_h"])
            left = tall["total_h"] - short["total_h"]
            if left < ROW_WARN or tall["blank_h"] >= left:
                continue
            draw = short.get("drawing")
            sev = "ERROR" if left >= ROW_ERROR and not draw else "WARN "
            label = short["label"] if short["label"].startswith(doc) else f"{doc} {short['label']}"
            fix = ("It asks for a drawing: set `work` to the room it needs" if draw else
                   "Give it more to do or more workspace, pair it with a taller item")
            out.append(f"{sev} {where} {label}: leaves about {left:.1f} in unused under it "
                       f"({short['total_h']:.1f} in next to {tall['label'].removeprefix('practice ')} at "
                       f"{tall['total_h']:.1f} in). {fix}, or set layout_ok: \"<reason>\"")
    return out


# ----------------------------------------------------------------------------- C: page fill
def break_items(lesson, doc: str) -> set[str]:
    """Numbers of the items an explicit page break follows (page_break_after, page_break_before on the next
    section or practice row, the QuickNotes page): the room under them is the author's choice."""
    out: set[str] = set()
    if doc == "practice":
        rows = lesson.practice.rows if lesson.practice else []
        for i, r in enumerate(rows):
            if i and r.page_break_before:
                out |= {c.n for c in rows[i - 1].cells if c.n}
        return out
    last = None
    for s in lesson.sections:
        if last and (s.page_break_before or (s.kind == "notes" and s.new_page)):
            out.add(last)
        for it in s.items:
            last = it.n or last
            if it.page_break_after and it.n:
                out.add(it.n)
    return out


def page_space_issues(where: str, name: str, report: list, practice: bool = False,
                      skip_pages: set[int] | None = None) -> list[str]:
    """report: pagefill.page_report of a student PDF. skip_pages: pages already reported as uneven."""
    if not report:
        return []
    out = []
    skip = skip_pages or set()
    for p in report[:-1]:
        if p.slack > PAGE_EMPTY and p.page not in skip:
            out.append(f"WARN  {where} {name} p{p.page}: {p.slack:.1f} in empty at the bottom of the page")
    used = [max(PAGE_BODY - p.slack, 0.0) for p in report]
    if practice and len(report) == 2 and sum(used) <= ONE_PAGE:
        out.append(f"ERROR {where} {name}: p1 uses {used[0]:.1f} in and p2 {used[1]:.1f} in "
                   f"({sum(used):.1f} in together); it should fit on one page")
    elif len(report) > 1 and used[-1] < LAST_USED * PAGE_BODY:
        out.append(f"WARN  {where} {name} p{report[-1].page}: last page is {used[-1] / PAGE_BODY:.0%} used; "
                   f"could merge onto p{report[-2].page} ({report[-2].slack:.1f} in free there)")
    return out
