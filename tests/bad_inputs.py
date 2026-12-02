"""Bad-input corpus: documents a weaker model is likely to write, and what the tool should do with each.

A case is a folder in tests/fixtures/bad_inputs/ (see the README there):
    case.yaml   what the case simulates, where the tool should catch it, and what it does today
    doc.yaml    the document as the model wrote it (a lesson or an assessment)
    figure.py   optional figures/bad.py

The harness copies a case into a throwaway unit and runs the real CLI commands in process (`check`, `figs`,
`build`), or renders the DOCX directly (`render`). `build` uses a stub PDF exporter, so no Word, OnlyOffice or
LibreOffice is needed; PDF-level checks are not part of this corpus.

    uv run python tests/bad_inputs.py                          # table of every case and what the tool does today
    uv run python tests/bad_inputs.py --plan escape-lint
    uv run python tests/bad_inputs.py --case esc-01 --show     # the full output of one case
    uv run python tests/bad_inputs.py --case esc-01 --keep /tmp/esc01   # leave the unit there to poke at
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import re
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree as ET

import yaml

ROOT = Path(__file__).parent / "fixtures" / "bad_inputs"
STEM = "bad"   # every case is built as <unit>/assessments/bad.yaml (or lessons/bad.yaml) with figures/bad.py

PLANS = ("escape-lint", "math-dry-run", "build-gate", "bounds-presence", "shrink-surface", "control", "limit")
STAGES = ("check", "figs", "render", "build")
EXPECT_STAGES = STAGES + ("all",)   # all: check, figs (if there is a figure), render and build must all be clean
OUTCOMES = ("error", "warn", "clean", "blocked", "renders")
TODAY = ("gap", "ok", "limit")
DOC_TYPES = ("assessment", "lesson", "reference")
CASE_KEYS = {"title", "plan", "simulates", "observed", "doc_type", "stage", "today", "expect", "fix",
             "fix_figure", "setup"}
EXPECT_KEYS = {"stage", "outcome", "mention", "match", "max_lines", "contains", "forbids"}
ID = re.compile(r"^([a-z]+-\d{2})-[a-z0-9-]+$")
DEFAULT_STAGE = {"renders": "render", "blocked": "build"}


class CaseError(ValueError):
    pass


@dataclass
class Expect:
    outcome: str
    stage: str
    mention: list[str] = field(default_factory=list)   # all must appear in the same issue line (any case)
    match: str | None = None                            # a regex that line must also match
    max_lines: int | None = None                        # the whole command output stays this short
    contains: list[str] = field(default_factory=list)  # renders: text the DOCX must contain
    forbids: list[str] = field(default_factory=list)   # renders: text the DOCX must not contain


@dataclass
class Case:
    id: str
    dir: Path
    title: str
    plan: str
    today: str
    stage: str
    doc_type: str
    simulates: str
    observed: str
    alternatives: list[Expect]
    fix: list[tuple[str, str]]
    fix_figure: list[tuple[str, str]]
    sentinel: bool

    @property
    def short(self) -> str:
        return ID.match(self.id).group(1)

    @property
    def has_figure(self) -> bool:
        return (self.dir / "figure.py").is_file()

    @property
    def has_fix(self) -> bool:
        return bool(self.fix or self.fix_figure)


# ------------------------------------------------------------------ loading
def _list(v, where: str) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return v
    raise CaseError(f"{where}: expected a string or a list of strings")


def _expect(raw: dict, case_stage: str, where: str) -> Expect:
    if not isinstance(raw, dict):
        raise CaseError(f"{where}: expect must be a mapping")
    extra = set(raw) - EXPECT_KEYS
    if extra:
        raise CaseError(f"{where}: unknown expect keys {sorted(extra)}")
    outcome = raw.get("outcome")
    if outcome not in OUTCOMES:
        raise CaseError(f"{where}: outcome must be one of {OUTCOMES}, not {outcome!r}")
    stage = raw.get("stage") or DEFAULT_STAGE.get(outcome) or case_stage
    if stage not in EXPECT_STAGES:
        raise CaseError(f"{where}: stage must be one of {EXPECT_STAGES}, not {stage!r}")
    if stage == "all" and outcome != "clean":
        raise CaseError(f"{where}: stage all is only for outcome clean")
    if outcome == "renders" and stage != "render":
        raise CaseError(f"{where}: outcome renders runs at stage render")
    if outcome == "blocked" and stage != "build":
        raise CaseError(f"{where}: outcome blocked runs at stage build")
    if raw.get("match"):
        re.compile(raw["match"])
    return Expect(outcome, stage, _list(raw.get("mention"), where), raw.get("match"), raw.get("max_lines"),
                  _list(raw.get("contains"), where), _list(raw.get("forbids"), where))


def _pairs(raw, where: str) -> list[tuple[str, str]]:
    out = []
    for item in raw or []:
        if not isinstance(item, dict) or set(item) != {"old", "new"}:
            raise CaseError(f"{where}: each fix is a mapping with exactly the keys old and new")
        out.append((str(item["old"]), str(item["new"])))
    return out


def _load_case(d: Path) -> Case:
    where = d.name
    if not ID.match(d.name):
        raise CaseError(f"{where}: folder names look like esc-01-short-slug")
    for need in ("case.yaml", "doc.yaml"):
        if not (d / need).is_file():
            raise CaseError(f"{where}: missing {need}")
    try:
        raw = yaml.safe_load((d / "case.yaml").read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise CaseError(f"{where}: case.yaml is not valid YAML ({str(e).splitlines()[0]}; quote or fold the line)") from e
    extra = set(raw) - CASE_KEYS
    if extra:
        raise CaseError(f"{where}: unknown case.yaml keys {sorted(extra)}")
    for need in ("title", "plan", "today"):
        if not raw.get(need):
            raise CaseError(f"{where}: case.yaml needs {need}")
    if raw["plan"] not in PLANS:
        raise CaseError(f"{where}: plan must be one of {PLANS}, not {raw['plan']!r}")
    if raw["today"] not in TODAY:
        raise CaseError(f"{where}: today must be one of {TODAY}, not {raw['today']!r}")
    doc_type = raw.get("doc_type", "assessment")
    stage = raw.get("stage", "check")
    if doc_type not in DOC_TYPES or stage not in EXPECT_STAGES:
        raise CaseError(f"{where}: bad doc_type or stage")
    ex = raw.get("expect")
    if raw["today"] == "limit":
        alts = []
    elif ex is None:
        raise CaseError(f"{where}: case.yaml needs expect (only today: limit cases may omit it)")
    elif isinstance(ex, dict) and set(ex) == {"any_of"}:
        alts = [_expect(e, stage, where) for e in ex["any_of"]]
    else:
        alts = [_expect(ex, stage, where)]
    setup = raw.get("setup") or {}
    if set(setup) - {"sentinel"}:
        raise CaseError(f"{where}: unknown setup keys {sorted(set(setup) - {'sentinel'})}")
    case = Case(d.name, d, str(raw["title"]), raw["plan"], raw["today"], stage, doc_type,
                str(raw.get("simulates", "")).strip(), str(raw.get("observed", "")).strip(), alts,
                _pairs(raw.get("fix"), where), _pairs(raw.get("fix_figure"), where), bool(setup.get("sentinel")))
    if case.fix_figure and not case.has_figure:
        raise CaseError(f"{where}: fix_figure given but there is no figure.py")
    if any(a.stage == "figs" for a in alts) and not case.has_figure:
        raise CaseError(f"{where}: stage figs needs a figure.py")
    return case


def load_cases(root: Path = ROOT) -> list[Case]:
    cases, problems = [], []
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
        try:
            cases.append(_load_case(d))
        except CaseError as e:
            problems.append(str(e))
    ids = [c.id for c in cases]
    shorts = [c.short for c in cases]
    problems += [f"duplicate case id {s}" for s in sorted(set(shorts)) if shorts.count(s) > 1]
    if problems:
        raise CaseError("\n".join(problems))
    assert len(ids) == len(set(ids))
    return cases


def _replace_once(text: str, old: str, new: str) -> str | None:
    """Replace the first place `old` occurs. When `old` starts a line (or follows a list dash), the lines after the
    first are indented the same way in both `old` and `new`, so a fix is written as if it began at column 0."""
    first = old.split("\n", 1)[0]
    at = text.find(first)
    while at != -1:
        prefix = text[text.rfind("\n", 0, at) + 1:at]
        if re.fullmatch(r"[ \-]*", prefix):   # the match opens a line or a list item
            indent = prefix.replace("-", " ")
            old_i = old.replace("\n", "\n" + indent)
            if text.startswith(old_i, at):
                return text[:at] + new.replace("\n", "\n" + indent) + text[at + len(old_i):]
        if text.startswith(old, at):
            return text[:at] + new + text[at + len(old):]
        at = text.find(first, at + 1)
    return None


def apply_fix(text: str, pairs: list[tuple[str, str]], where: str) -> str:
    for old, new in pairs:
        out = _replace_once(text, old, new)
        if out is None:
            raise CaseError(f"{where}: fix text not found in the document: {old[:50]!r}")
        text = out
    return text


# ------------------------------------------------------------------ materializing a case as a unit
UNIT_YAML = """course: Geometry
unit: 9
unit_title: Bad inputs
period: Period 4
budget:
  minutes: 40
  handout_pages: 3
  practice_pages: 2
