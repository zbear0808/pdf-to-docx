# Plan: bounds, presence and friendly validation

## Goal

Every value the layout cannot honor, every item that has no usable answer, every field the renderer ignores, and every schema or YAML mistake becomes one short ERROR (or WARN) that names the item, the field and the fix. A weak model sees all of them in one run, and no traceback.

## Evidence

Corpus (36 cases, all `gap`; every one runs through the real CLI):
- Presence and ignored fields: `bnd-01` MC without key, `bnd-02` distractor letters, `bnd-03` rubric levels, `bnd-04` numbering, `bnd-05` transformation without key figure, `bnd-06` non-answer text, `bnd-07` `no_answer` plus `answer`, `bnd-08`/`bnd-09` draw or table in a practice cell, `bnd-10` choices on a draw item, `bnd-36` id differs from file stem, `bnd-38` item number typed in the prompt.
- Ranges: `bnd-11` `fig_w: 9`, `bnd-12` `work: 30`, `bnd-13` `box: 12`, `bnd-14` negative `work`, `bnd-15` `choice_cols: 7`, `bnd-34` negative `points`.
- Schema and YAML: `bnd-24` typo `anwser`, `bnd-25` invented fields, `bnd-26` `kind: warm-up`, `bnd-27` choices as a string, `bnd-31` flat `fill`, `bnd-32` part without label, `bnd-33` duplicate id, `bnd-35` bad `type` and `demand`, `bnd-28` `answer: [B] reason`, `bnd-29` unquoted colon, `bnd-30` TAB indentation.
- Figures (`figs`): `bnd-18` `label_poly` arity, `bnd-19` `layer="key"`, `bnd-20` side labels versus drawn lengths, `bnd-21` angle label versus drawn angle, `bnd-22` figure returns `None`, `bnd-23` `P((0, 0))`, `bnd-37` matplotlib figure returned.

Verified on this checkout (scratch units and the harness):
- All the silent holes in the corpus list give `0 errors, 0 warnings` today. A typo'd key prints a 64-line Rich traceback ending `sections.0.items.0.anwser: Extra inputs are not permitted`. A duplicate item id ends with a bare `ValueError: duplicate item id 'q1'` (`numbering.py:107`).
- `Figure.label_poly` zips names with points (`figures/core.py:193`), so 2 names for 3 points label 2 and say nothing. `poly(layer="key")` raises a bare `KeyError: 'key'` (`core.py:150`); the other methods raise a clear `ValueError` (`core.py:111`). `P((0,0))` is shape (1, 2) and `P(0, 0)` is (2,) (`geometry.py:9`); `[O, A, B]` then fails inside numpy.
- Duplicate keys in one YAML mapping are silently last-wins (`x: 1` then `x: 2` loads as 2). Not in the corpus; one line in the loader catches it.

Measured on Units 2-3 (31 documents, throwaway scripts; these set the limits below): `fig_w` 1 to 5.6, `work` 0 to 3, `box` 1.3 to 2.6, `box_w` 0.9 to 3.6, `choice_cols` 1 to 5 (always at most the number of choices), `fill_cols` at most the number of rows, `points` 0.5 to 6, `after` 0.04 to 0.16, `max_pages` 1 to 5. All ids equal file stems. 0 numbering breaks, 0 distractor problems, 0 typed item numbers, 0 non-answer placeholders, 0 `no_answer` plus answer, 0 ignored fields (7 draw items, 0 draw/table/columns in practice cells, no `practice` on an assessment). 110 `label_poly` calls over 234 figures: 0 arity mismatches. The one MC item with no `key:` (`2.1` practice item 3) has `[C]` on its second answer line, so the rule accepts a `[X]` on any answer line. A first draft of the transformation rule hit two finished items (Unit 2 Test item 5 is a multiple-choice "Reflect ..."; 3.3 item 2 has no figure of its own), which fixed the conditions below.

## Current behavior (file:line)

