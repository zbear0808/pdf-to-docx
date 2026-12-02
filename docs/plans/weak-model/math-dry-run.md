# Plan: math and rich-text dry run

## Goal

`check` runs the same tokenizer and the same LaTeX converter the renderer uses, on every string the renderer will print, and reports what would fail or print wrong as an ERROR that names the item and the token. The converter accepts the usual LaTeX spellings. Inline markup that corrupts a printout is fixed in the tokenizer or reported. AP CS A gets real code spans and code blocks.

## Evidence

Corpus (all `gap`): `math-01` to `math-06` (must render), `math-07` to `math-13` (must be ERRORs), `mk-01` to `mk-05` (`mk-06` is the escape-lint plan's rule). Controls: `ctl-03` (every command the cheat sheet lists), `ctl-04` (Unicode math typed directly), `ctl-07` (`**bold**`, `*italic*`), `ctl-08` (spaces that are fine in math), `ctl-09` (primes), `ctl-10` (ordinary punctuation).

Verified on this checkout:
- `latex_to_omml_inner` (`docbuilder.py:73-208`) knows 42 symbols (`SYMBOLS`, `docbuilder.py:23-31`), 8 functions, and 8 structures. Of 208 common commands I tried, 53 convert and 155 raise: `\leq \geq \ne \% \bar \hat \vec \mu \sigma \lambda \omega \sum \cdots \dots \Rightarrow \rightarrow \therefore \mathrm \mathbf \operatorname \cot \sec \csc \binom \in \cup \cap \degree ...`. `\ne` fails and `\neq` works. `\alpha`, `\beta`, `\gamma`, `\delta`, `\phi`, `\varphi`, `\Delta`, `\lt`, `\gt` work, but `api_cheatsheet.md:179` says `\alpha` fails and does not list them.
- Failures are not all `ValueError`: trailing `^` or `_` is `IndexError`, a trailing backslash is `AttributeError` (`docbuilder.py:86-87`), unbraced `\frac12`, `\sqrt2`, `\overline x` are `ValueError: unbalanced braces`. `x}` and `{x` pass silently (`docbuilder.py:202`).
- `add_rich` (`docbuilder.py:223-244`): `3 * 4 * 5` prints "3 4 5" with the 4 in italics. `` `x` ``, `<br>`, `![](x.png)`, `\textbf{}` and `\(x\)` print as written. In `$$x^2$$ now` the leftover `$ now` starts with `$`, so it is sliced as math with `part[1:-1]` (`docbuilder.py:230-232`) and prints `x² no`. `$5 and $3` prints `5and3` in math italics.
- `check._dollar_issues` (`check.py:302-310`): odd `$` is an ERROR, an even count is a WARN, and the advice is wrong for `$5 cm$` ("write '3 dollars'").
- `_prompt_lines` (`render.py:75-80`) puts "(2 pts)" after the whole first string, so after the last line of a multi-line listing.
- `voice.py:23` already treats `$$...$$` and backtick spans as non-prose; the renderer does not.

Units 2-3 (31 documents, 2,740 text fields, 3,663 math spans by the renderer's own split, 3,666 by a plain `$...$` count), measured with throwaway scripts: 0 converter failures; 0 `$$`, backticks, `<br>`, images, `\(`; 6 fields use `*italic*` on purpose (`*Moves:*`); a flanking-aware tokenizer differs from today's `TOKEN` on 0 of 2,740 fields; the money and unit rule below fires on 0 of 3,666 spans.

## Design options

Dry run: (A) a separate validator. Drifts from the renderer. (B, recommended) one tokenizer and converter used by `add_rich` and by `check`. (C) render the whole DOCX inside `check`: faithful but about 1 s per document, and an error carries no item name. C stays as the build's backstop (staging, `add_note` from the build-gate plan).

Converter: widen (F7, recommended) rather than reject. Layout commands stay unsupported on purpose (`\hspace`, `\vspace`, `\newline`, `\begin`); the error says what to use instead.

Asterisks (mk-01, mk-02): (A) ERROR on any `*` pair. (B, recommended) CommonMark flanking rules: `*` opens only when followed by a non-space and not preceded by a letter or digit, closes only when preceded by a non-space and not followed by a letter or digit. `3 * 4 * 5`, `3*4*5`, `a *= 2`, `/* x */` stay literal; `*Moves:*` and `**all**` still work. Passes both corpus alternatives (`renders`).

Code (mk-02, mk-03; Period 6): (A) reject with an ERROR. Cheap, but AP CS A has code in most prompts and choices (the CodeHS source has multi-line code choices). (B, recommended) fenced blocks and backtick spans in any text field, monospace, no new schema field; models already write Markdown. (C) a `code:` field on items. Clean, but one more field to teach, and choices still need inline code.

## Changes

1. New `src/lesson_builder/symbols.py`: one table, `SYMBOLS: dict[str, Sym]` with `Sym(glyph, kind, note)`, plus `FUNCTIONS`, `ACCENTS`, `STYLES`, and `cheatsheet_md()`. `docbuilder.SYMBOLS` becomes `{cmd: s.glyph}` (`_measure_rich` still iterates it, `docbuilder.py:314`). Added: `\leq \geq \ne \lnot \mp \ast \star \bullet \in \notin \subset \subseteq \supset \supseteq \cup \cap \emptyset \varnothing \forall \exists \neg \land \lor \wedge \vee \partial \nabla \sum \prod \int \simeq \equiv \propto \nparallel \measuredangle \mid \nmid \{ \} \lbrace \rbrace \lfloor \rfloor \lceil \rceil \langle \rangle \| \Box \blacksquare \diamond`; arrows `\rightarrow \leftarrow \Rightarrow \Leftarrow \Leftrightarrow \Longrightarrow \implies \iff \mapsto`; dots `\dots \cdots \ddots \vdots`; Greek `\epsilon \varepsilon \zeta \eta \iota \kappa \lambda \mu \nu \xi \rho \sigma \tau \upsilon \chi \psi \omega \Gamma \Theta \Lambda \Xi \Pi \Sigma \Upsilon \Phi \Psi \Omega`; `\% \# \& \_ \degree \therefore \because \; \: \! \qquad \displaystyle \textstyle`; functions `\cot \sec \csc \sinh \cosh \tanh \exp \max \min \lim \sup \inf \det \gcd \deg`. `lesson-builder symbols` prints the table. `api_cheatsheet.md` section 6 is generated between `<!-- symbols:start/end -->` markers, and a test regenerates it and compares (this removes the wrong `\alpha` line and the stale "`\ne`, `\leq` fail" list).
2. `docbuilder.py` converter:
   - `class MathError(ValueError)` with `kind` (`cmd`, `brace`, `arg`, `syntax`), `cmd`, `expr`, `hint`. The message keeps the prefix `unknown latex command` (`tests/test_lesson_math.py:23`).
   - `_arg(s, i)`: a `{...}` group, or one token (a digit, a letter, or `\command`). Used by `\frac`, `\dfrac`, `\tfrac`, `\sqrt`, `\overline`, `\overrightarrow`, `\overleftrightarrow`, accents. `\frac12` is `\frac{1}{2}`; `\text` still needs braces.
   - Dangling `^`, `_`, `\sin^`, a trailing backslash, an unclosed `{`, an unmatched `}`: `MathError`, never `IndexError` or `AttributeError`.
   - Accents `\bar \hat \widehat \tilde \vec \dot` as `m:acc` with combining characters; `\mathrm \mathbf \mathit \operatorname \textbf \textit` as an upright (bold) run that keeps inner spaces; `\mathbb{R}` as ℝ ℕ ℤ ℚ ℂ; `\binom` as `m:f` with no bar. `\sum` is a glyph for now; limits placement is out of scope.
   - Unknown command hints: a small `HINTS` map (`\hspace`: "no spacing commands; use \quad or a space after \"; `\begin`: "matrices are not supported; use a table") and `difflib.get_close_matches` over the table (`\triange` -> `\triangle`).
3. New `src/lesson_builder/richtext.py`:
   - `tokenize(text) -> list[Seg(kind, text)]`, kinds `text, math, bold, italic, code, codeblock`. Order: fenced block, backtick span, `$...$` (no `$` inside), flanking `**` and `*`, text. An unmatched `$` stays text (fixes the `part[1:-1]` slice, math-12's stray `$`).
   - `walk_strings(lesson) -> Iterator[(where, text, role)]` over every field `add_rich` receives: title, framing, materials, directions, notes_title, QuickNotes strings and blocks, section title/sub/intro/box/bank, item and part `label`, `prompt` (string or list), `steps`, `choices`, `fill` (label and answer), `frame` (all three cells), `answer` (string or list), `rubric` `desc`, `table` (header, row_label, answers), `columns`, `proof` (given, prove, cells and `Blank` parts), `draw.key_note`, practice title, headings and explicit `selected` pairs, `distractors` values, `plan`, `guide_notes`. Practice cells and parts recurse.
   - `check_text(lesson) -> list[str]`: for each string, `tokenize`, run `latex_to_omml_inner` on every math segment in `try`, and apply the markup rules. One issue per distinct problem per field.
4. `docbuilder.add_rich` iterates `tokenize` segments. Code runs use `CODE_FONT = "Courier New"` at body size minus 1 pt, no math or emphasis inside. A code block is one paragraph per source line with leading spaces turned into no-break spaces, tabs into four, a light gray fill (prints in black and white). `_measure_rich` (`docbuilder.py:307-328`) measures code at 0.6 em per character and skips `*` only where it is markup.
5. `render._prompt_lines` (`render.py:75-80`): the point suffix goes after the first line of the first prose string (`str.partition("\n")`), or on its own line when the string starts with a code block. List prompts are unchanged.
6. `check.py`: call `richtext.check_text` early in `check_spec`; delete the `_dollar_issues` calls (`check.py:414-415`) and keep the odd-`$` ERROR text (`ctl-17` mentions `odd`).

Rules in `check_text` (all ERROR unless noted; none can be waived):

| Code | Fires on | Message (example) |
|---|---|---|
| `LB-MATH-CMD` | unknown command | `ERROR LB-MATH-CMD bad item 1 prompt: unknown LaTeX command \hspace in '$x = 5 \hspace{1cm} y = 6$'. No spacing commands: use \quad.` |
| `LB-MATH-BRACE` | `{` never closed, `}` extra | `... unbalanced braces in '$\frac{1}{2$': a { is never closed.` |
| `LB-MATH-ARG` | dangling `^`/`_`, missing argument | `... '$x^$' ends with ^ and nothing after it. Write x^2 or x^{10}.` |
| `LB-TEXT-DISPLAY` | `$$` | `... $$...$$ display math is not supported. Use single dollar signs: $\frac{x^2}{x}$.` |
| `LB-TEXT-DELIM` | `\(`, `\)`, `\[`, `\]` | `... '\(' is not a math delimiter here. Use $...$.` |
| `LB-TEXT-UNIT` | a span that is only a number, a space and a word (`$5 cm$`) | `... '$5 cm$' has a space in math, which is dropped (prints 5cm in italics). Write '$5\text{ cm}$' or put the unit outside the dollar signs.` |
| `LB-TEXT-MONEY` | two or more lowercase words in a span, or a span of digits followed by a digit | `... '$5 and a snack costs $' looks like money, so it prints as math ("5andasnackcosts"). Write 5 dollars in words.` |
| `LB-TEXT-HTML` | `<br>`, `<b>`... | `... '<br>' prints as text. For a new line use a list: prompt: ['Find $x$.', 'Then find $y$.'].` |
| `LB-TEXT-IMAGE` | `![alt](path)` | `... Markdown image '![triangle](assets/fig1.png)' prints as text. Put the file in figure: assets/fig1.png.` |
| `LB-TEXT-TICK` | unclosed backtick or fence | `... a backtick is never closed.` |

`LB-ESC-OUTSIDE` (escape-lint plan) skips `\(`, `\)`, `\[`, `\]`, which this plan reports. The money rule works on the span as written, after removing `\text{...}` and commands: `$AB \cong CD$` has no lowercase words and passes. The unit rule uses the old `\d[\d.,]*\s+[A-Za-z]{2,}` shape on the whole span, so `\frac{1}{k}` and `1 \cdot AB` do not match (a first draft that stripped commands first did: 5 false hits on Units 2-3, fixed; the final rule fires 0 times on 3,666 spans).

Cross-plan note: **gate-06 conflicts with math-01.** gate-06 requires `\leq` to stop a build; math-01 requires `\leq` to render. Once math-01 passes, gate-06 builds and publishes. Ask the corpus owner to change gate-06's `\leq` to `\hspace{1cm}` (which math-07 pins as unsupported).

## Tests

- `tests/test_math_convert.py`: every entry of `symbols.SYMBOLS` converts and its glyph is in the OMML text; unbraced `\frac12 \sqrt2 \sqrt x \overline AB`; each dangling case raises `MathError`, not `IndexError`; accents give `m:acc`; `(x+1)^2` unchanged from today.
- Golden guard: run old and new `latex_to_omml_inner` over every math span of `tests/fixtures/**` and compare strings (must be equal). Manual version for the teacher's units: a 10-line script that dumps `{doc, path, span: OMML}` before and after, then `diff`.
- `tests/test_richtext.py`: tokenizer table (the 12 asterisk and `$` strings in this plan, code spans, fences, unmatched `$`), `add_rich("$. (2 pts)")` prints `$. (2 pts)` as text, code runs use the code font, `_prompt_lines` puts the suffix after the first line.
- `tests/test_walker_coverage.py`: run `tests/fixtures/kitchen_sink` through the real renderer with `add_rich` patched to record every math span; every recorded span must be in `walk_strings` output. A new field the walker misses fails this test.
- `tests/test_cheatsheet_sync.py`: the generated block equals the file.
- Edit: `tests/test_lesson_checks.py::test_money_and_odd_dollars` asserts WARN (build-gate plan changes it to ERROR).

Corpus flips: math-01 to math-13 and mk-01 to mk-05 (18). Slice 1 (widen plus dry run) flips math-01 to math-09. math-11 already flips with the build-gate plan's step 1 (money WARN becomes ERROR, same line). Slice 2 (tokenizer, markup rules) flips math-10, math-12, math-13, mk-01, mk-02 (its `renders` alternative only needs `a * b * c` kept), mk-04, mk-05. Slice 3 (code spans) flips mk-03 through the `renders` alternative (`withdraw` shown, no backtick printed). Guards: ctl-03, ctl-04, ctl-07, ctl-08, ctl-09, ctl-10 and every `fix:` variant.

Verify on Units 2-3 (README command): `grep -cE "LB-MATH|LB-TEXT"` on both outputs must print 0, and the OMML golden diff must be empty.

## Rollout and compatibility

All additive. Anything that built before converts to the same OMML (golden test). The only behavior change in existing text is `*` handling: a `*...*` pair with a space inside the delimiter, or inside a word, is now literal. No field in Units 2-3 is affected. Money and unit lines become ERRORs (build-gate plan owns the severity). The cheat sheet loses its hand-written symbol list.

## Risks

- Word and OnlyOffice may draw `m:acc` over a single letter differently. Not checked visually; verify `\bar{x}`, `\hat{p}`, `\vec{AB}` once in Word before release.
- The walker can miss a new field. The coverage test is the guard.
- Courier New is missing on some Linux machines (LibreOffice substitutes Liberation Mono; widths match).
- Flanking rules differ from the old regex for `* x *` (never written on purpose).

## Effort and dependencies

L, in three slices: widen plus dry run (M), tokenizer and markup rules (S to M), code (M). Soft dependency on the build-gate plan's `problems.line` and `where`; independent of the other plans. The escape-lint plan's `probable()` reads `symbols.SYMBOLS`.

## Out of scope

Matrices, `cases`, `aligned`, `\\`; stacked limits for `\sum`; a group base for `(x+1)^2` and growing `\left(`; syntax highlighting or line numbers in code; a literal `\$`; Markdown tables in student text.

## Done when

- [ ] math-01 to math-13 and mk-01 to mk-05 pass and their markers are `today: ok` (gate-06 after its one-word change).
- [ ] `check` reports every math failure the build would hit; no `IndexError`, `AttributeError` or `ValueError` from the converter reaches the CLI.
- [ ] `symbols.SYMBOLS` is the only symbol list; the cheat sheet block is generated and tested.
- [ ] The golden OMML diff for Units 2-3 and the fixtures is empty.
