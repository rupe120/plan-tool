> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Report create repair rounds and prove the headless path

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A headless `create --iterate` prints the shared summary after each completed repair and rescan, including when a prose-only repair skips step and reference reproposal. An enabled loop that ends without applying anything reports why it ended. Wire the reporting into the existing loop in `plan_tool/create.py` and exercise it with stubbed model calls in `tests/test_create.py`. Use the findings the loop already carries forward and the graceful-stop path create already announced.

## Table of Contents

- [Summary](#summary) — What the operator sees.
- [Table of Contents](#table-of-contents) — Where to find each part of the detail.
- [Why](#why) — What create's current output leaves unclear.
- [Input](#input) — The snapshots, loop state, and stop path the summary reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two files this step edits.
- [Implementation](#implementation) — Where to report completed rounds and no-apply endings.
- [Tests](#tests) — Headless cases and lifecycle regressions.
- [Acceptance criteria](#acceptance-criteria) — Observable checks for the reporting path.
- [References](#references) — The graceful-stop and round-number contracts.
- [Applicable guardrails](#applicable-guardrails) — The limits of create's reporting change.
- [Deferred](#deferred) — Reporting work owned elsewhere.

## Why

`plan_tool/create.py`’s `_converge_create_plan()` prints a terminal banner for `should_continue()` stops and separate messages for deferral and exhausted eligible retries. Its two completed-round branches rescan and record the new findings without showing what changed. The operator can see individual events but cannot read the round’s progress and stop instructions together while create is still running.

## Input

- **Step 1** supplies the shared summary renderer and the read-only view of the active announced stop path. Use the interface that lands in `plan_tool/convergence.py`.
- **Findings and progress.** `plan_tool/create.py`’s `_converge_create_plan()` seeds `ConvergenceState.current_finding_ids` from the initial deterministic scan. `plan_tool/convergence.py`’s `record_iteration()` advances the round, rolls the prior and current ID sets forward, and updates the stall count. `finding_set_delta()` returns introduced, resolved, and persisted IDs in that order.
- **Stop path.** `plan_tool/create.py`’s `create_plan()` starts `StopRequest` after acquiring the mutation lock. A nested project can use the controlling checkout’s stop path. Read the active path from the request that made the announcement.
- **Test evidence.** Stubbed responses exercise create’s reporting and file lifecycle. Model repair quality is outside the proof.

## Files (creates vs edits)

- **New files:** None.
- **Existing files (edits only):**
  - `plan_tool/create.py` — Call the shared renderer at the existing create reporting points.
  - `tests/test_create.py` — Extend changed-round, no-apply, and graceful-stop coverage.

## Implementation

**Foundational logic** — Report the findings and stop facts already owned by the create loop.

- **Report both completed-round branches.** In `plan_tool/create.py`’s `_converge_create_plan()`, emit one summary after the rescan and `record_iteration()` in the `_reproposal_is_skippable()` branch and at the normal reproposal tail. In the normal branch, the summary must reflect the plan after step write-back and any References patch. In the prose-only branch, it must reflect the applied prose edits while retaining the existing skip of step and reference reproposal.
- **Use the findings the next iteration sees.** Tally severities from the completed rescan, including open findings excluded from apply dispatch. Use the matching prior and current ID sets for resolved, new, and carried-over counts. Read elapsed time and stall progress from the loop’s existing state and budget. The initial scan is the baseline for the first completed repair, and a clean rescan is a valid empty result.
- **Report no-apply endings at the decision that owns the reason.** Reuse the reason from `should_continue()` for a clean initial scan or another enabled policy stop. Use the outcome of the existing `open_apply` branch for deferral, exhausted eligible retries, or an empty eligible batch after filtering. Preserve the branch’s reason precedence and keep unresolved findings visible. Cover a graceful stop before the first edit through the existing stop outcome, with confirmation still owned by `create_plan()` after `StopRequest.consume()`. A no-apply ending must leave the completed-round counter intact and show comparison counts as unavailable when there is no completed repair to compare.
- **Keep reporting at the existing boundaries.** Print to stderr and use the active announced path for the shared stop instruction. Leave request observation and consumption in their current places. Keep the post-apply early exit for deferred or already-dispatched findings, parse rollback, and stage failures on their existing paths. Preserve the plan refresh and `write_plan()` sequence, replacement archival and cleanup in `_publish_create_plan()`, and finalization and checkpoint cleanup in `_finalize_create_plan()` and `create_plan()`.

A small formatter call beside each existing bookkeeping point is enough. A second scan could produce a different snapshot from the one used by the next iteration. A second stop check could change when a request takes effect. Use the existing scan and stop outcome for both reporting and control flow.
- **Report a drift halt before the first edit.** When the existing pre-apply drift check ends the loop before any dispatch, print the shared summary with zero completed repairs and the existing halt reason, using the scan already in hand. Leave the halt and write behavior unchanged, and cover this case in this step's tests.
- **Summarize the repair that ends the loop early.** When `_converge_create_plan()` saves an edit, rescans, and exits because only deferred or already-dispatched findings remain, print the repair summary from the before and after findings, even though this exit comes before either `record_iteration()` site. Label it with the completed count plus one. Because `record_iteration()` has not updated the streak here, show stall progress as unavailable when a stall limit is set, keep the disabled indication when it is not, and test both without touching the loop counters. Give the retry-blocked or deferral reason when it applies; when the rescan leaves neither, today's code prints nothing, so report that no findings remain. Do not advance the loop counter or move the stop boundary. Cover all three reasons, including the clean rescan, and the round label with a stubbed test, and treat it as a completed repair round in the acceptance criteria.
- **Report a rolled-back first edit.** When the first apply breaks parsing and is reverted, the loop leaves before any rescan. Print the shared no-apply summary with the existing rollback reason and the scan already in hand, without counting a completed repair or changing cleanup, and cover this exit in the tests.

## Tests

### Tests for this step

Reuse the stubbed invoker and temporary checkout patterns in `tests/test_create.py`. Drive the public command through `plan_tool/cli/app.py`’s `main()` with `--yes --iterate` for the headless proof.

- `test_headless_create_reports_completed_round_from_rescan` — Exercise normal and prose-only repairs with distinct before-and-after findings. Assert one summary per completed repair, the rescan’s severity counts and finding deltas, the saved edit, and the step and reference reproposal calls expected for each branch.
- `test_create_reports_why_enabled_loop_has_nothing_to_apply` — Exercise a clean initial scan, deferral, and exhausted eligible retries through the real loop decisions. Assert the selected reason, the remaining open findings, and zero apply calls for that pass. Verify disabled iteration produces no loop summary.
- `test_headless_create_announces_under_checkout_lock_and_keeps_published_plan` — Extend the existing nested-project case to post a request at the path captured from stderr and assert the pre-apply no-apply summary, honored stop, published plan, and request and checkpoint cleanup.
- `test_create_stop_keeps_completed_round_and_takes_precedence_over_natural_stop` — Extend the existing stop-during-apply case to assert that the saved and rescanned round is reported before the honored-stop message, with the same path as the startup announcement.

Keep the existing rollback, replacement restoration, checkpoint retention, and failed-apply stop cases green. All added and extended cases must pass before the step is complete.

## Acceptance criteria

- Headless `create --iterate` prints one shared summary on stderr after each completed repair and rescan in either branch.
- The summary reports the recorded round number (the completed count plus one for the early exit), current open severities, matching finding deltas, elapsed time, stall progress, and the announced stop path or its unavailability.
- An enabled loop that applies nothing reports its existing reason, including a clean first scan, deferral, exhausted eligible retries, or an honored stop before the first edit.
- A request posted at the announced path during a successful repair is honored after the completed round is saved and reported. Failure and rollback paths retain their existing outcomes and cleanup behavior.
- The changed-round, no-apply, and graceful-stop tests pass in `tests/test_create.py`.

## References

- [docs/ITERATION.md — Read “Request a graceful stop” for the request-file lifecycle.](../../../ITERATION.md#request-a-graceful-stop)
- [docs/how-to/pipeline/audit.md — Read “Round number — display only” for the boundary between display numbering and control flow.](../../../how-to/pipeline/audit.md#round-number--display-only)

## Applicable guardrails

- **Plan intent and step intent.** Give the operator create’s progress and stopping facts in the console.
- **Scope guardrails.** Keep the renderer downstream of apply selection and continuation decisions in `plan_tool/create.py`.
- **Audit guardrails.** Assert the facts and their source in both create branches and at enabled no-apply exits. Leave presentation wording to the shared renderer contract.
- **Expected placement.** Consume step 1’s renderer from create and keep ownership of formatting in `plan_tool/convergence.py`.
- **Out of scope.** Limit the create change to console reporting. Keep command behavior and persisted contracts under the plan’s existing fence.

## Deferred

- Detail, split, and merge reporting — Step 3 owns the shared detail repair path in `plan_tool/detail.py`’s `_converge_run_grade_step_detail()`.
- Completeness repair and closing summaries — Steps 4 and 5 own the reporting in `plan_tool/cli/completeness_phases.py`’s `_run_iterate_convergence_loop()` and `plan_tool/cli/completeness_cmd.py`’s `finalize_completeness_run()`.
- Reconcile reporting — The plan’s scope fence excludes the sibling `record_iteration()` calls in `plan_tool/cli/reconcile.py`.
