> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Honor graceful stop across split and merge

<!-- plan-tool:detail-format-version: 1 -->

## Summary

An iterating `split` or `merge` with detail authoring enabled honors a stop at the next safe boundary and tells the operator how to continue from disk. A split can stop after publication or between detail rounds and bodies. Once a merge starts moving files, it finishes the fold and saves the first merged body with all folded members as input before honoring the request. Reuse the command-lifetime lock in `plan_tool/cli/app.py`, the detail boundaries in `plan_tool/detail.py`, and the continuation and audit handoff in `plan_tool/cli/authoring.py`.

## Table of Contents

- [Summary](#summary) — What a stopped split or merge preserves.
- [Table of Contents](#table-of-contents) — Where to find the design and checks.
- [Why](#why) — Where the current commands can leave work unfinished.
- [Input](#input) — Which contracts and saved artifacts guide the handoff.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files.
- [Implementation](#implementation) — Lock ownership, stop boundaries, and continuation.
- [Tests](#tests) — Headless cases for the structural commands.
- [Acceptance criteria](#acceptance-criteria) — What a reviewer can verify on disk and at exit.
- [References](#references) — The existing lock and iteration contracts.
- [Applicable guardrails](#applicable-guardrails) — The plan’s limits on this step.
- [Deferred](#deferred) — Adjacent routes with separate owners.

## Why

`plan_tool/cli/authoring.py:cmd_split()` and `cmd_merge()` lock the selected Git checkout, but `plan_tool/cli/context.py:_lock_selected_plan_checkout()` acquires no lock outside Git. In `plan_tool/detail.py`, `split_step()` publishes the new structure before authoring replacement bodies, and `merge_steps()` reads the original bodies before it renumbers the plan. A stop during either command needs to preserve the published IDs and, for a merge, finish using the member material gathered before the fold. Both command handlers can then start `_run_completeness_tail()`, whose current result supplies audit guidance while the handlers retain their authoring exit status.

## Input

- **Request and lock.** Step 1 supplies the invocation-scoped request lifecycle. Step 2 supplies the reserved-path exclusion for participating Git operations. Use the landed interfaces and derive request ownership from the same root as the held mutation lock.
- **Selected plan and options.** `plan_tool/cli/authoring.py:cmd_split()` and `cmd_merge()` resolve the plan before choosing how to author it. Keep the selected path and root, original structural arguments, and iteration and audit choices available for continuation.
- **Progress and audit disposition.** Step 5 supplies detail progress and safe continuation rules. Step 4 supplies the nested audit’s saved stop disposition through the tail handoff. Use the landed contracts for both.
- **Merge input.** `plan_tool/detail.py:merge_steps()` has the original `member_steps` and reads the full existing member bodies into `prior_body` before migration. Some valid members have no saved body. Use their original step context as input too.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/cli/app.py` — Use the command-lifetime lock callback for structural writes against the selected root, including outside Git.
  - `plan_tool/cli/authoring.py` — Select participation, carry the request into structural work and the audit tail, and present the stop result and continuation.
  - `plan_tool/detail.py` — Observe split and merge boundaries and preserve original member input through the first merged body.
  - `tests/test_detail.py` — Exercise the structural boundaries and verify the artifacts and merge inputs.
  - `tests/cli/test_authoring_cmds.py` — Exercise lock lifetime, mode selection, tail results, and continuation through the public commands.

## Implementation

**Foundational logic** — Hold one mutation lock through the command and honor one request at successful boundaries that leave a safe continuation.

### Required behavior

- **Lock every write route.** Use `plan_tool/cli/app.py:main()` and its `ExitStack`-owned lock callback to keep the selected checkout’s lock through handler exit, including the audit tail and final reporting. `cmd_split()` and `cmd_merge()` must fall back to the selected project root outside Git. One-shot and `--no-detail` writes must contend for the same lock as participating runs. Preserve the existing dry-run preview lock and logging behavior.
- **Start request handling only for participating runs.** Enable it for iterating, detail-enabled writes, including runs with `--no-completeness`. Clear stale state and announce once under the lock using step 1. One-shot, `--no-detail`, and dry-run routes must leave request state alone. A started tail must receive the same state by identity.
- **Check after validation and before mutation.** In `plan_tool/detail.py:split_step()`, check before `_migrate_and_write_split()`. In `merge_steps()`, check after validating the fold and reading and validating member material, before `_migrate_downstream_details_after_merge()` or any other write or move. At either boundary, an honored request leaves the original plan and detail files intact and skips authoring and audit. Keep validation failures and existing confirmations on their current routes.
- **Check split publication and replacement progress.** Once `_migrate_and_write_split()` and its publication bookkeeping finish successfully, check before dispatching the first replacement. Pass the shared state into `generate_detail()` for each replacement so step 5’s successful round-end checks take effect, including a naturally final round. Check between replacement bodies and before the audit handoff. Keep completed bodies and pointers, and identify unfinished work using the published IDs.
- **Finish the merge fold and first body as one unit.** Once migration starts, defer stop consumption until the fold and first merged body have succeeded and their bookkeeping has finished. Use the existing `prior_body` handoff to retain every available full member body and make each original member visible in the authoring input, including members without a saved body. Use step 5’s first successful body boundary to end the unit before another quality round starts. Complete the fold’s archive bookkeeping before returning the stop. A fold or first-body failure keeps its failure disposition.
- **Use the audit’s result when it honors the request.** In `plan_tool/cli/authoring.py:_run_completeness_tail()`, reuse the handoff delivered by steps 4 and 5. A stop before the tail prevents it from starting. A stop inside the tail supplies the parent’s `stop_requested` reason, exit status, and saved continuation. Preserve the distinction between a graceful stop and the tail’s existing warning-only handling of ordinary failures.
- **Choose continuation from the publication state.** Before publication, offer the original structural command with its original arguments if it safely selects the same plan and checkout. After publication, offer targeted detail for unfinished bodies or a standalone `completeness-audit --iterate` when only the enabled audit remains. Apply step 5’s rules for incomplete quality work, overwrite authorization, suppression of early completeness runs, and manual guidance when a command cannot safely select the pending work. Post-publication guidance must exclude replay of `split` or `merge`.

### Suggested approach

Reuse the existing lock callback and step 5’s detail progress result. A small extension to the structural results can tell the handlers whether publication happened and which targets remain. Keep request parameters optional for existing callers such as `plan_tool/detail.py:merge_bridge()`. Use `plan_tool/locator.py:_controlling_git_repo()` for checkout selection and preserve the separate project root used to resolve plan-relative artifacts.

A generic stop check on entry to `generate_detail()` would let merge halt after renumbering but before the combined body exists. Keep the merge exception local to its first-body boundary. The existing plan, detail files, and audit checkpoints provide the continuation inputs, so the structural commands need no additional persisted state.

## Tests

Use temporary projects and stubbed model calls. Post requests from controlled callbacks at the intended boundary so the tests need neither a terminal nor sleeps. Keep the existing Git lock coverage in `tests/cli/test_app_lock.py:test_split_and_merge_guard_one_shot_and_structural_only_writes` and `test_contended_authoring_previews_preserve_active_snapshot` green.

### Tests for this step

- `tests/test_detail.py:test_structural_stop_after_validation_leaves_original_files_intact` — Cover split and merge with a fresh request before the first move or rewrite, and verify that invalid input retains its validation failure.
- `tests/test_detail.py:test_split_stop_after_publication_keeps_renumbering_without_starting_a_body` — Verify the saved step IDs and migrated detail pointers, with no replacement call.
- `tests/test_detail.py:test_split_stop_at_round_end_or_between_bodies_keeps_completed_work` — Cover a naturally finishing round and a request between bodies, verifying durable progress and that subsequent work stays idle.
- `tests/test_detail.py:test_merge_stop_during_fold_finishes_first_body_with_every_member` — Post the request after the fold starts, verify full saved bodies and context for a member without a body reach authoring, and check the saved pointer and archive outcome before any later quality or audit work.
- `tests/test_detail.py:test_failed_merged_body_keeps_failure_with_pending_stop` — Verify a failed first-body attempt preserves its failure disposition and produces no successful stop result.
- `tests/cli/test_authoring_cmds.py:test_structural_writers_hold_selected_root_lock_through_exit` — Cover Git and non-Git roots and participating, one-shot, and `--no-detail` writers. Verify a contender is refused and the lock remains held through the enabled tail and is released at exit.
- `tests/cli/test_authoring_cmds.py:test_structural_request_state_is_used_only_by_participating_runs` — Verify one announcement under lock for participating modes, including with `--no-completeness`, and unchanged request bytes and no announcement for one-shot, `--no-detail`, and dry-run.
- `tests/cli/test_authoring_cmds.py:test_structural_stop_chooses_continuation_from_saved_state` — Verify original-command guidance before mutation, saved IDs and `--no-completeness` for targeted detail after publication, and standalone audit when enabled and all bodies are ready. Cover manual guidance for unsafe selection or overwrite.
- `tests/cli/test_authoring_cmds.py:test_structural_parent_returns_the_started_audits_stop_result` — Verify shared request identity, one announcement, and the audit’s reason, status, and saved continuation at the parent boundary.

Every test for this step must be green before the step is finished.

## Acceptance criteria

- Every `split` and `merge` writer holds the selected root’s mutation lock through exit. An overlapping writer is refused before it can change the plan or request.
- A participating command honors a request after validation and before the first structural mutation. The original plan and detail files remain intact, and the continuation can safely select the original command.
- A split honors a request after publication, at a successful detail-round end, or between replacement bodies. Saved work remains usable under the published numbering.
- A merge that has started its fold saves the first merged body using input from every folded member before honoring the request. Its required bookkeeping finishes and a genuine failure retains its failure status.
- After publication, the operator receives targeted detail, standalone audit, or manual guidance under step 5’s rules. No continuation replays the structural change.
- A stop honored by the automatic audit is reported by the parent with `stop_requested`, the audit’s saved continuation, and the applicable `time_budget_exceeded` exit behavior.

## References

- [Iteration policy](../../../../ITERATION.md#how-the-loop-terminates) — Read the existing exit behavior that the graceful-stop result follows.
- [Repository mutation lock](../../../../../plan_tool/repo_lock.py) — Read `mutation_lock_path()` and `repo_mutation_lock()` for marker placement and lifetime.
- [Convergence policy](../../../../../plan_tool/convergence.py) — Read `should_continue()` for the natural round decision and use the request contract delivered by step 1.

## Applicable guardrails

- **The plan’s “Scope guardrails”, headless operation and model calls.** Add boundary checks to the existing call flow. Keep the current confirmations and support headless stopping without additional model calls.
- **The plan’s “Scope guardrails” and “Out of scope”, request ownership.** Use the shared request under the selected root’s held mutation lock.
- **The plan’s “Audit guardrails” and “Out of scope”, stop behavior.** Let active model calls finish and use the existing convergence rules for ordinary exits.

## Deferred

- Review-walk merge and detail-driven split entry points — `plan_tool/detail.py:merge_bridge()` remains under its existing caller’s policy. `_handle_phase_b_splits()` and `_handle_trigger_2_splits()` use step 5’s detail-owned boundaries.
- Reconcile and operator documentation — Reconcile is outside this plan’s stop scope. Step 7 owns the operator guide.
