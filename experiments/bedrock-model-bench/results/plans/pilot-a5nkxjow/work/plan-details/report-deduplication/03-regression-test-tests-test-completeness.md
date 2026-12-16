# Step 3 — Add regression tests for the deduplication acceptance criteria

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds three unit tests to `tests/test_completeness_report.py` that prove the plan's acceptance criteria at the function level, without touching any source file. The first test calls `build_report_md` with a non-empty `correctness` list and a `grouped_report_md` string that already contains `### Correctness (run these first)` with the same finding body, then asserts the body appears exactly once in the returned markdown. The second calls `_render_grouped_report` with `omit_correctness=True` and asserts the correctness heading is gone and the pointer text `## Conceptual correctness` is present. The third calls `_render_grouped_report` without the flag and asserts the heading is still present, guarding the standalone path. All three are placed immediately after the existing `test_grouped_report_indents_a_multiline_correctness_body` and follow the file's existing no-marker, no-class convention.

## Table of Contents

- [Summary](#summary) — What this step does and why it is a single file.
- [Table of Contents](#table-of-contents) — This list.
- [Why](#why) — What acceptance property these tests pin and why now.
- [Input](#input) — What steps 1 and 2 must have shipped for all three tests to be green.
- [Files (creates vs edits)](#files-creates-vs-edits) — One file, three additions.
- [Implementation](#implementation) — What each test asserts and how to build its inputs.
- [Tests](#tests) — The three new tests (this step IS the tests).
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [Applicable guardrails](#applicable-guardrails) — Scope limits that apply here.
- [Deferred](#deferred) — Out of scope.

## Why

Steps 1 and 2 add `omit_correctness=True` and wire it into `build_report_md`, but nothing in the existing test suite pins the deduplication property itself: that a finding body which appears once in `build_report_md`'s own correctness section does not appear a second time from the embedded grouped report. Without this test, a future change could re-introduce the duplication and the suite would stay green. The companion tests for the standalone path guard that the fix doesn't silently disable correctness reporting when `omit_correctness` is false.

## Input

This step depends on steps 1 and 2:
- **Step 1** ships `omit_correctness: bool = False` as a keyword-only parameter to `_render_grouped_report` in `plan_tool/cli/completeness_phases.py`. Without it, the `omit_correctness=True` call in the second test raises `TypeError`.
- **Step 2** wires `omit_correctness=True` into `_persist_and_present_report` so `build_report_md` receives a correctness-omitted grouped report. Without it, the deduplication test (the first new test) will fail because the finding body appears twice.

The third test (`_render_grouped_report` without the flag) is green at HEAD right now, since it only asserts the existing behavior.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `tests/test_completeness_report.py` — Add three test functions immediately after `test_grouped_report_indents_a_multiline_correctness_body`.

## Implementation

**What must be true when done:**

The three tests, placed together after `test_grouped_report_indents_a_multiline_correctness_body`, all pass with steps 1 and 2 merged.

**Test 1 — deduplication in `build_report_md`**

Build a `Recommendation` from `plan-correctness` with a distinctive, unique body string (something that won't collide with other report prose — e.g. `"dedup-sentinel body text"`). Construct a `grouped_report_md` string that contains both `### Correctness (run these first)` and that same sentinel body string — this simulates what the grouped report would have contained before step 2. Pass this string as `grouped_report_md` to `build_report_md`, passing the same recommendation in the `correctness` list. Assert `md.count("dedup-sentinel body text") == 1`. This is the key regression guard: if `build_report_md` receives a correctness-omitted grouped report (step 2's outcome), the sentinel appears exactly once; if the grouped report still carries the correctness block, it appears twice and the test fails.

One way to construct the `grouped_report_md` argument: build a minimal string like `f"### Correctness (run these first)\n\ndedup-sentinel body text\n\n## Other section\n"`. It does not need to be a real `_render_grouped_report` output — `build_report_md` embeds it verbatim.

The minimum `build_report_md` call: pass `plan_title`, `plan_name`, `iterate_enabled=False`, `stop_reason=None`, `iterations=0`, `applied=[]`, `deferred=[]`, `advisory_conceptual=[]`, `open_findings=[]`, the constructed `grouped_report_md`, and `correctness=[rec]`. No other arguments are needed.

**Test 2 — `_render_grouped_report` with `omit_correctness=True`**

Use the same call shape as `test_grouped_report_indents_a_multiline_correctness_body`: build a `_DeterministicReport(None, [], [], [], [], [], [])`, create a `Recommendation` from `plan-correctness`, and call `_render_grouped_report` with `SimpleNamespace(title="Demo")`, `SimpleNamespace(name="demo")`, the det, `correctness_recs=[rec]`, `conceptual_recs=[]`, `audit_recs=[]`, `iterate_enabled=False`, and `omit_correctness=True`. Assert:
- `"### Correctness (run these first)"` is NOT in the output.
- `"## Conceptual correctness"` IS in the output (the pointer text step 1 emits; the pointer's exact string is `_See **## Conceptual correctness — fix these first** above._` but asserting the heading fragment `## Conceptual correctness` is sufficient).

**Test 3 — `_render_grouped_report` without the flag**

Same call but without `omit_correctness` (or with `omit_correctness=False`). Assert:
- `"### Correctness (run these first)"` IS in the output.

This guards the standalone path: the fix must not remove the correctness section when it's printed to stdout in audit-only mode.

**Constraints:**
- Do not use `@pytest.mark` or put the tests in a class — the file uses flat, unmarked functions throughout.
- The sentinel string in test 1 must be unique enough that it won't match other prose `build_report_md` renders into the report (avoid words like "body" or "correctness" on their own, which appear in other assertions and report text).
- Test 2 and 3 must use the same call shape as `test_grouped_report_indents_a_multiline_correctness_body` so they read as a natural family.
- The third test passes at HEAD today (before steps 1 and 2); tests 1 and 2 require step 2 to be merged.

## Tests

### Tests for this step

- `test_build_report_md_correctness_body_appears_exactly_once` — calls `build_report_md` with a correctness rec whose body is a unique sentinel string AND a `grouped_report_md` containing both the `### Correctness (run these first)` heading and that sentinel; asserts `md.count(sentinel) == 1`.
- `test_render_grouped_report_omit_correctness_hides_heading` — calls `_render_grouped_report` with `omit_correctness=True` and asserts `"### Correctness (run these first)"` is absent and `"## Conceptual correctness"` is present.
- `test_render_grouped_report_default_keeps_correctness_heading` — calls `_render_grouped_report` without `omit_correctness` and asserts `"### Correctness (run these first)"` is present. Green at HEAD before steps 1 and 2.

## Acceptance criteria

- All three test functions exist in `tests/test_completeness_report.py` immediately after `test_grouped_report_indents_a_multiline_correctness_body`.
- None carries a `pytest.mark` decorator or lives inside a class.
- `test_render_grouped_report_default_keeps_correctness_heading` is green at HEAD before any other step in this plan is merged.
- `test_render_grouped_report_omit_correctness_hides_heading` raises `TypeError` at HEAD (before step 1) and passes after step 1 is merged.
- `test_build_report_md_correctness_body_appears_exactly_once` fails (sentinel appears twice) before step 2 is merged and passes after.
- The sentinel string in `test_build_report_md_correctness_body_appears_exactly_once` does not appear in any other report section `build_report_md` renders.

## Applicable guardrails

- The plan's **"## Scope guardrails"** restricts changes to `plan_tool/completeness_report.py`, `plan_tool/cli/completeness_phases.py`, and `tests/test_completeness_report.py` only. This step touches only `tests/test_completeness_report.py`.
- The plan's **"## Out of scope"** prohibits changing how findings are produced or changing other report sections. The tests assert existing outputs, not new behavior they themselves introduce.

## Deferred

- Companion cases in `tests/cli/test_completeness_cmd.py:TestRenderGroupedReport` — step 1's detail file already assigns those to that test class; they are not this step's work.
