> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Lock the checkout that contains the selected plan

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`detail`, `split`, `merge`, and `completeness-audit` refuse before writing when another invocation holds the Git worktree marker for the same plan, even when the invocations discover it through different roots. The command handlers in `plan_tool/cli/authoring.py` and `plan_tool/cli/completeness_cmd.py` use the selected file to identify its checkout, and `plan_tool/cli/app.py` holds the marker through the command’s final writes and commits. Automatic completeness audits inherit the exact path and discovery context from their parent. Standalone non-Git split and merge retain their existing plan selection and artifact destinations.

## Table of Contents

- [Summary](#summary) — What changes for the four commands.
- [Table of Contents](#table-of-contents) — Where to find the design and verification.
- [Why](#why) — How two discovery roots can lead to concurrent writes.
- [Input](#input) — The selected plan, its discovery context, and the existing marker identity.
- [Files (creates vs edits)](#files-creates-vs-edits) — Where the command wiring and tests belong.
- [Implementation](#implementation) — When to acquire markers and how to keep nested work on the selected plan.
- [Tests](#tests) — The contention, lifetime, and compatibility cases.
- [Acceptance criteria](#acceptance-criteria) — What to verify before finishing the step.
- [References](#references) — The existing discovery and locking contracts.
- [Applicable guardrails](#applicable-guardrails) — The boundaries that constrain this change.

## Why

`plan_tool/cli/app.py` already holds mutation markers for the duration of a CLI invocation. `plan_tool/locator.py:build_plan_tool_context` can select a nested manifest root inside a Git checkout, so the discovery-root marker alone can leave the same Git-backed plan writable from the outer checkout. `split` and `merge` are also absent from `plan_tool/cli/app.py:_LOCKED_MUTATING_COMMANDS`. The `apply` hit in `tests/cli/test_app_lock.py:test_roadmap_locks_its_external_plans_checkout` exercises roadmap destination locking. It provides a test pattern for checking marker ownership during a write.

## Input

- **Selected path and context.** `plan_tool/locator.py:resolve_plan_for_context` selects a path using `PlanToolContext.plans_dir` or the registered entries. Keep the selected path and context together. The path supplies checkout identity and the context supplies the roots used by existing artifact and audit code.
- **Effective marker.** `plan_tool/repo_lock.py:mutation_lock_path` identifies the marker, including the per-worktree Git directory named by a linked checkout’s `.git` file. Use that identity to tell whether the invocation already holds the marker.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/cli/app.py` — Enable the lock lifetime for split and merge and deduplicate acquisitions by effective marker.
- `plan_tool/cli/context.py` — Connect selected-plan checkout lookup to the command’s acquisition callback and support compatible split and merge selection.
- `plan_tool/cli/authoring.py` — Guard detail, split, and merge at the selected-plan boundary and pass that selection into their completeness tails.
- `plan_tool/cli/completeness_cmd.py` — Guard standalone audit selection and accept an already selected path and context for an automatic tail.
- `plan_tool/locator.py` — Reuse the existing Git ancestor lookup and preserve explicit-directory selection for split and merge as needed.
- `tests/cli/test_app_lock.py` — Exercise contention and compatibility through CLI dispatch.

## Implementation

**Required behavior**

- **Use the worktree containing the selected plan as the common lock identity.** After selecting an existing plan, use the nearest Git ancestor of its actual resolved path. Reuse `plan_tool/locator.py:_controlling_git_repo` or the existing Git ancestor lookup. Retain each command’s existing discovery-lock behavior and deduplicate by the effective marker in `plan_tool/cli/app.py:main`. Let its `ExitStack` hold each acquired marker through nested work, final reports, log cleanup, and commits, and release it on exit, including refusal while acquiring a later marker.
- **Guard detail before its authoring and reconciliation paths diverge.** `plan_tool/cli/authoring.py:cmd_detail` has both the context and path before it dispatches reconciliation or starts the authoring log. Acquire the plan checkout marker at that boundary. In `plan_tool/cli/reconcile.py`, `_cmd_detail_reconcile` starts the single-step log, `_cmd_detail_reconcile_all` starts logs within the sweep, and `_run_detail_reconcile_path` can walk saved findings or run a fresh audit. All of those routes must enter with protection already held, before any log, report, or apply write.
- **Preserve compatible split and merge selection before acquisition.** Register `plan_tool/cli/authoring.py:cmd_split` and `cmd_merge` for the CLI lock lifetime. Keep their current `--plans-dir` selection, `ctx.repo_root`, and artifact destinations, including standalone non-Git directories. In explicit-directory mode, wiring them directly into the locking branch of `plan_tool/locator.py:build_plan_tool_context` can call `require_explicit_plans_checkout` before selection and can reject or rebase the context. Keep the discovery pass unlocked as it is today. Acquire only the selected plan’s Git checkout marker, when present, after compatible plan selection and before `RunLogWriter.start` or any structural write. This ordering applies to one-shot and `--no-detail` runs.
- **Guard standalone completeness before entering the audit.** In `plan_tool/cli/completeness_cmd.py:cmd_completeness`, acquire the selected plan’s checkout marker before the audit can open a log, write a checkpoint or report, apply findings, or commit. Keep the existing CLI refusal from `plan_tool/cli/app.py` for a busy marker.
- **Carry the exact selection into each automatic completeness tail.** Pass both the parent’s `PlanToolContext` and selected path through `plan_tool/cli/authoring.py:_run_completeness_tail`. Use them in `plan_tool/cli/completeness_cmd.py:cmd_completeness` without loading context or resolving the name again. The audit reads the current contents at the selected path, including the parent’s edits. It uses the parent’s held markers and existing destinations, including in standalone non-Git split and merge. Preserve the tail’s existing suppression of a second run log and separate commit.
- **Acquire before a preview opens its log.** `plan_tool/run_log.py:RunLogWriter.start` writes the shared in-flight snapshot even when detail, split, or merge is previewing. On contention, the command must refuse before starting the logger so the active snapshot survives byte-for-byte.

**Suggested approach**

- Reuse `plan_tool/cli/context.py:_lock_command_repo` and add only the wiring needed to look up protection from a selected path. Keep split and merge’s explicit-directory compatibility at their selection boundary. Keep the common ancestor lookup and marker implementation shared with existing callers.
- Pass the parent’s selection as one internal input to the existing completeness handler. Preserve its standalone entry point and the `plan_tool/cli/app.py:cmd_completeness` call seam. Passing a slug or revised discovery flags would still permit a second selection. Passing the already selected path and context is enough to meet the requirement.

## Tests

Add the dispatch coverage in `tests/cli/test_app_lock.py` using `plan_tool/cli/app.py:main` and real mutation markers. Stub backend calls at their existing seams so successful cases exercise command selection and observable writes. Use the existing run checkout tests in that module as a fixture pattern. Cross-check existing behavior with `tests/cli/test_authoring_cmds.py`, `tests/cli/test_completeness_cmd.py`, `tests/cli/test_reconcile_engine.py`, `tests/test_locator.py`, and `tests/test_repo_lock.py`.

### Tests for this step

- `test_existing_plan_writers_contend_across_discovery_roots` — Cover all four commands with outer and nested manifest views of the same file. Exercise contention in both directions, assert the existing refusal before any plan or artifact change, and assert the blocked invocation advances after release.
- `test_split_and_merge_guard_one_shot_and_structural_only_writes` — Exercise one-shot and `--no-detail` split and merge and verify the marker is held before logging and through the structural write.
- `test_detail_reconciliation_locks_before_fresh_or_reused_writes` — Cross single-step and all-step reconciliation with fresh and reused reports. Assert contention precedes any log, report, or apply write, then verify the selected route can advance after release.
- `test_existing_plan_writer_keeps_discovery_and_checkout_markers_through_finalize` — For detail and standalone completeness audit, when discovery and checkout use distinct markers, observe both during nested work and final writes and at supported commit boundaries. When they identify the same marker, the invocation succeeds with one acquisition. Verify cleanup on return and after refusal on a later acquisition.
- `test_existing_plan_writers_use_independent_linked_worktree_markers` — Hold the marker for one linked checkout and verify the corresponding plan in another linked checkout of the same repository can advance under its own marker.
- `test_split_and_merge_ignore_a_separate_busy_discovery_marker` — Hold a distinct discovery-root marker while the selected plan’s Git checkout marker is free. Verify both commands acquire only the plan marker and complete through the real automatic audit.
- `test_completeness_tail_uses_parent_selection_after_discovery_changes` — For each parent, change discovery so a fresh lookup would select a different plan. Verify the real tail audits the original file with the original context while the parent’s markers are held, and that the alternate target receives no writes.
- `test_standalone_non_git_structural_commands_complete_their_audits` — Run split and merge against standalone non-Git `--plans-dir` fixtures that need no explicit repository root. Assert the selected plan changes, the automatic audit completes, and its artifacts land at the established destinations.
- `test_contended_authoring_previews_preserve_active_snapshot` — For each detail, split, and merge preview, seed an active snapshot and hold the plan checkout marker. Assert refusal, identical snapshot, plan, and detail bytes, and no new run log. Release the marker and repeat each preview. Verify the normal run log is created and the in-flight snapshot is published during execution and cleaned up on exit, with plan and detail bytes unchanged.

Every case in this list must be green before the step is done.

## Acceptance criteria

- The four commands must contend for the same effective marker when they select the same Git-backed plan through outer and nested discovery roots. A busy marker must produce the existing refusal before any scoped write. Retrying after release must permit progress.
- With the shared marker available, detail, split, and merge previews preserve normal run logging and the in-flight snapshot lifecycle while leaving plan and detail bytes unchanged.
- Split and merge complete with the automatic audit when only a separate discovery marker is busy. Their audit uses the parent’s selection and marker lifetime.
- Each acquired marker must remain held through nested command work, final writes, and any commit. Equivalent marker paths must be acquired once per invocation. Separate linked worktrees must use separate markers.
- Single-step and all-step detail reconciliation must be protected before the first write in both the fresh and saved-report routes. Contended previews must preserve the active snapshot, plan, and details.
- Automatic completeness tails from detail, split, and merge must audit the parent’s exact selected path and context even if discovery changes. Standalone non-Git split and merge must still select, write, and complete their automatic audit at the established destinations.

## References

- [`plan_tool/locator.py` — Start at `resolve_plan_for_context` for selection and `_controlling_git_repo` for checkout identity.](plan_tool/locator.py)
- [`plan_tool/cli/app.py` — Read `main` for the CLI lock lifetime and refusal.](plan_tool/cli/app.py)
- [`plan_tool/repo_lock.py` — Read `mutation_lock_path` for marker identity and linked worktree handling.](plan_tool/repo_lock.py)
- [`docs/OPERATIONS.md` — Read the repository mutation lock entry for the operator-facing refusal and recovery contract.](docs/OPERATIONS.md#caveats)

## Applicable guardrails

- **The plan’s Scope guardrails, command and behavior boundary.** Limit the new selected-plan lock requirement to the named existing-plan command paths. Preserve selection, destinations, and the existing marker contract.
- **The plan’s Audit guardrails, refusal and checkout independence.** Verify write ordering through command dispatch, including previews, and verify linked worktrees independently.
- **The plan’s Expected placement, lock ownership.** Keep marker ownership in the CLI lifetime and put the acquisition request at existing-plan selection boundaries.
- **The plan’s Out of scope, adjacent coordination.** Keep the plan’s exclusions in force when touching shared discovery and lock helpers. This step’s contention guarantee follows the selected plan.
