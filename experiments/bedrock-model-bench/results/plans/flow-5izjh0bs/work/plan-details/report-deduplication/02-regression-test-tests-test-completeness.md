# Step 2 — Add regression tests for no-double-correctness in `build_report_md` and `omit_correctness` guards in `_render_grouped_report`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds two sets of tests: a regression test in `tests/test_completeness_report.py` that calls `build_report_md` with a `grouped_report_md` string already containing a `### Correctness` block, plus a matching `correctness` list, and asserts the finding body appears exactly once in the assembled report. It also adds a class `TestRenderGroupedReportOmitCorrectness` in `tests/cli/test_completeness_cmd.py` with two cases directly exercising the `omit_correctness` parameter step 1 adds to `_render_grouped_report`: one case asserting the heading is absent and the pointer line is present when `omit_correctness=True`, one asserting the heading is present under the default `False`. Both test files follow the project's existing convention: plain `pytest` assertions, one class per concern, no I/O, no Claude calls.

## Table of Contents

- [Summary](#summary) — What the step does and the most important design decision.
- [Why](#why) — The property these tests pin and why it needs pinning.
- [Input](#input) — The step 1 outcome this step depends on.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two test files this step edits.
- [Implementation](#implementation) — What to write and where.
- [Tests](#tests) — The test cases this step adds.
- [Acceptance criteria](#acceptance-criteria) — Observable behaviors a reviewer can check.
- [Applicable guardrails](#applicable-guardrails) — Plan-level scope restrictions that bind here.

## Why

After step 1 adds `omit_correctness` and the two call sites pass `True`, the deduplication is a runtime behavior with no test to prevent regression. Without a test, a future refactor of `build_report_md` or `_render_grouped_report` can re-introduce the double-listing with nothing red. The regression test in `tests/test_completeness_report.py` pins the once-only property at the `build_report_md` level by asserting the finding body appears exactly once when both the `correctness` list and `grouped_report_md` carry it. The `TestRenderGroupedReportOmitCorrectness` class in `tests/cli/test_completeness_cmd.py` pins the renderer-level contract step 1 creates — both the suppression path (`omit_correctness=True`) and the default path — so each half of the branch is covered independently of `build_report_md`.

## Input

Step 1 adds `omit_correctness: bool = False` as a keyword-only parameter to `plan_tool/cli/completeness_phases.py:_render_grouped_report`. When `True`, the `### Correctness (run these first)` block (heading, italic intro, bullets) is replaced by the pointer line `_See the top-level ## Conceptual correctness section above._`. Step 2's tests are written against that contract. The `test_omit_correctness_true_replaces_block_with_pointer` and related cases in `tests/test_completeness_report.py` (from step 1's detail) are **not** this step's responsibility — step 1 names those test functions as its own. This step adds distinct tests for different concerns: the once-only regression at the `build_report_md` level, and the `omit_correctness` heading-present/absent guards.

## Files (creates vs edits)

**New files:** _(none)_

**Existing files (edits only):**

- `tests/test_completeness_report.py` — Add one test function `test_correctness_finding_not_duplicated_when_grouped_report_already_carries_it` in the `# ---------- build_report_md ----------` section.
- `tests/cli/test_completeness_cmd.py` — Add a new class `TestRenderGroupedReportOmitCorrectness` with two test methods, placed near the existing `TestRenderGroupedReport` class (to which these cases are logically adjacent but concern a separate behavioral axis).

## Implementation

### The regression test in `tests/test_completeness_report.py`

The test must call `build_report_md` with:
- A `grouped_report_md` string that includes `### Correctness (run these first)` and the finding's body text (simulating what `_render_grouped_report` currently produces before step 1 changes the two call sites).
- A non-empty `correctness` list carrying a `Recommendation` with the same body text.

Then assert the finding body text appears **exactly once** in the assembled report — `md.count("body pc-dup") == 1`, not two.

This test is the definitive regression guard: if `omit_correctness` is ever dropped from the two call sites, or `build_report_md` starts stripping its own embedded grouped report's correctness block, the test turns red and identifies which half broke.

**Construction details:**
- Use the file-level `_rec(rec_id, source, ...)` helper to build the `Recommendation`, passing `source="plan-correctness"` and an `anchor` kwarg (the helper forwards `**kw` to the dataclass).
- Build `grouped_report_md` as a plain string containing `### Correctness (run these first)\n` and the finding's body text. Exact formatting doesn't need to match production output; any string containing both the heading token and the body text is enough to verify counting.
- Pass `iterate_enabled=False`, `stop_reason=None`, `iterations=0`, empty lists for `applied`/`deferred`/`advisory_conceptual`/`open_findings` — the minimum to call `build_report_md`.

One way to anchor the finding text: use `_rec("pc-dup", "plan-correctness", "high", anchor="dup-anchor")`, which gives `body="body pc-dup"`. Then `grouped_report_md` includes `"body pc-dup"`, and `correctness=[<that rec>]`. Assert `md.count("body pc-dup") == 1`.

### The `TestRenderGroupedReportOmitCorrectness` class in `tests/cli/test_completeness_cmd.py`

Add a class near `TestRenderGroupedReport`. Both test methods call the **local** `_render_grouped_report` wrapper (which injects `verdict` from the listed recs) rather than `_render_grouped_report_with_verdict` directly — this matches how every other test in `TestRenderGroupedReport` calls it.

The two methods:

**`test_omit_correctness_true_heading_absent_pointer_present`** — calls `_render_grouped_report` with `omit_correctness=True` and a non-empty `correctness_recs`. Asserts:
  - `"### Correctness (run these first)"` is absent from the output.
  - The pointer line `"_See the top-level ## Conceptual correctness section above._"` is present.

**`test_omit_correctness_false_heading_present`** — calls `_render_grouped_report` with `omit_correctness=False` (explicit default) and a non-empty `correctness_recs`. Asserts:
  - `"### Correctness (run these first)"` is present.

Both cases use `_empty_det()` for the `_DeterministicReport` and `SimpleNamespace(title="P")` / `SimpleNamespace(name="p")` for plan and args — matching the `TestRenderGroupedReport` convention. The correctness rec can be constructed inline using `Recommendation(id=..., source="plan-correctness", ...)` or via the local `_rec(...)` helper (noting `_rec` in `test_completeness_cmd.py` takes `severity` as its first positional arg).

**Key constraint:** `omit_correctness` does not exist on `_render_grouped_report` until step 1 is done. These tests are red until step 1 is merged. The step 1 detail says: "the default-behavior/regression cases are writable red-first and are what guard existing callers WHILE the edit is made; only the new-arm cases are impossible before the parameter exists." Here the `omit_correctness=False` case compiles and passes at HEAD (the parameter didn't exist so it would raise `TypeError` before step 1 — but step 2 depends on step 1, so both cases become green together). Write them all in one pass after step 1 is complete.

**What must NOT be done here:** do not add an `omit_correctness=True` case to `test_completeness_report.py`'s free-standing (non-class) test functions — that group of tests for `_render_grouped_report` is explicitly owned by step 1's tests (`test_omit_correctness_true_replaces_block_with_pointer`, etc.). Step 2's `tests/test_completeness_report.py` addition is exclusively for `build_report_md`.

## Tests

### Tests for this step

**In `tests/test_completeness_report.py`:**

- `test_correctness_finding_not_duplicated_when_grouped_report_already_carries_it` — calls `build_report_md` with a `grouped_report_md` string containing `### Correctness (run these first)` and the finding's body, and a `correctness` list with the same finding; asserts the finding body text appears exactly once in the assembled report.

**In `tests/cli/test_completeness_cmd.py` (`TestRenderGroupedReportOmitCorrectness`):**

- `test_omit_correctness_true_heading_absent_pointer_present` — calls `_render_grouped_report(..., omit_correctness=True)` with a non-empty `correctness_recs`; asserts `### Correctness (run these first)` is absent and the pointer line is present.
- `test_omit_correctness_false_heading_present` — calls `_render_grouped_report(..., omit_correctness=False)` with a non-empty `correctness_recs`; asserts `### Correctness (run these first)` is present.

All three must be green before this step is considered done.

## Acceptance criteria

- `tests/test_completeness_report.py::test_correctness_finding_not_duplicated_when_grouped_report_already_carries_it` passes.
- `tests/cli/test_completeness_cmd.py::TestRenderGroupedReportOmitCorrectness::test_omit_correctness_true_heading_absent_pointer_present` passes.
- `tests/cli/test_completeness_cmd.py::TestRenderGroupedReportOmitCorrectness::test_omit_correctness_false_heading_present` passes.
- No existing test in either file is changed or deleted.
- The class `TestRenderGroupedReportOmitCorrectness` appears in `tests/cli/test_completeness_cmd.py`; there is no second class added for the `build_report_md` regression (it goes as a free-standing function matching the file's existing convention for that section).
- Running `pytest tests/test_completeness_report.py tests/cli/test_completeness_cmd.py` passes entirely.

## Applicable guardrails

The plan's **scope guardrails** list three files: `plan_tool/completeness_report.py`, `plan_tool/cli/completeness_phases.py`, and `tests/test_completeness_report.py`. Step 2's declared files are `tests/test_completeness_report.py` and `tests/cli/test_completeness_cmd.py` — both are test files. No production code is changed in this step. The scope fence's intent is to keep the deduplication fix and its tests in the named files; step 2 adds test-only content to those two files and is within that fence.
