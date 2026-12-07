> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Track finding IDs across counted audit revisions

<!-- plan-tool:detail-format-version: 1 -->

## Summary

The audit trend reports how many open finding IDs are new, recurring, or resolved on each counted revision when the evidence supports those counts. It reports a `recurring` outlook when the same finding ID remains open and blocking across the last three counted revisions, unless the current headline establishes convergence. Extend `build_audit_trend` in `plan_tool/convergence_diagnosis.py` using stored IDs and the existing stage-specific blocking rule. Add unit coverage in `tests/test_convergence_diagnosis.py`.

## Table of Contents

- [Summary](#summary) — Outcome and primary files.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — What severity totals leave unclear.
- [Input](#input) — Finding evidence, dispositions, and revision qualification.
- [Files (creates vs edits)](#files-creates-vs-edits) — Files in this step.
- [Implementation](#implementation) — Comparison rules and outlook order.
- [Tests](#tests) — Proof cases and regression coverage.
- [Acceptance criteria](#acceptance-criteria) — Observable results.
- [References](#references) — Existing code contracts.
- [Applicable guardrails](#applicable-guardrails) — Boundaries on identity and audit behavior.
- [Deferred](#deferred) — Work owned by later steps and existing advisory code.

## Why

`build_audit_trend` already selects same-stage revisions and counts open findings by severity. `test_equal_counts_on_distinct_revisions_keep_separate_rows` in `tests/test_convergence_diagnosis.py` pins the distinction between equal totals and distinct revisions. The trend still gives readers the same severity summary whether one blocker persists or each revision introduces a different blocker. Comparing the IDs already attached to those findings makes that distinction visible.

## Input

- `plan_tool/convergence_diagnosis.py` supplies `AuditTrendEvidence` for live results and `AuditTrendEvidence.from_saved_final` for replay and saved history. Both carry the sampled stage, revision, coverage, qualification, findings, and per-ID annotations.
- `plan_tool/convergence_diagnosis.py` uses `_audit_trend_row` to distinguish an observed empty finding set from unavailable findings evidence. A row can count toward the revision total while its findings evidence is incomplete or unavailable.
- `plan_tool/review.py` supplies the `id` field of `plan_tool/review.py:Recommendation` as the identity used by the comparison. The trend measures continuity of stored IDs. An ID change or reuse limits what the trend can establish about the underlying finding.

## Files (creates vs edits)

New files

- None.

Existing files

- `plan_tool/convergence_diagnosis.py` — Add derived change counts to `AuditTrendRow` and the `recurring` outlook to `build_audit_trend`.
- `tests/test_convergence_diagnosis.py` — Extend the trend tests with exact-ID comparisons, evidence boundaries, and outlook precedence.

## Implementation

**Required behavior**

- **Keep recorded qualification authoritative.** Whether a row is counted follows the existing recorded-qualification rule, which the audit guide gives precedence over coverage diagnostics; diagnostics only limit what a counted row can prove. A saved final marked confirmed with budget-limited diagnostics is a counted row whose evidence is incomplete, so its comparisons read unavailable.
- **Compare a replay through its own position.** An audit-only replay of an older final is compared over the counted history through that final's own saved position, so a newer retained final is not part of its comparison or recurrence window; the row still displays last. A replay with no valid creation time has no comparison, so its counts read unavailable.
- **Compare open finding IDs on adjacent counted results.** Use the `id` field of `plan_tool/review.py:Recommendation` and the owning result’s annotations through `plan_tool/convergence_diagnosis.py`’s `_is_resolved_in_run`, the same predicate used for severity counts. Count each distinct ID once per category. New IDs are open only in the later result, recurring IDs are open in both, and resolved IDs are open only in the earlier result. Keep revision selection, row order, severity totals, and counted-revision totals as defined by the existing trend.
- **Represent zero and unavailable separately.** Add `new_count`, `recurring_count`, and `resolved_count` as derived row fields, using `None` for unavailable counts. The first usable counted result provides the baseline, with its open IDs marked new and zero recurring or resolved when its evidence is complete. Uncounted rows do not participate. Once the baseline exists, preserve adjacency among counted results. A counted row with unavailable findings cannot supply either side of a comparison or be bypassed to compare the rows on either side.
- **Require complete evidence for claims based on absence.** A budget-limited or unconfirmed result is not a counted row and is skipped, so the adjacent counted rows are compared across it. A counted row whose evidence is marked incomplete makes both new and resolved unavailable for its comparisons, whether it is the later endpoint or the baseline, even if its observed findings support a severity count. When both endpoints have usable findings, their shared open IDs can still establish recurrence through observed presence.
- **Require one shared blocker across all three results.** For each of the last three counted results, evaluate its open recommendations using `plan_tool/convergence.py`’s `is_blocking_finding` with that result’s stage and `plan_tool/review.py`’s `classify_finding_domain`. The `recurring` outlook requires at least one ID in all three open blocking sets. Unavailable findings evidence in that window cannot establish the outlook. Keep the precedence `converged` for `clean` or `advisory-only`, then `recurring`, then `too-early` for fewer than three counted revisions, then `open`.

**Suggested approach**

Keep each selected `AuditTrendEvidence` alongside its existing row while building the trend. Use sets of stored IDs for the three counts and intersect the blocking ID sets for the outlook. Severity totals can stay flat when every ID changes, so use them for display and use the stored IDs for comparison. `load_audit_trend_history` and the existing evidence inputs already supply the full proof without a persistence change, model call, or new dependency.

`plan_tool/cli/completeness_cmd.py`’s `finalize_completeness_run` already passes live or replayed evidence to `build_audit_trend`. Retain that call signature. Step 3 owns the user-facing output through the existing renderer and serializer in `plan_tool/cli/completeness_phases.py`.

## Tests

### Tests for this step

Add or extend these cases in `tests/test_convergence_diagnosis.py`. Every case must be green before the step is complete.

- `test_three_counted_revisions_report_recurring_and_resolved_ids` — Keep blocking A open across `{A}`, `{A, B}`, and a third result with A open and B marked applied. Assert counts of `(1, 0, 0)`, `(1, 1, 0)`, and `(0, 1, 1)` in new, recurring, resolved order, with three counted revisions and a `recurring` outlook.
- `test_equal_severity_totals_with_different_ids_report_turnover` — Give three revisions the same severity totals and different IDs. Each comparison reports one new, zero recurring, and one resolved, with an `open` outlook.
- `test_change_counts_deduplicate_ids_and_use_owning_result_dispositions` — Repeat IDs in the inputs and verify each category counts an ID once. Applied and deliberate decline closures exclude IDs from their own result’s open set, while a drift skip leaves its ID open.
- `test_recurring_outlook_uses_the_stage_blocking_bar_on_every_result` — Verify that a medium code-domain completeness finding blocks in detail, that the same case falls below the bare-stage bar, and that a medium documentation finding falls below the detail-stage bar. A bare-stage medium code-domain correctness finding can establish recurrence. A shared ID that drops below the bar on any one of the three rows cannot establish it.
- `test_replay_of_an_older_final_compares_only_through_its_own_position` — Retain a newer final, replay an older one, and assert the replay row displays last, its new, recurring and resolved counts compare only the history through its own position, and an untimed replay reads unavailable.
- `test_confirmed_final_with_budget_limited_diagnostics_is_counted_but_incomplete` — Assert the row keeps its counted slot and its comparisons read unavailable.
- `test_incomplete_counted_endpoint_preserves_only_observed_recurrence` — Exercise an incomplete counted row on either side of a comparison, as endpoint and as baseline. Assert unavailable new and resolved counts, preserve recurrence for an ID observed open on both sides, and preserve the counted total. Add a budget-limited middle row and assert it is skipped, so the two complete counted rows around it are compared directly.
- `test_missing_findings_do_not_supply_a_baseline_or_bridge_counted_rows` — Verify that the first usable counted row supplies the baseline after missing evidence. A later counted row with unavailable evidence prevents a comparison across that gap and cannot prove three-result recurrence.
- `test_changes_compare_adjacent_counted_rows` — Place an uncounted row between usable counted rows and verify the comparison uses the preceding counted result while preserving display order and the counted total.
- `test_outlook_uses_current_headline_before_revision_threshold` — Extend the existing precedence test so `clean` and `advisory-only` beat a proven recurring blocker, and so the non-converged cases cover `recurring`, `too-early`, and `open`.

Run `uv run pytest tests/test_convergence_diagnosis.py -q` and the plan’s declared test command.

## Acceptance criteria

- The three-revision proof returns one recurring and one resolved ID on its third row and a `recurring` outlook.
- Exact-ID turnover remains visible with equal severity totals, and duplicate occurrences contribute once per change category.
- Missing evidence cannot prove a comparison or recurrence. Incomplete counted evidence leaves new and resolved unavailable on either side of a comparison; a budget-limited row is uncounted and skipped.
- The last three counted results must share an open ID that meets the blocking bar on every result. A converged headline takes precedence.
- Existing revision selection, ordering, severity totals, and counted-revision tests pass. The change is confined to the two declared files.

## References

- [Finding identity](../../../../plan_tool/review.py) — Read `_make_rec_id` for the source of the stored IDs.
- [Trend evidence and dispositions](../../../../plan_tool/convergence_diagnosis.py) — Read `load_audit_trend_history`, `_audit_trend_row`, and `_is_resolved_in_run` for result selection, usable findings, and per-result closure.
- [Stage blocking policy](../../../../plan_tool/convergence.py) — Read `is_blocking_finding` for the predicate the outlook uses.

## Applicable guardrails

- The plan’s “Scope guardrails”, audit behavior — Treat `recurring` as an outlook on the trend result. Audit verdicts, gates, and exit codes continue to use their existing inputs.
- The plan’s “Scope guardrails”, model calls — Derive the counts and outlook from the audit evidence already in memory.
- The plan’s “Audit guardrails” and “Out of scope”, finding identity — Limit comparisons to stored IDs and keep the existing advisory code outside the change.

## Deferred

- Cross-result carry-forward of deliberate declines — Step 2 owns the lasting effect of a saved decline.
- Text and JSON presentation and operator guidance — Steps 3 and 4 own those deliverables.
- Existing history and advisory matching — `plan_tool/convergence_diagnosis.py`’s `load_report_history` and `_matches` serve the separate diagnosis path. This step uses the selected trend evidence directly.
