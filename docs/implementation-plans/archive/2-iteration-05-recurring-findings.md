> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Iteration 05 Recurring Findings
intent: The audit trend says which findings are new, recurring or resolved, and flags
  a blocking finding that keeps coming back.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/iteration-05-recurring-findings.md
steps:
- id: 1
  intent: Let readers distinguish a stuck blocking finding from a stream of different
    findings.
  files:
  - plan_tool/convergence_diagnosis.py
  - tests/test_convergence_diagnosis.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/iteration-05-recurring-findings/01-extend-existing-iteration-02-trend.md
  status: done
  description: 'Extend the existing iteration-02 trend in build_audit_trend. Use three
    counted revisions at the same stage as the proof: keep one blocking finding ID
    open throughout, add a second ID on the middle revision, and close that second
    ID on the third. The third row reports one recurring and one resolved finding,
    and the outlook reads recurring. Compare adjacent counted results by their stored
    Recommendation.id and count each ID once per change category. Treat the first
    usable counted row as the baseline with its open IDs marked new. Rows without
    usable findings evidence cannot establish a comparison, and a counted result with
    incomplete evidence on either side of a comparison can neither resolve an ID nor
    establish one as new, so both counts read unavailable for it; a budget-limited
    result is uncounted and skipped. Preserve revision selection and counted-revision
    totals. Use is_blocking_finding with classify_finding_domain and require the same
    ID to be open and blocking in each of the last three counted results. Keep converged
    first, then recurring, then too-early and open. Add unit tests for the proof,
    equal severity totals with changing IDs, the bare and detail blocking bars, incomplete
    and budget-limited evidence, and outlook precedence. The trend builder already
    has the findings and stage it needs, so this adds only derived trend fields and
    uses the existing IDs, history loader, and blocking rule directly. No new runtime
    dependency is needed.'
- id: 2
  intent: Keep a deliberate decline closed when the same finding returns in the trend.
  files:
  - plan_tool/convergence_diagnosis.py
  - tests/test_convergence_diagnosis.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: The exact-ID comparison supplies the trend's open-finding counts and recurring
      outlook.
  detail: docs/implementation-plans/plan-details/iteration-05-recurring-findings/02-carry-deliberate-declines-forward-exact.md
  status: done
  description: Carry deliberate declines forward by exact ID within the same stage's
    trend history. Reuse _is_decline_close to recognize the saved decision, then use
    it when calculating later open findings, change counts, and the recurring outlook.
    A decline in a report still on disk applies even if a newer final for that revision
    omits the annotation, from that report's creation time forward, with no decision
    time stored, so a decline added later to an earlier report also covers an older
    final replayed by an audit-only run; a decline whose report was replaced is still
    counted by the invocation that replaces it and not by the next. The existing _is_resolved_in_run
    helper handles one report and also recognizes applied findings, so using its result
    as a lasting closure would suppress IDs that can legitimately return. Add unit
    tests for a declined ID returning, a decline on a superseded final, an applied
    ID returning, a drift skip, and stage isolation. Keep the carry-forward in memory
    and leave saved annotations, advisory matching, and audit decisions alone.
- id: 3
  intent: Make finding movement and persistent blockers visible in the audit result.
  files:
  - plan_tool/cli/completeness_phases.py
  - tests/cli/test_completeness_cmd.py
  complexity: low
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: The completed trend calculation supplies change counts and outlook with carried
      declines applied.
  detail: docs/implementation-plans/plan-details/iteration-05-recurring-findings/03-show-three-change-counts-existing.md
  status: done
  description: Show the three change counts in the existing completeness-audit text
    trend and use the current dataclass serialization to expose them as additive fields
    under audit_trend in --json. Distinguish unavailable comparisons from zero changes
    in both formats. Extend the existing marked CLI integration suite to run the three-revision
    proof with a stubbed audit sampler and check text and JSON parity, including the
    recurring outlook. Check that --fail-on-findings still follows the audit verdict
    even when a carried decline closes the ID in the trend. Preserve the existing
    report and sidecar writes and any replacement of their contents. The display consumes
    the computed trend without writing history or changing finalization.
