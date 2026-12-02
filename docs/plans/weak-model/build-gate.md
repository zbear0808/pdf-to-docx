# Plan: make `build` a gate

## Goal

`build` never publishes a document that has a blocking problem, never shows a traceback, and always ends with one verdict line. This plan also owns the pieces the other four plans use: the exception boundary, the code registry, the severity rule, the waiver field and the verdict line.

## Evidence

Corpus cases (all `stage: build`, all `gap` today): `gate-01` (spec errors, files still published), `gate-02` (unknown figure: traceback, none of the ERROR lines printed), `gate-03` (TODO left in), `gate-04` (money WARN published), `gate-05` (earlier good outputs must survive), `gate-06` (crash in the practice set leaves a new handout beside old practice files).

Verified on this checkout in a scratch unit:
- 4 spec ERRORs: `build` writes `e5b.docx`, `e5b.pdf`, `e5b Key.docx`, `e5b Key.pdf` and exits 1. `build --strict` skips them.
- Unknown figure: `FileNotFoundError` traceback from `render.py:35`. The ERROR lines that predicted it are never printed.
- A good build, then an edit whose answer text crashes only the key render: `g1.docx` was replaced (new hash), `g1 Key.docx` and both PDFs kept the old hashes. Half-new set, exit 1.
- A raw `scaffold --type lesson`: `check` says `0 errors, 24 warnings` (one `unfilled TODO` WARN per line), `build` exits 0 and writes 10 files.
- `--strict` appears in one skill line (`api_cheatsheet.md:14`). No skill says to use it.

## Current behavior (file:line)

- `cli.py:133-187` `build`: `issues` are printed only after the loop (`cli.py:183-186`). `--strict` only skips a document whose `check_spec` found errors (`cli.py:159-161`). `build_lesson` at `cli.py:162` has no try/except. Nothing in `cli.py` catches an exception. `main()` (`cli.py:355-359`) only fixes stdout encoding.
- `render.py:637-651` `render_lesson` writes handout, key, practice, practice key and guide one after another straight into `output/` (paths from `outputs()`, `render.py:616-634`).
- `fit.py:43-84` renders and exports every round into the same paths.
- `check.py:378-380` TODO is a WARN per line, and a trailing `# TODO` comment counts. `check.py:302-310` money is a WARN. `check.py:757-759` `summarize` counts by the `ERROR` prefix.
- `spec.py:354-377` `load_lesson` raises raw pydantic, YAML or `ValueError` (`numbering.py:107`). `status.py:70-75` already catches loader errors and prints the first line.
- The corpus harness patches `lesson_builder.fit.docx_to_pdf` and `lesson_builder.cli._output_issues` (`tests/bad_inputs.py:347-349`). Both names must stay.

## Design options

Gate:
1. Pre-render stop only (print spec issues first, stop on any ERROR). Flips gate-01 to gate-05 with no change to file layout. gate-06 and any future crash can still half-publish.
2. **Recommended:** option 1 as step 1, then render into `_temp/build/<stem>/` and publish only when every check passed (step 2). This is F2 from the hardening plan.
3. Build in a copy of the whole unit. Rejected: slow, and figure caches live in the unit.

Exception boundary:
1. Wrap `app()` in `main()`. Rejected: `CliRunner` and the corpus call `cli.app` directly and skip `main()`.
2. Subclass the click group. Rejected: Typer 0.27 vendors click as `typer._click`, so catching `click.ClickException` misses `typer.BadParameter` (checked). Needs private imports.
3. **Recommended:** a `@guarded` decorator under each `@app.command()`. Prototyped with `functools.wraps` and `CliRunner`: Typer still reads the signature, `typer.Exit` and `BadParameter` pass through, anything else becomes ERROR lines and exit 1, and the harness sees no escaped exception.

Waivers:
1. A comment such as `# lb-allow:` on the line. Needs a line number on every issue. Rejected.
2. **Recommended:** top-level `allow: {CODE: reason}` in the YAML. Visible, countable, needs no line mapping.
3. A `--allow CODE` flag. Rejected: leaves no trace in the file, and a weak model would use it freely.

## Changes

### Step 1: shared plumbing and the pre-render gate (S, about one day)

