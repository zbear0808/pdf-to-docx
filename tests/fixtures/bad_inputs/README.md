# Bad-input corpus

Documents a weaker model is likely to write, and what `lesson-builder` should do with each one. Every case is one
fault put into an otherwise good document, with the one-line fix beside it. The corpus is the acceptance test for
the weak-model hardening plans in `docs/plans/weak-model/`.

It was built from a read-only investigation of the tool. Each case was run against the current code, so the
`today` column is what the tool really does now.

## Run it

```bash
uv run pytest tests/test_bad_inputs.py -q                  # about 6 s; no Word, OnlyOffice or LibreOffice needed
uv run python tests/bad_inputs.py                          # table: what the tool does with every case today
uv run python tests/bad_inputs.py --plan escape-lint       # one plan
uv run python tests/bad_inputs.py --case esc-01            # the full output and verdict of one case
uv run python tests/bad_inputs.py --case esc-01 --keep /tmp/esc01   # leave the unit there to run by hand
uv run python tests/bad_inputs.py --update-readme          # rewrite the case table below
```

`--keep` writes a real unit, so you can run `uv run lesson-builder check /tmp/esc01/bad -l bad` yourself.

## How a case is laid out

```text
tests/fixtures/bad_inputs/<prefix>-<NN>-<slug>/
  case.yaml    what it simulates, what the tool should do, what it does today, and the fix
  doc.yaml     the document as the model wrote it (copied to assessments/bad.yaml or lessons/bad.yaml)
  figure.py    optional (copied to figures/bad.py)
```

The harness copies a case into a throwaway unit and runs the real CLI commands in process. `build` runs with a stub
PDF exporter and without the PDF-level checks, so the corpus covers the spec checks, the figure checks, the
renderer, and what `build` publishes, and nothing that needs a real PDF.

### case.yaml

| Key | Meaning |
|---|---|
| `title`, `simulates`, `observed` | prose: what the case is, why a model writes it, what happens today |
| `plan` | the plan that owns the fix: `escape-lint`, `math-dry-run`, `build-gate`, `bounds-presence`, `shrink-surface`; or `control` (must keep working) or `limit` (not automatable) |
| `today` | `gap` (the tool fails the expectation now), `ok` (it meets it), `limit` (documented, not run) |
| `doc_type` | `assessment` (default), `lesson` or `reference` |
| `stage` | where the tool should catch it: `check`, `figs`, `render` or `build` (`all` for clean controls) |
| `expect` | the behavior wanted, below. `any_of: [..]` accepts any one of several |
| `fix`, `fix_figure` | `old`/`new` text pairs that turn the bad document (and figure) into the correct one |
| `setup.sentinel` | put files where an earlier good build would have left them, before the build runs |

### Expected outcomes

| `outcome` | Passes when |
|---|---|
| `error` | the command exits non-zero, no exception escapes, and an `ERROR` line contains every `mention` string (any case) and matches `match`; `max_lines` caps the whole output |
| `warn` | the same, but a `WARN` line is enough |
| `clean` | no `ERROR`, exit 0, no exception (at `stage: all`: `check`, `figs`, `render` and `build` are all clean, and `contains`/`forbids` hold for the rendered text) |
| `blocked` | `build` exits non-zero, nothing new or changed under `output/` (apart from `output/figures/`), and, if `mention` is given, an `ERROR` line says why |
| `renders` | `render_lesson` succeeds and the DOCX text has every `contains` string and none of `forbids` |

An exception that escapes the CLI is never a pass. That is the contract the plans are built on: every problem that
should stop a build is an `ERROR` line that names the item and the token, and the tool never shows a traceback.

## What `today` means

* `gap` cases are strict `xfail`. When a fix makes one pass, pytest fails with `XPASS(strict)`: change that case's
  `today: gap` to `today: ok`. From then on it is a regression test.
* `ok` cases must always pass. They are the defects the tool already catches (`ctl-11` to `ctl-22`) and the good
  documents and legitimate constructs a new lint must not reject (`ctl-01` to `ctl-10`).
* Every case with a `fix:` also has a corrected variant that must stay clean at every stage the case touches, so a
  lint that flags the bad form but also the right form fails a test.

