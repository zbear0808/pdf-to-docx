# Plan: escape lint (control characters and bad escapes)

## Goal

Find text that YAML or Python has already corrupted before it reaches a document, in every string of the document and in figure files, and say how to fix it ("use single quotes", "write a raw string"). `check`, `figs` and `build` must show an ERROR that names the item and the symbol, never `0 errors` and never a traceback.

## Evidence

Corpus (all `gap` today): `esc-01` to `esc-09` (YAML text), `esc-10`, `esc-11` (figure files), and `mk-06` (LaTeX command outside math: same rule as `esc-09`; the corpus files it under math-dry-run).

Verified on this checkout:
- A double-quoted YAML string turns `\t`, `\n`, `\r`, `\a`, `\b`, `\v`, `\f`, `\e`, `\0` into control characters. TAB, LF and CR are legal XML, so the document builds with wrong text: `"$\triangle ABC$ ... $3 \times 4$ ... $x \neq 5$"` prints `𝑟𝑖𝑎𝑛𝑔𝑙𝑒𝐴𝐵𝐶 ... 3 𝑖𝑚𝑒𝑠4 ... 𝑥 𝑒𝑞5` and `check` says `0 errors` (a wrong "looks like money" WARN, esc-01). BEL, BS, VT, FF, ESC and NUL are illegal XML, so `build` dies with `XMLSyntaxError: PCDATA invalid Char value 12` (`\frac`) or `7` (`\angle`), with no item named. Checked for all nine characters with `add_rich`.
- `\circ`, `\cdot`, `\div`, `\sin`, `\sqrt`, `\pi`, `\le` and most other commands are not YAML escapes: `check` prints a 60-line Rich traceback ending in `found unknown escape character 'c'` (esc-07).
- In the teacher's 31 YAML files (Units 2-3) there are 8,445 scalars: 5,880 plain, 2,509 single-quoted, 42 `|`, 14 `>`, **0 double-quoted**. 1,040 single-quoted and 40 block scalars hold a backslash. 3,353 `\command` uses; 1,744 (52%) start with one of `a b e f n r t v` (`\triangle` 601, `\angle` 549, `\frac` 476). Strong models obey the single-quote rule; no tool enforces it.
- 4,311 strings in 45 YAML files (those 31 plus the kitchen sink, the shared-data pilot, `templates/`): 0 contain a control character other than LF, 0 contain a backslash outside `$...$`. The 52 strings with a newline are all `plan` or `guide_notes` block scalars.
- Figure files (42 including fixtures): 58 raw strings with a backslash, 9 non-raw with doubled backslashes, 1 `"Heritage\nLake"`, 0 non-raw strings with an invalid escape. `ctl-05` still pins `"$88^\circ$"` (invalid escape, Python keeps it) and `"Left\nRight"` (intended).

## Current behavior (file:line)

- `spec.py:358-359`: `yaml.safe_load(raw)`. A scanner error escapes `load_lesson`, `UnitSpec.lesson_specs` (`spec.py:336`) and `cli.py:52` as a traceback. `spec.py:376` keeps `raw` on the model.
- `check.py:176-201` `_student_texts` lists student text only. No check reads answers, `fill` answers, `plan` or `guide_notes` for control characters. `check.py:381-382` runs voice rules on student text only.
- `docbuilder.py:211-219` `add_math` parses the OMML string, which is where an illegal character raises. `docbuilder.py:223-244` `add_rich` does no checking.
- `figures/core.py:180-188` `_annotate` and `core.py:293-298` `_text` pass label text straight to matplotlib (`math_fix`, `core.py:54`). A TAB prints as a missing letter; a form feed is a `ParseException` printed as `$rac{1}{2}x$`. `core.py:467-494` `load_module` and `core.py:520-564` `render_all` raise whatever the figure code raises, with no file or line of the figure code.
- `integrity.py:149-180` `ast_labels` already parses figure files with `ast` without running them.

## Design options

YAML text:
- **A (recommended):** compose the YAML into nodes (`yaml.compose`), and for every scalar value check the decoded text: any control character except LF; LF inside a `$...$` span of a double-quoted scalar; `\\` followed by a letter; a backslash outside math and code. Catches the corruption in any quoting style and says which command it probably was. A correct `"$\\triangle$"` (doubled backslash) passes, as it should.
- B: ban every double-quoted scalar that has a backslash. Simple and gives one style, but flags text that is correct, and gives no help on single-quoted mistakes (esc-08, esc-09).
- C: repair silently on load. Rejected: it changes the author's text without telling anyone. A repair is offered as a command instead (`fmt --fix`, shrink plan), using `repair_text` below.

Figure files:
- **A (recommended): both.** A static `ast` scan before the figure module runs (finds every bad literal in one pass, even in a file that would crash, and in `f.custom` drawing code), plus a runtime guard in `Figure._annotate` and `_text` (catches built strings).
- B: flag every non-raw string with a backslash. Rejected: `ctl-05`.

## Changes

