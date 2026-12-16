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
  intent: Eliminate the double-listing of conceptual-correctness findings in a full
    completeness report so a reader counts each finding once.
  files:
  - plan_tool/completeness_report.py
  - tests/test_completeness_report.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/report-deduplication/01-build-report-md-when-embedding-grouped.md
  status: current
  description: 'In `build_report_md`, when embedding the grouped report markdown under
    `## Full grouped report`, strip the `### Correctness (run these first)` section
    from the embedded copy and replace it with a cross-reference line pointing to
    the top-level `## Conceptual correctness — fix these first` section. The stripping
    applies only when `correctness` is non-empty (the top-level section was rendered);
    when `correctness` is None or empty, the embedded grouped report keeps its correctness
    block unchanged. The strip is done by locating the `### Correctness (run these
    first)` heading in the `grouped_report_md` string and replacing everything from
    that heading up to (but not including) the next `### ` heading with a short pointer
    paragraph (`### Correctness\n\nSee **§ Conceptual correctness — fix these first**
    above.\n`). No destructive operations are affected: `build_report_md` does not
    delete, truncate, or overwrite any file — it returns a string; the caller (`write_completeness_report`)
    handles persistence. The standalone grouped report (printed to stdout in audit-only
    mode from `_persist_and_present_report`) is the ORIGINAL `grouped_md` string,
    unchanged — only the copy embedded inside `build_report_md`''s output is modified.
    Add a regression test in `tests/test_completeness_report.py` that calls `build_report_md`
    with a non-empty `correctness` list and a `grouped_report_md` containing a `###
    Correctness (run these first)` block with the same finding bullet, and asserts
    (a) the finding''s body text appears exactly once in the returned report, (b)
    the top-level `## Conceptual correctness — fix these first` section is present,
    and (c) the embedded grouped report''s `### Correctness` section contains the
    cross-reference pointer instead of the finding bullet. Add a second test confirming
    that when `correctness` is empty or None (no top-level section rendered), the
    embedded grouped report''s `### Correctness` section retains its original finding
    lines unchanged. Add a third test confirming the standalone `_render_grouped_report`
    output (with no stripping) still contains the full correctness block — this is
    verified by the existing tests for `_render_grouped_report` which assert finding
    bullets appear in its output, so just confirm one still passes.'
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