`src/lesson_builder/problems.py` (new):
```python
@dataclass(frozen=True)
class Code: name: str; severity: str; waivable: bool; summary: str; fix: str
CODES: dict[str, Code]                 # registry; a test fails if src/ uses a code that is not here
def line(code, loc, msg, severity="ERROR") -> str       # "ERROR LB-X bad item 3: msg"
def where(data: dict, path: str) -> str                  # "sections[0].items[2].parts[1].fill[0][0]" -> "item 3 part b. fill label"
def cap(issues, per_code=5) -> list[str]                 # 5 lines per code, then "... 35 more LB-X (lines 14, 15, ...)"
class SpecError(ValueError): lines: list[str]            # str(e) is the first line (status.py prints it)
def explain_exception(exc, ctx) -> list[str]             # dispatch below
def verdict(issues, waived=0) -> str                     # "RESULT: FAIL (2 blocking, 1 advisory)"
def apply_allow(lesson, issues) -> tuple[list, int]      # drops waived WARN, adds LB-ALLOW errors
```
`explain_exception` maps: `SpecError` to its lines; `yaml.YAMLError` to `yamlerr.friendly` (escape-lint creates it); `pydantic.ValidationError` to `spec_errors.friendly` (bounds plan; until then one line `ERROR LB-SPEC <doc> <first line>`); `MathError` (math plan) to `LB-MATH`; `FigureError` to `LB-FIG` with `figures/x.py:LINE`; lxml `XMLSyntaxError: invalid Char value` to `LB-ESC-CTRL` ("a control character reached the DOCX writer; run check"); `RuntimeError("DOCX -> PDF needs ...")` to `LB-ENGINE`; anything else to `ERROR LB-INTERNAL <Type>: <first line> (file.py:LINE)`. At most 3 lines. `e.__notes__` (below) supply the item name.

`cli.py`:
- `guarded` (about 15 lines) on all commands: new-unit, ingest, check, check-pdfs, build, figs, packet, retain, tidy, status, integrity, scaffold, brief, resolve, and the new `explain`, `release`. Global `--debug` and `LESSON_BUILDER_DEBUG=1` re-raise.
- `_finish(issues, waived)` replaces `_report` and the three copies of the summary: prints `N errors, M warnings`, then `RESULT: ...`, exits 1 on any ERROR. Exit 2 stays for usage errors.
- `build` order: load every document (a `SpecError` becomes issues, the others continue) -> figures (`_figures(..., issues=list)` collects `FigureError`s) -> `check_spec` per document, printed at once -> a document with any ERROR is BLOCKED and never rendered -> render, export, output checks for the rest -> packets only when every selected document published and `-l` is absent. `--strict` now means "advisories also fail the verdict" (used by `release`).
- `unit.lesson_specs(only, on_error=None)` in `spec.py`: today one bad file aborts every document.

`figures/core.py` (shared by the escape-lint and bounds plans, so it lands here): `class FigureError(ValueError)` with `file`, `line`, `figure`. `render_all` (`core.py:540-564`) and `load_module` (`core.py:467-494`) wrap the figure function and the module import: they find the innermost traceback frame in the figure file (`traceback.extract_tb`, or `SyntaxError.lineno`) and raise `FigureError("figures/bad.py:13 (figure bad_a): <first line>")` from the original. `_figures(unit, ..., issues=None)` collects them as `ERROR LB-FIG` lines and skips that file's figures (`check_spec` then gets `figures=None` for that document, its existing "not rendered" mode, so there is no cascade of "figure not registered"). The library API (`render_all` raising) is unchanged when `issues` is not passed.

`render.py`: `with _where(f"item {n}"):` around `_item`, `_cell_item`, `_draw`, `_proof`, the practice rows and `render_guide`. On an exception it calls `e.add_note("where: item 3 part b")` and re-raises (`add_note` exists, `requires-python >= 3.13`). This gives a crash an item name even when no lint saw it.

