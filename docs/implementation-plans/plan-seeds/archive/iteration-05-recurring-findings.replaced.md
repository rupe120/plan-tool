> **Replaced**: this file has been superseded by `docs/implementation-plans/2-iteration-05-recurring-findings.md`.
> Preserved here for history; do not edit.

# Recurring findings

## Outcome

The audit trend says which findings are new, recurring or resolved, and flags a
blocking finding that keeps coming back.

## Problem statement

The trend from `iteration-02` counts findings by severity, so a stuck finding
looks the same as a steady stream of different ones.

## Overview

The trend matches findings between results and gains a `recurring` value.

This is part 5 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It builds on 02.

## Architecture

- **Same finding** means the same finding id (`review.py:_make_rec_id`). No new
  matcher.
- Matching is between adjacent counted results. Incomplete or budget-limited
  results mark nothing resolved.
- A finding declined in an earlier report stays closed when the same id returns.
- `recurring`: one blocking finding, by the stage's own bar
  (`convergence.is_blocking_finding`), is open in each of the last three counted
  results. It ranks after `converged` and before `too-early`.

## In scope

The trend computation, its output and `--json` fields, and the audit how-to.

## Out of scope

- Fuzzy or title-similarity matching, a self-seeded verdict, a model call.
- Changing the existing advisories or their matcher.

## Allowed behavior changes

New counts, a new outlook value and a decline carried forward in the trend only.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- The trend gates nothing; carried declines change no verdict or exit code.

## Audit guardrails

Do not ask for matching reworded findings.

## Expected placement

`plan_tool/convergence_diagnosis.py`, the audit output of `completeness-audit`,
`docs/how-to/pipeline/audit.md`.

## Risks

- A finding given a new id reads as new, and a model can reuse an id for a
  different finding, so `recurring` can under- or over-report.

## Testing

A finding that survives three revisions reads `recurring`, a declined one stays
closed, and gates are unchanged.

## Acceptance criteria

- The trend shows new, recurring and resolved counts and flags `recurring`.
- A `changelog.d` fragment names the change.

## Deferred

- Matching reworded findings.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `plan_tool/review.py`: `_make_rec_id`.
- `plan_tool/convergence_diagnosis.py`: `load_report_history`,
  `_is_resolved_in_run`.
