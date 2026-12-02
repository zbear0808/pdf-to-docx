"""Bad-input corpus (tests/fixtures/bad_inputs): what the tool does with documents a weaker model might write.

Each case is a strict xfail while its `today:` line says `gap`. When a fix lands the case XPASSes, strict mode fails
the run, and you change that case's `today: gap` to `today: ok`. Cases marked `ok` must keep passing: they are the
defects the tool already catches and the legitimate input it must keep accepting. Every case with a `fix:` also
has a corrected variant that must stay clean, so a new lint cannot over-fire on the right way to write it.

    uv run pytest tests/test_bad_inputs.py -q
    uv run python tests/bad_inputs.py            # readable table of what the tool does today
"""
import pytest

import bad_inputs as bi

CASES = bi.load_cases()
RUN = [c for c in CASES if c.alternatives]
FIXED = [c for c in CASES if c.has_fix and c.alternatives]


def _param(case: bi.Case):
    marks = []
    if case.today == "gap":
        marks.append(pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"known gap ({case.plan})"))
    return pytest.param(case, id=case.id, marks=marks)


def test_corpus_is_well_formed():
    assert CASES, "no cases found"
    plans = {c.plan for c in CASES}
    assert {"escape-lint", "math-dry-run", "build-gate", "bounds-presence", "shrink-surface", "control"} <= plans
    for c in CASES:
        assert c.today == "limit" or c.alternatives, c.id
        if c.has_fix:   # the find/replace pairs must apply to the document and figure as written
            bi.apply_fix((c.dir / "doc.yaml").read_text(encoding="utf-8"), c.fix, c.id)
            if c.has_figure:
                bi.apply_fix((c.dir / "figure.py").read_text(encoding="utf-8"), c.fix_figure, c.id)


def test_readme_lists_every_case():
    assert bi.readme_catalog_is_current(CASES), "run: uv run python tests/bad_inputs.py --update-readme"


@pytest.mark.parametrize("case", [_param(c) for c in RUN])
def test_tool_handles_bad_input(case, tmp_path):
    ok, why, _ = bi.check_case(case, tmp_path)
    assert ok, why


@pytest.mark.parametrize("case", [pytest.param(c, id=c.id) for c in FIXED])
def test_corrected_variant_is_accepted(case, tmp_path):
    ok, why = bi.check_fixed(case, tmp_path)
    assert ok, why


# ---- the judging code itself, on made-up runs
def _exp(outcome, **kw):
    return bi.Expect(outcome, kw.pop("stage", bi.DEFAULT_STAGE.get(outcome, "check")), **kw)


def _run(output="", exit_code=1, exception=None, **kw):
    return bi.Run("check", exit_code, output, exception, **kw)


def test_error_needs_an_error_line_that_names_the_item():
    exp = _exp("error", mention=["item 2", r"\leq"])
    assert bi.evaluate(exp, _run("ERROR bad item 2: unknown command \\leq"))[0]
    assert not bi.evaluate(exp, _run("ERROR bad item 1: unknown command \\leq"))[0]
    assert not bi.evaluate(exp, _run("WARN  bad item 2: \\leq"))[0]
    assert not bi.evaluate(exp, _run("ERROR bad item 2: \\leq", exit_code=0))[0]


def test_an_escaped_exception_is_never_a_pass():
    exp = _exp("error", mention=["item 1"])
    assert not bi.evaluate(exp, _run("ERROR bad item 1: x", exception=ValueError("boom")))[0]
    assert not bi.evaluate(_exp("clean"), _run("", 0, ValueError("boom")))[0]


def test_warn_accepts_warn_or_error():
    exp = _exp("warn", mention=["item 1"])
    assert bi.evaluate(exp, _run("WARN  bad item 1: x", exit_code=0))[0]
    assert bi.evaluate(exp, _run("ERROR bad item 1: x"))[0]
    assert not bi.evaluate(exp, _run("0 errors, 0 warnings", exit_code=0))[0]


def test_clean_and_max_lines():
    assert bi.evaluate(_exp("clean"), _run("0 errors, 1 warnings", 0))[0]
    assert not bi.evaluate(_exp("clean"), _run("ERROR bad: x"))[0]
    short = _exp("error", mention=["line"], max_lines=2)
    assert bi.evaluate(short, _run("ERROR bad line 3: x\n1 errors"))[0]
    assert not bi.evaluate(short, _run("ERROR bad line 3: x\na\nb"))[0]


def test_blocked_means_exit_nonzero_and_nothing_published():
    exp = _exp("blocked", mention=["item 1"])
    msg = "ERROR bad item 1: x"
    assert bi.evaluate(exp, _run(msg, 1, before={"a.docx": "1"}, deliverables={"a.docx": "1"}))[0]
    assert not bi.evaluate(exp, _run(msg, 1, before={}, deliverables={"a.docx": "1"}))[0]
    assert not bi.evaluate(exp, _run(msg, 1, before={"a.docx": "1"}, deliverables={"a.docx": "2"}))[0]
    assert not bi.evaluate(exp, _run(msg, 0))[0]
    assert not bi.evaluate(exp, _run("", 1))[0]   # blocked, but the teacher is never told why


def test_renders_checks_the_text():
    exp = _exp("renders", contains=["≤"], forbids=["\\leq"])
    assert bi.evaluate(exp, _run(text="x ≤ 4", exit_code=0))[0]
    assert not bi.evaluate(exp, _run(text="x 4", exit_code=0))[0]
    assert not bi.evaluate(exp, _run(text="x ≤ 4 \\leq", exit_code=0))[0]
