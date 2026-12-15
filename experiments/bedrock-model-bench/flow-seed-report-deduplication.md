# Seed: a completeness report prints each correctness finding once

## Outcome
A full completeness report shows every conceptual-correctness finding once.

## Overview
`plan_tool/completeness_report.py:build_report_md` prints a `## Conceptual correctness — fix these first` section and also embeds a `## Full grouped report`. `plan_tool/cli/completeness_phases.py:_render_grouped_report` renders the same findings in its `### Correctness (run these first)` block. The grouped report embedded by `build_report_md` omits its correctness block and points to the top-level section; the standalone grouped report keeps it.

## Problem statement
The same finding appears twice, word for word. A reader counts two findings where there is one, and a session triaging the report can apply the same edit twice.

## Architecture
The change stays in the existing renderer and report builder. No new module or dependency.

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
