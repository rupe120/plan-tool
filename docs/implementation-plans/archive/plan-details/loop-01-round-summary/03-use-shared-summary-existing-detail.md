> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Report detail quality rounds with the shared summary

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Each completed detail repair round prints one step-labeled summary on stderr. When an enabled quality loop reaches an ending with nothing applied, the summary gives the existing reason. In `plan_tool/detail.py`, use the full scan for displayed findings and the existing apply-eligible state for stall progress. Cover the reporting and stop behavior in `tests/test_detail.py`, and prove that split and merge receive the same output through detail authoring in `tests/cli/test_authoring_cmds.py`.

## Table of Contents

- [Summary](#summary) — What the operator sees.
- [Table of Contents](#table-of-contents) — Where to find each section.
- [Why](#why) — What the current detail output leaves unclear.
- [Input](#input) — The scan results, progress state, and stop request the summary reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — The three files this step edits.
- [Implementation](#implementation) — Where to report progress and how to preserve the existing loop.
- [Tests](#tests) — Stubbed loop cases and split and merge command coverage.
- [Acceptance criteria](#acceptance-criteria) — Observable checks for completion.
- [References](#references) — The plan, detail loop, and graceful-stop contract.
- [Applicable guardrails](#applicable-guardrails) — The limits of the reporting change.
- [Deferred](#deferred) — Reporting work owned by other steps.

## Why

`plan_tool/detail.py:emit_detail_findings_summary()` prints a severity tally and individual findings for each nonempty scan. In `plan_tool/detail.py:_converge_run_grade_step_detail()`, the terminal banner prints another set of totals, and several no-apply paths give their reasons separately. The operator needs one place to see what the repair accomplished, what remains open, and how to request a stop while the batch is running.

## Input

- **Shared renderer.** Step 1 supplies the common round summary and the read-only view of the active announced stop path. Use the interface that lands in `plan_tool/convergence.py`.
- **Display evidence.** `plan_tool/detail.py:_cached_purity_findings()` supplies the initial scan and the post-apply rescans through the existing write-through path. These full lists include findings that triage or dispatch filters can leave open.
- **Loop progress.** `plan_tool/detail.py:_apply_eligible_ids()` supplies the IDs used to seed and advance `ConvergenceState`. `plan_tool/convergence.py:record_iteration()` owns the completed-round count and stall progress.
- **Graceful stop.** The `DetailBatchStop` object in `plan_tool/detail.py` holds the parent batch’s request. The active path can be unavailable even when a request object exists.
- **Verification limits.** Stubbed calls exercise the real reporting, stop, and file paths with controlled findings and apply outcomes. Model repair quality is outside this proof.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/detail.py` — Use the shared renderer in the detail quality loop and retain its individual finding messages.
  - `tests/test_detail.py` — Cover completed rounds, no-apply endings, and the surrounding lifecycle boundaries.
  - `tests/cli/test_authoring_cmds.py` — Drive split and merge through real detail authoring with stubbed calls.

## Implementation

**Foundational logic** — Report the full detail scan alongside the progress and stop facts the loop already owns.

- **Report at the completed-round boundary.** In `plan_tool/detail.py:_converge_run_grade_step_detail()`, emit one shared summary after the existing rescan and `record_iteration()`. Label it with the current step ID and use the completed repair count for its round number. The initial scan supplies the first comparison baseline. Keep the scan numbering used by the scan reporter independent of the repair count.
- **Compare full scans for display.** Take the severity tally from the full current scan. Compare IDs from the full scan before and after the round for resolved, new, and carried-over counts. A clean rescan is a known empty result. One way to do this is to retain the preceding full scan and use `plan_tool/convergence.py:finding_set_delta()` when the post-apply scan returns.
- **Read stall progress from the existing state.** Keep `_apply_eligible_ids()` as the input to `record_iteration()` and use the resulting stall count and budget for the summary. Feeding the full display set into the counter would let persistent deferred findings change when the loop stops.
- **Replace the separate totals and keep the finding messages.** In `plan_tool/detail.py:emit_detail_findings_summary()`, retain the severity-ordered finding lines, including their anchors, bodies, and confidence labels. Use the shared summary for numerical totals that the scan banner and terminal banner currently print. Preserve the existing stop reasons, triage and retry messages, and continuation hints.
- **Explain enabled endings with nothing applied.** Use the existing branch outcome for a clean scan, a policy stop, deferred or filtered findings, exhausted dispatches, or a graceful stop before apply. Use the latest scan when one exists, keep the completed-round count intact, and leave comparison counts unavailable when there is no completed repair to compare. A failed or rolled-back apply must never be presented as a completed repair. Keep disabled iteration and targeted recovery outside the reporting path. If the batch stops before an enabled quality scan starts at the `stop_before_quality` boundary, report why it skipped apply with scan evidence unavailable.
- **Reuse the announced request.** Read the active path from the batch stop's request and let the shared renderer handle unavailable stop support. Keep `DetailBatchStop.observe()` and the parent’s stop confirmation and cleanup at their existing boundaries. If a request arrives during a round that reaches its rescan and bookkeeping, report that round before the existing stop disposition.
- **Use the existing authoring routes.** `plan_tool/detail.py:split_step()` and `plan_tool/detail.py:merge_steps()` already call `generate_detail()` for the replacement steps. A direct renderer call in the quality loop serves both routes. Wrapper summaries would repeat the same facts and would need to recover the step’s scan and stall state from outside the loop.
- **Keep file operations at their current boundaries.** The run-grade authoring lifecycle writes or overwrites the detail, updates the pointer, and archives stale siblings before entering quality convergence. Keep apply rollback at `revert_apply_if_parse_broken()` and the existing structural-block restore in the loop. Split and merge retain ownership of their file moves, publication, and recovery.
- **Report a drift halt before the first edit.** When the existing pre-apply drift check ends the loop before any dispatch, print the shared summary with zero completed repairs and the existing halt reason, using the scan already in hand. Leave the halt and write behavior unchanged, and cover this case in this step's tests.

## Tests

### Tests for this step

- `tests/test_detail.py:test_detail_round_reports_full_scan_deltas_and_apply_eligible_stall_progress` — Drive `TestGenerateDetailIterationLoop` with stubbed scans and applies, including an open deferred finding and a clean rescan. Assert one step-labeled summary per completed round, the correct full-scan counts, the existing stall progress, and the individual finding messages without duplicate totals.
- `tests/test_detail.py:test_enabled_detail_reports_why_it_ends_without_applying` — Exercise a clean initial scan, a policy stop before dispatch, deferred or filtered findings, and exhausted dispatches. Assert the existing reason, the open findings, and zero apply calls for the ending pass. Verify disabled iteration and targeted recovery emit no quality-loop summary.
- `tests/test_detail.py:test_stop_after_quality_scan_or_round_keeps_active_body_and_skips_unstarted_work` — Extend the existing case to check that a stop observed before apply reports why nothing was applied, and a stop observed after a completed round leaves its summary and durable detail visible.
- `tests/test_detail.py:test_detail_rolled_back_apply_does_not_report_a_completed_repair` — Stub an apply that leaves an unparseable plan, verify restoration, and check that the report reflects the halt without counting a completed repair.
- `tests/cli/test_authoring_cmds.py:test_structural_authoring_reports_detail_rounds_with_the_parent_stop_path` — Use the existing `structural_command` and `structural_body_stub` fixtures for both commands. Drive `main()` with real split or merge and real detail convergence, stub the scan and apply calls, and isolate the completeness tail. Assert the saved replacement IDs and detail pointers match the summary labels, each expected summary appears once, and the path matches the single parent announcement.
- `tests/cli/test_authoring_cmds.py:test_structural_stop_chooses_continuation_from_saved_state` — Extend the merge quality-boundary case to verify the enabled pre-scan stop explains why nothing was applied, preserves the published detail, and leaves cleanup and continuation guidance to the parent.

Every added or changed case must pass before the step is done. Also rerun the existing detail overwrite, stale-sibling archival, split and merge migration, and request-cleanup cases in the two test files.

## Acceptance criteria

- Each completed repair round prints exactly one step-labeled shared summary on stderr after rescanning and recording the round. Individual finding messages remain visible.
- The open tally and comparison counts reflect full scans, including findings excluded from dispatch. Stall progress follows the existing apply-eligible counter.
- An enabled ending with nothing applied states the reason without advancing the repair count. Missing scan or comparison evidence reads as unavailable.
- Round output uses the exact active path announced by the parent batch and the shared stop note, or reports that graceful stop is unavailable.
- Split and merge integration tests reach the shared output through detail authoring and verify the saved replacement IDs. Neither command adds a wrapper summary.
- Existing checks for writes, overwrites, archival, file moves, apply rollback, stop handling, and request cleanup pass.

## References

- [Loop 01 Round Summary](../../2-loop-01-round-summary.md) — Read Architecture and Acceptance criteria for the shared reporting contract.
- [Detail quality loop](../../../../plan_tool/detail.py) — Find `_converge_run_grade_step_detail()` and `emit_detail_findings_summary()` for the existing reporting points.
- [Request a graceful stop](../../../ITERATION.md#request-a-graceful-stop) — Read how the parent announces, observes, and handles a request.

## Applicable guardrails

- **The plan’s Scope guardrails, report existing facts.** Read scan, progress, and stop data at the existing decision points. Keep continuation policy and quality judgments with their current owners.
- **The plan’s Audit guardrails, verify delivery.** Check that the facts reach the operator for detail, split, and merge. The shared renderer owns wording and layout.
- **The plan’s Expected placement, shared renderer.** Consume step 1’s renderer in `plan_tool/detail.py` and use the dependency direction established by that step.
- **The plan’s Out of scope, reporting-only change.** Keep the implementation within the declared files and the plan’s allowed behavior changes.

## Deferred

- Create and completeness-audit reporting — The other loop steps own those paths, including the completeness tail reached by split and merge.
- Session stop and pause guidance — The plan’s integration guidance step owns operator-session behavior.
