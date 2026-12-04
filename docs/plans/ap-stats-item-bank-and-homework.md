# AP Stats item bank (all units) and minimal homework (Units 6-10)

Two projects, in order:

1. **Item bank** for all 10 units, built from the `stats-archive` repo and stored in it. Scripts call Bedrock directly: one page per call for extraction, one question per call for tagging and solutions.
2. **Minimal homework** for each lesson in Units 6-10 (32 lessons), built with lesson-builder in `pdf-to-docx` from the bank. Units 1-5 come later and use the same bank.

## Decisions (teacher, Dec 2)

- Released FRQ/MC items may be used **word for word** (with a source citation on the key).
- **Up to 1 review item** per homework (an earlier lesson's target), included when it's useful.
- A homework is 1 page. If the problems need more room to write, it can be **one physical sheet, double-sided (2 pages max)**.
- The bank lives in the **stats-archive repo**.
- The script also **writes a solution for every problem**, as a separate worker running in parallel with tagging.
- **Skip student samples.**

## Design rules

- **One question per LLM call.** No call sees more than one page (extraction) or one question (tagging, solving). Stitching, linking, and indexing are deterministic Python.
- **One file per question, one file per stage.** Extraction, tags, and solution are separate files, so parallel workers never write the same file. The indexes are generated, read-only, and rebuilt by a script.
- **Cheapest model that's reliable for each step.**

  | Step | Model | Why |
  |---|---|---|
  | Extract (OCR + structure) | Haiku 5.5 (`global.anthropic.claude-haiku-5-5`) | well defined, checked by validators |
  | Tag | Haiku 5.5 | classification against a fixed list |
  | Solve | Sonnet 5.5 (`global.anthropic.claude-sonnet-5-5`) | numbers must be right; checked against the MC key / scoring guidelines |
  | Fallback for failed pages | Sonnet 5.5 | one rerun, then flag |

  Agent subagents are only for judgment work: QA spot checks and the homework steps. JSON is enforced through tool use (pydantic schemas).
- **Resumable and cached.** Each call is cached by (input hash, prompt version, model), so a rerun after an error or a prompt change costs only what changed. Every call is logged to `bank/_temp/ledger.jsonl`.

Both models were checked on Dec 2 with the `default-db` profile (`credential_process`), us-east-1, about 0.8 s per call.

## Part 1: item bank (in `stats-archive`)

### Archive inventory (Dec 2)

162 PDFs, 5,468 pages.

| Kind | Pages | In bank? |
|---|---|---|
| FRQ booklets (1998-2026, Form B 2002-2011) | ~630 | yes |
| Scoring guidelines + Form B MS | ~900 | yes (linked to the FRQs) |
| Full / MC exams (`01_Full_Official_Exams`) | 1,329 | yes (MC items + keys) |
| Chief Reader reports | 69 | yes (common errors per question) |
| Student samples (`Sample_Responses/`, `*_Student_Samples_*`, `*_STUDENT_MS`) | ~2,200 | **no** |
| CED, formula sheet, score stats | ~320 | no |

- 7 files have no usable text layer (1997 released exam, 2002 MC, 2007 MC, 2012 MS 1/2, 2015 MC MS, 1997 SG), so vision is required. Every page is sent as the image plus its text layer.
- The text layer on formula pages is screen-reader alt text ("mu sub x bar..."), so the prompt says to trust the image for math.
- Known duplicates: `2012_..._FRQ_ArchiveMirror.pdf`, and possibly `2012_Public_Practice_Exam` vs `STATS_2012_PRACTICE_PAPER`. These are removed in the assembly step.
- Expected size: about 230 FRQs (6 per form) and about 400 MC items, roughly 1,500 parts in total.

### Layout

The code lives next to the data, so the repo is self-contained. `pdf-to-docx` finds the bank through `ITEM_BANK=~/Documents/github/stats-archive/bank` in its `.env`.

```text
stats-archive/
├── .gitignore                     # new: bank/_temp/, .venv/, __pycache__/
├── pyproject.toml                 # new: uv project, script `item-bank` (pymupdf, boto3, pydantic, pyyaml, typer)
├── item_bank/                     # the CLI (one module per step + bedrock.py runner + schemas.py)
├── tests/
└── bank/
    ├── taxonomy.yaml              # lessons 1.1-10.5 + target ids (7.3-a, 7.3-b), from the Math Medic Learning Targets PDFs
    ├── items/
    │   ├── frq/2019/Q1.yaml           # extraction: stem, parts, tables, figures, linked scoring, common errors
    │   ├── frq/2019/Q1.tags.yaml      # tag worker only
    │   ├── frq/2019/Q1.solution.yaml  # solve worker only
    │   ├── frq/2008B/Q4.yaml          # Form B
    │   └── mc/2012-practice/Q07.yaml (+ .tags.yaml, .solution.yaml)
    ├── assets/<item-id>/fig1.png  # cropped figures, 300 dpi, B&W
    ├── index/                     # GENERATED, never hand-edited
    │   ├── items.jsonl            # one line per item: id, one-line summary, parts, tags, solution status
    │   └── by_lesson/7.3.md       # compact candidate list per lesson (what homework planners read)
    └── _temp/                     # pages/, raw/ (per-page JSON), cache/, ledger.jsonl, logs (gitignored)
```

### Files (sketch)

Item (`Q1.yaml`):

```yaml
id: frq-2019-Q1
source: {kind: frq, year: 2019, form: A, question: 1, file: 02_.../2019_AP_Statistics_FRQ.pdf, pages: [5, 6]}
stem: '...'                        # markdown + LaTeX ($\hat{p}$), tables as markdown
parts:
  - {label: a, prompt: '...', figures: [fig1]}
  - {label: b, prompt: '...'}
figures: [{id: fig1, file: assets/frq-2019-Q1/fig1.png, page: 5, bbox: [...]}]
scoring:                           # linked by year/form/question
  file: ...
  sections: [{parts: [a], solution: '...', E: '...', P: '...', I: '...', notes: ['...']}]
mc: {choices: {A: '...', B: '...'}, key: C}   # MC items only
common_errors: ['...']             # Chief Reader report, when one exists
extract: {model: ..., prompt_version: 3, page_hashes: [...], confidence: 0.93, flags: []}
```

Tags (`Q1.tags.yaml`): one entry per part, with `lessons` (primary first), `targets`, `demand` (compute / interpret / justify / design / conclude), `minutes`, `calculator`, `needs_figure`, `difficulty`, and `work_space` (S / M / L, used for the page budget).

Solution (`Q1.solution.yaml`), written in the style of the 4.8 Homework key:

```yaml
id: frq-2019-Q1
parts:
  a:
    answer: '...'                  # what goes on the key, in context, with units
    steps: ['...']                 # formula → numbers → result
    calculator: 'TI-84: 1-PropZInt ... = (0.412, 0.488)'   # when a calculator is used
    scoring_note: 'E needs context + ...'                   # from the linked scoring section
    common_error: '...'
check: {mc_key_match: true, numbers_match_scoring: true, flags: []}
solve: {model: ..., prompt_version: 1, item_hash: ...}
```

### Pipeline (`uv run item-bank <cmd>`)

| # | Command | LLM | What it does |
|---|---|---|---|
| 0 | `inventory` | none | Classify each PDF (frq / sg / mc-exam / mc-key / chief / skip), year, form, pages → `_temp/inventory.json`. Student samples → skip |
| 1 | `taxonomy` | Haiku, 1 call per unit PDF | Math Medic Learning Targets PDFs → `taxonomy.yaml`; teacher skims it once |
| 2 | `render` | none | Page PNG (150 dpi for the model, 300 dpi for crops) + text layer + candidate figure regions (PyMuPDF images + drawing clusters), numbered on an overlay |
| 3 | `extract` | **Haiku, 1 call per page** | Page image + text layer + doc-kind hint → JSON segments: question no., part label, kind (stem / part / table / choices / scoring / key / note), text, `continues_from_prev` / `continues_to_next`, figure region ids. No cross-page context, so all pages run in parallel |
| 4 | `assemble` | none | Stitch segments in page order into one file per question; crop figures; dedupe (normalized text shingles) |
| 5 | `link` | none | Attach scoring sections (year, form, question), MC keys (exam, number), Chief Reader errors |
| 6 | `validate` | none | Schema; 6 FRQs per form; part labels in order; MC has 5 choices and a key letter; every FRQ has scoring; no empty stems. A failed page gets one Sonnet rerun; if it still fails, it's flagged |
| 7a | `tag` | **Haiku, 1 call per item** | Item + cached `taxonomy.yaml` prefix (Bedrock `cachePoint`) → `*.tags.yaml` |
| 7b | `solve` | **Sonnet, 1 call per item** | Item text + its figures + its own scoring section / MC key (same question, so still one-question context) → `*.solution.yaml` |
| 7c | `check-solutions` | none | MC: solved letter = key letter. FRQ: every part answered; the final numbers appear in the scoring solution (within rounding). A mismatch gets one rerun without the scoring section (an independent solve); if it still disagrees, it's flagged |
| 8 | `index` | none | `items.jsonl` + `by_lesson/*.md` |
| 9 | QA | subagents (Sonnet) | Random 5% of items, all flagged items, and every Unit 6-10 tag and solution: compare against the page PNGs and the scoring PDF, fix the file, log it in `_temp/qa.md`. One item per subagent, 4 at a time |

- 7a and 7b share one worker pool (`item-bank enrich` runs both). They depend only on step 6 and write different files.
- Shared runner: a thread pool (default 16, `--workers`), exponential backoff on throttling, credential refresh, `--only 2019`, `--limit N`, and `--dry-run` (prints the cost estimate).

**Cost and time estimate:**

| Step | Volume | Cost |
|---|---|---|
| Extract | ~3,000 pages × ~4k in / ~1.5k out (Haiku) | ~$4 |
| Tag | ~630 items (Haiku) | < $1 |
| Solve | ~630 items × ~4k in / ~2.5k out (Sonnet) | ~$20-25 |
| Fallbacks | | a few dollars |

Total about $30, and about 1 hour of wall time at 16 workers.

### Pilot gate (before the full run)

Run steps 0-8 on 2019 FRQ + 2019 SG, 2008 Form B, and the scanned 2007 MC exam (~90 pages). Check 10 items and their solutions against the PDFs, then tune the prompts. Go if there are no wrong numbers, figures attach to the right question, scoring lines up, MC solve-vs-key agreement is above 95%, and tags look right on most items.

## Part 2: minimal homework, Units 6-10 (in `pdf-to-docx`)

### Scope

32 lessons: 6.1-6.5, 7.1-7.10, 8.1-8.5, 9.1-9.7, 10.1-10.5. Reviews, Day 1, and the Barbie Bungee finale are left out.

### Rule (add to `lesson-style` as an AP Stats homework section; it replaces §5 for these docs)

- **One item per learning target** in `taxonomy.yaml` (usually 2-3), plus **up to 1 review item** on an earlier lesson's target. About 15 minutes.
- **1 page.** Use 2 pages (one sheet, double-sided, `max_pages: 2`) only when the items need more room to write. Never more than 2.
- Each item checks only its target. Everything else is given: summary stats, calculator output, the conditions already checked, the test statistic. For example, a 7.x item gives the p-value and asks for the conclusion in context.
- Released items word for word. A multi-part FRQ is cut down to the part(s) that hit the target. Nothing that repeats another item with new numbers, and nothing that copies the Math Medic handout (its items are the `do_not_reuse` list).
- Key: the bank solution (`*.solution.yaml`) plus a short E/P/I note and the Chief Reader common error, with the source on the key ("2019 FRQ Q1(b)").
- Format follows `units/ap-statistics/unit-4-random-variables/assessments/4.8 Homework.yaml` (assessment doc type, Period 5), but much shorter.

### Setup (orchestrator)

1. `lesson-builder new-unit` for Units 6-10 under `units/ap-statistics/` (Period 5, `lessons: []`, like Unit 4).
2. Copy each Math Medic lesson PDF + answer key into `input/`, then run `lesson-builder ingest` (deterministic).
3. `lesson-builder scaffold <unit> "N.M Homework" --type assessment` for each lesson.
4. Copy bank figures for the chosen items into the unit's `assets/<stem>/`, so the unit stays self-contained.

### Per lesson (subagents, 3-4 at a time, logged in `_temp/specs/wave.md`)

| Step | Who | Reads (minimal context) | Writes |
|---|---|---|---|
| Plan + Write | 1 subagent (default model) | brief, the lesson's targets, its ingested handout + QuickNotes (`do_not_reuse`), `bank/index/by_lesson/N.M.md`, then only the 2-4 item + solution files it picks | `requirements.md`, YAML, figures if needed, build (0 errors, ≤ 4 builds) |
| Audit | read-only subagent | built pages + YAML + the cited item files | `audit.md`, plus a minimality check: each item ↔ one target (review item ↔ an earlier target), no busywork, the second page only if it's needed |
| Fix | resume the Plan + Write session | `audit.md` | YAML |

Plan and Write are merged because a 2-4 item homework is small (`lesson-orchestrator` §2, "small jobs"). Audit stays separate.

### Release (per unit)

`check` → `build` → packets → Drive. Copy the PDFs into `mathmedic-extractor/export/mathmedic/ap-statistics/Unit_0N_*/homework/` and `homework_keys/` so `mathmedic-packet-merger` can place each homework after its lesson.

### Order

Pilot 2 lessons (6.1, 6.2), teacher review, adjust the rule, then the rest of Unit 6 → 7 → 8 → 9 → 10.

## Remaining open item

- None. Sonnet writes the solutions (teacher, Dec 2).

## Status (Dec 2)

- **Built:** `stats-archive/item_bank/` (CLI `uv run item-bank`, 7 tests) and `stats-archive/bank/README.md`, which is the current reference for layout and commands.
- **Changes from the sketch above:**
  - Both models are `global.*` inference profiles.
  - Sonnet doesn't accept a forced `toolChoice`, so it gets `auto` plus an instruction.
  - Figure boxes come back in page-image pixels, then snap to PyMuPDF vector regions.
  - Scoring is stored per question as intent / solution / criteria / notes text, not per E/P/I section.
  - `extract.manual: true` protects hand-fixed items.
- **Pilot** (2019, 2008B, 2007MC: 124 pages, 52 items):
  - After two prompt fixes (MC questions labeled as FRQ stems; answer-key tables), validate shows 0 errors.
  - 5 pages were rerun on Sonnet.
  - All 40 MC keys match the key page, and all 40 MC solutions agree with them. 11 of 12 FRQ solutions agree with the scoring guidelines; 1 is marked review (dotplot readings the guideline doesn't list).
  - Figure crops checked by eye.
  - Pilot cost about $2.
- **Full run (Dec 2): done.** 2,700 pages → 841 items: 282 FRQs and 519 MC after removing 40 duplicates.
  - **Cost:** $17.66 in total, including the pilot.
  - **Fixes after the first pass:**
    - MC questions in practice exams that were labeled as FRQ, caught by the "FRQ numbers never pass 6" rule.
    - Bare (i)/(ii) sub-part labels, and the 2026 "Part B" headings.
    - JSON-string list fields, now decoded.
    - Expired signatures, now retried.
    - Weak-model JSON failures, now escalated to Sonnet.
    - The hand-circled 2015 MC key, read with a key-only Sonnet prompt: 39 of 40 keys.
  - **Validate:** 2 errors left: 2002MC Q38 missing, and one 2012P MC key.
  - **Solutions:** 673 ok, 38 review, 90 unverified. Unverified means third-party sets with no official answers (2018X, 2019X) and the few MC items without keys.
  - **Coverage:** every Unit 6-10 lesson has primary matches except 9.7 (writing an investigative question, which no exam asks).
  - **Next:** homework pilot for 6.1 and 6.2.
- **QA (Dec 2):** three subagent rounds (801, 175, and 50 items). Latest verdicts: 558 ok, 243 fix, 2 incorrect (frq-2024-Q3/Q4, in `bank/quarantine/`). History is in `stats-archive/bank/_temp/qa/wave.md`.
- **Hardening (Dec 2):**
  - new `item-bank lint` with 21 rules: 340 findings → 25 on the real bank;
  - scoring and Chief Reader structure;
  - sub-part and lead-in rules;
  - `textfix` owns escaping;
  - figure dedupe;
  - a second solve for items with no official answer;
  - `off_taxonomy` tags;
  - lessons derived only from targets;
  - verdicts carry the item hash.

  Applied to the real bank. 26 items changed student text and 116 FRQs changed scoring text: send those, plus the 2 quarantined items, to the next QA round. Total spend $42.32.
- **Homework pilot (Dec 2): done.**
  - Output: `units/ap-statistics/unit-6-confidence-intervals-for-proportions/output/Assessments/6.1 Homework*.pdf` and `6.2 Homework*.pdf`, one page each.
  - Rule: `lesson-style` §5b.
  - Builder gaps fixed in `src/`: `\hat`/`\bar`/`\tilde` accents, and "construct … confidence interval" no longer reads as a drawing task.
- **Units 6-7 homework (Dec 3): done.**
  - 6.1-6.5 and 7.1-7.10 are built with keys.
  - All are 1 page, except 6.4 and 7.10 (one double-sided sheet).
  - The wave brief is `units/ap-statistics/_temp/homework_brief.md`.
  - More builder fixes: hat/bar with sub- or superscripts, `\ne`, `\mu \sigma \sum \chi` and other statistics symbols, `check` errors on math that won't render, and "95 percent confidence interval" no longer reads as a drawing task.
  - Open builder gaps: a figure always prints after MC choices; a part with label '' prints a leading space.
- **QA round 5 (Dec 3):** 141 items. Latest verdicts overall: 541 ok, 254 fix, 8 incorrect (quarantined).
  - Three of the eight are regressions from the hardening, to fix next:
    - frq-2005B-Q6: the page-10 data table was dropped;
    - frq-2019-Q1: part (b)'s task was moved into the (c) intro;
    - frq-2019P-Q3: MC explanations were filed as FRQ scoring.
  - Both repos committed: stats-archive 3c0b579; pdf-to-docx 85ce54a, 862713a.
- **Units 8-9 homework (Dec 3): done.**
  - 8.1-8.5 and 9.1-9.7 are built with keys and committed in 605dcfe.
  - Two-page sheets: 8.2, 8.5, 9.2, 9.5. All others are 1 page.
  - Original items: 9.3 part (a) (hypotheses for μ1 − μ2) and 9.7 (investigative question).
  - Builder fix: subscript plus superscript on one base.
  - Open gaps:
    - `check` doesn't catch text running past the right margin, or a key answer printing under the next part;
    - an item takes only one figure;
    - a part with label '' prints a leading space;
    - stars in teacher-notes tables read as italics.