- id: 4
  intent: Help operators interpret the new counts and outlook without mistaking them
    for audit decisions.
  files:
  - docs/how-to/pipeline/audit.md
  creates:
  - changelog.d/completeness-audit-recurring-findings.md
  complexity: low
  change_type: non-code
  depends_on:
  - 3
  depends_on_notes:
    3: The shipped text and JSON output supply the examples and field names.
  detail: docs/implementation-plans/plan-details/iteration-05-recurring-findings/04-update-audit-how-text-example-outlook.md
  status: done
  description: Update the audit how-to's text example, outlook table, and JSON field
    reference to match the shipped output. Explain exact-ID matching, adjacent counted
    revisions, unavailable comparisons, the incomplete-evidence boundary and the skipped
    budget-limited row, and how a decline affects only the trend. Say that a decline
    is read from reports still on disk and applies from its report's creation time,
    and that new and resolved read unavailable when either counted result in a comparison
    is incomplete, and that a replay with no valid creation time uses only its own
    dispositions. Note that an ID change can make a finding read as new and that ID
    reuse can make different findings read as recurring. Add the changelog fragment
    and verify the example and field descriptions against the CLI test output.
---
# Iteration 05 Recurring Findings

## Overview

The trend matches findings between results and gains a `recurring` value.

This is part 5 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It builds on 02.

## Problem statement

The trend from `iteration-02` counts findings by severity, so a stuck finding
looks the same as a steady stream of different ones.

## Architecture

- **Same finding** means the same finding id (`review.py:_make_rec_id`). No new
  matcher.
- Matching is between adjacent counted results. Whether a row is counted follows its recorded qualification (the existing rule); coverage diagnostics only limit what a counted row can prove, and a result that is not counted is skipped, so adjacent counted rows are compared across it. An audit-only replay of an older final is compared over the counted history through that final's own position, not against a newer retained final, and still displays last. When either counted result in a comparison has incomplete evidence, the comparison can establish neither a resolved nor a new finding (an absent ID may be a sampling gap), so both counts read unavailable (not zero) for it.
- A finding declined in an earlier report that is still on disk stays closed when the same id returns, from that report's creation time forward (not display order). No decision time is stored and none is added, so a decline recorded later on an earlier report also covers rows created after that report, including an older final replayed by an audit-only run. A replayed final with no valid creation time uses only its own saved dispositions. A decline whose report a later final replaced is not recovered; the invocation that replaces it still counts the decline (its history was loaded first) and the next one reads the ID open.
- `recurring`: one blocking finding, by the stage's own bar
  (`convergence.is_blocking_finding`), is open in each of the last three counted
  results. It ranks after `converged` and before `too-early`.

## Scope guardrails

- No model call is added.
- The trend gates nothing; carried declines change no verdict or exit code.

## Audit guardrails

Do not ask for matching reworded findings.

## Expected placement

`plan_tool/convergence_diagnosis.py`, the audit output of `completeness-audit`,
`docs/how-to/pipeline/audit.md`.

## References

- `plan_tool/review.py`: `_make_rec_id`.
- `plan_tool/convergence_diagnosis.py`: `load_report_history`,
  `_is_resolved_in_run`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Fuzzy or title-similarity matching, a self-seeded verdict, a model call.
- Changing the existing advisories or their matcher.

## Risks

- A finding given a new id reads as new, and a model can reuse an id for a different finding, so `recurring` can under- or over-report.
- A decline lives in a saved report; if a later final replaces that report the decline is forgotten from the next invocation on and the finding reads open. Declines carry no decision time, so one added later to an earlier report also covers later rows.

## Testing

A finding that survives three revisions reads `recurring`, a declined one stays
closed, and gates are unchanged.

## Acceptance criteria

- The trend shows new, recurring and resolved counts and flags `recurring`.
- A `changelog.d` fragment names the change.

## Deferred

- Matching reworded findings.
