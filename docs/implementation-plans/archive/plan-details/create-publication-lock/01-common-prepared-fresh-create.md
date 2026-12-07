> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Lock fresh plan publication in its owning checkout

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Fresh create must hold the destination checkout’s existing worktree marker before writing or registering a plan. The destination’s parent determines checkout ownership, and create refuses a different owning checkout with instructions to run from there. Use the lock lifetime in `plan_tool/cli/app.py`, wire it through `plan_tool/cli/authoring.py`, and enforce it at the prepared publication boundary in `plan_tool/create.py`. Under the marker, recheck the destination and claim the plan file exclusively.

## Table of Contents

- [Summary](#summary) — Outcome and placement.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — Where the current lock and write leave gaps.
- [Input](#input) — Prepared destination and acquired marker.
- [Files (creates vs edits)](#files-creates-vs-edits) — Implementation and test files.
- [Implementation](#implementation) — Checkout selection, lock lifetime, and file ownership.
- [Tests](#tests) — Cases using real markers and stubbed model calls.
- [Acceptance criteria](#acceptance-criteria) — Observable results.
- [References](#references) — Code and operator guidance.
- [Applicable guardrails](#applicable-guardrails) — Plan constraints on this change.
- [Deferred](#deferred) — Adjacent behavior outside this step.

## Why

`plan_tool/cli/authoring.py:cmd_create` locks the selected project before preparation. A manifest-only project inside a checkout can take a project-local marker while an existing-plan writer holds the enclosing worktree’s marker. The existing create lock test in `tests/cli/test_app_lock.py:test_fresh_create_locks_the_seed_selected_checkout` covers the early refusal, and the `check` helper in `tests/cli/test_app_lock.py:test_detail_reconciliation_locks_before_fresh_or_reused_writes` covers detail reconciliation. The publication-order test in `tests/test_create.py:test_publish_create_plan_preserves_collision_to_manifest_order` covers approved replacement. Fresh publication still needs its own checkout check and exclusive claim because `plan_tool/create.py:write_new_plan` writes its initial stub through an overwrite-capable open.

## Input

- **Prepared target.** Read `plan_tool/create.py:PreparedCreatePlan` for `predicted_plan_path`, `output_dir`, `manifest_path`, and `should_replace`. Preparation validates output containment and checks slug collisions. Those results describe the target and approval at preparation time.
- **Acquired marker.** `plan_tool/repo_lock.py:repo_mutation_lock` yields the `RepoMutationLock` returned by acquisition. `plan_tool/cli/app.py:main` currently remembers a path predicted before acquisition. Publication needs the held marker’s identity, including whether acquisition used the project-local fallback.

## Files (creates vs edits)

- **New files:** None.
- **Existing files (edits only):**
  - `plan_tool/cli/authoring.py` — Pass the publication lock through `cmd_create` and send later lock refusals through its existing preparation error path.
  - `plan_tool/cli/app.py` — Make the actual held marker available through the command’s lock callback, including on reuse.
  - `plan_tool/repo_lock.py` — If needed, expose whether the acquired marker came from Git metadata or the project-local fallback.
  - `plan_tool/create.py` — Check checkout ownership and collisions at fresh publication, and track ownership from the exclusive claim.
  - `tests/test_create.py` — Exercise changed targets, competing entries, and failures on either side of the claim.
  - `tests/cli/test_app_lock.py` — Exercise marker selection, contention, lifetime, and refusal through the CLI.

## Implementation

**Foundational logic.** The prepared destination’s parent selects the worktree marker that must protect its first write.

1. **Keep the early lock and preparation order.** Leave the first `_lock_command_repo` call in `plan_tool/cli/authoring.py:cmd_create` in place. `plan_tool/create.py:_prepare_create_plan` must still run `validate_output_dir_in_repo` and preserve its diagnostic for an outside-project destination. Apply the new checks at `plan_tool/create.py:_publish_create_plan` after preparation, only when `PreparedCreatePlan.should_replace` is false. This covers the common fresh-publication path for inline and file-backed inputs, with or without iteration.
2. **Select the checkout from the parent.** Resolve the parent directory independently of the final filename. For a missing directory, use its nearest existing ancestor to identify the checkout and leave directory creation to publication under the marker. Compare that checkout with the one containing the selected project. A separate nested checkout, separate linked worktree, or Git checkout beneath a non-Git project must refuse before any plan write or registration and name the owning checkout to run create from. At publication, check project containment before checkout ownership, so a destination that fails both gets the outside-project diagnostic. A manifest-only directory within the same checkout must use that checkout’s Git marker. A non-Git destination keeps its current lock behavior. Reuse the deepest `.git` ancestor lookup in `plan_tool/locator.py:_controlling_git_repo` where it fits.  A failed Git subprocess alone cannot distinguish unreadable metadata from a non-Git destination.
3. **Use the marker the CLI actually holds.** Keep `plan_tool/cli/app.py:main` and its `ExitStack` responsible for acquisition and release. One bounded approach is to return the acquired `RepoMutationLock` through `args._lock_repo_root` and record actual acquisitions so the same held marker can be returned on reuse. Verify that a Git destination is protected by its worktree’s Git marker. A project-local fallback, including one chosen when Git metadata cannot be read, must fail that check even when the early lock already holds it. A pre-acquisition path calculation can help find a held marker, but it cannot prove what acquisition returned. Trust the existing Git marker resolution otherwise. Preserve the `plan_tool/repo_lock.py:acquire_repo_mutation_lock` contention message when a later acquisition refuses, and deliver it through the preparation recovery in `plan_tool/cli/authoring.py:cmd_create`. Route an `OSError` raised by that later acquisition (marker directory or file), or by any new pre-claim path resolution or destination scan in items 2 and 4, through the same recovery, keeping the cause in the diagnostic.
4. **Recheck and claim under the marker.** Confirm that the parent still points to the same directory and checkout, and revalidate project containment with `validate_output_dir_in_repo` before creating directories or claiming the file; a redirect can stay inside one checkout while leaving the project. Recheck the slug collision set with `plan_tool/create.py:find_collisions`, including unprefixed and legacy numeric-prefixed plans. Check the exact destination as a directory entry so a dangling symlink counts as occupied. Claim the file with exclusive creation in the fresh path of `plan_tool/create.py:write_new_plan`. The collision scan covers other filenames for the slug, and exclusive creation covers an entry that appears at the exact target after the scan.
5. **Carry the claim into existing recovery.** Record ownership when the exclusive create succeeds, including when writing or serialization subsequently fails before `write_new_plan` returns. On refusal or a lost claim, leave any competing entry intact and take the existing preparation recovery with the original diagnostic. A path’s presence or contents alone cannot make it this run’s artifact. After a successful claim, retain the written artifact and binding through the existing artifact-bearing error path, including errors that carry no artifact today: `DetailFormatError` re-raised by `create_plan` after registration must not reach `_rollback_branch_collision`. Keep the marker held through registration, convergence in `plan_tool/create.py:_converge_create_plan`, and command exit.

A callback at the shared publication boundary and an exclusive option on the existing first write are enough. A separate lock would miss contention with existing-plan writers, and extending their lookup policy would change callers outside this step.

## Tests

### Tests for this step

Use real marker files and Git worktree fixtures, with model calls stubbed. Every case below must be green before the step is finished.

- `tests/cli/test_app_lock.py:test_fresh_create_locks_the_seed_selected_checkout` — Preserve the early refusal before branch preflight and its contention diagnostic.
- `tests/cli/test_app_lock.py:test_fresh_create_contends_across_discovery_roots_and_holds_marker_until_exit` — From a manifest-only project, refuse while the enclosing checkout’s marker is held, preserve the diagnostic and preparation recovery, then succeed after release with the marker held through first write, registration, and iteration. Cover reuse when the early lock already holds the Git marker.
- `tests/cli/test_app_lock.py:test_fresh_create_refuses_other_owning_checkouts` — Cover a nested checkout, a linked worktree, and Git beneath a non-Git project, with the owning checkout named and no plan or registration written.
- `tests/cli/test_app_lock.py:test_fresh_create_verifies_the_actual_held_git_marker` — Exercise unreadable metadata and a fallback returned by acquisition when the pre-acquisition path indicates a Git marker. Cover both new acquisition and early-lock reuse.
- `tests/cli/test_app_lock.py:test_fresh_create_preserves_output_validation_and_supported_destinations` — Preserve the outside-project diagnostic, create a missing in-checkout directory under the marker, allow a project selected in its own linked worktree, and preserve non-Git create behavior.
- `tests/test_create.py:test_fresh_publication_refuses_a_changed_parent_or_checkout` — Change the parent’s directory or checkout across acquisition and verify refusal before write or registration.
- `tests/test_create.py:test_fresh_publication_refuses_a_same_checkout_redirect_outside_the_project` — Redirect the output directory after preparation to a sibling of the project in the same checkout; expect the outside-project diagnostic and no write or registration.
- `tests/test_create.py:test_fresh_publication_prefers_the_outside_project_diagnostic` — Redirect the prepared destination into a checkout outside the project; expect the outside-project diagnostic.
- `tests/cli/test_app_lock.py:test_fresh_create_recovers_from_pre_claim_scan_errors` — Raise `PermissionError` from the under-marker collision scan; expect preparation recovery, the cause, and no plan or registration.
- `tests/cli/test_app_lock.py:test_fresh_create_recovers_from_marker_io_errors` — Raise `OSError` from the later acquisition; expect preparation recovery, the cause in the diagnostic, and no plan or registration.
- `tests/test_create.py:test_fresh_publication_rechecks_slug_and_exact_entry_under_marker` — Introduce a slug collision or occupy the exact target, including with a dangling symlink. Verify that a symlink’s target never selects the checkout.
- `tests/test_create.py:test_fresh_publication_lost_claim_preserves_the_competing_entry` — Insert an entry after the checks and before the exclusive open. Assert that its bytes or link survive and that the error carries no owned artifact.
- `tests/cli/test_app_lock.py:test_fresh_create_recovers_according_to_exclusive_claim_ownership` — Verify preparation recovery and empty artifact reporting on a lost claim, and retained artifact and binding when publication fails after a successful claim, including a post-registration `DetailFormatError` that keeps its diagnostic.
- `tests/test_create.py:test_publish_create_plan_preserves_collision_to_manifest_order` — Preserve the approved-replacement sequence and confirm that the fresh-publication check does not run on that route.

## Acceptance criteria

- A fresh Git-backed plan can be published only inside the selected project’s checkout while that worktree’s actual Git marker is held. Checkout mismatch names the destination owner, and marker mismatch refuses before plan write or registration.
- The early lock retains its existing refusal behavior. The initial outside-project check retains its diagnostic, and later contention retains the marker’s diagnostic through create preparation recovery.
- Missing directories publish under the correct ancestor’s marker. Manifest-only discovery roots and checkout-root discovery share the same Git marker for the same destination. A linked worktree uses its own marker.
- A changed parent, new slug collision, occupied exact entry, or lost exclusive claim refuses without writing or registering a plan. A competing entry remains intact through the publication refusal and is never reported as this run’s artifact; the recovery branch switch is tracked separately in `BUG_BACKLOG.md`.
- A failure after a successful claim preserves the written artifact and binding. The worktree marker covers publication and iteration and releases on command exit.

## References

- [Selected-plan checkout locking](../../../../plan_tool/cli/context.py) — Read `_lock_selected_plan_checkout` for the existing writer’s checkout selection.
- [Mutation marker resolution and acquisition](../../../../plan_tool/repo_lock.py) — Read `mutation_lock_path` and `repo_mutation_lock` for Git, linked-worktree, and fallback behavior.
- [Create preparation and publication](../../../../plan_tool/create.py) — Read `_prepare_create_plan` and `_publish_create_plan` for the validation and first-write boundary.
- [Repository mutation lock operator guidance](../../../OPERATIONS.md#caveats) — Read the contention example across checkout-root and manifest-only discovery.

## Applicable guardrails

- **Plan intent and step intent** — Protect the new plan’s first write with the marker of the checkout entitled to publish it.
- **Scope guardrails and expected placement** — Keep the behavior change at the prepared fresh-publication boundary and use the existing CLI lock lifetime.
- **Audit guardrails** — Prove refusal before write or registration, contention across discovery roots, and marker retention through convergence. Use the current recovery path to observe pre-claim refusal.
- **Out of scope** — Apply the plan’s exclusions to adjacent writers, lifecycle behavior, and shared lock policy.

## Deferred

- Approved replacement, source-chain archival, and normalized artifact cleanup — These have separate ownership questions tracked in `BUG_BACKLOG.md`.
- Recovery, branch handling, binding cleanup, and interrupt-time ownership reporting — Retain the current behavior and use the plan’s follow-up routes for changes.
- Existing-plan checkout lookup and fallback policy in `plan_tool/cli/context.py:_lock_selected_plan_checkout` and discovery locking in `plan_tool/locator.py:build_plan_tool_context` — Keep their current contracts. Fresh publication supplies its own parent and verifies its own acquired marker.
- Validation of hand-edited or corrupted `.git` pointers and stop-request state — Outside the plan’s fresh-publication scope.
