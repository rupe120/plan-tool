> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Report completeness repair rounds with the shared summary

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Each completed `completeness-audit --iterate` repair round prints one shared summary on stderr. An enabled repair loop that ends without automatic edits reports the reason, including when conceptual findings remain for session review. Wire the summary into `plan_tool/cli/completeness_phases.py` using the findings the loop already collects, and exercise both outcomes with stubbed calls in `tests/cli/test_completeness_cmd.py`. The summary uses the internal repair iteration, which counts a different unit of work from the audit’s revision count.

## Table of Contents

- [Summary](#summary) — What the operator sees.
- [Table of Contents](#table-of-contents) — Where to find each section.
- [Why](#why) — What the current output leaves unclear.
- [Input](#input) — The findings, counters, and stop facts the summary reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two files this step edits.
- [Implementation](#implementation) — Where to report progress and terminal reasons.
- [Tests](#tests) — Stubbed reporting cases and existing lifecycle checks.
- [Acceptance criteria](#acceptance-criteria) — Observable completion checks.
- [References](#references) — The operator contracts for round numbering and graceful stop.
- [Applicable guardrails](#applicable-guardrails) — The boundaries of the reporting change.
- [Deferred](#deferred) — Related reporting owned by other steps.

## Why

The iteration-done line in `plan_tool/cli/completeness_phases.py`’s `_run_iterate_convergence_loop()` gives resolved, new, and total open counts. It leaves the severity mix, carried-over findings, stall progress, and stop instructions elsewhere or unavailable. If no finding reaches automatic apply, the loop can leave the operator with a halt message or manual-review guidance and no comparable repair summary.

## Input

- **Shared rendering and stop path.** Step 1 supplies the shared renderer and a read-only view of the announced stop path. Use the interface that lands in `plan_tool/convergence.py`. The `StopRequest` passed to the loop comes from `plan_tool/cli/completeness_cmd.py:cmd_completeness()`.
- **Repair findings.** The nested `_open_findings_now()` in `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()` combines deterministic well-formedness and self-consistency findings. Its initial scan is the baseline for the first repair. `plan_tool/convergence.py:record_iteration()` advances `ConvergenceState.iteration` and retains the previous and current ID sets for `finding_set_delta()`.
- **Terminal reason and conceptual evidence.** `plan_tool/cli/completeness_phases.py:_remap_iterate_stop_for_conceptual_bar()` can turn an existing stop reason into `terminal_hand_apply`. The loop retains the sampled or reused conceptual recommendations in `_audit_recs` for the report and session review.
- **Verification limits.** Stubbed calls exercise the reporting and file lifecycle with known findings and apply results. Model repair quality is outside this proof.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/cli/completeness_phases.py` — Replace the completed-iteration line and add shared reporting at existing no-edit endings.
  - `tests/cli/test_completeness_cmd.py` — Cover changed findings and no-edit endings, and update the graceful-stop assertion that reads the old line.

## Implementation

**Foundational logic** — Render the completeness repair loop’s progress and terminal reason from evidence it already owns.

- **Report completed repairs after bookkeeping.** In `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()`, replace the iteration-done line after the successful reparse, rescan, and `record_iteration()`. Tally severities from `current_findings` and take resolved, new, and carried-over counts from the matching previous and current ID sets through `plan_tool/convergence.py:finding_set_delta()`. A successful empty rescan supplies a known zero open count. Use the completed repair iteration, elapsed time, and stall progress from the live `ConvergenceState` and its budget.
- **Report the reason selected by the existing terminal branch.** Cover the `should_continue()` exit and the `not open_apply` exit when the loop ends without automatic edits. Use the reason after the existing conceptual-bar remap. Keep the specific guidance for manual fixes and deferrals, and acknowledge retained conceptual findings for session review when they remain, even if the deterministic repair set is empty. Keep those conceptual IDs outside the repair tally, delta, and continuation state.
- **Keep terminal evidence honest.** A no-edit ending uses the current completed-repair count, which can be zero. When the loop has only one scan or stops before collecting repair findings, pass unavailable comparisons or findings as appropriate. Report a stop before the first edit from the existing stop outcome, including the return immediately after conceptual sampling. Use the step 1 path view for graceful-stop instructions.
- **Keep lifecycle ownership at its current boundaries.** Leave `write_pre_apply_audit_checkpoint()` before apply dispatch. Keep apply, rollback, and post-edit validation at their current sites, so a failed reparse or rescan never produces a completed-round summary. Preserve the stop observations, the `_emit_scope_guard_plan()` tail, and the `iteration_session` exit. The command still owns request consumption.
- **Keep the change local to presentation.** A direct renderer call at the completed-round site and a small local way to share terminal formatting are enough. A fresh scan or audit-history lookup would read a different comparison and add work without improving the repair summary.
- **Report a drift halt before the first edit.** When the existing pre-apply drift check ends the loop before any dispatch, print the shared summary with zero completed repairs and the existing halt reason, using the scan already in hand. Leave the halt and write behavior unchanged, and cover this case in this step's tests.

## Tests

Use `tests/cli/test_completeness_cmd.py`. Extend `TestBarSteeringMidRun` for controlled finding evidence and `TestGracefulCompletenessStop` for stop timing. Keep the real repair loop and shared renderer in the exercised path.

### Tests for this step

- `test_completed_repair_summary_uses_deterministic_rescan_and_repair_iteration` — Stub apply and consecutive scans that resolve one ID, introduce one, and carry one over. Assert the current severity tally and all three counts on stderr, one summary for repair iteration 1, and the removal of the old line.
- `test_no_apply_summary_reports_current_reason_and_retained_conceptual_findings` — Stub a qualified conceptual blocker and no automatic work. Assert zero completed repairs, the existing `terminal_hand_apply` reason, session-review guidance, an unavailable delta, retention of the conceptual finding, and zero apply calls. Also exercise a clean no-apply case so the output follows the actual reason.
- `test_stopped_sampler_bypasses_apply_and_finalizer_calls` — Extend the existing test to assert the no-edit stop summary with unavailable repair evidence. Preserve its call assertions.
- `test_apply_stop_finishes_round_and_keeps_edits` — Replace the old line assertion with the shared summary and announced path on the successful branch. On the failed branch, assert that no completed-round summary appears and retain the rollback and pending-request assertions.

Run `uv run pytest tests/cli/test_completeness_cmd.py -q`. Every listed case and the existing checkpoint and rollback regressions must pass before the step is finished.

## Acceptance criteria

- Each completed repair iteration must emit one shared stderr summary at the existing reporting boundary. Its iteration number must come from the repair loop, and its finding counts must match the existing scans and ID sets.
- An enabled loop that ends without edits must say so and give the existing reason, including a stop before the first edit. When conceptual findings remain, the output must direct attention to session review while preserving their report disposition.
- A missing comparison must appear as unavailable, and a completed clean scan must register zero open findings.
- The summary must use the announced stop path when available and the shared unavailable indication otherwise. With `--json`, stdout must remain machine-readable.
- Checkpoint timing, apply and rollback outcomes, stop observation and consumption, and scope and lock cleanup must retain their existing behavior.

## References

- [Round number in the audit guide](../../../../how-to/pipeline/audit.md#round-number--display-only) — Defines the audit’s distinct-revision count.
- [Request a graceful stop](../../../../ITERATION.md#request-a-graceful-stop) — Describes the announced path and when a request can take effect.

## Applicable guardrails

- **Plan’s Scope guardrails — existing facts.** Keep the renderer downstream of the repair decisions and use the stop reason the loop already selects.
- **Plan’s Audit guardrails — operator evidence.** Verify the reported facts and their sources in the stubbed tests. Leave copy and layout to the shared renderer.
- **Plan’s Expected placement — shared renderer.** Consume step 1’s interface and keep completeness-specific evidence selection at the existing call site.
- **Plan’s Out of scope — reporting boundary.** Keep production changes within the completeness repair phase and preserve the command’s control flow and machine-readable contracts.

## Deferred

- Audit-run closing summary, revision counts, and edit-drift advisory — Step 5 owns the audit closing output and uses the existing advisory evidence from `plan_tool/convergence_diagnosis.py:classify_edit_drift()`.
- Create and detail repair summaries — Steps 2 and 3 own `plan_tool/create.py:_converge_create_plan()` and `plan_tool/detail.py:_converge_run_grade_step_detail()`, respectively.
