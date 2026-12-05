---
format_version: 1
title: Create Publication Lock
intent: Fresh CLI create holds the existing Git worktree marker for the plan it publishes
  and any existing Git-backed plan it replaces. An existing-plan writer and create
  contend when they target the same checkout through different discovery roots.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/create-publication-lock.md
steps:
- id: 1
  intent: Fresh create and existing-plan writers share the same checkout marker even
    when they start from different discovery roots.
  files:
  - plan_tool/cli/authoring.py
  - plan_tool/create.py
  - tests/test_create.py
  - tests/cli/test_app_lock.py
  complexity: medium
  change_type: feature
  status: current
  description: Lock the selected plan paths before fresh create publishes. Prove the
    fix by running create from a nested manifest-only project while the outer checkout's
    marker is held, then retrying after release. The existing project lock runs before
    create knows the publication targets, so pass the existing CLI checkout-lock callback
    to _publish_create_plan through create_plan. Use the prepared destination and
    every confirmed replacement path, including existing Git-backed source
    or provenance plans that the file-backed route will archive after
    publication. Establish and lock those paths before publishing the new
    plan. Apply the same approval and marker rule to an existing plan that
    normalized-source collision recovery would displace. If it cannot be
    included in the authorized set and is known before publication, refuse
    before any archive or publication write. If first discovered during
    cleanup, report the skipped cleanup and preserve both the existing
    plan and the published plan. Test the recovery
    route with a held marker and with an unchecked existing plan.
    Implicit source-chain approval follows the identities and contents
    read at source intake. Recheck them under the held markers before
    publication and refuse if a source plan changes. Post-publication archival
    uses only the authorized, checked source plan targets. Skip a target
    already consumed by replacement or now occupied by the newly published
    plan. Successful replacement archival of the source satisfies the
    source-archived prerequisite for its separate approved provenance
    target only if the authorized source itself moved. Removing an alias
    leaves that prerequisite unsatisfied while the source survives. Test that both archives complete while the new plan stays put. Test stale source intake and provenance overlapping the publication
    destination. A provenance file that was absent at preflight and later
    appears as a plan stays in place. Test that case and refusal with a held
    source checkout marker. Verify source,
    destination, and archives are untouched. For a final symlink, acquire the
    marker for the checkout containing the directory entry as well as the
    referent's checkout before any unlink, atomic replacement, or archive
    move. Cover a held directory-entry marker in a cross-checkout replacement.
    Acquire every required marker before the first archive or plan write.
    Under those markers, recheck that current replacements still match the
    user's authorization. Authorization covers the observed plan contents
    and resolved identity at confirmation. If a competing publication changes
    either at the same filename, refuse before any publication or archival.
    Recheck the full existing slug-collision set under the markers, including
    unprefixed and other numeric-prefix filenames. Refuse a new collision even
    when the predicted destination stays empty. Treat a dangling symlink
    as an occupied destination entry. Refuse a dangling destination link
    before mutation, including with blanket replacement approval. Existing
    replacement archival must clear a live symlink at the destination before
    the first plan write. If archival leaves the entry occupied, stop before
    the stub write. Keep earlier successful moves and manifest removals in
    place and report those moves. Remove a manifest entry only after
    successfully archiving the plan entry whose stored registration the move
    invalidates. Keep stored manifest spelling distinct from resolved file
    identity. Removing only an alias removes its own stored registration
    when present and preserves a direct registration for the surviving
    referent. Test both registrations and failure before removal.
    Archive confirmed aliases before moving their confirmed referents,
    preserving existing behavior for independently ordered targets. Test
    a destination alias that sorts after its confirmed referent. Preserve existing recovery for a partial
    move within the failed archive. Test a prior successful archive followed
    by a failure, and verify create never writes through a remaining link.
    Preserve the current ways to
    grant approval. Test these cases after the competing writer has released
    its marker. Reuse _lock_selected_plan_checkout and the CLI's
    marker deduplication and exit-time release. Keep project locking, non-Git behavior,
    branch handling, and preparation and selection unchanged. Make the initial writer
    use the checked destination and refuse any plan write whose actual target falls
    outside the checked paths, including if archiving a symlink changes where the
    destination resolves. Preserve the existing replacement archive and detail-bundle
    moves, source and bundle removals, temporary and partial archive cleanup, source
    restoration, manifest removal and registration, detail-directory rename, plan
    stub and final overwrites, concept sidecar replacement or clearing, convergence
    rewrites, and recovery and finalization writes. A busy marker must prevent publication
    from starting, and acquired markers must stay held through rollback, finalization,
    and command exit. Add unit coverage for refusing an unchecked destination and
    class-marked CLI integration tests with real markers and stubbed model work. Cover
    one-shot and iterative create, destination and replacement contention, unchanged
    plan and archive paths on refusal, successful retry with markers held during publication
    and iteration, release on exit, same-marker deduplication, independent linked
    worktrees, and the non-Git path.
- id: 2
  intent: The backlog shows which create lock gap is closed and which cross-checkout
    work remains.
  files:
  - BUG_BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  description: Remove the fresh-create publication-lock bug entry once the implementation
    and regression tests pass. Verify that the separate branch-switch and cross-checkout
    write entry still records the remaining scope and that its Part 03 dependency
    note reflects the shipped fix.
---
# Create Publication Lock

## Overview

