# lesson-builder API cheat sheet

Checked against `src/lesson_builder/` (Nov 25). If this sheet and the code disagree, the code wins. Field reference: `templates/unit/lessons/example.yaml`, `templates/unit/assessments/example.yaml`.

## 1. Commands (repo root, `uv run lesson-builder ...`)

| Command | What / flags |
|---|---|
| `new-unit DEST --course C --unit N --title T [--period P]` | unit folder from `templates/unit`; DEST empty or missing |
| `scaffold UNIT STEM [--type lesson\|assessment\|reference] [--forms A,B,Retake] [--title T] [--force]` | skeleton YAML (loads and builds; open spots say TODO), `figures/<stem>.py`, `_temp/specs/<stem>/requirements.md` + `changes.md`; adds the file to `unit.yaml` if no glob covers it. With `--forms`: one `<STEM> <form>.yaml` each (set/form/parallel_to filled), one shared `requirements.md` |
| `brief UNIT STEM --step plan\|figures\|write\|audit` | writes `_temp/specs/<stem>/brief_<step>.md`: inputs, files the step owns, schema subset, examples, done condition, reply format |
| `ingest SRC... -o OUT [--no-render]` | DOCX/PDF to Markdown with math, `_media/`, `_pages/` |
| `figs UNIT [-l STEM]... [--no-sheet] [--force]` | figures only (seconds): lint, print size, `_temp/figures/<stem>_sheet.png` (only `figs` writes the sheet; `build` doesn't) |
| `build UNIT [-l STEM]... [--strict] [--force-figures] [--no-packets] [--no-fit] [--no-retain]` | figures, DOCX, PDF, fit, checks, page-fill report, **retain + verify**, renders, diff; packets only without `-l` |
| `check UNIT [-l STEM]... [--no-outputs\|--spec-only]` | spec checks (incl. answer cues, white space beside stacked figures, boxes that fit their column) + checks of existing output: pages, key answers, student/key label positions (0.5 pt), key text Word cut off, a box wider than its cell (DOCX), actual-size figure widths (0.3 mm), page fill, two-cell row balance. `--spec-only` (= `--no-outputs`) reads no PDFs: seconds, run it after every YAML edit |
| `resolve UNIT [-l STEM]...` | resolved document + exact model facts in `_temp/specs/<stem>/resolved.json`; no figures or Word |
| `check-pdfs STUDENT.pdf KEY.pdf [--max-pages 3]` | any student/key pair |
| `retain UNIT [-l STEM]... [--verify-only]` | figure bundle `output/figures/<stem>/` + README (build runs it) |
| `integrity UNIT --set GLOB... [--vs GLOB...]` | forms share no letters, numbers, MC key positions; `--vs` docs (review, notes) reuse nothing from the set; also each doc's `do_not_reuse` |
| `tidy UNIT [--apply]` | lists Word temp files, `__pycache__`, stale diffs (deleted with `--apply`); reports orphan assets, unused figures, unlisted YAML, orphan figure files, redundant `work:` lines (never deleted) |
| `status UNIT [--checks]` | one row per document: handoffs (req/cha/aud), open Must fix, GAP lines, built x/y, PDFs, stale, figures retained (+ errors/warnings) |
| `packet UNIT [-l STEM]... [--order by-lesson\|lessons-first] [--name PREFIX]` | rebuild duplex packets from existing outputs; with `-l`, a packet of just those lessons in that order (`lessons-first`: all handouts, then all practice; keys the same way) |

`-l` matches the file stem or `id`; repeatable. Exit code 1 means errors. Quote stems with spaces.

**Build log lines to read:** `<id> handout 3p/3: p1 0.4 in [1-3]; p2 ...` (slack and items per page), `WARN handout p2: 2.1 in empty while p1 is full; page break before ...`, `handout OVER: item 7 starts p4 (budget 3)`, `p4 starts after a page break` (shrinking won't help), `WARN key: item 5 is on key p2 but student p1`, `item 4: the key answer needs 0.57 in; work gives 0.50 in, so both copies get 0.57 in` (workspace grew to hold the key answer; it can push items to the next page), `figures retained: <dir> (N files)`, `pages to review`. Growth lines are log lines, not counted errors. Uneven fill (`p2: 2.1 in empty while p1 is full`) and student/key page mismatches are counted WARNs (section 5, White space).

**Output checks (`build` and `check`):** every item and part label must start within 0.5 pt of the same spot on the student copy and the key; the ERROR names the first label that moved on each page, so the cause is the content just above it. Each key answer's closing words must be in the key PDF (Word drops text that overflows a fixed box). Figures drawn with `Figure(actual_size=...)` must print within 0.3 mm of their drawn width. Don't measure these by hand.

**Answer cues (`check`, WARN):** a box label or the prompt that states the correspondence a box asks for ("Scale factor from NPQ to RST" above `QNP ~ ___`); a box label that prints a short answer; another item that prints this item's correspondence, or (assessments) a distinctive answer number (a fraction, decimal, or whole number over 20); a later figure that draws in black what an earlier item's key adds. Point names keep their subscripts (`A_2` and `A_7` differ; index digits aren't values) here and in `integrity`.

## 2. Unit layout

```text
unit.yaml                 course, unit, unit_title, period, budget{minutes:30, handout_pages:3, practice_pages:2},
                          lessons: [3.1.yaml, ...], assessments: [assessments/*.yaml], targets: [...], figures: figures.py
lessons/<id>.yaml         one per lesson
assessments/<stem>.yaml   one per form (A, B, Retake); doc_type assessment | reference
figures/<stem>.py         per-document figures; <stem> = YAML file stem exactly ("Unit 3 Test A.py")
figures/_helpers.py       `_` files are not documents; `from _helpers import ...`
figures.py                legacy shared figures, seen by every document
assets/                   images; `figure: assets/x.png` (relative to the unit dir)
_temp/figures/<stem>/     <name>.png, <name>_key.png (answer layer only), <name>.json (meta + labels)
_temp/specs/<stem>/       requirements.md, changes.md, audit.md, brief_<step>.md
output/Lesson <id>/       Student Handout, Lesson Key, Practice Problems, Practice Key, Teacher Guide
output/Assessments/       <id>, <id> Key, <id> Teacher Notes (if plan, guide_notes, distractors, or blueprint)
output/Reference/         <id> (no key)
output/figures/<stem>/    retained PNGs + README (item -> figure -> file:function, helpers, regenerate commands)
```

A document sees `figures.py` names plus its own `figures/<stem>.py` (own file wins). Name figures `<stem>_<item>`.

## 3. YAML quick reference (unknown keys are errors)

**Document:** `id` | `doc_type` lesson*/assessment/reference | `title` | `notes_title`, `framing` (required for lessons) | `materials` | `directions` | `total_points` (= item + part points) | `max_pages` | `numbering: manual*|auto` | `headings: all*|warmup` (warmup: lessons print only a plain "Warm-up" heading; problems run on with no section headings; use it for every lesson) | `numbering_after_notes: restart*|continue` (continue: the in-class practice after the QuickNotes keeps counting, and `{ref:}` reaches across the notes; use it for every lesson) | `targets: [{id, understand, able_to, standard}]` (adds to unit `targets`) | `set`, `form`, `parallel_to`, `do_not_reuse: [globs]` | `source` | `sections` | `quicknotes` | `notes_height` 2.2 | `notes_figure`, `notes_fig_w` 1.8 (figure inside the QuickNotes box, right of the notes) | `practice` | `plan` | `guide_notes`. `header_right` is deprecated (WARN; the builder prints Name / Per / Score).

**Section:** `kind` warmup/together/partner/notes/apply/plain (`apply` = the in-class practice after the QuickNotes; cyu/exit are legacy closing checks) | `title` | `sub` | `intro` | `box` | `bank: [...]` (boxed, ` | ` separated) | `target` | `columns: 1|2` (2: items two per row; draw/table/columns items full width) | `items` | `page_break_before`. `notes` starts the QuickNotes page (`new_page: false` keeps QuickNotes on the same page, no second header: use it when a short lesson would otherwise leave a mostly empty page); numbering restarts after it unless `numbering_after_notes: continue`.

**Item** (Part shares the starred fields):

| Field | Default | Notes |
|---|---|---|
| `n` | None | "1" prints "1."; `numbering: auto` fills it (warm-up stays unnumbered; `n: ''` skips one) |
| `id`* | None | `{ref:id}` prints "Problem 4", `{num:id}` prints "4" (parts: "4b") in any text, including `plan`; unknown id is an ERROR |
| `model` | None | checked `scaled_rectangles` givens; requires item `id`; `{value:id.scale}` / `{value:id.answer}` resolve before rendering (see docs/lesson_builder.md) |
| `minutes` / `points`* | 0 / None | lessons: minutes ≤ budget; points print "(2 pts)" |
| `prompt`* / `steps` | "" / [] | `steps` print "Step 1: ..." under the prompt |
| `figure` / `key_figure` | None | registered name or path; an unknown name is a check ERROR |
| `fig` / `fig_w` | None | `fig: small\|medium\|wide` = 1.6 / 2.4 / 3.4 in; `fig_w` wins; neither = drawn width |
| `layout` | side | `stacked` = image under the text |
| `layout_ok` | None | `layout_ok: "<reason>"` waives the white-space checks for this item or practice cell (stacked figure, short one-cell row, unused room in a two-cell row). Say why, e.g. `'the room beside the figure is the drawing space'` |
| `choices`* / `choice_cols`* | None / 1 | 3-4 choices, at most 10 |
| `key`* / `select_all`* / `distractors`* | None / false / {} | `key: C` (or `'B, C, E'`); prints `[C]` before `answer` unless it starts with `[`. `distractors: {A: 'added instead of multiplied'}` |
| `answer`* | None | str or list. MC without `key`: `'[B] reason'` |
| `rubric`* / `scoring`* | [] / None | `rubric: [{level: 4, desc: '...'}]` (3-6 levels) on the key and Teacher Notes; `scoring: epi` (AP Stats) |
| `target`* / `type`* / `demand`* / `standard`* | None | `type` sr/cr/performance; `demand` mem/pwoc/pwc/dm; assessments get a Blueprint table in Teacher Notes |
| `work`* | see below | blank inches |
| `fill`* / `fill_cols`* / `box_w`* | None / one row / 1.3 | `[['$x =$', '15']]`. A row wider than its column (beside a side figure, in a grid cell) prints fewer columns, then wraps the label and shrinks the box (not under 0.9 in); `check` WARNs when the box prints narrower than `box_w` and ERRORs when it can't fit |
| `frame`* / `frame_box_w`* | None / 1.1 | rows `[before, answer, after(, w)]` or `{before, answer, after, w}`. Too wide for its column: the text wraps, then the box shrinks (as `fill`) |
| `box` / `table` / `columns` / `draw` / `parts` | None | write-in box; arrow table; notice/wonder; steps + drawing box; a./b. |
| `proof` | None | two-column proof: `given`, `prove`, `rows: [[statement, reason], ...]`; a cell `{ans: '...'}` is a blank (red on the key), `{before: '$\triangle KBQ \cong \triangle$', ans: '$ABQ$'}` prints `before` then the blank; `statement_w` 0.55, `height` 0.38. Works in practice cells and on parts (`parts: [{label, prompt, proof}]`) |
| `source`* / `after` / `page_break_after` / `no_answer`* | | provenance; 0.08; false; false |

**`work` default** (render `_work`): explicit value wins; else 0 if the item has `fill`, `frame`, `box`, `parts`, `table`, `columns`, `draw`, or `proof`; 0.2 with `choices`; else 0.8 (part 0.6). Don't write `work:` lines equal to the default (`tidy` reports them). Figure-only items still get 0.8.

**Workspace is one fixed height on both copies.** `work`, `box`, and `draw.height` print as exact-height slots; the key's red answer goes inside. When the key answer needs more room than the field gives, the builder makes the slot taller on **both** copies (build log: `the key answer needs ...`) so later items still line up. A long worked answer under a `fill`/`frame`/`parts` item (work 0) therefore adds blank space to the student copy: shorten it or plan for it with `work:`.

**Table:** `header`, `answers` (one fewer), `row_label` "Lands on", `first_w` 1.45, `height` 0.42. **Columns:** `headers`, `answers` (list per column), `height` 0.85, `italic`. **Draw:** `height` 3.0 (prints at this height, min 1.2 in; grows only when the key drawing needs more), `steps_w` 3.05, `key_figure`, `key_fig_w` 2.5, `key_note`.
**Practice:** `title`, `rows: [{cells: [Item, Item?], heading?, page_break_before?}]`, `selected: auto | ['1', '4', '6a'] | [['1', 'D'], ...]` (bare numbers take the item's `key`/`answer`), `font_size` 10.5. Cells ignore `draw`, `table`, `columns` (`proof` works). A one-cell row lays out like a full-width handout item: its figure goes to the right of the text (`layout: side`, the default; room 7.3 − 1.15 in), and fill boxes, frames, parts and workspace go under the text beside it; `layout: stacked` puts the figure under the text. In a two-cell row the figure always prints under the text.
**QuickNotes:** strings, or blocks `{target: LT1, title: '...', bullets: ['...']}` (bold heading + bullets).

## 4. Figures API (`from lesson_builder.figures import ...`)

**Shared numeric data:** `schema_version: 1` is optional on legacy documents. On an item, use
`model: {kind: scaled_rectangles, source_name: M, image_name: N, source_known: 8, image_known: 12, given_other: 10}`
with a stable `id`. `known_axis: height|width` (default height), `given_on: source|image` (default source).
Use `{value:id.fact}` in document text; `|decimal1`, `|decimal2`, `|comma2` select rounded formats. The default
returns exact TeX without `$`. Supported facts and a complete example are in `docs/lesson_builder.md`.
Figure functions call `resolve.model_for_figure(__file__, item_id)` and
`figures.comparison.scaled_rectangles(model, width_in=3.0, height_in=1.5)`; they never repeat the givens.
`comparison.split_triangle` is the labeled side-splitter view from the Unit 3 pilot; `line_family` draws
named lines clipped to a box, and `parallel_names(lines, reference)` computes the matching line set.

`Figure(width_in, height_in, name=None, key_frame="same", actual_size=None)`: one x/y scale. `layer="given"` is black (student + key), `layer="answer"` red (key only). Tick/arc/right-angle sizes are data units; `offset_pt` and `size` are points.
`actual_size="cm"` (or `"mm"`, `"in"`): one data unit prints as 1 cm, for ruler and tracing tasks. Leave out `width_in`/`height_in` (the canvas fits the drawing) and leave `fig_w`/`fig` out of the YAML (ERROR otherwise; a draw item's key figure prints at its drawn width unless `key_fig_w` is set). `check` measures the printed width in the PDF. Tell students to print at Actual size / 100%.
`key_frame="same"`: student and key share one frame (blank room where the answer goes). `key_frame="union"`: the student frame fits the given ink; the key keeps the scale and grows to fit the answer ink (replaces separate `_key` figures; the key prints wider).

| Method | Signature (defaults) |
|---|---|
| `poly` | `(pts, closed=True, layer, lw=None, dashed=False, fill=None, hatch=None)` |
| `seg` / `dots` / `grid` | `(a, b, layer, lw, dashed)` / `(pts, layer, size=14)` / `(x0, x1, y0, y1, step=1, lw=0.3, layer)` |
| `label` | `(pt, text, layer, direction=None, center=None, offset_pt=10, size=None, italic=True, fixed=False)`; italic wraps in `$..$` |
| `label_poly` | `(pts, names, layer, overrides=None, offset_pt=10)`; names `"ABC"` or list (None skips); overrides `{name: direction}` |
| `side_label` / `angle_label` | `(a, b, text, center, layer, offset_pt=10, italic=False, size=None, fixed=False)` / `(vertex, p1, p2, text, dist=None, layer, size=None, fixed=False)` (raw text: `'$40^\circ$'`) |
| `text` / `arrow` | `(pt, s, layer, size=None, fixed=False)` / `(a, b, layer="answer", dashed=True)` (**default layer answer**) |
| `ticks` / `parallel_marks` | `(a, b, n=1, layer, size=0.12)` / `(a, b, n=1, layer, size=0.13)` |
| `arc` / `right_angle` | `(vertex, p1, p2, n=1, r=0.35, layer, gap=0.07)` / `(vertex, p1, p2, size=0.18, layer)` |
| `custom` | `(fn, layer="given", extent=None, pad_pt=0)`: `fn(ax, color)` draws with matplotlib in data units; pass `color` to every artist; frame from `extent=[(x0,y0),(x1,y1)]` or the data limits (text doesn't count); keeps layers, trim, sidecar, lint |

Labels place themselves (requested spot first, then rotated or farther spots); lines under 0.6 pt are not obstacles; `fixed=True` keeps the spot. A label that still touches a line, dot, arrow or label is a `figs` ERROR, and `fixed=True` does not clear it. Colour on the student copy is an ERROR. Mixed prime styles (`A'` vs `A^{\prime}`) are a WARN. Default label 13 pt. Printed pt = text pt × placed width / drawn width, on the student copy and on the key copy (a `key_frame="union"` key is wider, so the same `fig_w` prints it smaller). Text from `custom` counts too. Under 7 pt is an ERROR, under 8 a WARN. A figure wider than its room is an ERROR: 7.3 in for a full row, 7.3 − 1.15 for `layout: side` (also a one-cell practice row), 7.3 / cells − 0.12 for a two-cell practice row or a two-column cell. Numeric side labels of one shape that don't match the drawn lengths (10%), or an angle label more than 5° off, are a WARN. Use `Figure(..., to_scale=False)` only for a figure that is meant to be not to scale. The `.json` sidecar lists label texts (integrity reads them) and `key_width_in`.

Figure-file mistakes are one `ERROR figures/<stem>.py:<line> (figure <name>): ...` line, and that document is not built: `O = P((0, 0))` (write `P(0, 0)`), a `layer` other than `"given"` or `"answer"`, `label_poly` with the wrong number of names, a function that doesn't `return f`, or a matplotlib figure instead of `Figure`.

**Geometry (`lesson_builder.figures`).** Transforms return `(N, 2)` arrays, even for one point.

| Helper | Returns |
|---|---|
| `P(*pts)` | `P((0,0),(4,0))` is (2,2); **`P((0,0))` is (1,2)**: use `P(0,0)` for one point |
| `rotate(pts, deg, about)` / `reflect(pts, p1, p2)` / `translate(pts, v)` / `dilate(pts, k, center=(0,0))` | (N,2); rotate is CCW degrees |
| `fit_rigid` / `is_rigid_image` / `needs_reflection` / `orientation` / `signed_area` | rigid copy / bool / bool / ±1 / float |
| `dist` / `midpoint` / `angle_deg(vertex, p1, p2)` / `cross2(u, v)` | float / (2,) / 0-180 / float |
| `similarity_ratio(src, img)` / `correspondence` / `congruence_statement` / `ssa_triangles` | k or None / dict / str / (long, short) |
| `is_parallel(a, b, c, d)` / `collinear(*pts)` / `on_ray(origin, through, p)` | bool (scale-free tolerances) |
| `foot(p, a, b)` / `extend(a, b, box, ray=True)` | (2,) / (2,2) clipped to `box=(x0, x1, y0, y1)` |
| `law_of_sines_side(known, opp_known, opp_want)` / `triangle_from_angles(A, B, angA, angB, above=True)` / `triangle_sas(a, b, ang_at_a, side_len, above=True)` | float / (3,2) [A, B, C] |
| `assert_dilation(center, src, img, k)` / `assert_similar(src, img, k=None)` / `assert_lengths([(a, b, label), ...], tol=0.03)` / `assert_distinct(angles, min_deg=4)` | AssertionError with the bad point or pair |
| `mark_congruent(f, groups, layer, size=0.12, r=0.35)` | ticks for segment groups `((a,b),(c,d))`, arcs for angle groups `((v,p1,p2),...)`; n counts up per group |
| `mark_parallel(f, segs, n=1, layer)` | chevrons on each `(a, b)` |
| `vertex_directions(pts)` | outward unit vector per vertex |

Templates (return `(Figure, info)` except `rotation_build`): `congruent_pair(src, names, motion, names_img, offset, marks)`, `rotation_build(tri, names, image_name)`, `reflection_build(tri, p1, p2, names, image_names=None, answer=True, marks=True, line_name=None)`, `dilation_task(pts, k, center, names, grid=None, rays=True, center_name="P", overrides=None, ray_past=0, lattice=None)`, `side_splitter(tri, t, names, split_names="DE", seg_labels=None, marks=False)`, `rect_pair(w, h, k, names=("M","N"), labels=None)`. Each asserts its own math; add `width_in`/`height_in` to size.

**Subject modules** (import from `lesson_builder.figures.<module>`; every helper takes `layer`):

| Module | Helpers |
|---|---|
| `coordinate` | `sc = axes(f, x0, x1, y0, y1, step=1, labels_every=1, grid=True, arrows=True, names=("x","y"))` first (returns the `Scale`, also `f.coord_scale`), then `plot_points(f, pts, names, coords=False)`, `plot_line(f, m, b, x0, x1, dashed)`, `plot_fn(f, fn, x0, x1, n=200, lw=1.3)`, `read_off(f, x, y=None, fn=None, layer="answer", to="xy")` (dashed lines from the point to both axes + dot), `slope_triangle(f, p, q)` (returns slope), `num_label`, `fmt(v, thousands=False)`. All take data units. **Different x and y scales** (0-15,000 by 0-16): keyword args `xstep=1000, ystep=2` (tick steps; one tick = one drawing unit, square cells; `sx=`/`sy=` drawing units per data unit override), `xlabels_every`/`ylabels_every`, `xgrid`/`ygrid` (light grid step), `xmajor`/`ymajor` (darker grid lines), `xfmt=","` (15,000) or a function, `xtitle`/`ytitle` (replace the x/y letters), `origin=True` (one 0 at the corner). Other marks: `sc.pt(x, y)`, `sc.pts(xs, ys)`. One `step` keeps the identity scale (old output unchanged). Use this instead of a local graph helper |
| `numberline` | `number_line(f, lo, hi, step=1, label_every=1, y=0, minor=None)` first, then `point(f, x, open)`, `segment_interval(f, a, b, open_a, open_b)`, `ray(f, x, "left"\|"right", open)` |
| `stats` | `dotplot(f, data, lo, hi, step)`, `histogram(f, data, bins, counts)`, `boxplot(f, values, y, five=False, outliers=True)`, `scatter(f, xs, ys, line=(m, b))`, `normal_curve(f, mu, sigma, shade=(a, b))`, `five_number`, `nice_axis`, `chart_axes`, `Scale` (same class as `coordinate.Scale`; charts return their Scale for later marks) |
| `cs` | `array_boxes(f, values, index=True, answer={i: v}, name)`, `reference_diagram(f, vars, objects, answer=(...))` with `Ref("obj")` arrows |
| `solids` | **Flat faces, oblique view** `view=Oblique(angle=35, k=0.5)` (= `CABINET`; 3-D x right, y back, z up; `view.pt((x,y,z))`): `box(f, w, d, h, at=(0,0,0))` (+ `corner[(i,j,k)]`), `prism(f, base, h, axis="up"\|"back"\|"right", at)` (convex 2-D base; `bottom`, `top`, `center_bottom/top`), `pyramid(f, base, h, apex=None)` (`apex`, `foot`, `base`), `pyramid_frustum(f, base, h, k)`, `polyhedron(f, verts, faces)`; hidden edges come from face normals (`hidden="dashed"\|"solid"\|"none"`; dict has `pts`, `edges`, `hidden_edges`, `verts3`). `section(f, solid, z=None, point=None, normal=None)` (sides on hidden faces dashed; `pts`, `pts3`), `cutting_plane(f, solid, z\|point+normal, margin=0.3)`, `plane(f, corners, view=None)`, `cubes(f, cells, view)` (opaque, painter's order; `count`, `corner(x,y,z)`), `depth_label(f, a, b, text, center)` for shortened depth edges (not scale-checked). **Round, page coords** (ellipse t=0.3 tall, true heights, back dashed): `ellipse(f, c, a, b, front="bottom", back="dashed")`, `cylinder(f, base, r, h, t=0.3)`, `cone(f, base, r, h)` (tangent sides; `apex`), `frustum(f, base, r_bottom, r_top, h)`, `sphere(f, center, r, equator=True)`; they return `base`, `top`, `bottom_rim_right`, `bottom_left/right`, ... `round_slice(f, solid, z)` (z above base, or above a sphere's center), `round_plane(f, solid, z, margin=0.35)`. **Markers:** `height_marker(f, bottom, top, text, x=None, side=-1)` (dashed height; `x` puts a dimension line there with leaders), `radius_marker(f, center, rim, text, side=(0,1))`, `dim(f, a, b, text, side=(-1,0))` |

Two-way tables and trace tables are YAML tables, not figures.

```python
"""3.4 figures. File stem must match lessons/3.4.yaml."""
from lesson_builder.figures import Figure, P, dilation_task, figure

S = "3.4"


@figure(f"{S}_q2")
def q2() -> Figure:
    f, info = dilation_task(P((1, 1), (3, 1), (1, 2)), 2, (0, 0), "ABC", grid=(0, 7, 0, 5))
    return f
```

## 5. What `check` catches (also run inside `build`)

| Area | ERROR | WARN |
|---|---|---|
| Answers | item/part without `answer`/`fill`/`frame`/`no_answer`; drawing prompt without key figure | |
| MC | empty or duplicate choice; "all/none of the above", "A and B"; key letter outside the choices; `key` disagrees with `[X]` in `answer` | not 3-4 choices (T/F and select-all exempt); one choice over twice the median length; a letter keys over half the items; same key 3 in a row |
| Voice (student text; list in `voice.py`) | | banned word (any form), dash in prose, exclamation point |
| Targets | unknown or duplicate target id | assessment target with no items; all `demand` mem/pwoc |
| Refs | unknown `{ref:x}`; "Problem N" missing in its group; `selected` number not a practice item | "Problem N" in `plan`/`guide_notes` not in the document |
| Text | odd `$`; `___` | `$3 and $5` money-as-math; `''` in a block scalar; `TODO` left in; `header_right` |
| Layout | box under 0.9 in; fill or frame row that can't fit its column even with wrapped labels and 0.9 in boxes (beside a side figure: smaller `fig_w`, fewer `fill_cols`, or `layout: stacked`); a box in the built DOCX wider than its cell (its right border is cut off); minutes over budget; points ≠ `total_points`; unknown figure name; print under 7 pt (student or key copy); figure wider than its room; label touching ink; colour on a student figure; figure-file error; pages over budget; student/key page count or item numbers differ; red on student copy | a fill or frame box that prints narrower than its `box_w` to fit its column; print under 8 pt; side or angle labels not to scale; mixed prime styles; colour or under 150 dpi asset |
| Bundle | retained PNG missing or not matching the DOCX image (build/`retain`) | |
| White space, spec (`check --spec-only`; `space.py`) | `layout: stacked` figure on a full-width item or a one-cell practice row with ≥ 4.0 in free beside it, figure ≥ 0.8 in tall, and the text fits beside it (≤ figure height + 1 in at the side width). Fix: `layout: side` (in practice, or pair it with another item in a two-cell row) | the same with ≥ 3.0 in free (or a flatter figure, or longer text); a one-cell practice row under about 1.5 in next to another one-cell row (same block): pair them |
| White space, built (`build`, `check`) | two-cell row (practice or `columns: 2`) whose shorter cell leaves ≥ 2.5 in unused, from the builder's estimates in `_temp/specs/<stem>/layout.json` (not counted when the taller cell's own blank workspace is that tall); a 2-page practice set whose pages use ≤ 9.5 in together ("should fit on one page") | the same row at ≥ 1.5 in, or ≥ 2.5 in when the short cell asks for a drawing (set its `work`); a page that is not the last with > 2.5 in empty at the bottom (not after an explicit page break or before the QuickNotes page); last page < 25% used ("could merge"); `p2: ... empty while p1 is full`; an item on a different page in the key than on the student copy |

## 6. Math in document text (`$...$` to Word OMML)

Supported: `\overline{}` `\overleftrightarrow{}` `\overrightarrow{}` `\text{}` `\frac{}{}` `\dfrac` `\tfrac` `\sqrt{}`, `^` `_` `'`, and `\triangle \angle \cong \sim \parallel \perp \circ \to \leftrightarrow \ldots \cdot \times \div \pm \neq \approx \le \ge \infty \theta \pi \ell \square \sin \cos \tan \left \right \colon \prime \quad \, \ `. Anything else (`\alpha`, `\mathrm`, `\%`, `\$`, `\ne`, `\leq`) fails the build. Spaces in math are dropped: use `\ ` or `\text{two words}`. `^\circ` prints °. Outside math: `**bold**`, `*italic*`. Primes: write `A'` in the final string (superscript prime; figures print U+2032).

## 7. Pitfalls

- **YAML primes:** in `'single quotes'` write `''` for one `'` (`'$A''B''$'`). In `|`/`>` blocks and plain scalars `''` stays two marks and prints a double prime (check WARN); write `A'`.
- **Quoting:** single-quote anything with `\` (`"\frac"` becomes a form feed). Quote values with `: `, ` #`, or a leading `[ { * - & ! % @ | >` or backtick (`answer: [B] reason` fails to parse; use `key: B`).
- **Money:** write "3 dollars". `\$` is not an escape: it still counts as `$` and crashes the build (the check message no longer suggests it).
- `np.cross` on 2-D vectors raises in numpy 2.5: use `cross2(u, v)`. `rotate(B, 180, about=M)` is (1,2): take `[0]`.
- A figure function must return a `Figure`. No answer layer means no `_key.png`; the key shows the student image.
- The figure cache watches the figure file, its `_*.py` siblings, the library, and `assets/`. `figs --force` only after editing something else a figure reads.
- Writes ≤ ~150 lines per call; edit tool, not `sed -i` or a regex replace; scratch scripts in `_temp/build/`, not `python -c`.
