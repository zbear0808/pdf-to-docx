"""lesson-builder CLI: new-unit, scaffold, brief, ingest, resolve, figs, build, check, check-pdfs, retain, integrity, tidy,
status, packet."""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path
from typing import List, Optional

import typer

from .spec import load_unit

app = typer.Typer(add_completion=False, help="Build lesson handouts, keys, practice sets, and packets from YAML.")
TEMPLATES = Path(__file__).resolve().parents[2] / "templates" / "unit"


def _out(msg: str):
    sys.stdout.write(msg + "\n")


def _figures(unit, force=False, docs=None, tolerant=False, issues: Optional[list] = None) -> dict:
    """Shared figures.py plus figures/<doc stem>.py per document. Returns {doc stem or "": rendered}.
    tolerant=True: a figure file that fails to load (another agent mid-edit) is skipped with a note, not fatal.
    issues=[...]: a figure file that fails to load or draw adds one ERROR line naming the file, line and figure,
    and its entry is None (see _figs_for); without it the FigureError is raised."""
    from .figures import render_all
    from .figures.core import FigureError

    def run(src, dest, key):
        try:
            out[key] = render_all(src, dest, force=force)
        except Exception as e:
            if tolerant:
                _out(f"WARN  {src.name} did not load ({type(e).__name__}: {e}); its labels are skipped")
                out[key] = {}
            elif issues is not None:
                msg = str(e) if isinstance(e, FigureError) else f"{src.name}: {type(e).__name__}: {e}"
                issues.append(f"ERROR {msg.splitlines()[0] if msg else type(e).__name__}")
                out[key] = None
            else:
                raise

    out: dict = {"": {}}
    tmp = unit.dir / "_temp" / "figures"
    shared = unit.dir / (unit.figures or "figures.py")
    if shared.is_file():
        run(shared, tmp, "")
    folder = unit.dir / "figures"
    if folder.is_dir():
        for p in sorted(folder.glob("*.py")):
            if p.stem.startswith("_"):  # shared helpers for this unit's figure files, not a document
                continue
            if docs is None or p.stem in docs:
                run(p, tmp / p.stem, p.stem)
    return out


def _figs_for(figs: dict, lesson) -> Optional[dict]:
    """The figures a document can use, or None when its figure file (or the shared one) failed to load."""
    if figs.get("", {}) is None or figs.get(lesson.stem, {}) is None:
        return None
    return {**figs.get("", {}), **figs.get(lesson.stem, {})}


def _lessons(unit, only: Optional[List[str]]):
    return unit.lesson_specs(only)


@app.command("new-unit")
def new_unit(dest: Path, course: str = typer.Option(...), unit: str = typer.Option(...),
             title: str = typer.Option(...), period: str = ""):
    """Start a unit folder from templates/unit."""
    if dest.exists() and any(dest.iterdir()):
        raise typer.BadParameter(f"{dest} already exists and is not empty")
    shutil.copytree(TEMPLATES, dest, dirs_exist_ok=True)
    y = dest / "unit.yaml"
    y.write_text(y.read_text(encoding="utf-8").format(course=course, unit=unit, title=title, period=period),
                 encoding="utf-8")
    for d in ("input", "output", "assets", "_temp"):
        (dest / d).mkdir(exist_ok=True)
    _out(f"created {dest}. Put sources in input/, then: lesson-builder ingest {dest / 'input'} -o {dest / '_temp/ingest'}")


@app.command()
def ingest(sources: List[Path], out: Path = typer.Option(..., "-o"), render: bool = True):
    """Source DOCX/PDF -> Markdown (math kept), images, and page renders."""
    from .ingest import ingest as run
    files = [f for s in sources for f in (sorted(s.glob("*.docx")) + sorted(s.glob("*.pdf")) if s.is_dir() else [s])]
    for md in run(files, out, render=render):
        _out(f"wrote {md}")


def _pairs(unit, l):
    hp = l.max_pages or unit.budget.handout_pages
    return [("handout", "key", hp), ("practice", "practice_key", unit.budget.practice_pages)]