Fresh CLI create acquires the existing Git worktree marker for the plan it publishes and for any existing Git-backed plan it replaces. This makes create and existing-plan writers contend when they target the same checkout through different discovery roots. Both one-shot and iterative create retain the markers through exit and preserve the existing project lock.

## Problem statement

Fresh create can write a plan or archive a replacement while an existing-plan writer holds the target checkout's marker. `cmd_create` (`plan_tool/cli/authoring.py:cmd_create`) takes the chosen project marker before `_prepare_create_plan` selects the output and replacement paths. In a nested manifest-only project, that marker differs from the outer Git checkout's marker used by the existing-plan writer. `_publish_create_plan` archives replacements and writes the prepared plan using those later paths. Part 03 needs this publication exclusion before it can rely on the checkout marker for stop-request ownership.

Source bug in `BUG_BACKLOG.md` is **Fresh create can publish or replace a plan under a different worktree's lock**. Keep the entry while implementation is pending and remove it when the fix ships.

## Architecture

Pass the existing CLI lock callback from `plan_tool/cli/authoring.py:cmd_create` to the common prepared publication boundary in `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`. Use the prepared destination and confirmed replacement plan paths to acquire their checkout markers through the existing CLI lock lifetime before any plan write or replacement archive move. Reuse `plan_tool/cli/context.py:_lock_selected_plan_checkout` and the existing marker contract in `plan_tool/repo_lock.py:mutation_lock_path`.

Include any Git-backed plan in the selected file-backed source chain that
the invocation is authorized to archive after publication, including plans
that normalized-source collision recovery could displace. Use the checked
source targets throughout, except paths consumed by replacement or occupied
by the new plan. A source archived during replacement permits archival of
its separately approved provenance plan only when the source itself was
moved. An archived alias of a surviving source does not qualify. A known unchecked normalized-source
collision blocks publication. One first discovered during cleanup is
reported and skipped, with both plans retained. Recheck the current slug-collision set and approvals under
the held markers before the first mutation. Approval follows the observed
plan identity and contents at source intake or replacement confirmation.

A plan path can identify a symlink entry and a referent in different worktrees.
Acquire both markers before publication when either location can be changed,
including entry unlink, atomic replacement, and rollback. Refuse a dangling
publication link before mutation. After any approved replacement archive,
the destination entry must be absent before the first plan write. If a later
archive failure blocks publication, report earlier successful moves and leave
their manifest removals in place. Manifest removal follows the registration
invalidated by the actual archived entry, including a stored alias path
when its referent survives. Failed or skipped moves retain the surviving
plan's registration. Archive confirmed aliases while their referents still
exist. Preserve the
project lock, earlier preparation behavior, and output and replacement selection. Hold the target markers through publication, rollback, and subsequent iterations until exit. Refuse any plan write outside the checked targets.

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

- [git-rev-parse](https://git-scm.com/docs/git-rev-parse) — Documents how Git resolves worktree roots and metadata paths, which helps identify the checkout that owns each prepared publication target.
- [git-worktree](https://git-scm.com/docs/git-worktree#_details) — Describes private and shared Git metadata for linked worktrees, which helps verify that distinct checkouts use independent publication markers.
- [os — Miscellaneous operating system interfaces](https://docs.python.org/3.13/library/os.html#os.open) — Documents os.open and its O_CREAT and O_EXCL flags, which the existing marker uses to refuse a competing writer.
- [contextlib — Utilities for with-statement contexts](https://docs.python.org/3.13/library/contextlib.html#contextlib.ExitStack) — Documents ExitStack and exception unwinding, which helps verify that multiple acquired markers stay held through publication and are released when the command exits.
- [pytest API Reference — monkeypatch](https://docs.pytest.org/en/stable/reference/reference.html#monkeypatch) — Documents how to temporarily replace callables in tests, which lets regression tests stub model calls while exercising real checkout markers.

- `plan_tool/cli/authoring.py:cmd_create`
- `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`
- `plan_tool/cli/context.py:_lock_selected_plan_checkout`
- `plan_tool/repo_lock.py:mutation_lock_path`

## Steps

See the `steps:` block in the frontmatter.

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
  or replacement archive write. For a cross-checkout symlink, contention
  on the entry's checkout also leaves both the link and referent untouched.
- A held source-plan marker or an unconfirmed new or changed collision under the
  acquired markers leaves the source, destination, and archives untouched.
  This includes a source changed after intake or a collision at a different
  priority prefix or a dangling destination link. If existing archival
  leaves a live link at the destination, create stops before the stub write
  and preserves its referent. An earlier successful archive and its manifest
  removal remain in place, and the failure reports that move. A failed
  symlink archive leaves the surviving plan registered. Successful alias
  archival clears the stored alias registration and preserves a direct
  registration for the surviving referent. A destination alias that sorts
  after its approved referent is still archived before the referent moves.
- A known unchecked normalized-source collision blocks publication. If one
  first appears during cleanup, create reports skipped cleanup and keeps
  both the conflicting plan and the published plan.
- Successful replacement archival of the source itself permits archival
  of a separately approved provenance plan. Removing an alias alone does
  not permit that archive while the source survives.
- Post-publication archive work leaves the new plan and any existing plan
  outside the approved, locked target set in place.
- Existing discovery-root locks and non-Git behavior remain supported.
- Reconcile the originating bug entry when the fix ships.

## Deferred

Branch switching and independent artifact targets stay in the separate
cross-checkout write bug entry.
