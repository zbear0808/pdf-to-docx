# Plan: shrink the authoring surface

## Goal

Make the model type less, so there is less to get wrong. Known-good patterns per item type, a scaffold that starts from them, labels and values derived from data instead of typed, a command that fixes quoting, a command that says what to do next, and a short fast-path skill. The lints in the other plans stay as the safety net.

## Evidence

Corpus: `shr-01` (a typed answer contradicts the item's `model:`). `lim-01` to `lim-03` are the documented limits: a wrong key, two correct choices, answers under the wrong prompts. They shrink only where an answer is computed from data.

Verified on this checkout:
- Reading load for the Write step of an assessment, from file word counts: `lesson-builder/SKILL.md` 888, `api_cheatsheet.md` 3,119, `authentic-writer` 983, `item-rules.md` 1,640, `handout-release-check` 778, `mll-literacy-scaffolding` 861 (Period 4), `assessment-builder/SKILL.md` 2,071: about 10,300 words. The generated brief adds 1,867 words (assessment) or 2,348 (lesson).
- `templates/` has only `unit/`. There is no `templates/patterns/`, no `pattern`, `fmt` or `next` command (`cli.py` command list). `brief.examples_md` (`brief.py:285-295`) pastes the first section of each kind from two generic examples.
- `scaffold.py:94-121`: the assessment skeleton has two constructed-response items and no multiple choice, fill, frame or parts; the lesson skeleton has one item per section (`scaffold.py:51-91`). Every open spot says `TODO`.
- One problem family exists: `scaled_rectangles` (`problem_models.py:32-109`). `resolve.py:1-4` says in its docstring "value lookup, not an expression language".
- `Figure.side_label(a, b, text, center, ...)` and `angle_label(v, p1, p2, text, ...)` require the number as typed text (`figures/core.py:262-279`).
- Windows leftovers: `brief.py:368` ("Windows pwsh"), `brief.py:28` ("PowerShell replace"), `orchestration.md:58` (`C:\Users\zubair\Documents\GitHub\pdf-to-docx, Windows pwsh`), `api_cheatsheet.md:189`. `AGENTS.md` (90 lines) never mentions lesson-builder.
- Prototype for the typed-literal rule on the 4 pilot documents of `tests/fixtures/shared_data_pilot` (each has a `scaled_rectangles` item): every number typed in a `fill` or `answer` cell equals one of the model's facts, so the rule fires 0 times there and once on shr-01.

## Design options

- Patterns: (A) today's two generic examples; (B, recommended) one small snippet per item type, with a header the tools read and a test that checks every pattern; (C) generate YAML from a Python DSL. C adds a second language to learn.
- Computed values: (A) a general expression evaluator (`answer_expr` or `{calc:...}`, B3 in the hardening plan). Not now: it reverses the choice in `resolve.py`, the model still has to write the expression correctly, and a safe evaluator needs its own review. (B, recommended) more `model:` families plus labels computed from coordinates. (C) later: values read from the figure sidecar (B2).
- Quoting: (A) lints only. (B, recommended) lints plus `fmt`, which repairs exactly what the escape lint flagged and nothing else.
- Instruction load: (A) shorten the long skills. (B, recommended) add one generated fast-path skill for weak models and leave the long ones for strong models.

## Changes

### 1. Pattern library (M; first slice S)

`templates/patterns/<name>.yaml`: a header the tools parse, then a YAML list of items to paste into `items:`.
```yaml
# PATTERN: mc
# use: one multiple-choice item with a key, distractors and an answer line
# doc: assessment, lesson
# requires: choices, key, answer
# forbids: draw, table
- points: 2
  type: sr
  prompt: 'Which value is the largest?'      # SAMPLE
  choices: ['3', '7', '5', '4']              # SAMPLE
  key: B
  answer: 'Seven is the largest.'            # SAMPLE
  distractors: {A: 'chose the first value'}  # SAMPLE
```
First set, about 14, each at most 25 lines: `mc`, `mc-select-all`, `mc-fractions`, `fill-one`, `fill-columns`, `frame-explain` (MLL sentence frame), `parts-rubric` (3-level rubric), `figure-item` (figure plus `fig: medium`), `draw-key`, `table-arrow`, `proof-blanks`, `practice-row` (two cells, `selected: auto`), `quicknotes`, `forms-ab-retake`. Period 5 and 6 add `stats-data-figure` and `code-trace` (fenced code plus multiple choice). Figure patterns live in `templates/patterns/figures/<name>.py` (`figure-triangle`, `figure-answer-layer`, `figure-dilation`): raw strings only, `P(0, 0)`, `layer="answer"`, `return f`.

`src/lesson_builder/patterns.py`: `Pattern(name, use, doc, requires, forbids, items_text)`, `load_all()`, `get(name)`. CLI: `pattern list` (name and use, one line each), `pattern show NAME`, and `pattern add UNIT STEM NAME [--section N]`, which splices the items at the end of that section's `items:` using YAML node marks (text edit, comments kept), suffixes any `id:` that already exists, then runs `check` and prints the verdict. `scaffold --items "mc:3,fill:2,frame:1,parts:1"` builds a skeleton from the same files.

`LB-PATTERN-SAMPLE` (ERROR): a line in `lesson.raw` that still ends with the `# SAMPLE` marker, so pasted sample text cannot go out unedited. The corpus controls contain no marker, so none is affected.

Guard: `tests/test_patterns.py` wraps each pattern in a minimal document, runs `load_lesson`, `check_spec` (0 errors, 0 warnings) and `render_lesson`, and checks the header and that no pattern has a double-quoted scalar with a backslash. A second test checks all patterns together in one document. With Word, a build plus `check_outputs` (marked `needs_word`). A change to the builder that breaks a pattern fails the suite, which is the point.

### 2. Richer scaffold (S to M)

`scaffold.py` composes `assessment_yaml` and `lesson_yaml` from patterns. Default assessment: `mc:3,fill:2,frame:1,parts:1`. It writes `id` equal to the file stem (bnd-36), `numbering: auto` (bnd-38), `schema_version: 1`, and keeps `TODO` only in title, targets and notes so `LB-TODO` forces them to be filled.

### 3. Derive instead of type (S to L)

- Labels from coordinates (S): `side_label(a, b, text=None, center, scale=1.0, places=1)` prints the drawn length times `scale`; `angle_label(v, p1, p2, text=None)` prints the drawn angle rounded to a degree. The typed form stays for figures that are not to scale (the bounds plan lints it). bnd-20 and bnd-21 cannot happen with derived labels.
- More `model:` families (M each): `problem_models.MODELS = {kind: class}`, and `resolve.collect` looks the kind up (`resolve.py:27` hard-codes `ScaledRectangles`). Candidates from the pilot and the hardening plan: `right_triangle` (find a side or an angle with trig), `similar_triangles` (missing side), and `summary_stats` for Period 5 (`data:` list gives mean, median, quartiles, IQR, standard deviation, five-number summary, outliers, and drives the `stats.py` figures from the same list). Exact `Fraction` where the math is rational; trig and standard deviation rounded through the existing `|decimalN` formats.
- `LB-MODEL-LITERAL` (WARN): inside an item that has a `model:`, a `fill`, `frame` or `answer` cell that holds a bare number or fraction with no `{value:...}` and equal to none of the model's facts. `WARN LB-MODEL-LITERAL bad item 1 part a.: typed 2, but the model's scale factor is 3/2. Use {value:rectangles.scale}.` Uses `integrity.numbers`.
- Not now: `answer_expr`, `{calc:}`, answers read from figure sidecars. The README lists this as an open question.

### 4. `fmt` (S to M)

`lesson-builder fmt UNIT [-l STEM] [--fix]`. Dry run by default: `file:line  "..." -> '...'` for each scalar the escape lint flagged (using `escapes.repair_text`). `--fix` splices the repairs in reverse order of offset, so everything else stays byte for byte (comments, spacing), then runs `check` and prints the verdict. It never touches a string that already decodes correctly, including `"\\triangle"`.

### 5. `next` (S to M)

`lesson-builder next UNIT [STEM] [--json]` reads state and prints one step and the exact command, at most 3 lines. It uses `status.doc_status` (handoffs, open Must fix, built, stale, load error), `brief.planned_figures` and `registered_figures`, and `check_spec(figures=None)` for errors, with no rendering. Order: no scaffold, plan not written, figures not registered, TODO left, ERRORs to fix, not built or blocked, no audit, open Must fix, release.
```
NEXT 3.4: fix 2 errors; first: ERROR LB-MATH-CMD 3.4 item 2 part b. answer: unknown LaTeX command \hspace
RUN   uv run lesson-builder check units/geometry/unit-3-similarity -l 3.4
```
A weak orchestrator calls `next` instead of planning.

### 6. Fast-path skill (M)

`.agents/skills/lesson-builder-fast/SKILL.md`, about 1,500 words, generated by `lesson-builder docs --fast` and compared by a test: ten rules (single quotes for any text with a backslash; run `next`; fix every ERROR before anything else; the last line must be `RESULT: PASS`), the command list from Typer, the schema subset with ranges (`brief.schema_md`), the supported math (`symbols.cheatsheet_md`), and where `pattern list` is. `brief --profile weak` loads only this skill and the patterns for the write step and drops the duplicated schema subset (target brief under 1,200 words). The long skills stay for strong models.

### 7. Housekeeping (S)

- `brief.py:368` `Repo | <path> (<platform> shell, Python via uv run)`; `brief.py:28` drop "PowerShell replace"; `orchestration.md:58` use `<repo root>` and no OS; `api_cheatsheet.md:189` drop the PowerShell clause.
- `AGENTS.md`: a short "Lesson builder" section: run `uv run lesson-builder next <unit>`; skill at `.agents/skills/lesson-builder-fast/SKILL.md`; never edit a DOCX; fix YAML or the figure file and rebuild; done means `RESULT: PASS`.

### 8. Optional last phase: weak-model evaluation harness (S to M)

`tests/weak_eval/` (not part of `pytest`): about 10 fixed tasks (an MC set, a lesson with a figure, a Period 5 item with data, a Period 6 code trace, a retake form), a runner that starts a given agent with the fast skill and a scratch unit, and a grader that runs `check` and `build` and records first-pass `PASS`, rounds to `PASS`, ERROR lines per round, and tokens. Output is a table per model. Success target: first-pass `PASS` on at least 70% of tasks and at most 2 rounds. The corpus is the negative suite; this is the positive one.

## Which corpus cases a model can no longer commit when it starts from a pattern, `scaffold --items` and `fmt` (the lints still catch them if it does not)

| Mechanism | Cases |
|---|---|
| Patterns and `fmt` write single-quoted YAML | esc-01 to esc-09, mk-06 (10) |
| Figure patterns: raw strings, `P(0, 0)`, `layer="answer"`, `return f`, pyplot never used | esc-10, esc-11, bnd-18, bnd-19, bnd-22, bnd-23, bnd-37 (7) |
| Derived labels | bnd-20, bnd-21 (2) |
| Patterns carry the real field names and shapes | bnd-24, bnd-25, bnd-26, bnd-27, bnd-28, bnd-29, bnd-30, bnd-31, bnd-32, bnd-35 (10) |
| Item patterns carry key, distractors, rubric, allowed field combinations; scaffold sets `id` and `numbering: auto` | bnd-01, bnd-02, bnd-03, bnd-04, bnd-07, bnd-08, bnd-09, bnd-10, bnd-36, bnd-38 (10) |
| Patterns write math as `$...$`, money in words, no code outside code spans | mk-01 to mk-05 (5) |

44 of the 73 gap cases. `shr-01` flips with `LB-MODEL-LITERAL`.

## Tests

`tests/test_patterns.py` (above), `tests/test_scaffold.py` additions (items composed, ids equal stems), `tests/test_fmt.py` (repair then `check` is clean; comments and untouched strings byte-identical; `"\\triangle"` untouched), `tests/test_next.py` (a table of states to the expected step), `tests/test_models.py` (each family's exact facts; unknown `kind` gives a friendly error; `{value:}` still works for `scaled_rectangles`), `tests/test_fast_skill_sync.py`, figure tests for derived labels, and `LB-MODEL-LITERAL` on the pilot fixture (0 hits) and shr-01 (1 hit). Corpus: shr-01 flips; guards are ctl-01 and ctl-02, and the pilot fixture.

Verify on Units 2-3 (manual, on the README's scratch copy `$S`; `units/` is never touched):
```bash
uv run lesson-builder check "$S/unit-3-similarity" --no-outputs | tail -2        # unchanged from the saved "before" output
uv run lesson-builder fmt   "$S/unit-3-similarity"                              # dry run; expect: 0 strings would change
uv run lesson-builder next  "$S/unit-3-similarity"                              # prints one step per document, no errors
```
The new commands do not write into `units/`.

## Rollout and compatibility

All additive: new commands, new templates, one new WARN and one new ERROR (`LB-PATTERN-SAMPLE`, only for files that contain the marker). Existing documents never contain the marker. The long skills keep working. `scaffold` output changes shape; the existing scaffold tests (`tests/test_lesson_scaffold.py`) are updated.

## Risks

- Patterns rot as the builder changes. The suite checks every pattern on every run.
- A pattern fits one unit too closely. Keep each generic and free of unit content.
- A weak model keeps sample text. The `# SAMPLE` marker blocks the build until it is removed; a model can delete the marker without editing, which no tool can see.
- Model families need exact math. Use `Fraction` and the existing decimal formats; test each family against hand-computed facts.
- The fast skill drifts. It is generated and compared by a test.

## Effort and dependencies

L overall. First slice M: the first 8 patterns, `pattern`, `scaffold --items`, `fmt`, housekeeping. Later: `next` (S to M), fast skill (M), derived labels (S), model families (M each), `LB-MODEL-LITERAL` (S), the eval harness (S to M). Depends on the lints (a pattern must pass all of them), `escapes.repair_text`, `symbols`, and the build-gate verdict line.

## Out of scope

`answer_expr` and `{calc:}`; reading answers from figure sidecars (B2, B3); fixing `lim-01` to `lim-03`; translating a source document into YAML; changing the strong-model skills beyond a pointer.

## Done when

- [ ] shr-01 passes; marker set to `today: ok`.
- [ ] `pattern list`, `pattern show`, `pattern add`, `scaffold --items`, `fmt`, `next` exist and have tests.
- [ ] Every pattern passes `check` with 0 errors and 0 warnings in the suite.
- [ ] The fast skill is under 1,500 words and its sync test passes.
- [ ] `brief.py`, `orchestration.md` and the cheat sheet have no Windows-only text; `AGENTS.md` points to `next`.