New `src/lesson_builder/escapes.py` (functions are pure; no I/O):
```python
CTL = {"\t": "t", "\n": "n", "\r": "r", "\x07": "a", "\x08": "b", "\x0b": "v", "\x0c": "f", "\x1b": "e", "\x00": "0"}
def probable(text, i) -> str                    # TAB + "riangle" -> "\triangle": longest known command that starts with CTL[text[i]] + the letters after it
def scan_yaml(raw: str) -> list[Finding]        # Finding(path, line, kind, text, commands, style, repaired)
def check_lesson(lesson) -> list[str]           # ERROR lines for lesson.raw, labeled with lesson item numbers
def repair_text(raw_slice: str) -> str          # '"a \\triangle b"' -> "'a \\triangle b'" (see below)
def check_figure_source(path) -> list[str]      # ast scan, ERROR lines
def guard_label(s: str) -> None                 # raises ValueError for the runtime guard
```
`KNOWN` command names come from the converter table (`docbuilder.SYMBOLS`, `FUNCTIONS`, plus `frac`, `sqrt`, `text`, `overline`...). After the math plan widens that table, `probable` knows the new names with no change.

Rules, run over every scalar value of the document (title, prompts, choices, `fill`, `frame`, answers, rubric, `plan`, `guide_notes`, QuickNotes, practice, table, proof, `distractors`):

| Code | Fires when | Message pieces |
|---|---|---|
| `LB-ESC-CTRL` | a control character other than LF, or LF inside a `$...$` span of a double-quoted scalar | names the commands (`\triangle`, `\times`, `\neq`), the characters (TAB, newline), the line, and the single-quote fix |
| `LB-ESC-DOUBLED` | a `$...$` span holds `\\` followed by a letter (`'$\\triangle ABC$'`) | "two backslashes in a row (JSON style); in single quotes write one" |
| `LB-ESC-OUTSIDE` | a backslash outside `$...$` and outside backtick code, except `\(`, `\)`, `\[`, `\]` (the math plan reports those as `LB-TEXT-DELIM`, so one cause gives one error) | `\n`/`\t`: "typed as two characters; for a new line use a list of lines". `\textbf`, `\vspace`, `\$`: "LaTeX is read only between dollar signs; for bold write **bold**, for money write 5 dollars" |

All three are ERRORs and cannot be waived. LF outside math in a double-quoted string is allowed (it renders as a line break). A real newline in a `|` block is never flagged.

`LB-ESC-CTRL` is one issue per scalar, not per character, and carries the repaired text when it is at most 100 characters:
```
ERROR LB-ESC-CTRL bad item 1 prompt (line 11): double quotes turned \triangle, \times, \neq into control characters (TAB, TAB, newline). Text with a backslash goes in single quotes: 'Name $\triangle ABC$, find $3 \times 4$, and say whether $x \neq 5$.'
```
`repair_text` reads the source slice (`raw[node.start_mark.index:node.end_mark.index]`) as literal LaTeX: `\\` becomes `\`, `\"` becomes `"`, every other `\X` stays, `'` becomes `''`, then single quotes are added. It is only a suggestion in messages.

Labels: new `problems.where(data, path)` (build-gate plan) turns `sections[0].items[2].parts[1].fill[0][0]` into `item 3 part b. fill label`. Paths without an item (`guide_notes`, `plan`, `title`) print the key name. Before the document loads there is no model, so `scan_yaml` also works on `yaml.safe_load(raw)` and uses an item's own `n` or its position.

Grouping: `problems.cap(issues, per_code=5)` (build-gate plan). A model that double-quotes every string gets five lines and `... 35 more LB-ESC-CTRL (lines 14, 15, ...); re-quote every string that has a backslash`. A scalar with an `LB-ESC-*` finding is skipped by the money and math rules (`richtext.check_text` gets the set of flagged paths), so one cause gives one error: esc-01 shows the escape ERROR and no "looks like money" line.

New `src/lesson_builder/yamlerr.py`:
```python
def friendly(exc: yaml.YAMLError, raw: str, name: str) -> list[str]   # at most 2 lines
```
First version handles `unknown escape character` and falls back to `ERROR LB-YAML bad line N: <problem>`. The bounds plan adds rows (tab, colon, `[B] reason`). The escape row uses `exc.context_mark` (start of the quoted string) and `problem_mark`, finds the line, and prints the repaired line:
```
ERROR LB-YAML-ESC bad line 11: "\c" is not a YAML escape inside double quotes. LaTeX goes in single quotes: prompt: 'Find $x$ when $m\angle B = 40^\circ$.'
```
Hook: `spec.load_lesson` catches `yaml.YAMLError` and raises `SpecError(yamlerr.friendly(...))` (build-gate `SpecError`). `check` prints the line and the verdict, three lines in all (corpus limit: 8).

Escape rules and the scan hook into `check.check_spec` (one call, before the other text checks). `check.py:378-380` stays as is until the build-gate plan replaces it.

