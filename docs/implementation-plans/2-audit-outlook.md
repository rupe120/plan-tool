---
format_version: 1
title: Audit Outlook
intent: Every `completeness-audit` run ends by showing how the plan's findings have
  moved across its audit runs and whether another run is worth making.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/audit-outlook.md
steps:
- id: 1
  intent: Produces one headless, model-free statement of how a stage's findings moved
    across runs and whether another run is worth making, so later consumers don't
    have to re-derive it.
  files:
  - plan_tool/convergence_diagnosis.py
  - tests/test_convergence_diagnosis.py
  complexity: high
  change_type: feature
  status: current
  description: 'Add the audit-outlook computation to plan_tool/convergence_diagnosis.py,
    next to the existing report-history owner. It takes the plan''s ReportHistory,
    the stage just audited and the current run''s result (its findings, how each was
    closed or deferred, and whether the audit was complete and not budget-limited).
    The series is build_collapsed_completeness_passes() limited to that one stage,
    so replays count once, with the current run appended as the newest result. A reused
    audit that matches the newest saved result is not added a second time. A finding
    is open unless an applied or declined annotation closed it (reuse _is_resolved_in_run)
    or it was deferred. Blocking uses convergence.is_blocking_finding at the series
    stage. Add a new one-to-one matcher for ''same finding'' between two results,
    so two different findings on one step count as one resolved and one new. It is
    a new private function. The existing _matches stays unchanged, along with its
    consumers: classify_edit_drift, classify_impact_recurrence, _build_prior_apply_set
    and telemetry_analysis. They intentionally treat sharing a step as a match, and
    widening the change to them would alter their advisories. Movement, per result,
    is open findings by severity plus new, recurring and resolved counts against the
    previous result. Outlook is decided first-match-wins: converged (the latest result
    is complete, not budget-limited and has no open blocking finding, which includes
    a single-pass clean audit), then recurring (one blocking finding matched open
    in each of the last three results), then too-early (fewer than three results),
    then open. Where classify_edit_drift already fires for the stage, the result carries
    its evidence, but no outlook value claims self-seeding. The step also ships the
    plain-text line renderer and the JSON-dict form beside the existing render_diagnosis
    precedent. Both are pure and read-only, with no model call and no filesystem writes.
    Unit tests in tests/test_convergence_diagnosis.py build RunSnapshot/CompatiblePass
    fixtures directly and cover: each outlook value and the precedence between them;
    a confirmed-dry result with an open HIGH finding is not converged; a budget-limited
    clean result is not converged; two different findings on one step count as one
    resolved and one new; collapsed replays count once; another stage''s results never
    enter the series; the current run is the latest result even when it has no saved
    report; a reused audit is not counted twice; applied, declined and deferred findings
    are not counted as open; and the existing _matches-based advisories still behave
    as at HEAD.'
