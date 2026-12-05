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
    every confirmed slug replacement path. Include the explicitly selected
    source plan if existing file-backed behavior archives it. Apply the same
    entry checks to non-Git sources and retain their archival route without
    acquiring a Git marker. Test a successful non-Git source archive.
    Lock those plan paths before publication. Keep ordinary non-plan cleanup
    on its existing route. A separate provenance plan stays in place with
    a reported skip.
    These cleanup rules apply only to entries not already handled as approved
    slug replacements. An independently approved slug replacement moves
    before publication, even when a provenance pointer names it. Test that
    overlap. Classify a file as a plan when the selected manifest registers
    it or the existing parser accepts it as a plan. Apply the classification
    to the selected source and provenance paths at preflight and cleanup.
    Test a registered malformed plan and a valid unregistered plan.
    Bind approval to the selected source identity and contents from the
    same intake read that supplies create's input. A later observation
    cannot replace that baseline. Test a source change between that read
    and a later observation. If the selected source is implicitly approved as a slug collision,
    the intake observation stays authoritative. Test a source changed between
    intake and collision selection. For interactive replacement, capture the observations used to
    present the prompt before waiting for an answer. For explicit replacement
    approval, use the initial collision selection. Under the held markers,
    recheck those observations and the full slug collision set. Include live
    and dangling matching symlink entries at every priority prefix in both
    scans, even when is_file is false. Test an edit during the prompt and
    a dangling collision at a prefix different from the destination. Refuse changed or new
    unapproved targets before publication. Carry the checked plan identities
    through cleanup. Leave late unchecked targets in place and report skipped
    cleanup. Preserve the new plan and skip the selected source if its
    entry was already consumed by slug replacement.
    Before archival or publication, inspect the actual directory entries,
    preserving their original paths before any final-link resolution. Refuse
    a live or dangling final symlink at the publication destination or at
    any existing plan entry the invocation proposes to archive, even with
    replacement approval. This includes slug collisions and the selected
    source plan. Skip and report any such link first found during source
    archival after publication. Bind each checked target to its
    resolved parent and held checkout identity. Record the original
    selected output directory before resolution and its initial resolved
    parent and checkout at output selection. Recheck that original directory
    under the acquired markers before any archive or plan write. Revalidate both before
    publication or an archive write, within the cooperating-writer boundary
    described below. Refuse before publication on a detected changed
    identity and report a skipped cleanup if first detected in cleanup.
    Test an output parent redirected to a different checkout. Test refusal before any mutation with an
    approved symlink replacement and with a dangling publication destination.
    Check all entry types at the exact destination before the first archive
    move. Only an approved ordinary replacement may occupy it. Test a
    directory appearing at the destination while a different-prefix plan
    is approved for replacement. After archival, require the destination
    entry to be clear before the first plan write. Claim it exclusively on
    the first stub write so an intervening entry cannot be followed or
    truncated. A lost claim is a no-plan refusal. Do not classify the
    intervening entry as this invocation's artifact. Use existing no-plan
    branch and binding rollback as a recovery attempt and report earlier
    moves and any state that still needs attention. Test a
    regular file arriving after the last pre-write check. A failed or skipped pre-publication
    archive of any approved slug collision stops create before writing the
    plan, even when the exact destination is free. Report earlier successful moves and leave
    their manifest removals in place. A failed target recheck or exclusive
    claim after an earlier move has the same partial-failure outcome. Remove a stored registration only when
    its plan entry actually moved. Use collision selection's registration
    identity to identify matching stored entries, including noncanonical
    relative spelling such as ./plans/demo.md. A genuinely unregistered
    plan needs no removal. A known entry left behind is a removal failure.
    Test both cases. Preserve recovery within the failed archive.
    Test a prior successful archive followed by a failure at another
    priority prefix.
    Attempt recovery after a failed archive move. If deletion of the
    original detail bundle may have partially succeeded, retain the complete
    archive copy and report where it is. Verify partial deletion preserves
    that copy. Report
    each detected failure to restore the source, remove a leftover archive
    copy, or remove a partial detail archive, with the recovery error and
    affected paths. Test that a recovery failure reaches the operator when
    publication stops.
    Reuse CLI marker deduplication and hold the markers through publication,
    rollback, convergence and exit. Preserve project locking, non-Git behavior,
    branch handling and destination selection. A publication lock refusal
    runs the existing no-plan branch and binding rollback before exit.
    Report the actual outcome of each rollback operation on marker refusal
    and a lost destination claim. Test a failed rollback operation.
    Test the restored checkout and binding on marker refusal. Test both create modes,
    contention on each prepared plan checkout, retry after release, held markers
    through publication and iteration, deduplication and independent worktrees.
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

The worktree marker coordinates cooperating plan-tool writers. The command
checks for path changes before writes and handles those it detects.
Independent filesystem changes can occur between a check and a write.
The project rule in `CLAUDE.md` calls for an attempt at graceful recovery
when a failure is detected. Report completed changes and identify plan
and detail paths where detected recovery failures need attention. Keep
and report the complete archived detail copy if the original may have
been partially deleted.

