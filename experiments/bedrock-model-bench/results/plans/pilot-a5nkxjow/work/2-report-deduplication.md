---
format_version: 1
title: Report Deduplication
intent: A full completeness report shows every conceptual-correctness finding once.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/report-deduplication.md
steps:
- id: 1
  intent: Gives `build_report_md` a way to embed the grouped report without the correctness
    block, eliminating the duplication.
  files:
  - plan_tool/cli/completeness_phases.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/report-deduplication/01-omit-correctness-keyword-only-parameter.md
  status: current
  description: 'Add an `omit_correctness` keyword-only parameter (default `False`)
    to `_render_grouped_report` in `plan_tool/cli/completeness_phases.py`. When `True`,
    the `### Correctness (run these first)` block (the heading, the italic blurb,
    and the finding or placeholder bullets through the next blank line) is replaced
    with a one-line pointer: `_See **## Conceptual correctness — fix these first**
    above._`. The standalone grouped report (audit-only stdout, the `--json` payload)
    is unaffected because existing callers keep the default. The correctness block
    today always renders (even when empty, it emits a "none" placeholder), so the
    replacement is unconditional under the flag and no empty-vs-nonempty branch is
    needed. No destructive operations exist on this write path.'
- id: 2
  intent: Wires the correctness-omitted grouped report into the full report builder
    so the persisted markdown shows each finding once.
  files:
  - plan_tool/cli/completeness_phases.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: The `omit_correctness` parameter this step passes to `_render_grouped_report`.
  detail: docs/implementation-plans/plan-details/report-deduplication/02-plan-tool-cli-completeness-phases-py.md
  description: In `plan_tool/cli/completeness_phases.py:_persist_and_present_report`,
    call `_render_grouped_report` a second time with `omit_correctness=True` to produce
    the variant embedded by `build_report_md`, while the original `grouped_md` (without
    the flag) continues to be used for the audit-only stdout print and the console
    summary path. Pass the correctness-omitted variant as `grouped_report_md` to `build_report_md`.
    Both call sites of `_persist_and_present_report` (`completeness_cmd.py:finalize_completeness_run`
    at line 888 and `completeness_phases.py:write_pre_apply_audit_checkpoint` at line
    1613) already pass the full `_render_grouped_report` result for the stdout/presentation
    path; this step threads the second variant through `_persist_and_present_report`
    for embedding only. No destructive operations; the stdout-printed grouped report
    is unchanged.
- id: 3
  intent: 'Proves the acceptance criteria: a full report contains each correctness
    finding once, and the standalone grouped report still lists them.'
  files:
  - tests/test_completeness_report.py
  complexity: low
  change_type: feature
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: The `omit_correctness` parameter tested here.
    2: The wiring that routes the correctness-omitted variant into `build_report_md`.
  detail: docs/implementation-plans/plan-details/report-deduplication/03-regression-test-tests-test-completeness.md
  description: Add a regression test to `tests/test_completeness_report.py` that calls
    `build_report_md` with a non-empty `correctness` list and a `grouped_report_md`
    string that contains `### Correctness (run these first)` with the same finding
    body, and asserts the finding body appears exactly once in the returned markdown.
    Add a companion test that calls `_render_grouped_report` with `omit_correctness=True`
    and asserts the `### Correctness (run these first)` heading is absent and the
    pointer text `## Conceptual correctness` is present. Add a third test that calls
    `_render_grouped_report` without the flag and asserts the correctness heading
    is still present (guards the standalone path). The existing test `test_grouped_report_indents_a_multiline_correctness_body`
    already exercises the non-omitted path; the new tests are additive beside it.
    All tests are unit-level (unmarked), matching the file's existing convention.
---
# Report Deduplication

## Overview

`plan_tool/completeness_report.py:build_report_md` prints a `## Conceptual correctness — fix these first` section and also embeds a `## Full grouped report`. `plan_tool/cli/completeness_phases.py:_render_grouped_report` renders the same findings in its `### Correctness (run these first)` block. The grouped report embedded by `build_report_md` omits its correctness block and points to the top-level section; the standalone grouped report keeps it.

## Problem statement

The same finding appears twice, word for word. A reader counts two findings where there is one, and a session triaging the report can apply the same edit twice.

## Architecture

The change stays in the existing renderer and report builder. No new module or dependency.

## Scope guardrails

- Change `plan_tool/completeness_report.py`, `plan_tool/cli/completeness_phases.py` and `tests/test_completeness_report.py` only.

## Audit guardrails

- Do not report gaps about how findings are produced or about other sections; both are out of scope.

## Expected placement

- The builder and renderer change in the two source files above, the test in `tests/test_completeness_report.py`.

## References

- `plan_tool/completeness_report.py:build_report_md`.
- `plan_tool/cli/completeness_phases.py:_render_grouped_report`.
- `tests/test_completeness_report.py`, the existing report tests.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Changing how findings are produced, and changing other report sections.

## Risks

- The standalone grouped report must keep its correctness block, and no other finding may be lost from the embedded one.

## Testing

- Add a regression test in `tests/test_completeness_report.py` that a full report contains a correctness finding once.

## Acceptance criteria

- A full report contains each correctness finding once.
- The standalone grouped report still lists correctness findings.
- The existing tests still pass.

## Deferred

*(empty)*