- id: 2
  intent: Makes every completeness-audit run end with its stage's movement and outlook,
    in a form both a person reading a captured log and a --json caller can use.
  files:
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/cli/completeness_phases.py
  - DATA_CONTRACT.md
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: the outlook computation, its text-line renderer and its JSON-dict form
  description: 'Call the outlook computation at the end of finalize_completeness_run
    in plan_tool/cli/completeness_cmd.py, for every run that reaches finalize: audit-only
    or --iterate, a fresh, reused or resumed audit, a withheld or skipped sidecar,
    and an iterate halt that returns early_exit_code. Build the current-run result
    from the audit_recs, outcome.applied_outcomes and outcome.deferred_recs that finalize
    already holds. Coverage comes from selected_audit_coverage and the stage from
    result_audit_stage. History comes from load_report_history(path), read before
    this run''s sidecar write so the current run is never counted twice. Without --json,
    print the plain movement and outlook lines on stderr, unconditionally. They are
    not gated on a sidecar write the way _emit_convergence_loop_advisories is, and
    they need no terminal or input. With --json, pass the result into _render_completeness_json
    in plan_tool/cli/completeness_phases.py, which adds top-level `movement` and `outlook`
    fields and leaves every existing field unchanged. Add both fields to the `completeness-audit
    --json` table in DATA_CONTRACT.md in the same step, because tests/test_data_contract.py
    drift-guards that table. Nothing gates on the outlook: has_blocking, _completeness_has_blocking_findings,
    --fail-on-findings, early_exit_code precedence and the rc stay computed exactly
    as today. Destructive operations: finalize''s existing report and sidecar writes
    (atomic) and its --commit commit_all are preserved unchanged, and this step adds
    no write, delete or overwrite. Integration tests in tests/cli/test_completeness_cmd.py
    use stubbed invokers and fixture reports. They check that the outlook appears
    with and without --iterate, and with and without --json. They check that a --json
    run with prior history reports itself as the latest result. They check that a
    reused-audit run is not counted twice and that a halted run still ends with the
    outlook. They also check that rc, has_blocking_findings and --fail-on-findings
    match a run where the computation is stubbed out.'
- id: 3
  intent: Lets operators and callers read the new output correctly and meets the acceptance
    criteria for the how-to and the changelog fragment.
  files:
  - docs/how-to/pipeline/audit.md
  creates:
  - changelog.d/audit-outlook.md
  complexity: low
  change_type: non-code
  depends_on:
  - 2
  depends_on_notes:
    2: the landed output lines and --json field names to describe
  description: 'Document the audit outlook in docs/how-to/pipeline/audit.md. Cover
    what a result is, that bare and detail are separate series, and how replays and
    the current run are counted. Cover what open, blocking and same-finding mean,
    and the four outlook values in precedence order with what the operator does next
    for each. Give the `movement` and `outlook` --json fields, and state that the
    outlook gates nothing and is no judgment of self-seeding (point to the existing
    edit_drift advisory). Add one sentence on the known limit: a reworded finding
    reads as new, so `recurring` can under-report. Add a changelog.d fragment named
    audit-outlook.md under `### Added`. Read field names from the landed modules rather
    than this plan. This is a non-code step. The test-authoring gate keys on change_type
    and does not apply. Verification is that every field and value named in the doc
    appears in the landed code, that the fragment follows changelog.d/README.md''s
    format, and that the doc''s links resolve.'
---
# Audit Outlook

## Overview

One computation reads the audit results for the stage just audited and reports
movement and an outlook, as printed lines and as `--json` fields. It works with
and without `--iterate`, pauses for nothing and gates nothing. This is the first
of two efforts; `uncapped-iteration` follows and reuses the computation.

## Problem statement

Real convergence work spans many separate `completeness-audit` invocations. In
this repository's saved reports (measured 2026-12-04, approximate: reports within
90 seconds counted as one run), 47 of 103 plans ran the bare-plan audit more than
three times and 45 of 93 ran the detail-grounded audit more than three times. The
operator judges the trend by reading reports, because no command states it.
`plan-tool convergence` reports `converging` for any series of three or more runs
(`convergence_diagnosis.py:_series_verdict`), so it cannot serve as that
statement.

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

## References

- `integrations/shared/DIRECTIVES.md` § "Trajectory, stopping, and the three
  exits": the manual process the outlook supports.
- `docs/how-to/pipeline/audit.md`: stages, coverage and confirmation.
- `plan_tool/convergence_diagnosis.py`: `load_report_history`,
  `build_collapsed_completeness_passes`, `_matches`, `classify_edit_drift`.
- `plan_tool/cli/completeness_cmd.py`: `finalize_completeness_run`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Any change to a loop's round cap or stop rules, and per-round output inside a
  loop; both belong to `uncapped-iteration`.
- The `plan-tool convergence` verdict, filed separately in `BUG_BACKLOG.md`.
- Applying findings, a model-written review, a new subcommand or saved artifact.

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