def _output_issues(unit, l, figs: dict, pdfs: dict) -> list[str]:
    """Output checks for each student/key pair that exists, with the document's actual-size figures, and the
    key's answers checked for text Word cut off."""
    from .check import actual_figures, box_overflow, check_outputs, clipped_answers, no_answer_labels
    actual = actual_figures(l, figs)
    skip = no_answer_labels(l)
    out = []
    for a, b, n in _pairs(unit, l):
        if a in pdfs and b in pdfs and pdfs[a].exists() and pdfs[b].exists():
            out += check_outputs(pdfs[a], pdfs[b], n, actual=actual[a], no_answer=skip[a])
            out += clipped_answers(l, pdfs[b], a, Path(pdfs[a]).stem)
            if Path(pdfs[a]).with_suffix(".docx").exists():
                out += box_overflow(Path(pdfs[a]).with_suffix(".docx"), Path(pdfs[a]).stem)
            out += _space_issues(l, a, b, pdfs)
    from .space import layout_issues, layout_path
    if unit.dir:
        out += layout_issues(layout_path(unit, l), l.id)
    return out


def _space_issues(l, a: str, b: str, pdfs: dict) -> list[str]:
    """Page fill of a student copy (space.page_space_issues), uneven fill, and items on different pages in the
    key than on the student copy."""
    from .pagefill import mismatch, page_report, uneven
    from .space import break_items, page_space_issues
    try:
        rs, rk = page_report(pdfs[a]), page_report(pdfs[b])
    except Exception as e:  # a report must never break a check
        return [f"WARN  {l.id} {a}: page-fill report failed ({e})"]
    out = [w.replace("WARN ", f"WARN  {l.id} ", 1) for w in uneven(a, rs)]
    skip = {int(m.group(1)) for w in out if (m := re.search(r" p(\d+): ", w))}
    breaks = break_items(l, a)
    skip |= {p.page for p in rs if p.items and p.items[-1] in breaks}
    out += page_space_issues(l.id, a, rs, practice=a == "practice", skip_pages=skip)
    m = mismatch(b, rs, rk)
    if m:
        out.append(m.replace("WARN ", f"WARN  {l.id} ", 1))
    return out


@app.command()
def check(unit_dir: Path, lesson: Optional[List[str]] = typer.Option(None, "--lesson", "-l"),
          outputs: bool = typer.Option(True, help="also check rendered PDFs in output/"),
          spec_only: bool = typer.Option(False, "--spec-only",
                                         help="spec checks only (same as --no-outputs): no PDFs are read")):
    """Spec checks (answers, blanks, refs, minutes, points, key figures, answer cues, white space beside
    stacked figures) and output checks (pages, key answers, student/key label positions, actual-size figure
    widths, page fill, two-cell row balance)."""
    outputs = outputs and not spec_only
    from .check import check_spec, summarize
    from .render import outputs as out_paths
    unit = load_unit(unit_dir)
    specs = _lessons(unit, lesson)
    issues = []
    figs = _figures(unit, docs={l.stem for l in specs}, issues=issues)
    for l in specs:
        lf = _figs_for(figs, l)
        issues += check_spec(unit, l, lf)
        if outputs and lf is not None:
            issues += _output_issues(unit, l, lf, {k: v.with_suffix(".pdf") for k, v in out_paths(unit, l).items()})
    for i in issues:
        _out(i)
    e, w = summarize(issues)
    _out(f"{e} errors, {w} warnings")
    raise typer.Exit(1 if e else 0)


@app.command("check-pdfs")
def check_pdfs(student: Path, key: Path, max_pages: int = 3):
    """Output checks for any student/key PDF pair (also for documents not built from YAML)."""
    from .check import check_outputs, summarize
    issues = check_outputs(student, key, max_pages)
    for i in issues:
        _out(i)
    e, w = summarize(issues)
    _out(f"{e} errors, {w} warnings")
    raise typer.Exit(1 if e else 0)