- `spec.py:21-22` `extra="forbid"`; no field has a range. `load_lesson` (`spec.py:354-377`) raises the pydantic error; the doc then gets no other check.
- `check.py:13` `DRAW` verbs are draw, sketch, construct, mark, shade, plot, graph. `check.py:430-435` is the key-figure ERROR. `check.py:206-208` `_answer_letters` reads only the first answer line. `check.py:218-247` `_mc_issues` never asks whether a key exists. `check.py:93-101` `_box_issues` is the only numeric-field range check (minimum 0.9; the 10-choice limit is at `check.py:369`).
- `render.py:332-338` `_cell_item` ignores `draw`, `table`, `columns` (practice cells; in a `columns: 2` section such items are diverted to full width, `render.py:358-360`, so only practice cells lose them). `render.py:120-159` `_draw` ignores `choices`, `choice_cols`, `layout`, `box`, `table`, `columns`, `proof`, `fig_w`, `work`. `render.py:616-634` `outputs` never renders `practice` for assessments.
- `core.py:540-542` `render_all` raises `TypeError: @figure('bad_a') returned Figure, not Figure` for a matplotlib figure.

## Design options

Ranges:
- A: `Field(ge=, le=)` in `spec.py`. Rejected: a violation is a load error, so nothing else is checked in that run, there is no WARN tier, and the limit cannot depend on context (a half-width practice cell is 3.4 in, a page is 7.3).
- B: constants inside `check.py`. Works, but the schema the model reads (`brief.schema_md`) shows nothing.
- **C (recommended):** declare each range once on the field as `Annotated[float, Range(lo, hi, unit, warn_lo, warn_hi)]` in `spec.py` (pydantic ignores the extra metadata; checked on 2.13), enforce it in `check`, and print it in the brief's schema listing. `check` sees explicit values only.

Schema errors: keep pydantic's `extra="forbid"` and translate its errors. They are the only checks that stop a document from loading, so they are printed first and the raw-text rules (escape scan, TODO) still run on the file.

