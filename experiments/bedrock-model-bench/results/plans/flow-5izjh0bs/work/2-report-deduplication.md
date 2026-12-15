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
  intent: Eliminate the double-listing of correctness findings in a full completeness
    report
  files:
  - plan_tool/cli/completeness_phases.py
  - plan_tool/cli/completeness_cmd.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/report-deduplication/01-omit-correctness-keyword-only-parameter.md
  status: current
  description: 'Add an `omit_correctness` keyword-only parameter (default `False`)
    to `_render_grouped_report` in `plan_tool/cli/completeness_phases.py`. When `True`,
    the function skips its `### Correctness (run these first)` block and instead emits
    a one-line pointer (`_See the top-level ## Conceptual correctness section above._`)
    so the embedded grouped report does not duplicate findings already rendered by
    `build_report_md`. When `False` (the default, used for standalone/audit-only output),
    the correctness block renders unchanged. No existing caller changes signature
    — the default preserves current behavior everywhere. The two call sites that produce
    `grouped_md` destined for `build_report_md` (at `:1613` in `completeness_phases.py`
    and `:888` in `completeness_cmd.py`) pass `omit_correctness=True`. The standalone
    print path (audit-only mode, which prints `grouped_md` to stdout without embedding
    it in `build_report_md`) continues to call with the default `False` and keeps
    its correctness block. No destructive operation is affected: the grouped report
    is a computed string, not a persisted artifact, so the narrowed block leaves every
    other reader (JSON payload, sidecar, console summary) unchanged.'
- id: 2
  intent: Pin the once-only correctness-finding property so the duplication cannot
    regress
  files:
  - tests/test_completeness_report.py
  - tests/cli/test_completeness_cmd.py
  complexity: low
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: The omit_correctness parameter and the two call-site changes this step's tests
      exercise
  detail: docs/implementation-plans/plan-details/report-deduplication/02-regression-test-tests-test-completeness.md
  description: 'Add a regression test in `tests/test_completeness_report.py` that
    calls `build_report_md` with a `grouped_report_md` string containing `### Correctness
    (run these first)` and correctness finding text, plus a non-empty `correctness`
    list carrying the same finding. Assert the full report contains the finding''s
    anchor or body text exactly once — not twice. Add a companion unit test in `tests/cli/test_completeness_cmd.py`
    for `_render_grouped_report`: one case with `omit_correctness=True` asserting
    the `### Correctness` heading is absent and the pointer line is present, and one
    case with the default `False` asserting the heading is present (guards the standalone
    path). These tests follow the project''s existing convention: unmarked (unit),
    `pytest` assertions, one class per concern.'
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
