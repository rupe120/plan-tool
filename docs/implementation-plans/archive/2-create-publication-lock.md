> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Lock new-plan publication
intent: Keep new-plan publication inside the chosen Git checkout and acquire its existing
  worktree marker before writing.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: This change reuses the existing CLI marker at one publication
  boundary.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/create-publication-lock.md
steps:
- id: 1
  intent: Acquire the selected plan checkout marker before publishing a new plan.
  files:
  - plan_tool/cli/authoring.py
  - plan_tool/cli/app.py
  - plan_tool/repo_lock.py
  - plan_tool/create.py
  - tests/test_create.py
  - tests/cli/test_app_lock.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/create-publication-lock/01-common-prepared-fresh-create.md
  status: done
  description: 'At the common prepared fresh-create publication boundary, when no
    collision is approved for replacement, take the existing worktree marker for the
    checkout that contains the prepared destination''s parent directory, through the
    existing CLI lock callback. The final path entry never selects the checkout. Refuse,
    before any plan write or registration, when that checkout differs from the one
    containing the selected project (a nested checkout, a linked worktree, or a Git
    checkout beneath a non-Git project) and name the owning checkout to run create
    from. A destination that the existing output-directory check already rejects as
    outside the project keeps that refusal and message. Refuse likewise when the destination
    is in Git and the marker actually acquired is not that worktree''s Git marker,
    including the project-local fallback taken when Git metadata cannot be read. The
    check reads the marker actually held, whether newly acquired or reused from the
    early lock, not a path computed before acquisition. A refusal or filesystem error
    from this later acquisition reaches the existing create preparation recovery with
    its cause in the diagnostic. Under the marker and before creating directories
    or claiming the file, recheck that the destination is still inside the selected
    project, with the existing outside-project diagnostic, which takes precedence
    over a checkout-ownership refusal. A filesystem error from any new check before
    the claim reaches the same preparation recovery with its cause. The existing marker
    resolution is trusted otherwise; validating a hand-edited or corrupted `.git`
    pointer is out of scope. The existing early project lock stays unchanged and first:
    its refusals behave as today, and this publication check adds to it after preparation,
    so output-directory validation and approved replacement keep their current behavior.
    An output directory that does not exist yet is identified by its nearest existing
    ancestor and is still created by publication, under the marker. A manifest-only
    folder inside the selected checkout shares its marker, and a non-Git destination
    keeps current behavior. Under the marker, confirm the parent still resolves to
    the same directory and checkout, recheck the slug collision set and the exact
    destination entry including a dangling link, and create the file exclusively.
    A refusal uses the existing preparation recovery and keeps its original diagnostic.
    Only a successful exclusive create makes the file this run''s own. A lost claim
    leaves the competing entry intact, never reports it as this run''s artifact, and
    follows the preparation recovery; a failure after a successful claim, including
    a detail-format refusal during convergence, keeps the written plan and its binding
    with its original diagnostic. Hold the marker through publication, create iterations
    and exit. Leave recovery behavior, branch handling and approved replacement unchanged.
    Test with real markers and stubbed model calls.'
- id: 2
  intent: Describe the new-plan lock and reconcile the narrow backlog entry.
  files:
  - docs/OPERATIONS.md
  - BUG_BACKLOG.md
  - changelog.d/create-publication-lock.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  detail: docs/implementation-plans/plan-details/create-publication-lock/02-describe-contention-new-plan.md
  status: done
  description: Describe contention for new-plan publication, add the required changelog
    fragment, and remove the narrowly scoped publication bug when its tests pass.
    Keep the replacement, archive and normalized cleanup follow-ups.
---
# Lock new-plan publication

## Overview

Fresh create publishes a new plan while holding the worktree marker of the
checkout that receives it, in both one-shot and iterative modes. The change
sits in the CLI lock lifetime (`plan_tool/cli/app.py`) and the publication
boundary (`plan_tool/create.py`).

## Problem statement

Create takes the selected project's marker before it knows where the plan will
land. A destination in another checkout is then written without that
checkout's marker. See the new-plan publication entry in `BUG_BACKLOG.md`.

## Architecture

The Git checkout containing the selected project is the boundary. The prepared
destination's parent directory identifies the receiving checkout. Publication
proceeds only when the two are the same checkout and its own Git marker (not a
fallback) is held, or
when the destination is outside Git. The collision and occupancy check that
authorizes the write runs under the marker, and the first write is exclusive.
That successful create, not the existence of a file at the path, establishes
ownership.
Publication refusals go through the recovery create already has. The existing
early project lock is unchanged: it still runs first, and this check is added
after preparation. The marker coordinates
cooperating plan-tool commands only.

## Scope guardrails

Cover the first write of a new plan without approved collision replacement.
Do not add or change recovery, branch restoration, binding cleanup or lock
types.

## Audit guardrails

Judge refusal before a plan write or registration, contention between
discovery roots, and retention of the marker through convergence. Behavior of
the existing recovery path is tracked in `BUG_BACKLOG.md` and is out of scope.

## Expected placement

The CLI lock lifetime and the prepared publication boundary in
`plan_tool/cli/authoring.py` and `plan_tool/create.py`.

## References

- `plan_tool/cli/context.py:_lock_selected_plan_checkout`
- `plan_tool/repo_lock.py:mutation_lock_path`
- `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`

## Steps

See the frontmatter.

## Out of scope

Approved collision replacement, source-chain archival, normalized artifact
cleanup, other write targets, branch switching and restoration, binding
cleanup, interrupt-time ownership reporting, validation of hand-edited or
corrupted `.git` pointers, changes to the early project lock, existing-plan commands' lock
fallback, and stop-request state.

## Risks

A writer can finish between preparation and acquisition, so only the check
under the marker authorizes the write.

## Testing

Real markers, stubbed model calls: a held marker refuses, runs preparation
recovery and keeps its diagnostic, and releasing it permits progress; an
acquired marker that differs from the expected one refuses; nested manifest shares the marker; nested checkout, linked
worktree inside the project, non-Git parent with a child checkout, and unverifiable
or fallback marker refuse; an absent output directory publishes under the marker; a lost
exclusive claim keeps the competing file and runs recovery;
a new same-slug collision and an occupied destination refuse; non-Git
publication is unchanged.

## Acceptance criteria

- One-shot and iterative create hold the receiving checkout's marker from
  before the first plan write until exit.
- The marker actually held is what gets checked, and a refusal from the
  publication acquisition attempts the existing preparation recovery.
- A filesystem error while acquiring the marker or running a pre-claim check, or a destination redirected
  outside the selected project after preparation, refuses with no plan or
  registration written.
- A held or unverifiable marker, or a destination in a checkout other than the selected project's, refuses before any plan write or registration
  and names the cause. Destinations outside the project keep the existing
  refusal.
- A same-slug collision or occupied destination found under the marker refuses
  and leaves the other entry intact. A lost exclusive claim does the same and
  follows the preparation recovery. Preservation is promised through the
  publication refusal; what the recovery branch switch can overwrite is
  tracked in `BUG_BACKLOG.md`.

- Fresh create publishes into a not-yet-existing output directory inside the
  selected checkout while holding its marker.
- Nested manifest-only projects and non-Git publication keep working.
- The narrow bug entry is reconciled on shipment.

## Deferred

Replacement and source archival, recovery safety, and the stop-request work in
Part 03 have their own entries. Part 03 verifies deferred writers before it
claims ownership.