Figure checks: static `ast` for mistakes that raise no error (non-raw escapes) or only a cryptic one (`Name = P((x, y))`, where numpy fails with no file or line); runtime guards in the `Figure` methods for everything else, with file and line from the traceback (the build-gate plan's `FigureError`).

## Changes

### 1. Ranges (S)

`spec.py`: `@dataclass(frozen=True) class Range: lo, hi, unit, warn_lo, warn_hi`. New `src/lesson_builder/bounds.py`: `check_ranges(unit, lesson) -> list[str]`, which walks items, parts, practice cells, `draw`, `table`, `columns`, `proof` and the document, reads `model_fields[name].metadata`, and checks fields in `model_fields_set`.

| Field | ERROR outside | WARN outside | Why |
|---|---|---|---|
| `fig_w` | 0.3 to 7.3 (1 cell row or `columns: 1`), to 3.4 in a two-cell practice row or `columns: 2` | | page text is 7.3 in (`docbuilder.py:436`); 3.4 is `fig: wide`; Units 2-3 max 5.6 |
| `work`, `box`, `draw.height` | 0 (box and draw: 0.2) to 8 | above 4 | usable page height; Units 2-3 max 3 |
| `box_w`, `frame_box_w` | above 6 | | minimum 0.9 stays in `_box_issues` |
| `choice_cols` | below 1 or above the number of choices | | |
| `fill_cols` | below 1 or above the number of `fill` rows | | |
| `points`, `minutes`, `after` | below 0; `after` above 1 | `points` equal to 0 | |
| `max_pages` | below 1 | above 8 | |
| `notes_height`, `notes_fig_w`, `font_size`, table and proof widths | declared the same way in `spec.py` | | |

Messages (code `LB-RANGE`): `ERROR LB-RANGE bad item 1: fig_w 9 is wider than the page (limit 7.3 in). Use fig: wide (3.4 in) or a value up to 7.3.` / `... work 30 is more than a page of blank space (limit 8 in). Did you mean 3?` / `... choice_cols 7, but the item has 4 choices.` / `... points -2 is negative.`

### 2. Presence rules (S to M, in `check.py`, new codes)

| Code | Level | Rule |
|---|---|---|
| `LB-MC-KEY` | ERROR | `choices` and neither `key` nor `[X]` on any answer line (change `_answer_letters` to scan all lines). Skips `no_answer` and reference documents. |
| `LB-MC-DISTRACTOR` | ERROR | a `distractors` letter outside A..last choice, or equal to the key |
| `LB-RUBRIC-LEVELS` | WARN | fewer than 3 or more than 6 levels, or a repeated level |
| `LB-NUM-SEQ` | WARN | numeric `n` repeats or skips inside a numbering group (manual numbering) |
| `LB-KEYFIG` | ERROR | the existing key-figure rule (`check.py:430-435`, verbs draw, sketch, construct, mark, shade, plot, graph) is unchanged. The new imperative verbs `reflect, rotate, translate, dilate, enlarge, reduce` count only when the item has a `figure`, no `key_figure`, no answer layer, and its answer is prose only (no `choices`, `fill`, `frame`, `table`, `columns`, `proof`, `draw`, `parts`). That keeps Unit 2 Test item 5 and 3.3 item 2 clean. |
| `LB-ANSWER-EMPTY` | WARN | an answer that is exactly `TBD`, `TBA`, `TODO`, `see key`, `see above`, `see below`, `...`, `?`, `-` |
| `LB-FIELD` | ERROR | a field the layout ignores: `no_answer: true` with `answer`; `draw`, `table`, `columns` in a practice cell; `choices`, `choice_cols`, `layout`, `box`, `table`, `columns`, `proof` on a draw item; `practice` on an assessment (A2 of the hardening plan, built from the render paths above) |
| `LB-ID-STEM` | WARN | `id` differs from the file stem (outputs use the id, figure files and bundles use the stem) |
| `LB-NUM-TYPED` | WARN | the first prompt line starts with `1.` or `1)` while the item has an `n` (the builder prints it) |

### 3. Friendly schema errors (M)

New `src/lesson_builder/spec_errors.py`: `friendly(exc: ValidationError, data: dict, name: str) -> list[str]`. `load_lesson` catches `ValidationError`, `numbering`'s duplicate-id `ValueError` and `resolve`'s `ValueError`, and raises `SpecError(lines)` (build-gate plan). For each error:
- `loc` becomes `item 1`, `item 1 part 2`, `section 1`, `practice item 3` with the printed number (`problems.where`).
- `extra_forbidden`: names the field and the closest valid name with `difflib.get_close_matches` over the owning model's fields (found by walking `LessonSpec` annotations along `loc`). A small `SYNONYMS` map covers invented names: `solution`, `answers`, `explanation` -> `answer`; `options` -> `choices`; `correct` -> `key`; `question`, `text` -> `prompt`; `image`, `diagram` -> `figure`; `difficulty` -> `demand`; `hint` -> "no hint field; put it in `steps` or the prompt".
- enum errors list the valid values and the closest (`kind 'warm-up'` -> `warmup`; `type 'short'` -> `sr, cr or performance`).
- type errors add a per-field example from `FIELD_HINTS` (`fill: [['$x =$', '5']]`, `choices: ['3', '7']`).
- `missing`: `item 1 part 1: missing label. Write label: a.`
- at most 6 lines, then `... N more`.

`yamlerr.py` (escape-lint plan creates it) gets rows: `[B] reason` after a key (`answer: [B] text`) gives "put the letter in `key: B` and quote the text"; `mapping values are not allowed here` gives "a colon and a space in an unquoted value starts a new key; quote the whole value" with the repaired line; `found character '\t'` gives "this line is indented with a TAB; replace it with spaces"; fallback prints the problem and the line text. `load_lesson` uses a loader that raises on duplicate mapping keys (`LB-YAML-DUPKEY`).

Examples: `ERROR LB-SCHEMA bad item 1: unknown field 'anwser'. Did you mean 'answer'?` / `ERROR LB-SCHEMA bad item 1: type 'short' is not valid. Use sr, cr or performance.` / `ERROR LB-YAML bad line 15: 'answer: [B] Seven is the largest.' YAML reads [B] as a list. Put the letter in key: B and quote the text.` / `ERROR LB-SPEC-DUPID bad item 2: id 'q1' is already used by item 1. Ids must be unique.`

### 4. Figures (M)

Status (Dec 2026): done, except the static-analysis part of the `escapes` plan. bnd-11, bnd-18 to bnd-23 and bnd-37 are `ok`. `FigureError` and `source_issues` (the `P((x, y))` rule) are in `figures/core.py`. The scale lint is `Figure.scale_lint` (`meta["scale_lint"]`). Also added: label collisions and colour on student copies are ERROR, printed size is checked on the key copy and for `custom` text, and a figure wider than its room is an ERROR (`check.figure_uses`). New cases: bnd-39 to bnd-42.

- `figures/core.py`: `_layer(layer)` raises one `ValueError` for every method (`poly`, `custom`, `_add`): `layer 'key' is not a layer. Use "given" (student copy, black) or "answer" (key only, red).` `label_poly` raises when `len(names) != len(pts)`. `render_all` turns a `None` or matplotlib result into a `FigureError` that says `return f` or `build it with lesson_builder.figures.Figure, not pyplot`. `Figure(to_scale=True)` is a new field.
- `escapes.check_figure_source` (escape-lint plan) gains one rule through a shared `ast` visitor: `LB-FIG-P1` for `Name = P((x, y))` (not `P((x, y))[0]`, not an argument): `ERROR LB-FIG-P1 figures/bad.py line 9: 'O = P((0, 0))' is a 1x2 array, not a point. Write P(0, 0).` Prototype: 1 hit (bnd-23), 0 in the 42 real figure files.
- Geometry lint (`bnd-20`, `bnd-21`): `side_label` and `angle_label` record numeric labels; `_write_meta` (`core.py:582`) writes `meta["geometry"]`. Side labels are grouped into shapes by shared endpoints; a group with 2 or more numeric labels is a WARN when the largest and smallest drawn-length-to-label ratio differ by more than 10%. An angle label is a WARN when it differs from the drawn angle by more than 5 degrees. Opt out with `Figure(to_scale=False)`. `check_figures` (`check.py:119`) prints `WARN LB-FIG-SCALE bad item 1: figure bad_a: side labels 3, 4, 5 are drawn with lengths 6.0, 4.0, 7.2 (ratios differ by 2.0x). Draw to scale (assert_lengths) or use Figure(to_scale=False).` Prototype over the teacher's 234 figures: 80 shapes and 79 angle labels checked, 0 flags. Without the grouping 5 figures with two similar shapes at different scales were flagged.

### 5. Brief

`brief.schema_md` (`brief.py:238-248`) appends the range: `work: float = 0.8 (0 to 8 in)`. The brief then states the limits before the model writes.

## Tests

New: `tests/test_bounds.py` (each range at, below and above; context limits for cells; `Range` metadata read from `model_fields`); `tests/test_presence.py` (each rule, with its negative: MC key on a later answer line, a MC "Reflect" item, an item with no figure, a reference document); `tests/test_spec_errors.py` (each translation, the 6-line cap, difflib suggestions, YAML rows, duplicate-key loader); `tests/test_figure_guards.py` (arity, layer for each method, `None`, matplotlib figure, `P((0,0))` lint including `P((0, 0))[0]` clean, geometry lint with grouping and `to_scale=False`). The kitchen sink (`tests/fixtures/kitchen_sink`) uses every field and must stay clean, which checks the limits against realistic values.

Corpus flips: all 36 `bnd-*` cases. Guards: ctl-01 and ctl-02 (every common item type), ctl-11 to ctl-22 (existing ERRORs keep their text), ctl-18 (draw without key figure), ctl-21 (box minimum), ctl-22 (figure text size), every `fix:` and `fix_figure:` variant.

Verify on Units 2-3 (README command): expected `diff` shows no new lines; also run `grep -cE "LB-(RANGE|MC|NUM|KEYFIG|FIELD|ID|ANSWER|RUBRIC|FIG)"` on the check and `figs` output: 0.

## Rollout and compatibility

Always on. The rules were written against Units 2-3 and the kitchen sink, and each fires 0 times there. A document that failed schema validation before still fails; only the text changes. `figures` that returned a matplotlib figure never worked. `Figure(to_scale=...)` is optional, default `True`.

## Risks

- A legitimate item hits a new ERROR (the transformation rule is the likeliest). It is limited to prose-only answers with a figure and no answer layer. The fix is a key figure, which the item needed anyway. No waiver for ERRORs.
- Limits too tight for a future document. They live in one place per field in `spec.py`.
- pydantic messages change between versions. `friendly` falls back to `ERROR LB-SCHEMA <path>: <message>` for any type it does not know.

## Effort and dependencies

L: ranges S, presence M, friendly errors M, figures M. Needs build-gate step 1 (`SpecError`, `problems.where` and `cap`, `FigureError` wrapper) and the escape-lint plan's `yamlerr.py`.

## Out of scope

Checking that answers are right (lim-01 to lim-03); layout estimates (A4); label placement (B1); the `fmt --fix` rewriter (shrink plan); making `P((x, y))` return a flat point (the teacher's Unit 3 figure uses `P((11, 5))[0]`).

## Done when

- [ ] bnd-01 to bnd-15 and bnd-18 to bnd-38 pass; markers set to `today: ok`.
- [ ] Every ERROR in these cases is at most 8 lines of output including the summary (bnd-24: 6).
- [ ] Controls and the Units 2-3 verification show no new lines.
- [ ] `brief --step write` prints the ranges.
