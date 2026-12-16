# Step 1 — Add `omit_correctness` keyword-only parameter to `_render_grouped_report`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds `omit_correctness: bool = False` as a keyword-only parameter to `_render_grouped_report` in `plan_tool/cli/completeness_phases.py`. When `True`, the entire `### Correctness (run these first)` block — heading, italic blurb, and finding bullets (or the "none" placeholder) — is replaced by the single line `_See **## Conceptual correctness — fix these first** above._`. The two existing production callers in `plan_tool/cli/completeness_cmd.py` and `plan_tool/cli/completeness_phases.py` keep the default (`False`) and are not changed. Step 2 of this plan will pass `omit_correctness=True` when embedding the grouped report inside `build_report_md`; this step only adds the mechanism.

## Table of Contents

- [Summary](#summary) — What the step does and why it is narrow.
- [Table of Contents](#table-of-contents) — This list.
- [Why](#why) — The duplication problem this parameter enables fixing.
- [Files (creates vs edits)](#files-creates-vs-edits) — One file edited, one test file changed.
- [Implementation](#implementation) — How to add the parameter and what it replaces.
- [Tests](#tests) — Cases to add and cases that must stay green.
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [Applicable guardrails](#applicable-guardrails) — Scope limits that apply here.
- [Deferred](#deferred) — What this step intentionally does not do.

## Why

`build_report_md` in `plan_tool/completeness_report.py` assembles the full persisted report. It already renders its own `## Conceptual correctness — fix these first` section, then embeds `grouped_report_md` verbatim as `## Full grouped report`. That embedded grouped report opens with `### Correctness (run these first)`, which re-lists the same findings the reader just saw one heading above. The goal of the overall plan is to eliminate that duplication. This step creates the knob that lets a future caller ask for the grouped report without its correctness block; until step 2 connects that knob to `build_report_md`, the duplicate stays in place but the mechanism is ready.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/cli/completeness_phases.py` — Add `omit_correctness: bool = False` as a keyword-only parameter to `_render_grouped_report`. When `True`, skip emitting the heading, blurb, and bullets/placeholder of the `### Correctness (run these first)` block and emit the one-line pointer instead.
  - `tests/cli/test_completeness_cmd.py` — Add cases to `TestRenderGroupedReport` covering the new parameter. The default-behavior case must pass at HEAD before the edit; the `omit_correctness=True` cases land with the implementation.
  - `tests/test_completeness_report.py` — Add a companion case asserting the correctness heading is absent when `omit_correctness=True`, placed alongside the existing calls to `_render_grouped_report` in that file.

## Implementation

**What must be true when done:**

- `_render_grouped_report` accepts `omit_correctness` as keyword-only with default `False`.
- Calling it without the argument produces byte-identical output to today.
- Calling it with `omit_correctness=True` replaces the entire correctness block with the pointer line.

**Where the work lives:**

The function is `_render_grouped_report` in `plan_tool/cli/completeness_phases.py`. The correctness block to replace runs from the `_p("### Correctness (run these first)")` call through the `_p("")` that follows the if/else bullets — that trailing blank line is the block's closing boundary and must be included in the replacement. When `omit_correctness=True`, the replacement is exactly one `_p(...)` call that emits `_See **## Conceptual correctness — fix these first** above._` followed by `_p("")`.

**Key design decision — unconditional replacement:**

The plan says the correctness block always renders today, even when empty (the placeholder bullet covers that). Under `omit_correctness=True` the replacement is therefore unconditional: no branch on whether `correctness_lines` is empty or not. This avoids a subtle asymmetry where an empty-findings run under the flag would behave differently from a non-empty one.

**Rejected alternative — omitting rather than replacing:**

Silently dropping the block would make the grouped report's structure depend on whether it is embedded or standalone, which would confuse a reader who opens the grouped-report portion of a persisted `.md` file and finds no correctness section at all. The pointer line is cheap and self-documenting.

**Caller audit — zero-diff guarantee:**

The two production callers must not be modified:
- `plan_tool/cli/completeness_cmd.py` — the `grouped_md = _render_grouped_report(...)` call in the audit-only branch of `finalize_completeness_run`. No change.
- `plan_tool/cli/completeness_phases.py` — the `grouped_md = _render_grouped_report(...)` call inside `write_pre_apply_audit_checkpoint`. No change.

Both callers omit the new parameter and therefore keep the existing behavior. The keyword-only-with-default mechanism is what makes this true structurally.

## Tests

### Tests for this step

All cases belong in `tests/cli/test_completeness_cmd.py` inside `TestRenderGroupedReport`, with a single companion case in `tests/test_completeness_report.py`.

**Default-behavior guard (writable and green at HEAD, before the edit):**

- `test_correctness_group_present_by_default` — calls `_render_grouped_report` without `omit_correctness` and asserts `### Correctness (run these first)` is in the output. This case already exists under the name `test_correctness_group_always_present`; the existing test covers the default and need not be duplicated. Confirm it stays green; do not remove it.

**New-arm cases (land with the implementation):**

- `test_omit_correctness_replaces_block_with_pointer` — calls `_render_grouped_report` with `omit_correctness=True` and asserts the output contains `_See **## Conceptual correctness — fix these first** above._`.
- `test_omit_correctness_removes_heading` — calls with `omit_correctness=True` and asserts `### Correctness (run these first)` is absent from the output.
- `test_omit_correctness_removes_blurb` — calls with `omit_correctness=True` and asserts the italic blurb text (`_Verified: file paths resolve`) is absent.
- `test_omit_correctness_unconditional_when_findings_present` — calls with `omit_correctness=True` and a non-empty `correctness_recs` list; asserts the finding body does not appear and the pointer line does.
- `test_omit_correctness_unconditional_when_findings_empty` — calls with `omit_correctness=True` and an empty `correctness_recs`; asserts the placeholder bullet (`_(none — paths resolve`) is absent and the pointer appears. This pins the unconditional replacement rule so a future author cannot add an empty-vs-nonempty branch.

**Companion in `tests/test_completeness_report.py`:**

- `test_grouped_report_omit_correctness_hides_heading` — calls `_render_grouped_report` with `omit_correctness=True` and asserts `### Correctness (run these first)` is not in the output. Placed alongside the existing calls to `_render_grouped_report` in that file.

## Acceptance criteria

- `_render_grouped_report` in `plan_tool/cli/completeness_phases.py` accepts `omit_correctness` as a keyword-only parameter with default `False`.
- Calling it without `omit_correctness` (or with `omit_correctness=False`) produces output containing `### Correctness (run these first)`.
- Calling it with `omit_correctness=True` produces output containing `_See **## Conceptual correctness — fix these first** above._` and not containing `### Correctness (run these first)`.
- The placeholder bullet `_(none — paths resolve, deps coherent, concepts sound)_` does not appear in `omit_correctness=True` output even when `correctness_recs` is empty.
- The existing `test_correctness_group_always_present` test in `TestRenderGroupedReport` remains green unchanged.
- Neither production caller in `plan_tool/cli/completeness_cmd.py` nor in `plan_tool/cli/completeness_phases.py` has any diff (zero-line-diff requirement).
- All five new cases in `TestRenderGroupedReport` and the one companion in `tests/test_completeness_report.py` are green.

## Applicable guardrails

- **Plan "## Scope guardrails":** this step touches only `plan_tool/cli/completeness_phases.py` and the two declared test files. It does not touch `plan_tool/completeness_report.py` — that file is in scope for the plan but not this step.
- **Plan "## Out of scope":** this step does not change how findings are produced and does not change any report section other than making the correctness block replaceable under the flag. All other sections of `_render_grouped_report` remain untouched.

## Deferred

- Connecting `omit_correctness=True` to `build_report_md` — that is step 2's work; this step only adds the knob.
- Changing the correctness block's content, wording, or finding format — out of scope for this plan.