@app.command()
def build(unit_dir: Path, lesson: Optional[List[str]] = typer.Option(None, "--lesson", "-l",
                                                                     help="file stem or id; repeatable"),
          fit: bool = True, strict: bool = False, packets: bool = True, force_figures: bool = False,
          retain: bool = typer.Option(True, help="copy used figures to output/figures/<stem>/ with a README")):
    """Figures -> DOCX -> PDF (fit to page budget) -> renders, diff, checks, figure bundle, packets."""
    from .check import check_spec, summarize
    from .diff import diff_renders, snapshot
    from .export import pdf_engine, pdf_to_pngs
    from .fit import build_lesson
    from .render import Figures
    from .retain import retain as retain_figs
    unit = load_unit(unit_dir)
    specs = _lessons(unit, lesson)
    if lesson and not specs:
        raise typer.BadParameter(f"no document matches {lesson}")
    figs_issues: list = []
    figs = _figures(unit, force_figures, docs={l.stem for l in specs}, issues=figs_issues)
    engine = pdf_engine()
    _out(f"PDF engine: {engine or 'none found'}" + ("" if engine in ("word", None) else
         " (not Word: line positions and wrapping can differ from Word's PDFs by a few pt)"))
    issues = figs_issues
    tmp = unit.dir / "_temp"
    for l in specs:
        lf = _figs_for(figs, l)
        spec_issues = check_spec(unit, l, lf)
        issues += spec_issues
        if lf is None:
            _out(f"{l.id}: not built, its figure file has errors (fix them, then run `figs`)")
            continue
        if strict and summarize(spec_issues)[0]:
            _out(f"{l.id}: spec errors, not built (--strict)")
            continue
        docx, pdfs, pages = build_lesson(unit, l, Figures(unit, lf), fit=fit, log=_out)
        _out(f"{l.id}: " + ", ".join(f"{k} {n}p" for k, n in pages.items()))
        issues += _output_issues(unit, l, lf, pdfs)
        if retain:
            from .retain import verify
            res = retain_figs(unit, l, lf)
            issues += res.errors
            if res.rows:
                issues += verify(unit, l, res.out_dir)
                _out(f"   figures retained: {res.out_dir} ({len(res.files)} files)")
        cur = tmp / "renders" / "current" / l.stem
        if cur.exists():
            shutil.rmtree(cur)
        for p in pdfs.values():
            pdf_to_pngs(p, cur)
        prev = tmp / "renders" / "previous" / l.stem
        changed = diff_renders(cur, prev, tmp / "renders" / "diff" / l.stem) if prev.exists() else ["(first build)"]
        snapshot(cur, prev)
        _out(f"   pages to review ({cur}): {', '.join(changed) if changed else 'none changed'}")
    if packets and unit.packets and not lesson:
        _packets(unit)
    for i in issues:
        _out(i)
    e, w = summarize(issues)
    _out(f"{e} errors, {w} warnings. Renders: {tmp / 'renders' / 'current'}")
    raise typer.Exit(1 if e else 0)


def _packet_groups(outs: list[dict], kinds: tuple, order: str = "by-lesson") -> list[list[Path]]:
    """Packet groups (each starts on a front page). by-lesson: each lesson's documents together (handout +
    practice). lessons-first: every lesson's first kind (handouts), then every lesson's next kind (practice)."""
    if order == "lessons-first":
        return [[o[k]] for k in kinds for o in outs if k in o]
    return [[o[k] for k in kinds if k in o] for o in outs]


