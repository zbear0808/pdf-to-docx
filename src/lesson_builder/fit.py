"""Render, export, and shrink workspace until each document fits its page budget."""
from __future__ import annotations

from pathlib import Path

from .export import docx_to_pdf
from .pagefill import overflow, page_report, pinned, slack_list, summary_line, uneven
from .render import Figures, render_lesson
from .spec import LessonSpec, UnitSpec

STEP = 0.88       # workspace multiplier per round
FLOOR = 0.6       # never shrink workspace below 60%
GROUP = {"handout": "handout", "key": "handout", "practice": "practice", "practice_key": "practice"}


def _reports(pdfs: dict, log=print) -> dict:
    out = {}
    for k in GROUP:
        if k in pdfs:
            try:
                out[k] = page_report(pdfs[k])
            except Exception as e:  # a report must never break a build
                out[k] = []
                log(f"  page-fill report failed for {pdfs[k].name}: {e}")
    return out


def _summary(lesson: LessonSpec, rep: dict, budget: dict, scale: dict, log):
    """Page-fill summary per document. Uneven fill and student/key page mismatches are issues now
    (cli._space_issues); only a last page left empty after a workspace shrink is logged here."""
    for k, r in rep.items():
        if not r:
            continue
        log(f"  {lesson.id} " + summary_line(k, r, budget[k]))
        if scale[GROUP[k]] < 1.0:
            for w in uneven(k, r, shrunk=True):
                if f" p{r[-1].page}:" in w:
                    log(f"  {lesson.id} {w}")


def build_lesson(unit: UnitSpec, lesson: LessonSpec, figs: Figures, fit: bool = True, log=print,
                 reports: dict | None = None):
    """Returns (docx_paths, pdf_paths, page_counts), all keyed like render.outputs(). If `reports` is a dict,
    it is filled with the final page-fill report per document (pagefill.PageFill lists)."""
    hp = lesson.max_pages or unit.budget.handout_pages
    budget = {"handout": hp, "key": hp, "practice": unit.budget.practice_pages,
              "practice_key": unit.budget.practice_pages}
    scale = {"handout": 1.0, "practice": 1.0}
    while True:
        grown = []
        docx = render_lesson(unit, lesson, figs, scale, grown)
        exported = docx_to_pdf(list(docx.values()), log=log)
        pdfs = {k: p for k, (p, _) in zip(docx, exported)}
        pages = {k: n for k, (_, n) in zip(docx, exported)}
        rep = _reports(pdfs, log)
        if reports is not None:
            reports.clear()
            reports.update(rep)
        over = {GROUP[k] for k in GROUP if k in pages and pages[k] > budget[k]}
        if not fit or not over:
            _summary(lesson, rep, budget, scale, log)
            _grown(lesson, grown, log)
            return docx, pdfs, pages
        for k in GROUP:
            if GROUP[k] in over and rep.get(k):
                msg = overflow(rep[k], budget[k])
                if msg:
                    log(f"  {lesson.id} {k} OVER: {msg}; slack {slack_list(rep[k])}")
                hint = pinned(rep[k], budget[k])
                if hint:
                    log(f"  {lesson.id} {k}: {hint}; shrinking only helps if the pages before it merge")
        shrunk = False
        for grp in over:
            if scale[grp] * STEP >= FLOOR:
                scale[grp] *= STEP
                shrunk = True
                log(f"  {lesson.id} {grp}: over {budget[grp]} pages, workspace x{scale[grp]:.2f}")
        if not shrunk:
            log(f"  {lesson.id}: still over budget at minimum workspace; cut content (lesson-style section 4)")
            _summary(lesson, rep, budget, scale, log)
            _grown(lesson, grown, log)
            return docx, pdfs, pages


def _grown(lesson: LessonSpec, grown: list, log):
    """Workspace the builder made taller so the key's answer fits: both copies get the taller space, so the key
    lines up with the student copy, but it can push items to the next page."""
    for where, field, was, used in grown:
        log(f"  {lesson.id} {where}: the key answer needs {used:.2f} in; {field} gives {was:.2f} in, so both "
            f"copies get {used:.2f} in (shorten the answer, or set {field} >= {used:.2f} to plan for it)")


def outputs_dir(unit: UnitSpec) -> Path:
    return unit.dir / "output"
