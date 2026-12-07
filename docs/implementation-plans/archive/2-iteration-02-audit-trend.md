> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Iteration 02 Audit Trend
intent: Every `completeness-audit` run ends by showing findings by severity across
  the plan's audited revisions and whether another run is worth making.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/iteration-02-audit-trend.md
steps:
- id: 1
  intent: Show how open findings change across audited revisions and whether the current
    audit certifies a stop.
  files:
  - plan_tool/convergence_diagnosis.py
  - tests/test_convergence_diagnosis.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/iteration-02-audit-trend/01-build-revision-trend-beside-saved.md
  status: done
  description: Build the revision trend beside the saved-report history reader. The
    smallest proof is one ordinary completeness-audit with a saved final for an earlier
    revision. Show both sets of severity counts, end with the current revision, and
    report too-early when both results count and the current headline is still open.
    Reuse the existing saved-review loader, final-role check, and within-report open-finding
    rule. Add a trend-specific calculation because normalized history drops coverage
    and the full revision identity, and the existing convergence summary collapses
    by finding IDs. Within the sampled stage, use the plan and detail digests as the
    revision key, matching the existing audit round number's text identity. Context-only
    changes can require a new audit but do not add a trend revision. Keep the latest
    result for each revision and order the retained historical results by their report
    time, oldest first. Let the current result replace its saved counterpart and always
    place it last. Use the same finding kinds and dispositions as the final sidecar
    for saved and current counts, including when no sidecar is written. Mark incomplete
    and budget-limited results. Use the owning final's recorded qualification for
    the three-result threshold, even if saved diagnostic coverage disagrees. A saved
    or live result whose audited revision is not confirmed current at finalization
    shows unavailable counts and does not advance that threshold. When evidence is
    missing, show unavailable counts where appropriate and never infer a zero or count
    an unidentified revision. A historical Markdown-only artifact has no trusted stage
    or revision and stays outside the series and threshold. A live terminal plan-quota
    run can still appear from the in-memory result. Use the history from before the
    final report save and append the current result from memory. Without a sampled
    stage and revision, show only the current unavailable row and count zero revisions.
    If history cannot be enumerated, mark it unavailable and use the current result.
    If an enumerated historical completeness sidecar is unreadable, mark history partial
    and retain the eligible readable rows. Distinguish a missing reports directory
    from an existing location that cannot be enumerated in the trend reader, preserving
    other readers' behavior. Pick converged only from the current run's clean or advisory-only
    headline, then too-early below three counted revisions, then open. The outlook
    supplies context for the existing verdict's next action. Audit-only replay counts
    the selected saved audit's full finding set with its saved dispositions. Use the
    qualification on the final report that owns each row. An iterative replay that
    produces a new final uses that final's qualification. An audit-only replay that
    writes no final uses the selected saved report. If the live freshness check fails,
    the current replay row shows unavailable counts and is excluded from the threshold.
    Add unit tests for all three outlooks, repeated and replayed revisions, retained
    report order (history A, B, A plus current C yields B, A, C), equal counts on
    distinct revisions, stage separation, mixed-revision finalization, and missing
    or incomplete evidence.
- id: 2
  intent: Give operators and scripts the same trend when an audit finishes.
  files:
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/cli/completeness_phases.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Provides the stage-specific severity counts and outlook for both renderers.
  detail: docs/implementation-plans/plan-details/iteration-02-audit-trend/02-read-prior-trend-history-before.md
  status: done
  description: Read the prior trend history before attempting the final report save,
    so the current invocation enters the trend only from its in-memory result. Show
    the trend when finalization returns an audit result. Pass the current run's sampled
    revision, stage, coverage, revision status, final finding set, and existing headline
    directly to the calculation. For audit-only replay, project stage, counts and
    qualification from the selected saved report. If its stage is absent, show only
    the unavailable current row. For an iterative replay, use the new final's existing
    qualification. Current checks still drive the existing audit verdict. Share the
    final sidecar's finding selection and dispositions so live and saved counts agree.
    A disk reload alone misses audit-only reuse and runs whose sidecar is withheld
    or cannot be written. Print the counts and outlook after the human-readable audit
    result and before any optional commit message and add them to the existing single
    --json payload. Preserve the current Markdown and findings-sidecar writes, filename
    reservation, checkpoint lifecycle, plan edits, and optional commit, including
    the reuse skip and terminal plan-quota withholding. The trend adds no writes,
    model calls, prompts, per-round output, or input to gates or exit codes. Keep
    edit_drift and the convergence command unchanged. Extend the existing class-marked
    CLI integration coverage for iterate and non-iterate runs in text and JSON, including
    replay, incomplete and mixed-revision output, a single current row on a terminal
    plan-quota stop, unsampled results, quota stops both before and after a usable
    sample, mixed conforming and malformed passes, unavailable or partial history,
    including an existing non-directory report location, replay with differing current
    checks or a revision that changes during replay, context-only edits, and unchanged
    next steps, halt, and --fail-on-findings results. A report error that already
    ends the command keeps its existing behavior, as do errors from the earlier audit-reuse
    lookup.