lessons: {lessons}
assessments: {assessments}
figures: figures.py
"""


def materialize(case: Case, dest: Path, variant: str = "bad") -> Path:
    """A unit holding only this case. variant "fixed" applies the case's fix to the document and figure."""
    dest = Path(dest)
    lesson = case.doc_type == "lesson"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "unit.yaml").write_text(
        UNIT_YAML.format(lessons="[bad.yaml]" if lesson else "[]", assessments="[]" if lesson else "[assessments/*.yaml]"),
        encoding="utf-8")
    folder = dest / ("lessons" if lesson else "assessments")
    folder.mkdir(exist_ok=True)
    doc = (case.dir / "doc.yaml").read_bytes()
    if variant == "fixed":
        doc = apply_fix(doc.decode("utf-8"), case.fix, case.id).encode("utf-8")
    (folder / f"{STEM}.yaml").write_bytes(doc)
    if case.has_figure:
        fig = (case.dir / "figure.py").read_bytes()
        if variant == "fixed":
            fig = apply_fix(fig.decode("utf-8"), case.fix_figure, case.id).encode("utf-8")
        (dest / "figures").mkdir(exist_ok=True)
        (dest / "figures" / f"{STEM}.py").write_bytes(fig)
    (dest / "output").mkdir(exist_ok=True)
    return dest