def _packets(unit, only: Optional[List[str]] = None, order: str = "by-lesson", name: Optional[str] = None):
    """Duplex packets of the lessons (handout + practice; key + practice key). Assessments stay separate.
    `only` picks lessons (file stem or id) in that order; `name` replaces the "<course> Unit <n>" file prefix.
    The DOCX packets need Microsoft Word; without it only the PDF packets are built."""
    from .export import word_available
    from .packet import docx_packet, pdf_packet
    from .render import outputs as out_paths
    out = unit.dir / "output"
    name = name or f"{unit.course} Unit {unit.unit}"
    lessons = [l for l in unit.lesson_specs() if l.doc_type == "lesson"]
    if only:
        by_key = {k: l for l in lessons for k in (l.path.stem if l.path else None, str(l.id)) if k}
        unknown = [k for k in only if k not in by_key]
        if unknown:
            _out(f"packet: no lesson {', '.join(unknown)} in {unit.dir}")
            raise typer.Exit(1)
        lessons = [by_key[k] for k in only]
    if not lessons:
        return
    word = word_available()
    if not word:
        _out("DOCX packets skipped: merging DOCX files needs Microsoft Word. Building the PDF packets only.")
    for label, kinds in (("Student Packet", ("handout", "practice")), ("Key Packet", ("key", "practice_key"))):
        groups = _packet_groups([out_paths(unit, l) for l in lessons], kinds, order)
        missing = [p for g in groups for p in g if not p.with_suffix(".pdf").exists()]
        if missing:
            _out(f"{label}: skipped, not built yet: {', '.join(p.stem for p in missing)}")
            continue
        n, starts = pdf_packet([[p.with_suffix(".pdf") for p in g] for g in groups], out / f"{name} {label}.pdf")
        docx = out / f"{name} {label}.docx"
        if word:
            m = docx_packet(groups, docx)
            _out(f"{name} {label}: PDF {n}p (lessons start {starts}), DOCX {m}p")
        else:
            old = f"; {docx.name} is from an older build" if docx.exists() else ""
            _out(f"{name} {label}: PDF {n}p (lessons start {starts}), DOCX skipped{old}")


@app.command()
def figs(unit_dir: Path, lesson: Optional[List[str]] = typer.Option(None, "--lesson", "-l"),
         sheet: bool = typer.Option(True, help="write a contact sheet per document"), force: bool = False):
    """Figures only (seconds): render, lint labels, check printed text size, write contact sheets.
    Loop on this until it is clean, then run `build`."""
    from .check import check_figures, placed_widths, summarize
    from .figures.sheet import contact_sheet
    unit = load_unit(unit_dir)
    specs = _lessons(unit, lesson)
    issues = []
    rendered = _figures(unit, force, docs={l.stem for l in specs}, issues=issues)
    for l in specs:
        lf = _figs_for(rendered, l)
        if lf is None:
            continue
        own = rendered.get(l.stem, {})
        issues += check_figures(l, lf)
        if sheet and own:
            # only explicit fig_w / fig: a figure at its drawn width prints each image (a wider union key
            # too) at its own width, as the builder places it
            widths = {n: max(w for _, w, _ in uses) for n, uses in placed_widths(l, lf, explicit=True).items()
                      if n in own}
            out = contact_sheet(own, unit.dir / "_temp" / "figures" / f"{l.stem}_sheet.png", widths)
            _out(f"{l.id}: {len(own)} figures -> {out}")
    for i in issues:
        _out(i)
    e, w = summarize(issues)
    _out(f"{e} errors, {w} warnings")
    raise typer.Exit(1 if e else 0)


@app.command()
def packet(unit_dir: Path, lesson: Optional[List[str]] = typer.Option(None, "--lesson", "-l",
                                                                         help="lessons to include, in this order"),
           order: str = typer.Option("by-lesson", help="by-lesson (handout, practice per lesson) or lessons-first "
                                                       "(all handouts, then all practice)"),
           name: Optional[str] = typer.Option(None, help="file name prefix (default '<course> Unit <n>')")):
    """Rebuild the duplex student and key packets from existing outputs (each document starts on a front page).
    With -l, packets of just those lessons, e.g. `packet <unit> -l 2.8 -l 2.9 --order lessons-first
    --name "Lessons 2.8-2.9"`."""
    if order not in ("by-lesson", "lessons-first"):
        _out("--order must be by-lesson or lessons-first")
        raise typer.Exit(1)
    _packets(load_unit(unit_dir), only=lesson, order=order, name=name)


def _report(issues: list[str]):
    from .check import summarize
    for i in issues:
        _out(i)
    e, w = summarize(issues)
    _out(f"{e} errors, {w} warnings")
    raise typer.Exit(1 if e else 0)