## Add a case

1. Make the folder `<prefix>-<NN>-<slug>/` (lower case) with `doc.yaml`, `case.yaml` and, if needed, `figure.py`.
2. Keep it to one fault. Write the document the way a weaker model would, and write the `fix` that makes it right.
3. Run `uv run python tests/bad_inputs.py --case <id>` and set `today` to what it shows.
4. `uv run python tests/bad_inputs.py --update-readme`, then `uv run pytest tests/test_bad_inputs.py -q`.

## Not covered

* `lim-*` cases are mistakes no check can see (a wrong key, two correct choices, answers under the wrong prompts).
  They document the limit. `answer_expr` and `model:` (shrink-surface plan) are the only way to shrink it.
* PDF-level checks (label drift, clipped key text, actual-size widths, page budgets) have their own tests and need a
  real exporter. Renders in the investigation came from OnlyOffice, not Word.
* Weak-model behavior itself is simulated, not measured. The cases are the mistakes found in the investigation and
  the ones the cheat sheet already warns about.

## Cases

<!-- catalog:start -->
| Case | Stage | Today | What it is |
|---|---|---|---|
| **escape-lint** | | | |
| `esc-01-dq-triangle-times-neq` | check | gap | Double-quoted YAML turns \triangle, \times and \neq into TAB and newline characters |
| `esc-02-dq-frac` | check | gap | Double-quoted \frac becomes a form feed and the build dies on an illegal XML character |
| `esc-03-dq-choices` | check | gap | Double-quoted LaTeX inside a choices list |
| `esc-04-dq-answer` | check | gap | Control character in the key-only answer text |
| `esc-05-dq-fill-label` | check | gap | Control character in a fill-box label |
| `esc-06-dq-guide-notes` | check | gap | Control character in teacher-only guide_notes |
| `esc-07-dq-invalid-escape` | check | gap | Double-quoted YAML with an escape YAML does not know (\circ) |
| `esc-08-json-double-backslash` | check | gap | Doubled backslashes inside single quotes (JSON-style escaping) |
| `esc-09-literal-backslash-n` | check | gap | A literal \n typed inside a single-quoted prompt |
| `esc-10-figure-nonraw-theta` | figs | gap | Non-raw Python string in a figure label ("$\theta$" holds a TAB) |
| `esc-11-figure-nonraw-frac` | figs | gap | Non-raw Python string with \frac in a figure label (form feed) |
| **math-dry-run** | | | |
| `math-01-inequalities` | render | gap | \leq, \geq and \ne are the usual LaTeX spellings but the converter only knows \le, \ge and \neq |
| `math-02-percent-degree` | render | gap | \% and \degree are standard LaTeX but unknown to the converter |
| `math-03-stats-symbols` | render | gap | AP Statistics symbols (\bar, \hat, \mu, \sigma, \sum) are rejected by the converter |
| `math-04-text-styles` | render | gap | \mathrm, \vec and \operatorname are unknown to the converter |
| `math-05-arrows-dots` | render | gap | \Rightarrow, \therefore, \dots and \cdots are rejected |
| `math-06-unbraced-args` | render | gap | Valid LaTeX without braces (\frac12, \sqrt2) crashes the converter |
| `math-07-unknown-command` | check | gap | A LaTeX layout command the converter will never support (\hspace) |
| `math-08-unbalanced-braces` | check | gap | A closing brace is missing inside math |
| `math-09-trailing-caret` | check | gap | An exponent or subscript with nothing after it |
| `math-10-unit-in-math` | check | gap | A unit typed inside math with a space ($5 cm$) |
| `math-11-money-dollar-signs` | check | gap | Dollar amounts written with $ signs |
| `math-12-display-math` | check | gap | Display math with $$ ... $$ |
| `math-13-paren-delimiters` | check | gap | Math written between \( and \) |
| `mk-01-asterisk-multiplication` | check | gap | Multiplication typed with asterisks |
| `mk-02-asterisks-in-code` | check | gap | A code listing with two asterisks (Period 6 AP CS A) |
| `mk-03-backticks` | check | gap | Backticks around identifiers |
| `mk-04-html-br` | check | gap | HTML <br> pasted from the ingest output |
| `mk-05-markdown-image` | check | gap | Markdown image syntax pasted from the ingest output |
| `mk-06-latex-outside-math` | check | gap | LaTeX text commands outside math (\textbf, \vspace) |
| **build-gate** | | | |
| `gate-01-spec-errors-published` | build | gap | build with blocking spec errors still writes the documents into output/ |
| `gate-02-unregistered-figure` | build | gap | build crashes on an unknown figure and hides the check error that predicted it |
| `gate-03-todo-placeholders` | build | gap | A scaffold with its TODO placeholders left in |
| `gate-04-money-warning-blocks` | build | gap | A WARN that means the printed document is corrupt must stop the build |
| `gate-05-earlier-outputs-survive` | build | gap | A failing build must leave the last good outputs alone |
| `gate-06-practice-crash-half-new` | build | gap | A crash while rendering the practice set leaves a new handout beside old practice files |
| **bounds-presence** | | | |
| `bnd-01-mc-without-key` | check | gap | A multiple-choice item with no key letter |
| `bnd-02-distractor-letters` | check | gap | distractors name a letter that is not a choice, and the key letter |
| `bnd-03-rubric-levels` | check | gap | A rubric with two levels (the house rule is 3 to 6) |
| `bnd-04-numbering-gap-duplicate` | check | gap | Hand-numbered items that repeat 2 and skip to 5 |
| `bnd-05-transform-without-key-figure` | check | gap | A transformation task whose figure has no answer layer |
| `bnd-06-non-answer-text` | check | gap | An answer that is not an answer ('TBD') |
| `bnd-07-no-answer-plus-answer` | check | gap | no_answer true together with an answer |
| `bnd-08-draw-in-practice-cell` | check | gap | A draw box inside a practice cell (practice cells ignore draw, table and columns) |
| `bnd-09-table-in-practice-cell` | check | gap | An arrow table inside a practice cell |
| `bnd-10-choices-on-draw-item` | check | gap | choices on an item that also has a draw box |
| `bnd-11-fig-w-too-wide` | check | ok | fig_w 9 (the page is 7.3 in wide) |
| `bnd-12-work-too-tall` | check | gap | work 30 (inches of answer space) |
| `bnd-13-box-too-tall` | check | gap | box 12 (a write-in box taller than the page) |
| `bnd-14-negative-work` | check | gap | A negative work value |
| `bnd-15-choice-cols-too-many` | check | gap | choice_cols 7 on a four-choice item |
| `bnd-18-label-poly-arity` | figs | ok | label_poly given two names for three vertices |
| `bnd-19-wrong-layer-name` | figs | ok | layer="key" (the layers are "given" and "answer") |
| `bnd-20-side-label-vs-length` | figs | ok | Side labels 3, 4, 5 on a triangle drawn 6, 4, 7.2 |
| `bnd-21-angle-label-vs-drawn` | figs | ok | An angle labeled 30 degrees that is drawn at 45 degrees |
| `bnd-22-figure-returns-none` | figs | ok | A figure function that never returns the figure |
| `bnd-23-single-point-p` | figs | ok | P((0, 0)) for a single point (it returns shape (1, 2); P(0, 0) returns (2,)) |
| `bnd-24-typo-key` | check | gap | A mistyped field name (anwser) |
| `bnd-25-invented-fields` | check | gap | Fields the schema does not have (solution, hint) |
| `bnd-26-bad-section-kind` | check | gap | kind warm-up (the kinds are warmup, together, partner, notes, cyu, exit, plain) |
| `bnd-27-choices-as-string` | check | gap | choices written as one string instead of a list |
| `bnd-28-answer-bracket-key` | check | gap | answer: [B] reason (YAML reads [B] as a list) |
| `bnd-29-unquoted-colon` | check | gap | An unquoted prompt that contains a colon and a space |
| `bnd-30-tab-indentation` | check | gap | A TAB used to indent one line |
| `bnd-31-fill-flat-list` | check | gap | fill written as one flat list instead of a list of [label, answer] pairs |
| `bnd-32-part-without-label` | check | gap | A part with no label |
| `bnd-33-duplicate-ids` | check | gap | Two items with the same id |
| `bnd-34-negative-points` | check | gap | Negative points |
| `bnd-35-bad-item-enums` | check | gap | type short and demand medium (type is sr, cr or performance; demand is mem, pwoc, pwc or dm) |
| `bnd-36-id-differs-from-stem` | check | gap | The id inside the file does not match the file name |
| `bnd-37-matplotlib-figure` | figs | ok | A figure function that returns a matplotlib Figure |
| `bnd-38-number-typed-in-prompt` | check | gap | The item number typed into the prompt as well as numbering the item |
| `bnd-39-label-on-a-line` | figs | ok | A side label pinned on top of its segment (offset_pt=0, fixed=True) |
| `bnd-40-union-key-text-too-small` | figs | ok | A key_frame="union" figure whose key image is shrunk by fig_w |
| `bnd-41-custom-text-too-small` | figs | ok | Text drawn with ax.text inside Figure.custom at 5 pt |
| `bnd-42-colour-on-student-copy` | figs | ok | A blue fill on the given layer (student copies print black and white) |
| **shrink-surface** | | | |
| `shr-01-typed-answer-vs-model` | check | gap | A typed answer that contradicts the item's own model (scale is 3/2, the key says 2) |
| **control** | | | |
| `ctl-01-good-assessment` | all | ok | A well-formed assessment with every common item type |
| `ctl-02-good-lesson` | all | ok | A well-formed lesson with every section kind, QuickNotes and a practice set |
| `ctl-03-all-supported-math` | all | ok | Every LaTeX command the cheat sheet says the converter supports |
| `ctl-04-unicode-symbols` | all | ok | Unicode math symbols typed directly (they come out of the ingest step) |
| `ctl-05-figure-string-forms-ok` | figs | ok | Figure string forms that are legal Python (raw, doubled backslash, intended \n, invalid-escape-only) |
| `ctl-06-block-scalar-newlines` | all | ok | A multi-line prompt in a / block scalar (real newlines are legitimate) |
| `ctl-07-bold-italic-markup` | all | ok | Intended **bold** and *italic* markup |
| `ctl-08-spaces-in-math-ok` | all | ok | Spaces inside math that are fine (equations, and units inside \text) |
| `ctl-09-primes-in-single-quotes` | all | ok | Primes written as '' inside single quotes (the documented way) |
| `ctl-10-ordinary-punctuation` | all | ok | Ordinary punctuation, fractions, quotes, colons and commas in plain text |
| `ctl-11-blank-underscores` | check | ok | Underscore blank typed into a prompt |
| `ctl-12-all-of-the-above` | check | ok | "All of the above" as a choice |
| `ctl-13-key-letter-outside-choices` | check | ok | The key letter is not one of the choices |
| `ctl-14-unknown-ref` | check | ok | A {ref:id} that points at no item |
| `ctl-15-points-vs-total` | check | ok | total_points does not equal the sum of the item points |
| `ctl-16-unknown-figure` | check | ok | A figure name that is neither registered nor a file |
| `ctl-17-odd-dollar-sign` | check | ok | A single $ left in a prompt |
| `ctl-18-draw-without-key-figure` | check | ok | A drawing task whose figure has no answer layer |
| `ctl-19-lesson-minutes-over-budget` | check | ok | Item minutes add up to more than the 40-minute period |
| `ctl-20-missing-answer` | check | ok | An item with no answer |
| `ctl-21-narrow-fill-box` | check | ok | A fill box narrower than 0.9 in |
| `ctl-22-figure-text-too-small` | figs | ok | A figure shrunk until its labels print under 7 pt |
| **limit** | | | |
| `lim-01-wrong-key-arithmetic` | - | limit | The key is arithmetically wrong (3x + 5 = 20 gives x = 5, not 4) |
| `lim-02-duplicate-correct-choices` | - | limit | Two choices are both correct (0.5 and 1/2) |
| `lim-03-answers-shifted` | - | limit | The answers of two items are swapped (perimeter 20 and area 25) |
<!-- catalog:end -->