# ------------------------------------------------------------------ running
@dataclass
class Run:
    stage: str
    exit_code: int | None = None
    output: str = ""
    exception: BaseException | None = None   # anything that escaped: not typer.Exit / SystemExit
    before: dict = field(default_factory=dict)        # deliverables before the run (sentinels)
    deliverables: dict = field(default_factory=dict)  # deliverables after the run
    text: str = ""                                    # DOCX text (render stage)

    @property
    def lines(self) -> list[str]:
        return self.output.splitlines()

    @property
    def issues(self) -> list[str]:
        return [l for l in self.lines if l.startswith(("ERROR", "WARN"))]

    @property
    def errors(self) -> list[str]:
        return [l for l in self.lines if l.startswith("ERROR")]


def deliverables(unit_dir: Path) -> dict[str, str]:
    """Student, key and guide files under output/ (retained figure bundles don't count), with a short hash."""
    base = Path(unit_dir) / "output"
    out = {}
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(base)
        if p.is_file() and p.suffix in (".docx", ".pdf") and "figures" not in rel.parts:
            out[rel.as_posix()] = hashlib.sha1(p.read_bytes()).hexdigest()[:10]
    return out


def make_sentinels(unit_dir: Path) -> None:
    """Pretend an earlier good build left these files; a build that is blocked must not touch them."""
    from lesson_builder.render import outputs
    from lesson_builder.spec import load_lesson, load_unit
    unit = load_unit(unit_dir)
    path = next(iter(unit.doc_paths()))
    for p in outputs(unit, load_lesson(path)).values():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"SENTINEL: output of an earlier good build")
        p.with_suffix(".pdf").write_bytes(b"SENTINEL: output of an earlier good build")


def _invoke(*args) -> Run:
    from typer.testing import CliRunner

    from lesson_builder import cli
    r = CliRunner().invoke(cli.app, [str(a) for a in args])
    exc = None if r.exception is None or isinstance(r.exception, SystemExit) else r.exception
    return Run("", r.exit_code, r.output, exc)


def run_check(unit_dir: Path) -> Run:
    run = _invoke("check", unit_dir, "-l", STEM, "--no-outputs")
    run.stage = "check"
    return run


def run_figs(unit_dir: Path) -> Run:
    run = _invoke("figs", unit_dir, "-l", STEM)
    run.stage = "figs"
    return run


