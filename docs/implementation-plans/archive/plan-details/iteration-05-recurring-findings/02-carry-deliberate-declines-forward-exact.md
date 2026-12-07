> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Carry deliberate declines forward by exact finding ID

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A deliberately declined finding stays closed when its exact ID returns in a result from the same audit stage, starting at the declining report’s creation time. The trend uses that closure for open severity totals, finding change counts, and the `recurring` outlook. Extend `plan_tool/convergence_diagnosis.py` to derive closures in memory from the saved finals captured before the current write. Add unit coverage in `tests/test_convergence_diagnosis.py` for returns, replay, report replacement, and stage isolation.

## Table of Contents

- [Summary](#summary) — Observable outcome and primary files.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — How a saved decline gets lost from the trend.
- [Input](#input) — Report timestamps, annotations, and step 1’s result.
- [Files (creates vs edits)](#files-creates-vs-edits) — Files in this step.
- [Implementation](#implementation) — Closure rules and the trend calculation.
- [Tests](#tests) — Cases that prove the rules.
- [Acceptance criteria](#acceptance-criteria) — Observable behavior.
- [References](#references) — Code and documentation anchors.
- [Applicable guardrails](#applicable-guardrails) — Limits on trend behavior.
- [Deferred](#deferred) — Existing consumers outside this change.

## Why

`plan_tool/convergence_diagnosis.py`’s `_audit_trend_row` filters findings using only the row owner’s annotations. `build_audit_trend` also selects a single final for each prior revision, so a newer final with empty annotations can hide a decline recorded in an earlier final that still exists. When the same ID returns, that loss can inflate the open counts and make a deliberately closed finding look like a persistent blocker.

## Input

- **Step 1** supplies exact-ID change counts and the blocking recurrence outlook for counted revisions.
- **Saved finals** come from `plan_tool/convergence_diagnosis.py`’s `load_audit_trend_history`. Its `AuditTrendHistory.finals` holds readable completeness finals with valid creation times, including finals the trend later drops from row selection.
- **Current evidence** comes from `plan_tool/convergence_diagnosis.py`’s `AuditTrendEvidence`. The `from_saved_final` path can preserve the replayed report’s original `created_at` for comparison, while fresh evidence represents the current invocation.
- **Saved decisions** are keyed by finding ID in the `annotations` field of `plan_tool/review_persistence.py:SavedReview` in `plan_tool/review_persistence.py`. `update_annotation` preserves the report’s `created_at`, so the trend can establish the report’s age but has no separate timestamp for the decision.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/convergence_diagnosis.py` — Apply same-stage, time-bounded decline closures to the audit trend’s open findings.
- `tests/test_convergence_diagnosis.py` — Extend the saved history and trend unit cases.

## Implementation

**Required behavior**

- **Collect declines before selecting one row per revision.** In `plan_tool/convergence_diagnosis.py`’s `build_audit_trend`, use the same-stage finals in the captured history, including a final superseded by a newer report for the same revision or omitted because it shares the current revision. A saved decline can supply closure evidence even when its report supplies no displayed row.
- **Use the saved decision as recorded.** Reuse `plan_tool/convergence_diagnosis.py`’s `_is_decline_close`, which recognizes a `skip` with an empty `halt_reason`. Keep `_is_resolved_in_run` for each row’s own dispositions. Carrying its full result forward would turn an `applied` finding into a lasting closure and hide a legitimate return. A drift skip leaves the finding open.
- **Handle an untimed replay.** A replayed final whose `created_at` is not a valid timestamp uses only its own saved dispositions and receives no time-bounded declines from other reports; cover it in the replay test.
- **Use creation time for each saved result.** A decline applies to the exact ID in its own stage at the source report’s `created_at` and on later results. Earlier results remain eligible to show the ID open. For example, an annotation added today to Monday’s report covers a Wednesday final replayed today. A decline originating in Thursday’s report cannot close that Wednesday replay, even though the current row appears last.
- **Use the invocation’s captured history.** `plan_tool/cli/completeness_cmd.py`’s `finalize_completeness_run` loads history before persisting the current report and passes the selected saved final through `AuditTrendEvidence.from_saved_final` on audit-only replay. A report overwritten during persistence supplies its decline to that invocation. The next invocation uses the finals it can read at that point.
- **Feed the same open findings into each trend calculation.** Apply carried closures to the findings used by `_audit_trend_row` for severity totals and by step 1 for change counts and blocking recurrence. Preserve row selection, evidence availability, the stage’s blocking rule, and outlook precedence. A carried decline alone cannot turn unavailable evidence into a known zero or change the audit headline.

**Suggested approach**

- Keep a local lookup of the earliest source report time for each declined ID in the selected stage. Build it from `AuditTrendHistory.finals` before collapsing rows, and retain each row owner’s timestamp where needed. `plan_tool/convergence_diagnosis.py`’s `_parse_saved_created_at` supplies the existing timestamp parsing. Fresh current evidence can use all applicable declines from the captured history. Replayed evidence needs its saved timestamp as the cutoff.
- Filter the step 1 open finding set once per usable row, then use that result for the three trend calculations. The existing pre-write snapshot and report times support the full behavior within the trend module. Keep the lookup local to the call and reuse the existing CLI wiring and annotation schema.

## Tests

### Tests for this step

Add these unit cases in `tests/test_convergence_diagnosis.py` near the existing trend tests. Reuse `_trend_evidence`, `_save_trend`, and `_trend` where they fit.

- `test_returning_declined_id_stays_closed_from_source_report_forward` — An earlier row still counts the ID, the declining row resolves it, and later returns add neither open severity nor new or recurring counts and cannot trigger a `recurring` outlook. A different ID with the same title remains open.
- `test_decline_on_superseded_final_survives_revision_selection` — A newer final owns the revision’s single row, and the older final still on disk keeps the exact ID closed despite the newer final’s empty annotations.
- `test_audit_only_replay_uses_report_creation_time_for_declines` — A decline added after the replayed final was written still closes the ID when its source report predates the replayed final. A decline whose source report postdates the replayed final leaves the replayed row open.
- `test_replaced_report_decline_lasts_for_the_captured_invocation_only` — Build once from history captured before overwriting a declining sidecar, then again from newly loaded history. The first trend keeps the ID closed and the second sees it open.
- `test_applied_id_can_return_as_new` — The owning report counts the ID as closed, and a later report with the same ID and no disposition counts it as open and new.
- `test_drift_skip_leaves_id_open_for_recurrence` — A blocking ID with a drift skip stays open and can trigger `recurring` across three counted revisions.
- `test_decline_carry_forward_is_isolated_by_audit_stage` — A decline in one stage does not close the same ID in the other stage.

Every listed test and the existing trend tests must be green before the step is finished.

## Acceptance criteria

- A saved decline still in the captured history must close only its exact ID in its own audit stage, from the source report’s creation time forward. This includes superseded finals and audit-only replay.
- When an invocation replaces the sole report carrying a decline, its trend must still use the captured decision. A subsequent invocation must read the returned ID as open if its evidence supplies no other closure.
- The open severity totals, change counts, and recurrence outlook must agree on which IDs are open. Applied findings must be eligible to return, and drift skips must leave findings open.
- The trend calculation must leave saved annotations intact and preserve qualification, audit decisions, and exit behavior.

## References

- [Recommendation identity](../../../plan_tool/review.py) — Find `_make_rec_id` for the stored ID format.
- [Trend and diagnosis](../../../plan_tool/convergence_diagnosis.py) — See `build_audit_trend`, `load_audit_trend_history`, and `_is_resolved_in_run`. `load_report_history` supplies the separate diagnosis history.
- [Completeness finalization](../../../plan_tool/cli/completeness_cmd.py) — See `finalize_completeness_run` for pre-write history capture and audit-only replay.
- [Audit trend guide](../../../docs/how-to/pipeline/audit.md#what-makes-a-revision-distinct) — See how the trend selects a row for each revision.

## Applicable guardrails

- **The plan’s Scope guardrails, model use and audit authority.** Derive the change from saved evidence inside the trend calculation. Keep the existing qualification and decision paths independent of the closure lookup.
- **The plan’s Audit guardrails and Out of scope, finding identity and advisories.** Use stored IDs at the trend boundary. Leave semantic matching and advisory evaluation with their existing owners.

## Deferred

- **Advisory history and matching** — `plan_tool/convergence_diagnosis.py`’s `load_report_history`, `build_collapsed_completeness_passes`, and `_matches` serve the existing diagnosis and advisories. They retain their current disposition and matching behavior.
