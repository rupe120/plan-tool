> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Shared Plan Writer Lock
intent: Detail, split, merge, and completeness audit commands that resolve the same
  Git-backed plan through different discovery roots contend for its checkout marker.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: The change reuses the existing Git worktree mutation marker
  and refusal.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/shared-plan-writer-lock.md
steps:
- id: 1
  intent: Serialize the four existing-plan commands across discovery roots.
  files:
  - plan_tool/cli/app.py
  - plan_tool/cli/context.py
  - plan_tool/cli/authoring.py
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/cli/reconcile.py
  - plan_tool/locator.py
  - tests/cli/test_app_lock.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/shared-plan-writer-lock/01-after-detail-split-merge-completeness.md
  status: done
  description: After detail, split, merge, or completeness-audit resolves the existing
    plan, acquire the existing marker for the Git worktree containing the actual resolved
    file before the command makes any plan or artifact write. Make split and merge
    acquire their markers after compatible plan selection, including one-shot and
    structural-only routes. Reuse Git ancestor lookup and the CLI lock lifetime. Keep
    discovery-root protection and deduplicate acquisitions by the effective marker.
    Hold each marker through nested command work, final writes and commits. Test bidirectional
    contention on the same plan through an outer Git checkout and a nested manifest,
    refusal before changes, advancement after release, and separate linked worktree
    markers. Cover all four routes. Include single-step and all-step detail reconciliation,
    through fresh and reused reports, before log, report, or apply writes. Preserve
    split and merge's existing standalone non-Git --plans-dir selection and destinations
    before lock acquisition. Automatic completeness tails from detail, split, and
    merge use the exact plan path and discovery context selected by their parent,
    under its held markers. They cannot rediscover or switch targets, or impose an
    early Git checkout requirement. Test that a changed discovery view cannot redirect
    any tail and that standalone non-Git split and merge complete their automatic
    audits. Detail, split, and merge previews use the plan checkout marker before
    writing a shared in-flight snapshot. Test that contended previews leave the active
    snapshot, plan, and details intact.
- id: 2
  intent: Describe the refusal and reconcile the tracked bug when coverage ships.
  files:
  - docs/OPERATIONS.md
  - BUG_BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  detail: docs/implementation-plans/plan-details/shared-plan-writer-lock/02-explain-which-commands-share-plan.md
  status: done
  description: Explain which commands share the plan checkout marker and why a nested
    discovery project can receive a refusal. Keep current retry and manual recovery
    guidance. Remove the narrow bug entry when its verification passes and retain
    the separate follow-up entry.
---
# Shared Plan Writer Lock

## Overview

Four existing-plan commands share the marker of the Git worktree containing the
resolved plan. Nested manifest projects retain their project locks.

## Problem statement

An outer Git checkout and a nested manifest-only project can resolve the same
plan under different mutation markers. With the outer marker held, the outer
`detail --dry-run` invocation refuses while the nested invocation proceeds.
Both resolve the same file. See the matching entry in `BUG_BACKLOG.md`.

## Architecture

Resolve the existing plan using the existing selector. Acquire the plan's
actual Git worktree marker through the command's existing lock lifetime before
any plan or artifact write. Hold it through command exit. Preserve each
command's existing discovery-lock behavior and acquire each effective marker
once. For split and merge, including their nested audit, the plan worktree
marker is the only new acquisition. With a non-Git target these routes retain
their existing unlocked behavior. A busy standalone discovery marker cannot
refuse split or merge when their plan checkout marker is free. Split and
merge and their automatic completeness tail still accept a standalone non-Git
plans directory. Git-backed previews take the shared marker before diagnostic
writes that update the per-plan in-flight snapshot. Detail reconciliation
takes the same marker as ordinary detail authoring. Nested completeness
uses the parent's exact plan path and discovery context.

## Scope guardrails

The command set is `detail`, `split`, `merge`, and
`completeness-audit`. This plan changes lock identity for the common plan
target. Its guarantee concerns competing invocations of these commands that
resolve the same plan. Discovery, artifact destinations, marker format, and
manual recovery keep their current contracts.

## Audit guardrails

Judge whether each scoped command reaches the shared marker before any write
to the selected plan or its artifacts, and whether contention across views
uses the existing refusal. Preserve independent linked worktrees.

## Expected placement

The CLI lock lifetime and the scoped existing-plan resolution call sites.
Use the existing marker implementation in `plan_tool/repo_lock.py`.

## References

- `plan_tool/locator.py:resolve_plan_for_context`
- `plan_tool/cli/app.py` repository lock lifetime
- `plan_tool/repo_lock.py:mutation_lock_path`
- `docs/OPERATIONS.md` repository mutation locking

## Steps

See the frontmatter.

## Out of scope

Other writers, fresh create publication, branch switches, and coordination
between distinct plans through a shared or cross-checkout destination.
Stop files, continuation guidance, new locks, and lock recovery changes are
also outside this plan.

## Risks

One still-unlocked route can bypass another scoped writer. Acquiring the same
marker twice can also make an invocation refuse itself.

## Testing

Use the same plan through an outer checkout and a nested manifest. Verify
each scoped route refuses before writing when the shared marker is held.
Exercise both directions, successful writing after release, and independent
linked worktrees.

## Acceptance criteria

- The four scoped commands contend for the existing Git worktree marker when
  both discovery roots resolve the same plan. A refused command leaves the
  plan and its artifacts untouched, including an active in-flight snapshot.
  Preview logging still runs when the shared marker is available.
- Automatic completeness audits stay on the same plan as their parent even
  if another discovery view becomes preferred during the command.
- Detail and standalone completeness audit keep their discovery-root locks.
  Split and merge refuse on a busy plan checkout marker. A busy separate
  discovery-root marker leaves them free to proceed. Independent linked
  worktrees retain separate markers.
- The originating bug entry is reconciled when the fix ships.

## Deferred

`BUG_BACKLOG.md` tracks branch transitions, fresh publication, and writes
whose owner differs from the selected plan's checkout. Part 03 consumes the
shared marker for existing-plan routes and separately needs to establish
exclusive ownership for iterative create at publication.