def _fake_export(paths, out_dir=None, log=None):
    """Stand-in for DOCX -> PDF: one page with a line of text per file."""
    import pymupdf
    out = []
    for p in paths:
        p = Path(p)
        pdf = (Path(out_dir) if out_dir else p.parent) / f"{p.stem}.pdf"
        doc = pymupdf.open()
        doc.new_page(width=612, height=792).insert_text((72, 72), "stub export")
        doc.save(str(pdf))
        doc.close()
        out.append((pdf, 1))
    return out


def run_build(unit_dir: Path, sentinel: bool = False) -> Run:
    """`build -l bad` with the stub exporter and without the PDF-level checks (they need real PDFs)."""
    from lesson_builder import cli
    if sentinel:
        make_sentinels(unit_dir)
    before = deliverables(unit_dir)
    # If build is reorganized and either name below moves, update this function: a failing fixed variant on a
    # build case is the sign.
    with contextlib.ExitStack() as stack:
        stack.enter_context(mock.patch("lesson_builder.fit.docx_to_pdf", _fake_export))
        if hasattr(cli, "_output_issues"):
            stack.enter_context(mock.patch("lesson_builder.cli._output_issues", return_value=[]))
        run = _invoke("build", unit_dir, "-l", STEM)
    run.stage, run.before, run.deliverables = "build", before, deliverables(unit_dir)
    return run