@app.command()
def retain(unit_dir: Path, lesson: Optional[List[str]] = typer.Option(None, "--lesson", "-l"),
           verify_only: bool = typer.Option(False, "--verify-only", help="compare the bundle to the built DOCX")):
    """Copy each document's figures to output/figures/<stem>/ with a README (figure -> source function)."""
    from .retain import retain as run, verify
    unit = load_unit(unit_dir)
    specs = _lessons(unit, lesson)
    figs = None if verify_only else _figures(unit, docs={l.stem for l in specs})
    issues = []
    for l in specs:
        if not verify_only:
            res = run(unit, l, _figs_for(figs, l))
            issues += res.errors
            if not res.rows:
                continue
            _out(f"{l.id}: {len(res.rows)} uses, {len(res.files)} files -> {res.out_dir}"
                 + (f" ({len(res.removed)} stale removed)" if res.removed else ""))
        issues += verify(unit, l)
    _report(issues)


@app.command()
def tidy(unit_dir: Path, apply: bool = typer.Option(False, "--apply", help="delete temp files, caches, stale diffs")):
    """List litter: Word temp files, caches, stale diffs, orphan assets and figures, redundant `work:` lines."""
    from .tidy import apply as run, find_litter, summary
    unit = load_unit(unit_dir)
    found = find_litter(unit)
    for f in found:
        _out(str(f))
    if apply:
        _out(f"deleted {len(run(found))} paths")
    _out(summary(found))


@app.command()
def status(unit_dir: Path, checks: bool = typer.Option(False, "--checks", help="also count spec errors/warnings")):
    """One row per document: handoff files, open Must fix lines, GAP lines, outputs, retained figures."""
    from .status import format_table, unit_status
    _out(format_table(unit_status(load_unit(unit_dir), with_checks=checks)))


@app.command()
def integrity(unit_dir: Path, set_: List[str] = typer.Option(..., "--set", help="stem globs of the forms"),
              vs: Optional[List[str]] = typer.Option(None, "--vs", help="review/notes docs that must not reuse")):
    """Exam integrity across forms (letters, numbers, keys) and between a test and its review/notes."""
    from .integrity import check_set
    unit = load_unit(unit_dir)
    figs = _figures(unit, tolerant=True)
    rendered = {l.stem: _figs_for(figs, l) for l in unit.lesson_specs()}
    _report(check_set(unit, list(set_), list(vs or []), rendered=rendered))


@app.command()
def scaffold(unit_dir: Path, stem: str, type_: str = typer.Option("lesson", "--type",
                                                                 help="lesson | assessment | reference"),
             forms: Optional[str] = typer.Option(None, help="comma list, e.g. A,B,Retake"),
             title: Optional[str] = None, force: bool = False):
    """Skeleton YAML, figures/<stem>.py, and _temp/specs/<stem>/ handoff files for a new document."""
    from .scaffold import scaffold as run
    fl = [f.strip() for f in forms.split(",")] if forms else None
    for p in run(unit_dir, stem, doc_type=type_, forms=fl, title=title, force=force, log=_out):
        _out(f"wrote {p}")


@app.command()
def brief(unit_dir: Path, stem: str, step: str = typer.Option("plan", help="plan | figures | write | audit")):
    """One-file brief for a step subagent: inputs, files it owns, schema subset, examples, done condition."""
    from .brief import brief as run
    _out(f"wrote {run(unit_dir, stem, step=step)}")


@app.command("resolve")
def resolve(unit_dir: Path, lesson: Optional[List[str]] = typer.Option(None, "--lesson", "-l")):
    """Write resolved text and exact model facts to _temp/specs/<stem>/resolved.json (no figures or Word)."""
    import json

    from .resolve import resolved_document
    unit = load_unit(unit_dir)
    specs = _lessons(unit, lesson)
    if lesson and not specs:
        raise typer.BadParameter(f"no document matches {lesson}")
    for l in specs:
        out = unit.dir / "_temp" / "specs" / l.stem / "resolved.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(resolved_document(l), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _out(f"resolved {l.id}: {out}")


def main():
    for s in (sys.stdout, sys.stderr):   # redirected output on Windows is cp1252; figure labels use primes
        if hasattr(s, "reconfigure") and (s.encoding or "").lower().replace("-", "") != "utf8":
            s.reconfigure(encoding="utf-8", errors="replace")
    app()
