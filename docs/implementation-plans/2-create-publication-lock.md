---
format_version: 1
title: Lock new-plan publication
intent: Keep new-plan publication inside the chosen Git checkout and acquire
  its existing worktree marker before writing.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: This change reuses the existing CLI marker at one publication boundary.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/create-publication-lock.md
steps:
- id: 1
  intent: Acquire the selected plan checkout marker before publishing a new plan.
  files:
  - plan_tool/cli/authoring.py
  - plan_tool/cli/gitcommit.py
  - plan_tool/cli/app.py
  - plan_tool/repo_lock.py
  - plan_tool/create.py
  - tests/test_create.py
  - tests/cli/test_app_lock.py
  complexity: medium
  change_type: feature
  status: current
  description: At the common prepared fresh-create publication boundary, when
    no collision is approved for replacement, take the marker for the worktree
    that contains the prepared destination's parent directory. Resolve the
    parent normally and do not follow the final entry when choosing its marker.
    Use the checkout containing the selected project as the command boundary.
    A manifest-only folder in that checkout can share its marker. A nested
    Git checkout or linked worktree is a separate project. Refuse publication
    into it from the outer project before any plan write or registration,
    and tell the operator to run create from the owning checkout. Test both
    a nested manifest and a nested Git checkout.
    Bind publication and its recheck to the resolved parent used for
    acquisition. Carry preparation's approved project boundary and resolved
    destination parent into publication. Compare the current parent and
    checkout against that selection before acquisition and under the marker,
    and confirm the destination remains inside the prepared project boundary.
    Refuse a redirect found either before or after acquisition. For a Git
    destination, verify that acquisition actually holds its Git worktree
    marker. A project-local fallback does not establish that ownership.
    Refuse before writing when that marker cannot be resolved or confirmed.
    Test a transient linked-worktree metadata read failure at acquisition.
    Refuse a detected change before writing or registration. Test a
    redirection to another checkout between acquisition and recheck.
    Test a final destination link that disappears between marker selection and
    the entry check. Any successful write still holds the parent's marker. Use the existing CLI marker
    lifetime and deduplication. Acquire before the first plan write and hold
    through publication, convergence, and exit. Keep preparation checks.
    The under-marker recheck alone authorizes publication. Recheck the
    full slug collision set and exact destination entry, including a live or
    dangling final symlink. Refuse if a collision has appeared or the
    destination is occupied. Claim the destination exclusively on the first
    write. A confirmed failed claim follows no-plan recovery. Record
    successful acquisition before writing the stub. If interrupted while
    acquiring the entry and ownership cannot be established, leave the
    entry and any binding in place and report the uncertainty and paths
    for inspection. A confirmed acquisition permits retained-plan recovery
    if writing or closing later fails. Test confirmed and uncertain
    interruption and a post-open failure. Carry confirmed ownership through
    publication, convergence and CLI exit. Test a detail-format refusal
    after publication that keeps the plan and binding and reports its
    original diagnostic. Test an interrupt before the claim
    while an intervening file exists.
    Preserve existing no-plan recovery attempts and report detected failures
    or outstanding state. On refusal, report the actual results of branch
    restore and binding cleanup. If the removal return value is ambiguous,
    check whether the binding is absent, still present or unverifiable.
    Remove only the candidate-branch binding this invocation installed.
    Scope the removal to that value at the Git config operation, so a
    different binding survives. Test a same-slug binding updated from a
    separate linked worktree before recovery.
    Report those outcomes distinctly and test all three. Attempt each
    applicable recovery action independently. Preserve the original failure
    and report each recovery outcome even if another recovery action raises.
    Carry all observed conflicting paths into recovery, including the
    exact destination and every newly observed same-slug collision at
    any priority prefix. Skip a branch restore that could replace any
    such entry. Still attempt binding cleanup and report the skip. Test
    an ignored alternate-prefix collision tracked by the original branch.
    Any branch restore on this recovery route must have Git refuse to
    overwrite ignored files, including paths not observed by preflight.
    Test an ignored entry arriving after a completed check followed by
    interruption before the claim. Verify the entry survives, recovery
    reports the Git refusal, and binding cleanup is attempted.
    Apply publication-specific recovery starting when the prepared destination
    is handed to publication. Earlier failures, including iteration budget
    refusal before destination selection, keep existing preparation recovery.
    Within publication, skip branch restoration when the
    under-marker collision check has not finished, including lock refusal and
    interruption during the check. In those no-plan cases, still attempt
    binding cleanup and report the skip and original diagnostic. Test both
    failure paths with an ignored same-slug entry tracked by the original
    branch. Test that a failed restore is reported as
    failed while preserving the existing recovery calls. Leave approved replacement and source-archive
    behavior to their own work. Verify real worktree contention through a
    nested project, refusal before writing or registration, progress after
    release, one-shot and iterative coverage, separate linked worktrees and
    the non-Git path. Cover an intervening same-slug publication at another
    priority prefix and an intervening entry at the exclusive first write.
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
  description: Describe contention for new-plan publication, add the required
    changelog fragment, and remove the narrowly scoped publication bug when
    its tests pass. Keep the replacement, archive and normalized cleanup
    follow-ups.