- id: 3
  intent: Help readers interpret the trend and decide whether to audit another revision.
  files:
  - docs/how-to/pipeline/audit.md
  creates:
  - changelog.d/completeness-audit-trend.md
  complexity: low
  change_type: non-code
  depends_on:
  - 2
  detail: docs/implementation-plans/plan-details/iteration-02-audit-trend/03-update-audit-how-text-json-output-what.md
  status: done
  description: Update the audit how-to with the text and JSON output, what counts
    as a distinct revision and how incomplete, stale, or unavailable evidence appears,
    including partial versus unavailable history, the unavailable row for an unsampled
    invocation, when an incomplete result shows counts, the boundary of the trend-history
    fallback, and why historical reports without attributable evidence do not appear
    as revision rows. Explain that the existing audit verdict determines the next
    action for too-early and open. Preserve its distinction between retries and stops
    that require a correction first. Explain which final report supplies qualification
    for each replay mode, why a legacy replay without a recorded stage shows unavailable
    counts, and how a failed live freshness check affects the current replay row.
    Explain that counts alone cannot identify a recurring finding. Add the changelog
    fragment and verify the guide against the landed output and JSON keys.
---
# Iteration 02 Audit Trend

## Overview

One computation over saved final reports prints counts per audited revision and an outlook,
and adds both to `--json`.

This is part 2 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It builds on 01.

## Problem statement

Real convergence work spans many separate invocations: in this repository's saved
reports (measured 2026-12-04, approximate), 47 of 103 plans ran the bare-plan
audit more than three times and 45 of 93 the detail-grounded audit. The
existing convergence command can flag churn across two audits. A severity
breakdown for each distinct audited revision is still missing.

## Architecture

The trend runs headless and adds no pause, prompt, or model call.

- **Series.** One result per pair of audited plan and detail digests, for the stage just audited,
  ending with the current run. Bare and detail are separate. Replaying or
  repeating an audit of unchanged text adds no result, even when a context
  change requires a new audit. Read prior history
  before saving the final report, so the current run enters once from memory
  even if its saved artifact has no sidecar or revision metadata. Order the
  latest retained historical reports by report time, oldest first, and put
  the current result last.
- **Historical evidence.** A historical artifact needs a trusted stage and
  revision to appear in the series. A Markdown-only report supplies neither.
- **Counts.** Per result, open findings by severity, counting the same kinds of
  finding for saved and current results. Audit-only replay counts the selected
  saved audit's full finding set with its saved dispositions. Fresh final
  results use the findings and dispositions the final sidecar would expose,
  including when it is withheld. Findings without a saved disposition remain
  open for this projection.
- **Incomplete or budget-limited results** are shown and marked. The owning final's
  recorded qualification determines threshold eligibility when saved coverage
  diagnostics disagree.
- **Count availability.** A revision identifier alone does not establish
  findings evidence. With no usable sample, counts are unavailable even
  when the revision is known. A usable sample is a conforming conceptual
  sample with findings evidence and can yield zero findings. An incomplete
  result with a usable sample and a current revision shows its available
  counts. The owning final's recorded qualification controls eligibility. Once counts are available,
  count the owning final's full finding set, including retained findings from
  malformed passes. Apply this rule to fresh, saved, and replayed results.
- **Revision status.** When an audited revision is stale or cannot be confirmed
  current at finalization, the trend shows the run with unavailable counts and
  excludes it from the window. Read qualification from the final result
  represented by the row. An iterative replay uses its new final result,
  and audit-only reuse uses the selected saved final. Later history reads
  use the status recorded on each final report. If live finalization cannot
  confirm that an audit-only replay still matches disk, the current row
  shows unavailable counts and is excluded even if the selected final
  qualified when written.
