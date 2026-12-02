# Weak-model hardening plans

For teacher review. Nothing here is built. Written at HEAD `2e0758a` from a read of the code, a set of throwaway prototypes run in a scratch folder (no repo file was changed), and the corpus in `tests/fixtures/bad_inputs/`.

## Goal

A much weaker model must be able to run the lesson-builder pipeline, and the tool must not hand back a malformed document without an agent noticing. Today the tool trusts the author to get text-level details right. When the author does not, one of three things happens: (1) a wrong document is built and `check` says 0 errors, (2) the build crashes with a traceback that names no item, (3) bad files are written into `output/`. These five plans close all three.

## Definition of done

Measured with the corpus (98 cases: 73 `gap`, 22 `control`, 3 `limit`; `uv run python tests/bad_inputs.py`):

1. All 73 `gap` cases pass and their marker changes from `today: gap` to `today: ok` (strict xfail forces it). One case needs a one-word edit first: **gate-06 contradicts math-01** (see question 1), so the count is 72 as written, 73 after the edit.
2. The 22 `control` cases (`ctl-01` to `ctl-22`) keep passing, and every case with a `fix:` keeps a clean corrected variant (`test_corrected_variant_is_accepted`).
3. `uv run pytest` is green, including the kitchen sink. Two Word-only assertions in `tests/test_kitchen_sink.py` change (build-gate plan); they are skipped on macOS, so run them on the Windows machine.
4. `check` on Units 2 and 3 is unchanged except for the WARN lines a plan lists (none are expected). Baseline at this HEAD with `--no-outputs`: Unit 3 `0 errors, 15 warnings`; Unit 2 `1 errors, 7 warnings` (the one error is old: `2.1: plan timing table runs to 45 min`).

## The five plans

| Plan | Owns (corpus cases that flip) | Effort | Depends on |
|---|---|---|---|
| [`build-gate.md`](build-gate.md) | gate-01 to gate-06 (6). Owns the shared pieces: exception boundary, codes, severity, verdict line, staged publish, `release`. | L: step 1 S, step 2 M, step 3 M | none |
| [`escape-lint.md`](escape-lint.md) | esc-01 to esc-11 (11) and mk-06 (1; same rule as esc-09) | M | build-gate step 1 (soft) |
| [`math-dry-run.md`](math-dry-run.md) | math-01 to math-13 (13), mk-01 to mk-05 (5) | L: three slices | build-gate step 1 (soft) |
| [`bounds-and-presence-lints.md`](bounds-and-presence-lints.md) | bnd-01 to bnd-15, bnd-18 to bnd-38 (36) | L | build-gate step 1; escape-lint (`yamlerr.py`) |
| [`shrink-authoring-surface.md`](shrink-authoring-surface.md) | shr-01 (1). A model that starts from a pattern cannot commit 44 of the other gap cases. | L: first slice M | all lints |

6 + 12 + 18 + 36 + 1 = 73. Two cases flip together: gate-04 and math-11 (money WARN becomes ERROR). esc-07 and bnd-28, bnd-29, bnd-30 share one function (`yamlerr.py`: escape-lint creates it, bounds adds rows).

## Decisions made once (build-gate owns them; the others consume them)

1. **Severity.** `ERROR` line = BLOCK: the printed document would be wrong, the build would crash, or a hard rule is broken. `build` refuses to publish that document and exits 1. `WARN` line = ADVISE: judgment or heuristic, never blocks. Line prefixes stay `ERROR` and `WARN ` so existing tests, the harness and `summarize` keep working. WARN becomes ERROR for TODO placeholders, money-as-math and a unit with a space inside math.
2. **Codes.** Flat `LB-<NAME>` (`LB-ESC-CTRL`, `LB-MATH-CMD`, `LB-TODO`), written after the severity: `ERROR LB-MATH-CMD bad item 3 part b.: ...`. Registry in new `src/lesson_builder/problems.py`. New and promoted checks carry a code; old lines are not retrofitted, because tests assert `startswith("ERROR T key p1: ...")`. `lesson-builder explain <code>` prints the registry entry (a minimal C2).
3. **Exception boundary.** A `@guarded` decorator under every `@app.command()`, not a wrapper in `main()`: the harness and the tests call `cli.app` through `CliRunner`, which skips `main()`. Typer 0.27 vendors click as `typer._click`, so `click.ClickException` does not match `typer.BadParameter` (checked). The decorator passes `typer.Exit`, `Abort`, `BadParameter`, `SystemExit` and `KeyboardInterrupt` and turns every other exception into at most three ERROR lines and exit 1. `--debug` re-raises. Prototyped with `functools.wraps` and `CliRunner` on a toy app.
4. **Output contract.** One issue per line, naming the item (`item 3`, `item 3 part b.`, `practice item 2`) or file and line, and the token, with a fix when there is one. A friendly error is at most 8 lines of output including the summary. `check`, `figs`, `build` and `release` end with `N errors, M warnings` (kept) and then `RESULT: PASS|FAIL (N blocking, M advisory[, K waived])`. Skills say "done when the last line is `RESULT: PASS`".
5. **Waivers.** Only WARN codes, with a reason, in a new top-level `allow: {LB-VOICE-EXCL: 'house wording'}`. Waiving an ERROR code is itself an ERROR. The verdict counts waivers, so a lazy one shows. No `--allow` flag.
6. **Rollout.** New ERRORs are always on; no `--legacy` flag. Measured on a scratch copy of Units 2 and 3 (31 documents, 2,740 text fields, 3,663 math spans, 234 figures): every new ERROR rule fires 0 times. Two rules were narrowed after a first draft hit finished items (the money and unit rule; the transformation-needs-key-figure rule). The only blocking finding is the old 2.1 plan table: today `build -l 2.1` publishes anyway, after the gate it stops until that table is fixed.
7. **Schema version.** Additive optional fields (`allow:`, `Figure(to_scale=)`) keep `schema_version: 1`. A breaking change bumps to 2; a higher version in a file gets "update lesson-builder", not `Input should be 1`.
8. **Shared modules, and who creates them.**

