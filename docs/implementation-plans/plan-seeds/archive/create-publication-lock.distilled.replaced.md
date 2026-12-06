> **Replaced**: this file has been superseded by `docs/implementation-plans/2-create-publication-lock.md`.
> Preserved here for history; do not edit.

## Overview

Fresh CLI create acquires the existing Git worktree marker for the plan it publishes and for any existing Git-backed plan it replaces. This makes create and existing-plan writers contend when they target the same checkout through different discovery roots. Both one-shot and iterative create retain the markers through exit and preserve the existing project lock.

## Problem statement

Fresh create can write a plan or archive a replacement while an existing-plan writer holds the target checkout's marker. `cmd_create` (`plan_tool/cli/authoring.py:cmd_create`) takes the chosen project marker before `_prepare_create_plan` selects the output and replacement paths. In a nested manifest-only project, that marker differs from the outer Git checkout's marker used by the existing-plan writer. `_publish_create_plan` archives replacements and writes the prepared plan using those later paths. Part 03 needs this publication exclusion before it can rely on the checkout marker for stop-request ownership.

Source bug in `BUG_BACKLOG.md` is **Fresh create can publish or replace a plan under a different worktree's lock**. Keep the entry while implementation is pending and remove it when the fix ships.

## Architecture

Pass the existing CLI lock callback from `plan_tool/cli/authoring.py:cmd_create` to the common prepared publication boundary in `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`. Use the prepared destination and confirmed replacement plan paths to acquire their checkout markers through the existing CLI lock lifetime before any plan write or replacement archive move. Reuse `plan_tool/cli/context.py:_lock_selected_plan_checkout` and the existing marker contract in `plan_tool/repo_lock.py:mutation_lock_path`.

Preserve the project lock, earlier preparation behavior, and output and replacement selection. Hold the target markers through publication, rollback, and subsequent iterations until exit. Refuse any plan write outside the checked targets.

## Out of scope

Branch switching, worksheet outputs, independently located archive or
manifest destinations, non-Git cross-root coordination, and graceful-stop
state, announcement, and continuation.

## Risks

Taking the marker after replacement starts can leave the old plan archived
on refusal. Dropping the marker after the first write can leave convergence
rounds exposed. Acquiring the same marker twice can cause self-refusal.

## Testing

Exercise fresh create from a nested discovery root. Hold the marker for the
new destination or an existing replacement plan and verify refusal before
publication or replacement archive writes. Release it and verify progress
under the marker through publication and create iterations. Confirm the
unchanged non-Git path and independent worktrees.

Use real checkout markers and stub model work in regression tests. Check
the plan and archive paths before and after a refused publication.

## Acceptance criteria

- Both fresh create modes acquire the prepared plan worktree's marker
  before publication and retain it until exit.
- A held marker on a confirmed replacement path prevents any publication
  or replacement archive write.
- Existing discovery-root locks and non-Git behavior remain supported.
- Reconcile the originating bug entry when the fix ships.

## Deferred

Branch switching and independent artifact targets stay in the separate
cross-checkout write bug entry.

## Input

- `plan_tool/cli/context.py:_lock_selected_plan_checkout`
- `plan_tool/repo_lock.py:mutation_lock_path`

Protect the plan destination and confirmed replacement plans. Preserve
selection, branch handling, and the existing checkout marker contract.

## Scope guardrails

Protect the plan destination and confirmed replacement plans. Preserve
selection, branch handling, and the existing checkout marker contract.

## Audit guardrails

Check that normal and iterative create share the pre-publication lock
boundary and that a refusal leaves plans and replacement archives untouched.

## Expected placement

Pass the existing CLI lock callback from authoring to the common create
publication boundary, where the prepared target paths are available.

## References

- `plan_tool/cli/authoring.py:cmd_create`
- `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`
- `plan_tool/cli/context.py:_lock_selected_plan_checkout`
- `plan_tool/repo_lock.py:mutation_lock_path`
