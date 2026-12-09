> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Put the shared summary in the completeness audit closing output

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Iterative and one-shot completeness audits end with one shared console summary that gives the audit result, the audited stage, the distinct revision count for that stage, the total across stages, and any eligible advisories. `plan_tool/cli/completeness_cmd.py` and `plan_tool/cli/completeness_phases.py` bring those facts together at finalization. `plan_tool/completeness_report.py` extends the existing read-only revision count using stage evidence already stored in final sidecars. Under `--json`, the closing block goes to stderr and stdout retains its existing JSON payload.

## Table of Contents

- [Summary](#summary) — What the operator sees.
- [Table of Contents](#table-of-contents) — Where to find each section.
- [Why](#why) — Which audit facts are currently hard to read together.
- [Input](#input) — The revision, stage, trend, and advisory evidence.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files this step edits.
- [Implementation](#implementation) — How the closing block uses the existing evidence and finalization path.
- [Tests](#tests) — History cases and stubbed audit tails.
- [Acceptance criteria](#acceptance-criteria) — Observable output and lifecycle checks.
- [References](#references) — The revision count and advisory contracts.
- [Applicable guardrails](#applicable-guardrails) — The plan boundaries that govern the change.
- [Deferred](#deferred) — The neighboring consumers outside this step.

## Why

`plan_tool/completeness_report.py:audit_round_number()` counts distinct audited revisions across stages. It cannot tell the operator how much history belongs to the stage that supplied the current result. `plan_tool/cli/completeness_phases.py:_persist_and_present_report()` presents iterative and one-shot results separately, and `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` prints history advisories later on the text path, after the JSON path has already returned. Bringing the result, stage history, and warnings together lets the operator review the audit before deciding what to do next.

## Input

- **Shared rendering and repair rounds.** Step 1 supplies the shared renderer. Step 4 supplies completeness repair-round output. This step uses the renderer for the audit run’s final result.
- **Audited stage and revision.** `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` has the sampled stage and the captured reused result. `plan_tool/completeness_report.py:audited_revision_of()` exposes the revision carried by the qualified result. Each final sidecar, loaded as a `SavedReview`, carries its audit stage and audit revision.
- **Finding counts.** `plan_tool/convergence_diagnosis.py:build_audit_trend()` provides the current row’s `severity_counts`, `resolved_count`, `new_count`, and `recurring_count`. Its comparison and replay rules determine which counts are available.
- **Advisories.** `plan_tool/completeness_report.py:prepare_audit_shape_advisory_display()` checks whether the audit-shape advisory is current. `plan_tool/cli/completeness_cmd.py:_convergence_loop_advisory_lines()` supplies impact recurrence, bare-mechanism findings, and edit drift through the existing diagnosis functions.
- **Verification.** Stubbed model calls supply controlled findings and let the tests exercise the real closing and persistence paths.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/cli/completeness_cmd.py` — Assemble closing facts in the common finalization path and collect eligible history advisories after persistence.
  - `plan_tool/cli/completeness_phases.py` — Supply the facts the closing block needs; leave existing live output as it is.
  - `plan_tool/completeness_report.py` — Extend the read-only revision history with stage counts.
  - `tests/cli/test_completeness_cmd.py` — Exercise the closing block, output streams, and finalization lifecycle.
  - `tests/test_completeness_report.py` — Pin stage attribution and the existing revision identity rules.

## Implementation

**Foundational logic** — Present one audit-closing summary from the evidence that belongs to the audit being reported.

- **Count distinct revisions across all stages and within the audited stage.** Extend the history read behind `plan_tool/completeness_report.py:_saved_audit_round_keys()` so a qualifying final sidecar can contribute the same normalized revision key to the total and to its recorded stage. Retain eligibility through `is_reusable_audit_sidecar()`, the existing digest-pair identity, and legacy absolute-path comparison. A valid revision with no recognized stage contributes to the total. If the same revision has evidence in both stages, it contributes once to each stage and once to the total.
- **Use the stage and revision of the audit that supplied the result.** Use the captured sampled stage for fresh results and the saved stage for reused results, including reuse that skips the final write. Add the current audited revision to the applicable sets even when the invocation writes no final findings sidecar. If the audited stage is missing, display the stage and its count as unavailable and retain the total when the revision is known. If the audited revision is missing, display both counts as unavailable. Use `finalize_completeness_run()`’s sample and reuse evidence for this display so edits during the audit cannot silently relabel what it judged.
- **Capture prior comparison evidence before persistence.** Take open severity from the final audit result, not the trend, because the trend omits some deterministic findings. Use the current row from `plan_tool/convergence_diagnosis.py:build_audit_trend()` for audit-to-audit changes and say they cover the trend's findings only. Map recurring to carried over. Show the changes as unavailable when the row has no actual earlier audit to compare, including a first audit, where the trend counts every finding as new; leave the trend's own values and JSON as they are. Read the prior trend before the final write so sidecar replacement cannot change the comparison. Inherited tails need those counts for the closing block even though they suppress the separate trend presentation.
- **Close both modes through the same presentation path.** In `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()`, pass the final result and available facts to the shared renderer. Show the stage count beside the total and use invocation elapsed time where measured. Report stall progress only when the invocation supplies comparable loop state. Omit the graceful-stop instruction from the closing block. Keep the block and its advisories on stderr under `--json`, with the existing stdout JSON payload intact.
- **Add the block last; move nothing.** Print it after the existing output in both modes. Leave `console_summary()`, the grouped report, saved reports and JSON as they are, so some facts appear twice on screen. Repeat the prepared audit-shape display in the block. Collect history advisories after the final write, retaining `_emit_convergence_loop_advisories()`’s existing skips for reuse without a write, withheld final findings, and failed writes, and show them only when this run wrote a final findings sidecar: a stopped sampler that saves Markdown alone shows none. Where that helper prints them today, keep it; the block repeats the same lines. Reuse the existing impact-recurrence and mechanism/edit-drift composition.
- **Keep the change local to presentation and the read-only count.** One approach is to collect total and per-stage key sets during the existing revision scan and use the same finalizer for both audit modes. The trend’s `counted_revisions` uses comparison evidence, so it cannot supply the stage revision count. Keep the existing saved report round value, persistence arguments, checkpoint replacement, commit flow, and `_consume_honored_stop()` boundary. The inherited `plan_tool/cli/authoring.py:_run_completeness_tail()` already reaches the common finalizer and supplies the parent’s next-step and result sinks.
- **Never let the block change the outcome.** A history read added for the block, including on one-shot reuse and inherited tails, that fails leaves the affected fields unavailable. Report writes, JSON, commits, stop consumption and exit codes behave as before. Cover one-shot reuse and an inherited tail with unreadable history.
- **Leave neighbors as they are.** The question flow in `plan_tool/questions.py` keeps its total-only revision count, and standalone convergence diagnosis keeps its presentation; this step only reuses its classifiers.
- **Keep trend evidence apart from trend presentation.** The closing block may build the trend for its counts, but the existing switch still decides whether the trend is printed on its own and whether `audit_trend` appears in the JSON. Inherited tails are always text (`plan_tool/cli/authoring.py` sets `json` to false), so verify that a real inherited tail with comparable history shows the counts in its closing block without printing a separate trend, and verify unchanged JSON through standalone iterative and one-shot audits.
- **Judge “no earlier audit” the way the trend row does.** A replayed result's changes are computed only from evidence saved before it, even when later revisions are displayed. Use that same history and replay cutoff to decide availability, so replaying a plan's first result beside later saved revisions shows its changes as unavailable. Leave the trend and JSON as they are, and cover this replay case in the tests.

## Tests

### Tests for this step

Every listed case must be green before this step is finished.

- `tests/test_completeness_report.py:test_stage_counts_share_total_revision_identity` — Covers a bare-to-detail transition, unchanged saves, a detail-only change, a revert, legacy absolute-path normalization, and a revision evidenced in both stages.
- `tests/test_completeness_report.py:test_stage_counts_use_only_eligible_finals_with_audited_revisions` — Confirms a final with no recognized stage still counts toward the total and that checkpoints, unreadable sidecars, and revisionless finals contribute no keys.
- `tests/cli/test_completeness_cmd.py:test_closing_summary_uses_stage_and_revision_from_audit_evidence` — Covers a live stage change after sampling, unchanged reuse with no write, a known current revision with final findings withheld, and missing stage or revision evidence.
- `tests/cli/test_completeness_cmd.py:test_closing_summary_uses_current_trend_row_for_audit_deltas` — Checks measured zero and unavailable comparisons including a first audit, an open deterministic finding that the trend does not track, and that prior history is read before the final write.
- `tests/cli/test_completeness_cmd.py:test_closing_advisories_repeat_with_existing_eligibility` — Exercises fresh and stale audit-shape evidence, edit drift with and without matching bare-mechanism guidance, impact recurrence, the history-read skips when no usable final sidecar is written (including a stopped sampler beside older evidence), and that existing output lines are unchanged.
- `tests/cli/test_completeness_cmd.py:test_json_audits_close_on_stderr_and_keep_existing_payload` — Runs both modes with stubbed calls, parses stdout as one existing-shape payload, checks advisory placement on stderr, and retains the malformed-history regression.
- `tests/cli/test_completeness_cmd.py:test_authoring_tail_keeps_original_presentation` — Extend the detail, split, and merge cases to expect one closing block while preserving the parent’s final-result and next-step handling.
- `tests/cli/test_completeness_cmd.py:test_closing_output_preserves_report_and_stop_lifecycle` — Extend existing finalization coverage to check saved content, checkpoint replacement, commit and request-consumption order, and return codes for ordinary completion, findings, and early exits.

## Acceptance criteria

- Both audit modes print one run-closing summary with the result, stage, stage count, total revision count, and available audit-to-audit progress.
- An unchanged re-audit leaves both counts stable. A revision with missing stage evidence still contributes to the total. Missing current evidence appears as unavailable for the fields that depend on it.
- Each eligible advisory appears in the closing block, existing output is unchanged, and a failed history read changes neither saved artifacts nor the exit code. History-based advisories that require a final sidecar read it after the write.
- With `--json`, stdout parses as the existing JSON response and the closing block appears on stderr.
- Standalone and inherited tails retain their report writes, sidecar replacement, commits, stop request handling, saved content, and exit codes. Inherited tails continue to hand next-step commands to the parent.

## References

- [Audit guide — Round number, display only](../../../../how-to/pipeline/audit.md#round-number--display-only) — Defines revision identity and history eligibility.
- [Convergence diagnosis](../../../../../plan_tool/convergence_diagnosis.py) — See `build_audit_trend()` for comparison evidence and `classify_edit_drift()` for advisory eligibility.

## Applicable guardrails

- The plan’s **Scope guardrails** and **Step intent** confine this change to presenting the evidence already available to audit finalization.
- The plan’s **Audit guardrails** make delivery of those facts the verification target. Tests can assert the output stream, placement, and values while allowing wording to evolve.
- The plan’s **Expected placement** keeps formatting in the shared renderer and audit history access in its existing owners.
- The plan’s **Out of scope** keeps the closing block outside continuation policy and the persisted and machine-readable contracts.

## Deferred

None.