---
# Lock new-plan publication

## Overview

When fresh create publishes a new Git-backed plan without replacing a
collision, it holds the selected project's Git worktree marker. A nested
Git checkout is a separate project, even inside the selected project's
directory tree.
This applies to one-shot and iterative create.

## Problem statement

Create takes the selected project marker before it knows where the plan
will land. A nested project can hold a different marker from the checkout
that owns the prepared plan destination. See the new-plan publication
entry in `BUG_BACKLOG.md`.

## Architecture

The Git checkout containing the selected project sets the boundary.
A nested manifest-only directory can use its enclosing checkout's marker.
A nested Git checkout or linked worktree owns its own plans. Fresh create
refuses a prepared destination owned by a different checkout and tells the
operator to run the command there. The command acquires no marker for that
other checkout.

Keep the current project lock and existing publication path selection.
At the common publication boundary, pass the prepared destination's parent
directory to the existing CLI checkout lock callback. Hold the marker through
publication, any create iterations, and exit. A non-Git destination
uses its existing project lock behavior. The final entry never selects
the checkout. Keep the existing preparation checks. Only the recheck
under the parent checkout marker authorizes publication. The recheck
and write use the same resolved parent selected by preparation and passed
to acquisition. Recheck containment in preparation's approved project
boundary before acquiring the marker and again under it. If the
recheck detects that the parent or checkout changed, refuse before writing
or registering. The publication check uses the marker actually acquired.
A Git destination requires its Git worktree marker. Refuse if metadata
failure leaves that marker unverified or acquisition used a fallback.

Recheck the existing slug collision set and the exact destination entry
under the acquired marker before publishing. A new collision, including
a different priority prefix or a matching live or dangling link, causes
refusal. Any occupied exact destination also causes refusal. Use an
exclusive first write to avoid truncating a file or following a link that
appears after that check. A confirmed failed claim leaves the other entry
intact and uses no-plan recovery. Record successful acquisition before stub
writing. A later write or close failure reports this invocation's retained
artifact and preserves its binding. Carry the confirmed acquisition result
through later publication failures, convergence failures and CLI exit.
Report the original failure, retaining the owned plan and binding. When an interrupt leaves acquisition
unverifiable, preserve the entry and any binding and report the uncertain
state for inspection. A no-plan refusal attempts existing
recovery and reports detected failures or outstanding state. Binding
cleanup reports a confirmed absence, a surviving binding, or an
unverifiable state based on the observed result. Binding cleanup removes
only this invocation's candidate-branch value. Preserve and report a
different value written by another invocation in shared Git config. Attempt each applicable
recovery action independently and report its outcome along with the original
publication failure. If branch restoration could overwrite a known
intervening entry, skip the restoration, report it, and attempt binding
cleanup independently. This applies to every observed collision path as
well as the exact destination. This publication recovery policy starts
when publication receives the prepared destination. Earlier failures retain
their existing preparation recovery and original branch restoration attempt.
If publication starts and the under-marker check never completes,
including lock refusal or interruption during the scan, skip and report
branch restoration and attempt binding cleanup independently when no-plan
recovery applies. When restoration runs, use Git's no-overwrite-ignore
behavior so protection does not depend on seeing an intervening file
before switching branches.

