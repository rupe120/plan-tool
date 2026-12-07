> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Stop the detail batch at a safe boundary

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A stop request ends the whole `detail --iterate` or `detail --detail-only` batch at the next successful boundary. The active body keeps its write, plan pointer, checkpoint bookkeeping, and requested per-step commit. `plan_tool/detail.py` stops dispatching work and records what remains, while `plan_tool/cli/authoring.py` uses that result to give safe continuation guidance or relay the disposition of a completeness audit that already started.

## Table of Contents

- [Summary](#summary) — What a stopped batch keeps.
- [Table of Contents](#table-of-contents) — Where to find the implementation and checks.
- [Why](#why) — Where the current batch can start work after a stop.
- [Input](#input) — The request, saved plan, and audit result.
- [Files (creates vs edits)](#files-creates-vs-edits) — The code and test changes.
- [Implementation](#implementation) — Boundary order and continuation selection.
- [Tests](#tests) — Headless cases for saved work, splits, and the audit tail.
- [Acceptance criteria](#acceptance-criteria) — Observable results for a stopped batch.
- [References](#references) — Existing contracts to reuse.
- [Applicable guardrails](#applicable-guardrails) — Limits on request handling and scope.
- [Deferred](#deferred) — Related routes owned elsewhere in the plan.

## Why

`plan_tool/detail.py:_prepare_run_grade_detail()` adopts canonical orphan files for the batch before the serial loop starts, so a target can acquire a pointer before its turn. After the serial loop, `plan_tool/detail.py:generate_detail()` runs two split handlers that can re-enter authoring, and `plan_tool/cli/authoring.py:cmd_detail()` can start a whole-plan audit after a productive result. A stop confined to the per-body quality loop would leave those paths free to start work. The batch needs one stop result that survives from the active round through final reporting.

## Input

- **Request and Git bookkeeping.** Step 1 supplies the shared request lifecycle. Step 2 supplies the reserved-path exclusion for participating Git bookkeeping. Use the landed interfaces and the selected checkout’s lock root.
- **Authoring mode and target state.** `plan_tool/cli/authoring.py:cmd_detail()` pins audit iteration on for `--detail-only` while disabling the body’s iteration budget. Track the actual targets selected by `plan_tool/detail.py:_prepare_run_grade_detail()`, including regeneration targets, and their dispositions. An existing body alone cannot establish that a requested replacement ran.
- **Saved plan and audit disposition.** Use the plan on disk for current IDs after a split. Step 4 supplies the nested iterative audit’s stop disposition, exit behavior, saved evidence, and continuation guidance. Read that result through the handoff in `plan_tool/cli/authoring.py:_run_completeness_tail()`.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/detail.py` — Observe boundaries in the serial lifecycle, keep adoption with its target, and report unfinished work.
  - `plan_tool/cli/authoring.py` — Own the detail command’s request lifecycle and route stopped runs to the appropriate summary and continuation.
  - `tests/test_detail.py` — Exercise body, pointer, checkpoint, lesson, and split boundaries.
  - `tests/cli/test_authoring_cmds.py` — Exercise mode selection, commits, audit handoff, and continuation commands.

## Implementation

**Foundational logic** — A successful detail boundary can stop all later work in the invocation while keeping the active unit’s durable work.

### Required behavior

- **Start once under the selected lock.** In `plan_tool/cli/authoring.py:cmd_detail()`, use the lock acquired through `_lock_selected_plan_checkout()` (outside Git, take the selected project root's existing mutation lock first) and start the shared request lifecycle before participating authoring begins. Both `--iterate` and `--detail-only` participate, even though the latter has no per-body quality loop. Preserve existing dry-run, reconcile, and plain one-shot routing. The CLI already rejects parallel jobs for these participating modes.
- **Check each target before acting on it.** Keep `_prepare_run_grade_detail()` free to inspect files and checkpoints for dispatch and progress. For a participating batch, `plan_tool/detail.py:_run_grade_detail_lifecycle()` must check for a stop before adopting that target’s canonical orphan with `update_step_detail_field()`, prompting for replacement, or starting model work. Apply the ordinary adoption and replacement rules when the target proceeds. A later target must keep its original pointer if the batch stops before reaching it.
- **Finish the active round and body bookkeeping.** In `plan_tool/detail.py:_converge_run_grade_step_detail()`, check after the initial quality scan and after completed rounds, using the rescan and `record_iteration()` as orientation. A successful boundary must observe a request even if `should_continue()` would end the loop naturally. Carry the stop back through `_run_grade_detail_lifecycle()` so a usable body keeps its write, pointer, checkpoint accounting, and requested per-step commit. Skip `_capture_detail_lessons_after_validation()` if it has yet to start. If lesson capture is already active, let it finish and check before dispatching more work. Preserve genuine authoring, publication, and commit failures under the existing failure rules. A failed required save or commit cannot certify a successful stop or a safe continuation.
- **Stop before deferred splits and after publication.** Cover the in-round `BLOCKED-STRUCTURAL` route in `_converge_run_grade_step_detail()` and the deferred handlers `_handle_phase_b_splits()` and `_handle_trigger_2_splits()` in `plan_tool/detail.py`. Finish the active apply’s required recovery before checking whether to start separate split work. If a split is already publishing, finish publication and check before another split or recursive replacement authoring. Keep the existing publication bookkeeping. List still-pending split recommendations for explicit review, marking any target whose old ID cannot safely be mapped. Base body continuations on the saved plan’s numbering and keep completed bodies that were carried through the split.
- **Let a started audit own its stop disposition.** In `plan_tool/cli/authoring.py:cmd_detail()`, check before `_run_completeness_tail()` and skip it if the batch stops before it starts. When it starts, pass the same request state to the selected audit. If the audit honors it, use step 4’s saved disposition, reason, exit behavior, and continuation in the parent summary. Preserve the existing ownership of final Git bookkeeping for effects already saved. A stop must take precedence over ordinary next-step advice that assumes the batch finished.
- **Offer only safe continuations.** Verify that each command selects the same saved plan and checkout and reaches only unfinished targets, including any implicit regeneration targets. Every targeted `detail --step N` continuation carries `--no-completeness` and the original body iteration mode, using `--no-iterate` for `--detail-only`. In a forced batch, emit a separate `detail --step N --force --no-completeness` continuation per pending replacement, with the same mode rule. Carry forward established overwrite authorization for the targets it covers. If quality rounds remain for a saved body and continuing would require replacing it without authorization, identify the body and remaining work in manual guidance. Use manual guidance as well when selection or checkout identity is uncertain. If the original invocation enabled the audit, offer one standalone `completeness-audit --iterate` after all pending bodies succeed, retaining requested purity. If only an enabled, unstarted audit remains, offer that command immediately.

### Suggested approach

Pass an optional invocation state through the serial orchestration and existing split re-entry paths. Use a small in-memory record of completed and pending work to build the summary. Keep the existing `generate_detail()` results and module-level test seams usable by callers that do not supply the state. Let the CLI format commands from the saved plan and the batch or audit disposition.

A blanket rerun cannot recover the intended target set because `--force` selects completed bodies too, and a split changes the meaning of earlier step IDs. Targeted commands and manual guidance cover the required cases using the existing plan and checkpoint formats.

## Tests

Use temporary checkouts and existing fake invokers to post the request during a known unit. Assert which calls start, then reread the plan and detail files. Use real Git for the commit case and exercise emitted selectors against the saved plan.

### Tests for this step

Every test below must be green before this step is finished.

- `tests/test_detail.py:test_stop_after_quality_scan_or_round_keeps_active_body_and_skips_unstarted_work` — Covers a naturally finishing boundary and a boundary with quality work still open. The body and pointer survive, checkpoint accounting completes, and later rounds, targets, and unstarted lesson capture stay idle.
- `tests/test_detail.py:test_stop_before_target_leaves_its_adoptable_pointer_unset` — Stops before a later target with a canonical orphan and verifies that its pointer stays unset, while the no-request case still adopts the file.
- `tests/test_detail.py:test_stop_after_started_lesson_capture_keeps_its_result_and_ends_batch` — Lets the active lesson capture finish and verifies that the next target and split phase stay idle.
- `tests/test_detail.py:test_stop_skips_deferred_splits_and_reports_candidates_for_review` — Verifies that a pending request prevents deferred split work and preserves the candidate information in the stop summary.
- `tests/test_detail.py:test_stop_after_split_publication_uses_saved_numbering` — Covers in-round and deferred publication with another split or replacement pending. The saved plan keeps the published split and carried bodies, and pending body IDs come from the saved plan.
- `tests/cli/test_authoring_cmds.py:test_detail_stop_commits_active_step_without_staging_request` — Drives `--iterate --commit`, verifies the active body and pointer in Git, and verifies that subsequent work and the request path stay outside the commit.
- `tests/cli/test_authoring_cmds.py:test_detail_commit_failure_keeps_failure_disposition_with_pending_stop` — Verifies that a per-step commit failure retains its failure result and does not produce successful stop guidance or start the audit.
- `tests/cli/test_authoring_cmds.py:test_detail_stop_defers_unstarted_tail_and_relays_started_tail_disposition` — Covers both participating modes before and during the tail. Verifies one announcement under the selected checkout lock, shared request identity in the started tail, and the audit’s saved disposition and exit code in the parent result.
- `tests/cli/test_authoring_cmds.py:test_detail_stop_continuations_select_only_unfinished_targets` — Exercises normal and forced batches, the `--detail-only` mode translation, implicit regeneration, and a saved split. Verifies per-target overwrite flags, early audit suppression, and one later audit only when originally enabled, with requested purity.
- `tests/cli/test_authoring_cmds.py:test_detail_stop_prints_manual_guidance_for_unsafe_selection_or_overwrite` — Covers ambiguous selection and a saved body with unfinished quality rounds and no authorized replacement.
- `tests/cli/test_authoring_cmds.py:test_detail_stop_with_only_enabled_audit_pending_offers_standalone_audit` — Verifies the audit-only continuation and the corresponding no-audit case.
- `tests/cli/test_authoring_cmds.py:test_nonparticipating_detail_preserves_existing_request_handling` — Verifies that plain one-shot, reconcile, and dry-run routes leave the request alone and keep their existing behavior.

## Acceptance criteria

- One honored request ends the whole participating invocation with reason `stop_requested` and the existing `time_budget_exceeded` exit behavior. Actual failures retain their existing disposition.
- The active body’s successful write, pointer, checkpoint bookkeeping, and requested per-step commit survive. Later targets perform no adoption or authoring, and unstarted lesson capture, deferred split work, and automatic audit stay idle.
- A published split survives the stop. Pending split proposals appear for explicit review and body continuations use the saved plan’s IDs for unfinished work.
- A started audit receives the same request and supplies the parent’s saved stop disposition. An enabled audit that has yet to start appears as a standalone continuation at the appropriate point.
- Emitted detail commands select only unfinished work, preserve authorized replacements, and defer the audit until the bodies are ready. Unsafe selections and unauthorized replacements receive manual guidance.

## References

- [Round continuation](../../../..//plan_tool/convergence.py) — Read `should_continue()` for the existing round decision.
- [Mutation lock](../../../../plan_tool/repo_lock.py) — Check which checkout owns the request.
- [Commit footprint](../../../../plan_tool/cli/commit_footprint.py) — Check which saved authoring changes a commit covers.
- [Iteration guide](../../../ITERATION.md) — Read the detail and completeness loop behavior.

## Applicable guardrails

- **The plan’s “Scope guardrails”, lock ownership.** Keep request setup and consumption inside the selected checkout’s locked command.
- **The plan’s “Scope guardrails”, headless operation and call count.** Boundary handling adds neither a prompt nor a model call. Existing authoring and split confirmations keep their current routes.
- **The plan’s “Audit guardrails”, active calls.** Observe requests at successful boundaries after active work returns.
- **The plan’s “Out of scope”, ownership and stop policy.** Reuse the shared request path and leave other stop rules and redirected parent handling with their existing owners.

## Deferred

- Split and merge command entry points — Their command-level request wiring belongs to the separate structural-command step. Detail’s own split boundaries are covered here.
- Reconcile and operator documentation — Reconcile is outside the plan’s stop scope, and operator documentation belongs to the plan’s documentation step.