Pass the existing CLI lock callback from `plan_tool/cli/authoring.py:cmd_create` to the common prepared publication boundary in `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`. Use the prepared destination and confirmed replacement plan paths to acquire their checkout markers through the existing CLI lock lifetime before any plan write or replacement archive move. Reuse `plan_tool/cli/context.py:_lock_selected_plan_checkout` and the existing marker contract in `plan_tool/repo_lock.py:mutation_lock_path`.

For source-chain archival, an entry is a plan if the selected
manifest registers it or the existing parser accepts the file as a plan.
Use this rule at preflight and cleanup. A registered malformed file still
receives plan protection. An independently approved slug replacement follows
the pre-publication archive flow even when the provenance also names it.

Include the explicitly selected source plan if its existing route archives
it. A non-Git source uses the same checks and its existing archival route
without a Git marker. Use the checked source target and skip it if replacement
already moved it or the new plan occupies its former path. Preserve a
separate provenance plan and report the skip. Recheck the full
slug-collision set and approvals under the held markers. Include matching dangling links in both scans. Approval
follows the identity and contents observed during source intake, before the
interactive prompt, or at selection for explicit replacement approval.
The source identity and contents from the read that supplies create's
input are authoritative for source archival approval, including when that
source also matches a slug collision.

Reject live and dangling final symlinks at the publication destination and
at every plan entry selected for archival. Check the original directory
entry before resolving the final component, then verify the applicable
targets under their markers before any publication or archive move. Skip
and report a symlink first discovered during source archival. Bind targets to their
resolved parents and held checkout identities. Check the original output
directory selection against the identity observed at selection. Changed identity causes
pre-publication refusal or a reported cleanup skip.

Before any archive, the exact destination must be absent or an approved
ordinary replacement. Claim the destination exclusively at the first plan write, refusing an
intervening entry without overwriting it. A lost claim is a no-plan
refusal with the same rollback and partial-move reporting. Retained-plan
recovery applies only to an artifact this invocation created.
Any failed or skipped approved slug-collision archive stops publication.
A failed check after a successful move has the same outcome.
Report earlier successful moves and leave their manifest removals in place. A failed or skipped move
retains its plan registration. Registration cleanup recognizes the stored entries that
collision selection recognized. If the move succeeds and unregistering
fails, stop publication and report both the move and the outstanding
registration. After publication, apply registration removal only to the
explicitly selected source plan actually archived and only in the selected
manifest. On failure keep the published plan, stop further cleanup, and
report the move and outstanding registration. Return exit 1 for incomplete
cleanup, with recovery guidance for the stale registration. Preserve the
new plan's branch and binding. Hold the markers through publication,
rollback, subsequent iterations and exit. A lock refusal follows the
existing no-plan branch and binding rollback. Report restoration and
binding cleanup according to the result of each attempt.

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
boundary and that a preflight refusal leaves plans and archives untouched.
Later refusal stops further archive moves and plan writing, attempts
existing recovery as applicable, and reports what already moved. Judge
contention between cooperating plan-tool writers and observed failures.
Filesystem races after a path check fall outside the lock guarantee.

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

Normalized artifact cleanup, branch switching, worksheet outputs, independently located archive or
manifest destinations, non-Git cross-root coordination, and graceful-stop
state, announcement, and continuation. Coordination with independent
filesystem writers or protection against directory changes after a check
is outside this plan.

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
- At preflight, a held marker, unapproved new or changed target, or live or dangling
  final symlink at a publication or planned archive target causes refusal
  before publication or archive moves. Preserve all affected entries,
  including links and referents. An unexpected occupied destination of any
  entry type or a changed target parent or checkout also refuses before
  publication or archival.
- The first plan write refuses an intervening entry without overwriting
  it or treating it as a plan this invocation produced. The no-plan
  rollback runs and the failure reports any completed archive moves.
  A publication lock refusal attempts the existing no-plan branch and
  binding rollback and reports any state that still needs attention.
- If a check fails after archival starts or any approved slug-collision
  archive fails or is skipped, including
  at another priority prefix, create stops before the stub write, reports earlier successful moves and keeps their manifest
  removals. The failed move retains its plan registration. Any detected
  recovery failure identifies the plan and detail paths needing attention.
  If original detail deletion may have been partial, the complete archive
  copy is retained and its path reported.
- Source-chain archival skips separate provenance plans and late unchecked
  plan targets left after approved slug replacements, reports the skip, and
  preserves the published plan.
- A failed manifest removal after a pre-publication move stops publication.
  After a source move in cleanup, removal failure preserves the published
  plan, branch and binding, stops further cleanup and returns exit 1 with
  registration recovery guidance. Both outcomes identify the completed move
  and any registration left behind in the selected manifest.
- Existing discovery-root locks and non-Git behavior remain supported. An
  eligible non-Git source passes the applicable entry checks and archives
  through its existing route without a Git marker.
- Reconcile the originating bug entry when the fix ships.

## Deferred

Branch switching, independent artifact targets, and support for archiving
symlinked plans stay in the separate cross-checkout write bug entry.
Normalized artifact cleanup has its own entry in `BUG_BACKLOG.md`.