- **History availability.** This policy applies to the trend's history read.
  The earlier audit-reuse lookup and the separate console advisory reader keep their existing error behavior. An absent
  reports directory means empty history.
  If the reports location exists but cannot be enumerated, including when it
  is a file, mark history unavailable and
  display the current run's evidence. If a historical completeness sidecar in
  an otherwise readable inventory cannot be read, mark history partial and
  use the eligible readable rows. A readable inventory with no eligible rows
  shows empty history. These states do not change the audit verdict or exit.
- **Unsampled result.** When no sampled stage or revision is available, show
  only the current row with unavailable counts and count zero revisions.
  Report history as unavailable because this invocation cannot select a series.
  For audit-only replay the selected final must supply the stage.
- **Outlook**, first match wins:

  | Value | When | What the operator does next |
  | --- | --- | --- |
  | `converged` | The run's own headline is `clean` or `advisory-only` | Stop |
  | `too-early` | Fewer than three counted results | Follow the existing audit verdict for the next action |
  | `open` | Anything else | Follow the existing audit verdict for the next action |

- `converged` is taken from the run's headline and never recomputed.
- The existing `edit_drift` advisory is left as it is.

## Scope guardrails

- No model call is added.
- The trend gates nothing: no exit code, `--fail-on-findings` or
  `has_blocking_findings` reads it.
- Trend computation and output add no input or prompt. Existing replay
  prompt behavior is preserved.

## Audit guardrails

Do not ask for finding identity or a judgment of the outlook's accuracy.

## Expected placement

`plan_tool/convergence_diagnosis.py`, `cli/completeness_cmd.py`,
`cli/completeness_phases.py`, `docs/how-to/pipeline/audit.md`.

## References

- `integrations/shared/DIRECTIVES.md` § "Trajectory, stopping, and the three
  exits".
- `plan_tool/convergence_diagnosis.py`: `load_report_history`.
- `plan_tool/cli/completeness_cmd.py`: `finalize_completeness_run`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Matching findings between results, new/recurring/resolved counts and a
  `recurring` value (`iteration-05`).
- Output inside a loop, loop stop rules, the `plan-tool convergence` verdict.

## Risks

- Counts alone cannot show that one finding is stuck.
- Repeated audits of unchanged text never reach three results.

## Testing

Each outlook value is reachable; a run the tool itself does not certify never
reads `converged`; repeats of one revision do not advance the series; gates and
exit codes are unchanged.

## Acceptance criteria

- An attributable row with a recorded current, confirmed final counts toward the threshold even when missing usable-sample metadata makes its severity counts unavailable. Audit-only replay remains subject to the live freshness check.

- The text trend follows the audit result and precedes any optional commit message.
- Every `completeness-audit` invocation that returns an audit result shows the trend
  and outlook, with or without `--iterate` and `--json`. Existing non-trend failures, including report, reuse, and console advisory
  failures, keep their existing error and exit behavior.
- A result whose audited revision cannot be confirmed current at finalization
  shows unavailable counts and does not advance the trend window.
- A Markdown-only current run appears once, at the end. A failed trend history read
  still delivers the existing audit result and exit status.
- A quota stop before any usable sample shows unavailable counts in text
  and JSON, even when the sampled revision can be identified.
- A quota stop after a usable sample with current revision evidence shows
  the counts. Its unconfirmed final status keeps it outside the window.
- An unsampled result does not select history. Audit-only replay shows the
  selected final's counts and qualification. Iterative replay uses the new
  final's qualification, both live and in later history, within the same
  revision row.
- An audit-only replay whose sampled revision changes before finalization
  shows unavailable counts and does not advance the window.
- A replay of a saved final without a recorded stage shows only the unavailable
  current row. A fresh result with a sidecar has the same counts live and in history.
- A context-only change does not add a trend row when the plan and detail
  digests are unchanged.
- An unreadable historical sidecar yields a partial-history indication in text
  and JSON while eligible readable rows remain in the series.
- `converged` appears only when the run's own headline certifies it.
- A `changelog.d` fragment names the change.

## Deferred

- Recurring findings (`iteration-05`). Per-round output inside loops, after this
  ships.
