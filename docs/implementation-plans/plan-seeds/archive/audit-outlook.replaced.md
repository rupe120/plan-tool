> **Replaced**: this file has been superseded by `docs/implementation-plans/2-audit-outlook.md`.
> Preserved here for history; do not edit.

# Audit outlook across runs

## Outcome

Every `completeness-audit` run ends by showing how the plan's findings have moved
across its audit runs and whether another run is worth making.

## Problem statement

Real convergence work spans many separate `completeness-audit` invocations. In
this repository's saved reports (measured 2026-12-04, approximate: reports within
90 seconds counted as one run), 47 of 103 plans ran the bare-plan audit more than
three times and 45 of 93 ran the detail-grounded audit more than three times. The
operator judges the trend by reading reports, because no command states it.
`plan-tool convergence` reports `converging` for any series of three or more runs
(`convergence_diagnosis.py:_series_verdict`), so it cannot serve as that
statement.

## Overview

One computation reads the audit results for the stage just audited and reports
movement and an outlook, as printed lines and as `--json` fields. It works with
and without `--iterate`, pauses for nothing and gates nothing. This is the first
of two efforts; `uncapped-iteration` follows and reuses the computation.

## Architecture

Settled by the owner on 2026-12-03 and 2026-12-04: no pause or prompt; computed
from findings the tool already holds, with no model call; works headless.

Design decisions:

- **Results.** One result is one audit's findings. The series is the plan's saved
  final reports for the stage just audited, with replays of one audit counted once
  (`convergence_diagnosis.py:build_collapsed_completeness_passes`), followed by
  the current run. Bare and detail are separate series.
- **The current run is always the latest result**, including when no report is
  saved for it (`--json`, a reused audit, a withheld report). A reused audit adds
  no second copy.
- **Open finding.** One not closed by a declined or applied annotation and not
  deferred.
- **Blocking.** The audit's own stage bar, `convergence.is_blocking_finding`.
- **Same finding.** Matching is one-to-one between two results. Sharing a step is
  not enough: two different findings on one step are one resolved and one new.
- **Movement.** Per result: open findings by severity where one is carried, and
  counts of new, recurring and resolved against the previous result.
- **Outlook.** First match wins:

  | Value | When | What the operator does next |
  | --- | --- | --- |
  | `converged` | The latest audit is complete, not budget-limited, and has no open blocking finding | Stop |
  | `recurring` | One blocking finding is open in each of the last three results | Look at that finding before another run |
  | `too-early` | Fewer than three results | Run another |
  | `open` | Anything else | Judge from the movement |

  A single-pass clean audit that is not budget-limited counts as `converged`.
- **Self-seeded findings** are a judgment. Where the existing `edit_drift`
  advisory applies, its evidence is shown; no outlook value claims it.
- **Headless.** Plain lines readable in a captured log; `--json` carries
  `movement` and `outlook` so a caller does not parse prose.

## In scope

The movement and outlook computation beside the existing report-history owner;
the end-of-run output and `--json` payload of `completeness-audit`; the audit
how-to.

## Out of scope

- Any change to a loop's round cap or stop rules, and per-round output inside a
  loop; both belong to `uncapped-iteration`.
- The `plan-tool convergence` verdict, filed separately in `BUG_BACKLOG.md`.
- Applying findings, a model-written review, a new subcommand or saved artifact.

## Allowed behavior changes

New output lines and new `--json` fields. Existing fields are unchanged.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- Movement and outlook gate nothing: no exit code, `--fail-on-findings` or
  `has_blocking_findings` reads them.
- No command waits for input, and nothing needs a terminal.

## Audit guardrails

- Do not ask for a judgment of the outlook's accuracy or a predictive model.

## Expected placement

The computation in `plan_tool/convergence_diagnosis.py`; output in
`cli/completeness_cmd.py` and `cli/completeness_phases.py`; documentation in
`docs/how-to/pipeline/audit.md`.

## Risks

- Reworded findings can be read as new, so `recurring` may under-report.
- The existing matcher treats findings on one step as the same; reusing it
  unchanged breaks the same-finding rule.

## Testing

With stubbed invokers and fixture reports: each outlook value and the precedence
between them; a confirmed-dry result with a HIGH finding is not `converged`; two
different findings on one step count as one resolved and one new; replays count
once; the series holds one stage only; a `--json` run with prior history reports
itself as the latest result; closed and deferred findings are not counted; exit
code and gates match a run without the output.

## Acceptance criteria

- Every `completeness-audit` run ends with movement and an outlook for its stage,
  with or without `--iterate` and `--json`.
- `converged` is never reported while an open blocking finding exists.
- The audit how-to describes the values and fields, and a `changelog.d` fragment
  names the change.

## Deferred

- Per-round output inside loops (`uncapped-iteration`).
- A model-written review.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `integrations/shared/DIRECTIVES.md` § "Trajectory, stopping, and the three
  exits": the manual process the outlook supports.
- `docs/how-to/pipeline/audit.md`: stages, coverage and confirmation.
- `plan_tool/convergence_diagnosis.py`: `load_report_history`,
  `build_collapsed_completeness_passes`, `_matches`, `classify_edit_drift`.
- `plan_tool/cli/completeness_cmd.py`: `finalize_completeness_run`.
