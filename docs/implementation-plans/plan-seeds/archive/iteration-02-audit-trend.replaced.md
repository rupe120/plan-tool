> **Replaced**: this file has been superseded by `docs/implementation-plans/2-iteration-02-audit-trend.md`.
> Preserved here for history; do not edit.

# Trend after each audit

## Outcome

Every `completeness-audit` run ends by showing findings by severity across the
plan's audited revisions and whether another run is worth making.

## Problem statement

Real convergence work spans many separate invocations: in this repository's saved
reports (measured 2026-12-04, approximate), 47 of 103 plans ran the bare-plan
audit more than three times and 45 of 93 the detail-grounded audit. No command
states the trend; `plan-tool convergence` reports `converging` for any series of
three or more runs (`convergence_diagnosis.py:_series_verdict`).

## Overview

One computation over saved final reports prints counts per audited revision and an outlook,
and adds both to `--json`.

This is part 2 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It builds on 01.

## Architecture

Settled by the owner: no pause or prompt, no model call, works headless.

- **Series.** One result per audited plan revision, for the stage just audited,
  ending with the current run. Bare and detail are separate. Replaying or
  repeating an audit of unchanged text adds no result.
- **Counts.** Per result, open findings by severity, counting the same kinds of
  finding for saved and current results.
- **Incomplete or budget-limited results** are shown and marked, and do not count
  toward the three-result window.
- **Outlook**, first match wins:

  | Value | When | What the operator does next |
  | --- | --- | --- |
  | `converged` | The run's own headline is `clean` or `advisory-only` | Stop |
  | `too-early` | Fewer than three counted results | Apply fixes and audit the new revision |
  | `open` | Anything else | Judge from the counts |

- `converged` is taken from the run's headline and never recomputed.
- The existing `edit_drift` advisory is left as it is.

## In scope

A computation beside the report-history owner; end-of-run output and `--json`
fields of `completeness-audit`; the audit how-to.

## Out of scope

- Matching findings between results, new/recurring/resolved counts and a
  `recurring` value (`iteration-05`).
- Output inside a loop, loop stop rules, the `plan-tool convergence` verdict.

## Allowed behavior changes

New output lines and new `--json` fields. Existing fields are unchanged.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- The trend gates nothing: no exit code, `--fail-on-findings` or
  `has_blocking_findings` reads it.
- No command waits for input.

## Audit guardrails

Do not ask for finding identity or a judgment of the outlook's accuracy.

## Expected placement

`plan_tool/convergence_diagnosis.py`, `cli/completeness_cmd.py`,
`cli/completeness_phases.py`, `docs/how-to/pipeline/audit.md`.

## Risks

- Counts alone cannot show that one finding is stuck.
- Repeated audits of unchanged text never reach three results.

## Testing

Each outlook value is reachable; a run the tool itself does not certify never
reads `converged`; repeats of one revision do not advance the series; gates and
exit codes are unchanged.

## Acceptance criteria

- Every `completeness-audit` run ends with counts and an outlook, with or without
  `--iterate` and `--json`.
- `converged` appears only when the run's own headline certifies it.
- A `changelog.d` fragment names the change.

## Deferred

- Recurring findings (`iteration-05`). Per-round output inside loops, after this
  ships.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `integrations/shared/DIRECTIVES.md` § "Trajectory, stopping, and the three
  exits".
- `plan_tool/convergence_diagnosis.py`: `load_report_history`.
- `plan_tool/cli/completeness_cmd.py`: `finalize_completeness_run`.