`check.py`:
- TODO: one `LB-TODO` ERROR per document, found with `yaml.scan` (`ScalarToken.value` has the word `TODO`; comments are never scalar tokens, so the scaffold's `# TODO` hints no longer count). Message: `ERROR LB-TODO bad: 2 TODO placeholders at lines 12, 13. Replace each one.`
- Money (`check.py:302-310`): severity ERROR, code `LB-TEXT-MONEY`. Wording and the `$5 cm$` split belong to the math plan.
- Voice WARNs get codes `LB-VOICE-WORD`, `LB-VOICE-DASH`, `LB-VOICE-EXCL` (new `voice.voice_coded`; `voice_issues` stays for its tests).
- `spec.LessonSpec.allow: dict[str, str] = {}` and `apply_allow` at the end of `check_spec`. Example, for the three Unit 3 tests:
  `allow: {LB-VOICE-EXCL: 'house directions wording'}`. A waived line is dropped and counted: `RESULT: PASS (0 blocking, 0 advisory, 1 waived)`. `allow: {LB-MATH-CMD: x}` gives `ERROR LB-ALLOW bad: LB-MATH-CMD is an error and cannot be waived`.

Example output (build, 3 errors):
```
bad: BLOCKED, 3 errors. Nothing was written to output/ (draft not rendered).
ERROR LB-TODO bad: 2 TODO placeholders at lines 12, 13. Replace each one.
ERROR bad item 1: figure 'missing_fig' is not a registered figure or a file under the unit folder
ERROR bad item 2: '___' blank; use fill/frame boxes
3 errors, 0 warnings
RESULT: FAIL (3 blocking, 0 advisory). Fix the ERROR lines, then run build again.
```

### Step 2: staged publish (M, about one day)

- `render.outputs(unit, lesson, root=None)` (root replaces `unit.dir / "output"`), and `render_lesson(..., root=None)`, `fit.build_lesson(..., root=None)`, `retain.figure_uses/retain/verify(..., root=None)`. All default to today's behavior, so `tests/test_lesson_render_schema.py` and the kitchen sink are unaffected. `_packets` keeps calling `out_paths(unit, l)` with no root (`tests/test_lesson_export.py:154` monkeypatches `outputs(unit, l)`).
- Per document: clear `_temp/build/<stem>/`, render, export, `_output_issues`, `retain` and `verify` all against `root=_temp/build/<stem>`. `docx_to_pdf(paths, out_dir=None)` already writes the PDF next to the DOCX (`export.py:162`), so the stub exporter in the harness works unchanged.
- `publish(stage, unit)` in new `src/lesson_builder/publish.py`: pre-flight (destination folder writable, no `PermissionError` on open, which is what a Word-held file gives), copy old files to `_temp/build/<stem>/_prev/`, then `os.replace` each file (DOCX, PDF, figure bundle folder). A failure restores from `_prev/` and reports `ERROR LB-PUBLISH output/X.docx is locked; close it in Word`. Order: figure bundle, PDFs, DOCX.
- A BLOCKED document keeps its staged draft and its PNG renders (`_temp/renders/current/<stem>/`) so an audit can still look at it. The message says where: `draft left in _temp/build/bad/`.
- `status` shows old outputs of a blocked document as stale (sources newer). That is the right signal.

### Step 3: `release`, quiet log, skills (M)

- `lesson-builder release UNIT [-l STEM]... [--set GLOB]... [--vs GLOB]...`: check, build (staged), `integrity` for each `set:` found in the documents (or `--set`), retain verify (done inside build), `tidy` as advisory, `status` (open Must fix lines are ERROR `LB-MUSTFIX`, stale outputs ERROR `LB-STALE`). Prints one line per step then the verdict. `--strict` is on.
- Quiet default log: `build` prints one line per document (`bad: handout 2p, key 2p, published`) and the issues. Page-fill, fit and slack lines print with `-v` or when a document is over budget (`OVER`, `still over budget`, `the key answer needs`). The full log goes to `_temp/build/<stem>/build.log`.
- `lesson-builder explain LB-X`: prints `Code.summary` and `Code.fix`. This is the minimal C2. Per-stem detail stays in the hardening plan.
- Skills: replace "0 errors" with "the last line is `RESULT: PASS`" in `brief.py:413` (`done["write"]`), `lesson-builder/SKILL.md` step 6, `orchestration.md` (step 3 row, Release step 1), `assessment-builder/SKILL.md` Release step 1, `handout-release-check/SKILL.md` "Run before release". Mention `release` in Release step 6.

Codes this plan owns: `LB-TODO`, `LB-INTERNAL`, `LB-ENGINE`, `LB-ALLOW`, `LB-PUBLISH`, `LB-MUSTFIX`, `LB-STALE`, `LB-VOICE-*`, and the severity of `LB-TEXT-MONEY`.

## Tests

New `tests/test_gate.py` (stub exporter copied from `tests/bad_inputs._fake_export`, no Word):
- a command that raises `ValueError` gives exit 1, one `ERROR LB-INTERNAL` line, no escaped exception; `typer.BadParameter` still exits 2; `--debug` re-raises.
- two documents, one with an error: the good one is published, the bad one is not, packets are skipped, exit 1.
- crash in `render_practice` (monkeypatch): every file under `output/` keeps its hash (gate-05 and gate-06 mechanism without the math plan).
- `publish` restores `_prev/` when one `os.replace` fails.
- `allow:` drops a WARN and counts it; an ERROR code in `allow:` is rejected; `RESULT` counts.
- every `LB-...` string found in `src/` is in `CODES`, and every entry has fix text.
- `release` on `tests/fixtures/kitchen_sink` ends in `RESULT: PASS`.

Edits to existing tests: `tests/test_lesson_checks.py::test_money_and_odd_dollars` asserts money as `WARN`; change to `ERROR`. Two Word-only assertions in `tests/test_kitchen_sink.py::test_full_build_with_packets` break: line 234 expects the last output line to start with `0 errors, 0 warnings` (it is now the line above `RESULT:`), and line 235 expects page-fill lines (now behind `-v`). They are skipped on macOS, so run them on the Windows machine before merging.

Corpus flips: gate-01, gate-02, gate-03, gate-04, gate-05 with step 1. **gate-06 cannot pass as written once math-01 passes.** Its document uses `\leq`, and math-01 requires `\leq` to render, so the build then succeeds and publishes (`blocked` fails with "the build exited 0"). Today the crash comes from the unsupported `\leq`. Recommended one-word corpus edit: use `\hspace{1cm}` in gate-06 (math-07 pins it as unsupported). With that edit gate-06 flips at step 1 through the dry run (`LB-MATH-CMD` names `\hspace` at check time, nothing is rendered), and the staged publish in step 2 makes it pass even without the dry run. Controls that guard it: ctl-01, ctl-02 and every fixed variant must still publish (`check_fixed` requires exit 0 and deliverables); ctl-11 to ctl-22 are now also `blocked` at build.

Verify on Units 2-3 (manual; the README command first makes the scratch copy `$S` of the source folders, and nothing under `units/` is touched):
```bash
uv run lesson-builder check "$S/unit-3-similarity" --no-outputs | tail -2          # expect: 0 errors, 15 warnings, then RESULT: PASS
uv run lesson-builder build "$S/unit-3-similarity" -l 3.1 --no-retain | tail -3    # expect RESULT: PASS; files appear only in the copy's output/
uv run lesson-builder build "$S/unit-2-congruent-triangles" -l 2.1 | tail -3       # expect BLOCKED by the old plan-table ERROR; nothing written
```

## Rollout and compatibility

- Output prefixes `ERROR` and `WARN ` are unchanged. Old lines gain no code. New and promoted lines carry one.
- `build` without errors behaves as before apart from the quiet log and the `_temp/build/` staging folder. Paths in `output/` and names do not change.
- Only the teacher's `Unit 3 Test A/B/Retake` directions WARN (`NO WORK = NO CREDIT!`) would want an `allow:`. They do not block, so adding it is optional.
- Orchestration docs that tell agents to read page-fill lines should say `build -v`.

## Risks

- Publishing across folders: `os.replace` is atomic per file, not for the set. The `_prev/` restore covers the gap. Windows file locks are the likely failure and get a clear message.
- A BLOCKED document hides its draft from `output/`. Mitigated by the staged draft path in the message and the renders.
- A weak model waives warnings to reach PASS. Mitigated: only WARN codes, a reason is required, and the verdict line counts waivers.
- `guarded` must not swallow `typer.Exit(1)` raised by commands. Covered by the first test.

## Effort and dependencies

Step 1 S, step 2 M, step 3 M. No dependency. The math, escape and bounds plans plug translators into `explain_exception`; until they land, step 1 prints a one-line fallback.

## Out of scope

C1 (fit loop stops when pinned), F1 (one Word session), F4/F5 (caching), D2 (incremental builds), C4 (build budgets by code), E-items. The staged folder does not need a lock file; two builds at once are still unsupported.

## Done when

- [ ] gate-01 to gate-05 pass and their markers are `today: ok`; gate-06 passes after its `\leq` is changed to a command that stays unsupported (see above).
- [ ] No command prints a Python traceback on any corpus case (`r.exception` is empty in the harness).
- [ ] A failed build leaves every file under `output/` byte-identical (test in `tests/test_gate.py`).
- [ ] `check`, `figs`, `build` and `release` end with `RESULT: PASS|FAIL (...)`; skills use it as "done when".
- [ ] README Units 2-3 command shows no new lines for `check`.