Figure files:
- `check_figure_source(path)` parses with `ast`, joins f-string literal parts (placeholders become `0`), skips docstrings, decodes each string, and applies the same decoded-text rules: a control character other than LF, or LF inside a `$...$` span, is an error. Nothing else is flagged, so `"$88^\circ$"` (Python keeps the invalid escape) and `"Left\nRight"` pass. Message:
  `ERROR LB-ESC-PYSTR figures/bad.py line 13 (figure bad_a): "$\theta$" is a normal Python string, so \theta holds a TAB (control character). Use a raw string: r"$\theta$".`
- `cli._figures` calls it before `render_all` for each figure file and skips rendering a file that has an error, so there is no second, cryptic error from the same string. For that document `check_spec` is called with `figures=None` (its existing "not rendered" mode, `check.py:339-345`), so `figure 'x' is not registered` does not pile on.
- `Figure._annotate` and `Figure._text` call `guard_label(s)` first. This repeats the rule at run time, for strings built by code. The build-gate plan's `FigureError` adds `figures/bad.py:13 (figure bad_a)` from the traceback.

Prototype results (throwaway scripts on this checkout): the rules find all of esc-01 to esc-09 and mk-06 with the right line and command (`\triangle`, `\frac`, `\angle`, `\neq`, `\times`), and the AST scan finds esc-10 and esc-11. They find nothing in the 22 controls, in the 45 YAML files above, or in the 42 figure files.

## Tests

New `tests/test_escape_lint.py`:
- `probable` table for all nine control characters, with and without a known command after them.
- `scan_yaml`: `"$\triangle$"` flagged; `"$\\triangle$"` clean; `'$\triangle$'` clean; LF outside math in `"..."` clean; LF inside math flagged; `|` block with real newlines clean; a typed TAB inside a block flagged; `'$\\triangle$'` flagged; `'$a \\ b$'` clean; backslash in backticks clean; `\textbf`, `\n`, `\$` outside math flagged.
- `repair_text` round trips: repaired text loads to the intended LaTeX.
- `yamlerr.friendly` on esc-07 gives one line with `single quotes` and the repaired text.
- Figure source: the 5 prototype cases above, an f-string, and a docstring with `\t` (clean). Runtime guard: `Figure().label((0, 0), "$\theta$")` with a TAB raises `ValueError` naming raw strings.
- Zero findings on every `tests/fixtures/**/*.yaml`, every fixture figure file, and `templates/`.
- Over the 22 controls through the real CLI: none emits an `LB-ESC` line.

Corpus flips (gap -> ok): esc-01 to esc-11 and mk-06 (12 cases). Guards: ctl-03, ctl-04, ctl-05, ctl-06, ctl-08, ctl-09, ctl-10 and every `fix:` variant (`check_fixed`).

Verify on the real units (manual, scratch copy only; commands in the README):
```bash
uv run lesson-builder check "$S/unit-3-similarity" --no-outputs | grep -c "LB-ESC"   # expect 0, also for unit 2
uv run lesson-builder figs  "$S/unit-3-similarity" --no-sheet | grep -c "LB-ESC"     # expect 0
```
Expected diff against the saved `before` files: none.

## Rollout and compatibility

Always on. Units 2-3, the kitchen sink, the pilot and `templates/` produce no findings, so no document needs an edit. The rule adds one scan of `lesson.raw` per document (milliseconds). `escapes.py` and `yamlerr.py` are new; `spec.py`, `check.py`, `cli.py` and `figures/core.py` each gain a few lines.

## Risks

- A legitimate backslash in text (AP CS A: Java `"\n"`). Safe once code is written in backticks (exempt from `LB-ESC-OUTSIDE`); until the math plan renders code spans, backticks print literally but are not blocked. No Geometry or Stats text has a backslash outside math.
- `probable` guesses wrong for an unknown command. Cosmetic: the message still says the character and the single-quote fix.
- A future Python may make invalid escapes (`"$88^\circ$"`) a SyntaxError. Out of scope; `ctl-05` pins the current rule and Python 3.13 only warns.

## Effort and dependencies

M (1 to 2 days): YAML scan and messages S, `yamlerr` S, figure static scan and runtime guard S to M, tests S. Soft dependency on build-gate step 1 (`problems.where`, `cap`, `SpecError`, `guarded`). It can ship first with plain f-strings and move to `problems.line` later.

## Out of scope

`fmt --fix` (shrink plan, uses `repair_text`); the other YAML hints (tab indentation, unquoted colon, `[B] reason`: bounds plan); supporting a literal `\$`; scanning requirements or brief files; a `LB-` code for old messages.

## Done when

- [ ] esc-01 to esc-11 and mk-06 pass; their `today: gap` markers are `today: ok`.
- [ ] No control character can reach `add_math`: the XMLSyntaxError path is unreachable from documents (test with the corpus).
- [ ] `check` on esc-07 prints at most 3 lines and mentions `single quotes`.
- [ ] Controls and the Units 2-3 verification show no new lines.
- [ ] The ERROR text is the whole instruction: no new prose rule is needed in the skills or the cheat sheet, and the single-quote rule can stay one line.