| Module | Created by | Used by |
|---|---|---|
| `problems.py` (`line`, `where`, `cap`, `SpecError`, `CODES`, `verdict`, `apply_allow`, `explain_exception`) | build-gate step 1 | all |
| `FigureError` and its wrapper in `figures/core.py` | build-gate step 1 | escape-lint, bounds |
| `escapes.py`, `yamlerr.py` | escape-lint | bounds (YAML rows), shrink (`repair_text` for `fmt`) |
| `symbols.py`, `richtext.py` (tokenizer, string walker, dry run) | math-dry-run | escape-lint (`probable`), shrink (fast skill) |
| `bounds.py`, `spec_errors.py`, `Range` in `spec.py` | bounds | shrink (brief shows ranges) |
| `publish.py`, `release` | build-gate steps 2 and 3 | none |
| `patterns.py`, `templates/patterns/`, `fmt`, `next`, fast skill | shrink | none |

## Recommended order

| Milestone | What | Cases flipped (running total) | Parallel? |
|---|---|---|---|
| M0 (half a day) | `problems.py`, `@guarded`, `_finish` and the `RESULT` line, `FigureError` | 0. Every traceback becomes one named line. | one person first |
| M1 (about a week) | A: build-gate step 1 (stop before rendering, TODO, money, waivers). B: escape-lint. C: math slice 1 (widen converter, `symbols.py`, dry run) | gate-01 to gate-05, math-11 (6); esc-01 to esc-11, mk-06 (12); math-01 to math-09 (9). **27 of 73** | A, B, C in parallel: they touch different files and add one hook line each to `check.py` |
| M2 | bounds (ranges, presence, friendly errors, figure guards); build-gate step 2 (staged publish) | bnd-01 to bnd-38 (36); gate-06 after its edit. **64** | bounds and staging in parallel; bounds' friendly YAML rows wait for `yamlerr.py` |
| M3 | math slices 2 and 3 (tokenizer, code spans); build-gate step 3 (`release`, quiet log, skills "done when") | math-10, 12, 13, mk-01 to mk-05 (8). **72** | yes |
| M4 | shrink: patterns (start writing them during M2), `scaffold --items`, `fmt`, `next`, fast skill, model families, optional evaluation | shr-01. **73** | pieces are independent |

Biggest weak-model gain first: M0 plus M1. They close the three failure classes (silent wrong document, crash with no item, bad files published) for the most common mistakes. Nothing in M2 or later is needed to get that. Edits to `figures/core.py` come from three plans; land them in order (M0, escape-lint, bounds) to avoid conflicts.

```
M0 problems.py + @guarded + FigureError
 +-- gate step 1 -----------------------------+--> gate step 2 (publish.py) --> step 3 (release, quiet log, skills)
 +-- escape-lint (escapes.py, yamlerr.py) ----+--> bounds friendly YAML rows
 +-- math slice 1 (symbols, converter, dry run) --> math slices 2-3 (tokenizer, code)
 +-- bounds (ranges, presence, figure guards)
all lints --> patterns --> scaffold --items, fmt, next, fast skill --> evaluation harness
```

## Verify on the teacher's Units 2 and 3

Private (the folders are tracked in git but `.gitignore` lists `/units*`). Run on a copy of the source folders only:

```bash
S=$(mktemp -d)/units; mkdir -p "$S"
rsync -a --exclude _temp --exclude output --exclude input --exclude __pycache__ units/geometry/ "$S/"
for u in unit-2-congruent-triangles unit-3-similarity; do
  uv run lesson-builder check "$S/$u" --no-outputs > "$S/$u.txt"; tail -2 "$S/$u.txt"
  uv run lesson-builder figs  "$S/$u" --no-sheet  > "$S/$u.figs.txt"; tail -2 "$S/$u.figs.txt"
done
```

Save the outputs before changing code and again after, then `diff`. Expected: no new lines. Each plan names an extra grep for its codes (all must print 0 on these units).

## Status of earlier plans

`docs/workflow_hardening_plan.md` and `docs/plans/phase1.md` proposed these, and none is built (there are no `LB-` codes, no `templates/patterns/`, no math dry run, and `build` writes straight into `output/`):

| Earlier item | Where it lands |
|---|---|
| A2 strict schema, no ignored fields | bounds, `LB-FIELD` (built from the render paths) |
| A3 math dry run, F7 converter coverage | math-dry-run |
| F2 build into `_temp/build/`, move when it passes | build-gate step 2 |
| C2 stable codes, `explain` | build-gate steps 1 and 3 (minimal) |
| G pattern library, `pattern list/show/new` | shrink-authoring-surface |
| B3 `answer_expr` | deferred (question 6); `model:` families first |
| C4 build budgets by error code | easier after this; not planned here |
| C1 fit loop stops when pinned, F1, F4, F5, D1, D2 | untouched |

## Not verified

- Word-only paths: the tests skipped on this Mac (`needs_word`), Windows file-lock behavior of `os.replace` during publish, and how Word and OnlyOffice draw `m:acc` accents (`\bar{x}`, `\hat{p}`, `\vec{AB}`). Check these once on the Windows machine.
- Every result above comes from throwaway scripts in a scratch folder. No plan has been implemented or run as code in the repo.
- The boundary was prototyped on a toy Typer app, not on the 14 real commands. `Annotated[..., Range]` metadata was tested on a toy model. The `yaml.compose` marks and the repair splice were not tested on CRLF files.
- My counts differ from the brief's: Unit 3 `check` has 15 WARNs here (brief: 20); 3,353 `\command` uses of which 52% start with a silent letter (brief: 3,617, 54%); 1,040 single-quoted scalars with a backslash (brief: 1,178); 155 of 208 commands fail the converter (brief: 89 of 141, a different list). The finished figure files here contain no non-raw `"$88^\circ$"` (they use raw strings); `ctl-05` still pins that form.
- Only Units 2 and 3 were available. Nothing was checked against Unit 1, Unit 4 sources, or Periods 5 and 6 documents; the CodeHS source (`docs/sources/codehs-unit-1-assessment.md`) was read only to size the code decision.

## Open questions for the teacher (each with my recommendation)

1. **gate-06 and math-01 contradict each other.** Both use `\leq`: one needs it to stop a build, the other needs it to render. Change gate-06's `\leq` to `\hspace{1cm}`, which math-07 pins as unsupported? *Recommend yes; the corpus owner edits one word.*
2. **Should `build` withhold a document that fails PDF-level checks** (page budget, label drift, clipped key text), or only spec errors? *Recommend withhold on any ERROR. The staged draft and its page renders stay in `_temp/` so an audit can still look at it.*
3. **Waivers.** Allow `allow: {CODE: reason}` for WARN codes only, with no waiver for ERRORs? *Recommend yes. The three Unit 3 "NO WORK = NO CREDIT!" lines can stay plain WARNs or carry one waiver line each.*
4. **Lesson 2.1's plan table runs to 45 minutes (an old ERROR).** After the gate, `build -l 2.1` stops until it is fixed. Fix the table or raise that unit's budget? *Recommend fix the table; it is one edit.*
5. **Code in Period 6 documents.** Fenced blocks and backtick spans with no new field, or reject code, or a `code:` field? *Recommend fenced blocks and spans: models already write them, and CodeHS items have multi-line code in choices.*
6. **Computed answers.** Add `answer_expr` or `{calc:}` now, or only more `model:` families (right triangle, similar triangles, summary statistics) plus labels computed from coordinates? *Recommend families first; the existing design says "not an expression language" on purpose. Revisit after a pilot.*
7. **Asterisks.** `3 * 4 * 5` and `a*b*c` stay literal and italics need the marks to touch the words (`*like this*`). Acceptable? *Recommend yes: 0 differences on all 2,740 text fields of Units 2 and 3.*
8. **Weak-model evaluation.** Which model, and when? *Recommend after M2, with the weakest model you would really use, loading only the fast skill and the patterns, 10 fixed tasks, success = first-pass `RESULT: PASS` on 7 of 10 and at most 2 rounds.*
