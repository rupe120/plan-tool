> **Replaced**: this file has been superseded by `docs/implementation-plans/2-create-publication-lock.md`.
> Preserved here for history; do not edit.

# Lock fresh create publication

## Outcome

Fresh CLI create holds the existing Git worktree marker for the plan it
publishes and any existing Git-backed plan it replaces. An existing-plan
writer and create contend when they target the same checkout through
different discovery roots.

## Problem statement

`cmd_create` holds the chosen project marker before `_prepare_create_plan`
selects output and replacement paths. In a nested manifest-only project that
marker differs from the outer Git checkout's marker. `_publish_create_plan`
archives replacement plans and writes the prepared plan using those later
paths. Part 03 needs this publication exclusion before it can rely on the
checkout marker for stop-request ownership.

Source bug: **Fresh create can publish or replace a plan under a different
worktree's lock** in `BUG_BACKLOG.md`. Keep the entry while implementation
is pending and remove it when the fix ships.

## Architecture

Use the prepared destination and confirmed replacement plan paths to acquire
their checkout markers through the existing CLI lock lifetime before
publication starts. Preserve the project lock. Keep the markers through
publication, rollback, and subsequent iterations. If publication would
write a plan outside the checked targets, refuse that write.

## In scope

Fresh CLI create publication, including replacement and both iterative and
one-shot paths. The plan destination and the existing plans it can replace
supply the worktree identities.

## Out of scope

Branch switching, worksheet outputs, independently located archive or
manifest destinations, non-Git cross-root coordination, and graceful-stop
state, announcement, and continuation.

## Allowed behavior changes

A held target marker can refuse plan publication before the plan write or
any replacement archive move. Earlier create preparation keeps its current
behavior.

## Allowed reorganization

Reuse the existing CLI lock lifetime at the common prepared publication
boundary. Keep output and replacement selection unchanged.

## Verification

Exercise fresh create from a nested discovery root. Hold the marker for the
new destination or an existing replacement plan and verify refusal before
publication or replacement archive writes. Release it and verify progress
under the marker through publication and create iterations. Confirm the
unchanged non-Git path and independent worktrees.

## Stop / defer

Defer other write destinations and branch transitions to the existing
cross-checkout write backlog entry. Do not add a marker type.

## References

- `plan_tool/cli/authoring.py:cmd_create`
- `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`
- `plan_tool/cli/context.py:_lock_selected_plan_checkout`
- `plan_tool/repo_lock.py:mutation_lock_path`

## Scope guardrails

Protect the plan destination and confirmed replacement plans. Preserve
selection, branch handling, and the existing checkout marker contract.

## Audit guardrails

Check that normal and iterative create share the pre-publication lock
boundary and that a refusal leaves plans and replacement archives untouched.

## Expected placement

Pass the existing CLI lock callback from authoring to the common create
publication boundary, where the prepared target paths are available.

## Risks

Taking the marker after replacement starts can leave the old plan archived
on refusal. Dropping the marker after the first write can leave convergence
rounds exposed. Acquiring the same marker twice can cause self-refusal.

## Testing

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