The marker coordinates writers that acquire the same Git worktree marker.
Existing-plan commands retain their current behavior when Git metadata
cannot be read. Their fallback lock does not establish exclusion against
a verified Git marker. Independent filesystem changes can still occur. Apply the graceful-recovery rule in
`CLAUDE.md`.

## Scope guardrails

Cover the first writes of a new plan without approved collision
replacement. The guarantee applies to the published plan destination and
its checkout marker. Archived sources and other destinations have their
own scope.

## Audit guardrails

Judge refusal before a plan write or registration, contention across
discovery views, and retention of the marker through convergence. Apply
the explicit exclusion for replacement and source archival.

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
cleanup, independently located artifact targets, branch switching changes,
new lock types, existing-plan commands' lock fallback policy, and
stop-request state and continuation.

## Risks

A check at the invocation root can protect a different checkout. A writer
can complete and release its marker after initial selection, so the final
collision check must happen under the marker.

## Testing

Use real markers and stub model calls. Verify a held target marker refuses
before publication or registration and releasing it permits progress.
Cover separate linked worktrees, non-Git destinations, new slug collisions,
and an intervening entry at the first write. Verify an ignored collision
at another priority prefix survives branch recovery when the original
branch tracks that path. Exercise held-marker refusal, interruption before
the under-marker check completes, and collision found under the marker.
Also interrupt after the check when an ignored entry arrives before claim.

## Acceptance criteria

- One-shot and iterative new-plan publication take and hold the selected
  project's Git worktree marker through publication and exit. A manifest-only
  child shares that marker. Fresh create refuses a destination inside a
  different nested Git checkout or linked worktree before writing or
  registering, with guidance to run create from that checkout.
  A linked-worktree metadata failure that prevents confirming that marker
  refuses before writing or registering.
- Contention, a new same-slug collision, or an occupied destination refuses
  before publication or registration. A lost exclusive claim preserves
  the intervening entry and follows the no-plan recovery path. A failed
  branch restore is reported as failed. Binding recovery distinguishes
  confirmed absence, a surviving binding, and an unverifiable result.
  It preserves and reports a binding replaced by a same-slug create in
  another linked worktree.
  Interruption before a known unstarted claim uses no-plan recovery.
  Failure after a confirmed claim reports the retained artifact and
  preserves its binding, including a format refusal during convergence.
  Preserve the original diagnostic. Uncertain acquisition preserves the entry and
  any binding and reports what the operator needs to inspect. Failure in one recovery
  action still allows the others to run and leaves the original failure visible.
  Branch recovery preserves all observed collisions and intervening entries
  at any priority prefix, including ignored files a restore could replace.
  A failure before the under-marker check completes skips branch
  restoration and reports that outcome and the original failure while
  still attempting binding cleanup when no-plan recovery applies. If a
  restore runs, Git refuses to overwrite ignored intervening entries,
  including entries that arrive after the check. Report the skipped restore.
- The chosen marker follows the destination parent even when a final
  symlink disappears before the entry check. The existing preparation
  checks remain, and the under-marker recheck governs publication. A parent
  redirected outside the prepared project before marker selection, or to
  another checkout before the locked recheck, causes refusal before a
  write or registration.
- A failure before destination selection keeps the existing preparation
  recovery, including the original branch restoration attempt.
- Existing selection, project locking, and independent worktrees remain
  supported. The narrow bug entry is reconciled on shipment.

## Deferred

Replacement and source archival have their own backlog item. Part 03 can
use this marker for new-plan publication when it proves exclusive ownership
for that route. Replacement creation is deferred. Before enabling a stop
request, Part 03 still has to verify that deferred writers cannot invalidate
the claimed ownership.