_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_M = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def docx_text(path: Path) -> str:
    """Text of a DOCX in reading order, math runs included, one line per paragraph."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    keep = (f"{{{_W}}}t", f"{{{_M}}}t")
    return "\n".join("".join(t.text or "" for t in p.iter() if t.tag in keep) for p in root.iter(f"{{{_W}}}p"))


def run_render(unit_dir: Path) -> Run:
    """Render the DOCX files (no PDF) and read their text back."""
    from lesson_builder import cli
    from lesson_builder.render import Figures, render_lesson
    from lesson_builder.spec import load_unit
    run = Run("render")
    try:
        unit = load_unit(unit_dir)
        lesson = unit.lesson_specs([STEM])[0]
        figs = cli._figures(unit, docs={lesson.stem})
        out = render_lesson(unit, lesson, Figures(unit, cli._figs_for(figs, lesson)))
        run.text = "\n".join(docx_text(p) for k, p in out.items() if k in ("handout", "key"))
        run.exit_code = 0
    except Exception as e:   # noqa: BLE001  the corpus is about what escapes
        run.exception, run.exit_code = e, 1
    return run


def run_stage(case: Case, stage: str, unit_dir: Path) -> Run:
    if stage == "check":
        return run_check(unit_dir)
    if stage == "figs":
        return run_figs(unit_dir)
    if stage == "render":
        return run_render(unit_dir)
    return run_build(unit_dir, sentinel=case.sentinel)


# ------------------------------------------------------------------ judging
def _mentions(line: str, exp: Expect) -> bool:
    low = line.lower()
    return all(m.lower() in low for m in exp.mention) and (not exp.match or re.search(exp.match, line) is not None)


def _first(e: BaseException) -> str:
    text = str(e).strip().splitlines()
    return f"{type(e).__name__}: {text[0][:90]}" if text else type(e).__name__


def evaluate(exp: Expect, run: Run) -> tuple[bool, str]:
    """Does this run meet the expectation? Returns (ok, why not)."""
    if run.exception is not None:
        return False, f"an exception escaped the tool ({_first(run.exception)})"
    if exp.outcome == "renders":
        miss = [s for s in exp.contains if s not in run.text]
        bad = [s for s in exp.forbids if s in run.text]
        if miss or bad:
            return False, "rendered text " + "; ".join(
                ([f"lacks {miss}"] if miss else []) + ([f"still has {bad}"] if bad else []))
        return True, ""
    if exp.outcome == "clean":
        if run.errors or run.exit_code not in (0, None):
            return False, f"expected no errors, got {run.errors[:2] or run.exit_code}"
        return True, ""
    kinds = ("ERROR",) if exp.outcome in ("error", "blocked") else ("ERROR", "WARN")
    hits = [l for l in run.issues if l.startswith(kinds) and _mentions(l, exp)]
    if exp.outcome == "blocked":
        if run.exit_code in (0, None):
            return False, "the build exited 0"
        if run.deliverables != run.before:
            new = sorted(set(run.deliverables) - set(run.before))
            changed = sorted(k for k in run.before if run.deliverables.get(k) != run.before[k])
            return False, f"deliverables written despite errors (new: {new}; replaced: {changed})"
        if (exp.mention or exp.match) and not hits:
            return False, f"blocked silently: no ERROR line mentioning {exp.mention or exp.match}"
        return True, ""
    if exp.outcome == "error" and run.exit_code in (0, None):
        return False, f"exit code {run.exit_code}; issues: {run.issues[:2] or 'none'}"
    if not hits:
        want = " + ".join(exp.mention + ([exp.match] if exp.match else [])) or "any"
        return False, f"no {'/'.join(kinds)} line mentioning [{want}]; got: {run.issues[:2] or 'no issues'}"
    if exp.max_lines and len(run.lines) > exp.max_lines:
        return False, f"{len(run.lines)} lines of output (the limit is {exp.max_lines})"
    return True, ""


def describe(run: Run, exp: Expect) -> str:
    """One phrase for what the tool does with this input today."""
    if run.exception is not None:
        return f"crashes: {_first(run.exception)}"
    if exp.outcome == "renders":
        return "renders" if not exp.contains or all(s in run.text for s in exp.contains) else "renders, glyph missing"
    if exp.stage == "build":
        new = len(set(run.deliverables) - set(run.before))
        changed = sum(1 for k in run.before if run.deliverables.get(k) != run.before[k])
        if run.deliverables == run.before:
            return f"blocked, exit {run.exit_code}"
        return f"published {new + changed} file(s), exit {run.exit_code}"
    if run.errors:
        return f"{len(run.errors)} ERROR, first: {run.errors[0][:70]}"
    if run.issues:
        return f"WARN only: {run.issues[0][:70]}"
    return "silent: 0 errors, 0 warnings"


def check_case(case: Case, workdir: Path) -> tuple[bool, str, "Run | None"]:
    """Run the bad document; pass if any alternative expectation holds."""
    unit = materialize(case, Path(workdir) / "bad")
    runs: dict[str, Run] = {}
    whys, last = [], None
    for exp in case.alternatives:
        if exp.stage == "all":
            stages = {"check", "render", "build"} | ({"figs"} if case.has_figure else set())
            glyph = Expect("renders", "render", contains=exp.contains, forbids=exp.forbids) \
                if exp.contains or exp.forbids else None
            problems = _stage_problems(case, unit, stages, glyph)
            if problems:
                whys.append("clean@all: " + "; ".join(problems))
                continue
            return True, "", None
        run = runs.get(exp.stage) or runs.setdefault(exp.stage, run_stage(case, exp.stage, unit))
        ok, why = evaluate(exp, run)
        if ok:
            return True, "", run
        whys.append(f"{exp.outcome}@{exp.stage}: {why}")
        last = run
    return False, " | OR | ".join(whys), last


def _stage_problems(case: Case, unit: Path, stages: set[str], glyph: Expect | None = None) -> list[str]:
    """Run each stage the case touches on a unit; a stage is a problem if it raises, reports an ERROR, exits non-zero
    (build: also if nothing is published), or (render) misses the expected text."""
    problems = []
    for stage in STAGES:
        if stage not in stages:
            continue
        run = run_stage(case, stage, unit)
        if run.exception is not None:
            problems.append(f"{stage}: {_first(run.exception)}")
        elif stage == "render":
            if glyph is not None:
                ok, why = evaluate(glyph, run)
                if not ok:
                    problems.append(f"render: {why}")
        elif stage == "build":
            if run.exit_code != 0 or not run.deliverables:
                problems.append(f"build: exit {run.exit_code}, {len(run.deliverables)} deliverables; {run.errors[:2]}")
        elif run.errors or run.exit_code != 0:
            problems.append(f"{stage}: {run.errors[:2] or run.exit_code}")
    return problems


def check_fixed(case: Case, workdir: Path) -> tuple[bool, str]:
    """The corrected document must pass every stage the case touches without an error."""
    unit = materialize(case, Path(workdir) / "fixed", variant="fixed")
    stages = {a.stage for a in case.alternatives} | {"check"}
    glyph = case.alternatives[0] if len(case.alternatives) == 1 and case.alternatives[0].outcome == "renders" else None
    problems = _stage_problems(case, unit, stages, glyph)
    return not problems, "; ".join(problems)


# ------------------------------------------------------------------ report
def status(case: Case, ok: bool) -> str:
    if case.today == "limit":
        return "limit"
    if case.today == "gap":
        return "gap" if not ok else "FIXED (set today: ok)"
    return "ok" if ok else "REGRESSED"


def report(cases: list[Case], show: bool = False, keep: Path | None = None) -> int:
    rows, bad = [], 0
    for c in cases:
        if c.today == "limit":
            rows.append((c, "limit", "(documented limit, not run)"))
            continue
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(keep) if keep else Path(tmp)
            ok, why, run = check_case(c, work)
            exp = c.alternatives[0]
            now = describe(run, exp) if run else ("clean at every stage" if ok else why[:90])
            if show:
                print(f"=== {c.id}  ({c.title})\n--- output ---\n{run.output if run else '(stage all: see verdict)'}")
                print(f"--- verdict: {'pass' if ok else 'FAIL'} {why}\n")
        st = status(c, ok)
        bad += st in ("REGRESSED",) or st.startswith("FIXED")
        rows.append((c, st, now))
    if show:
        return 1 if bad else 0
    w = max(len(c.id) for c, _, _ in rows)
    for plan in PLANS:
        mine = [r for r in rows if r[0].plan == plan]
        if not mine:
            continue
        gaps = [r for r in mine if r[1] == "gap"]
        head = f"\n## {plan}: {len(mine)} cases" + (f", {len(gaps)} gaps today" if gaps else "")
        print(head)
        for c, st, now in mine:
            print(f"{c.id:<{w}}  {c.stage:<6} {st:<22} {now}")
    total_gap = sum(1 for _, st, _ in rows if st == "gap")
    print(f"\n{len(rows)} cases, {total_gap} gaps today, "
          f"{sum(1 for _, st, _ in rows if st == 'ok')} already caught or clean, "
          f"{sum(1 for _, st, _ in rows if st == 'limit')} documented limits")
    if bad:
        print(f"{bad} case(s) disagree with their `today:` line: fix the case.yaml")
    return 1 if bad else 0


# ------------------------------------------------------------------ catalog (README table)
CATALOG_START, CATALOG_END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def catalog_markdown(cases: list[Case]) -> str:
    rows = ["| Case | Stage | Today | What it is |", "|---|---|---|---|"]
    for plan in PLANS:
        mine = [c for c in cases if c.plan == plan]
        if mine:
            rows.append(f"| **{plan}** | | | |")
        for c in mine:
            rows.append(f"| `{c.id}` | {c.alternatives[0].stage if c.alternatives else '-'} | {c.today} | "
                        f"{c.title.replace('|', '/')} |")
    return "\n".join(rows)


def readme_catalog_is_current(cases: list[Case], readme: Path = ROOT / "README.md") -> bool:
    text = readme.read_text(encoding="utf-8")
    a, b = text.find(CATALOG_START), text.find(CATALOG_END)
    return a != -1 and b > a and text[a + len(CATALOG_START):b].strip() == catalog_markdown(cases)


def update_readme(cases: list[Case], readme: Path = ROOT / "README.md") -> None:
    text = readme.read_text(encoding="utf-8")
    a, b = text.index(CATALOG_START), text.index(CATALOG_END)
    readme.write_text(f"{text[:a + len(CATALOG_START)]}\n{catalog_markdown(cases)}\n{text[b:]}", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--plan", choices=PLANS)
    ap.add_argument("--case", help="case id or prefix, e.g. esc-01")
    ap.add_argument("--show", action="store_true", help="print the full output of each selected case")
    ap.add_argument("--keep", type=Path, help="materialize the selected case here and leave it")
    ap.add_argument("--update-readme", action="store_true", help="rewrite the case table in the README")
    a = ap.parse_args(argv)
    cases = load_cases()
    if a.update_readme:
        update_readme(cases)
        print(f"updated {ROOT / 'README.md'}")
        return 0
    if a.plan:
        cases = [c for c in cases if c.plan == a.plan]
    if a.case:
        cases = [c for c in cases if c.id.startswith(a.case)]
    if not cases:
        print("no matching cases")
        return 2
    if a.keep:
        shutil.rmtree(a.keep, ignore_errors=True)
    return report(cases, show=a.show or bool(a.case), keep=a.keep)


if __name__ == "__main__":
    sys.exit(main())
