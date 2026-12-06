> **Replaced**: this file has been superseded by `docs/implementation-plans/2-shared-plan-writer-lock.md`.
> Preserved here for history; do not edit.

# Shared mutation lock for plan writers

## Outcome

Plan-tool writers that target the same plan in a Git worktree contend for the same mutation marker before either can change the plan or its artifacts.

## Overview

Part 03 graceful stop depends on this prerequisite. The plan's containing Git
worktree supplies a lock identity shared by writers running through different
discovery views.

## Problem statement

`locator.py:build_plan_tool_context` can select different manifest roots for the
same plan file. The CLI acquires the selected root's marker, and
`repo_lock.py:mutation_lock_path` gives a Git checkout and a nested
manifest-only project different marker paths. A scratch checkout confirms the
gap: the same plan resolves through both roots, both locks can be held
simultaneously, and an outer lock blocks a direct `detail --dry-run` but
allows the nested-root invocation through.

Source bug: **Different discovery roots can hold separate locks while targeting
the same plan** in `BUG_BACKLOG.md`. Remove its entry when the fix ships.

## Architecture

- Derive the common lock from the resolved plan file's containing Git
  worktree. For publication or replacement, account for the worktrees of
  the plan paths the command will write or move.
- Use the existing exclusive mutation marker and CLI lock lifetime. Acquire
  the common marker before the first plan or artifact mutation and hold it
  through final writes and commits. Keep discovery-root locks wherever they
  protect separate project state. Acquire any shared marker only once per
  command.
- Git worktree identity is per checkout, including linked worktrees. Keep the
  settled marker format and manual recovery procedure.

## In scope

The lock identity and lifetime for Git-backed plan writers, including create publication, detail, split, merge, and completeness audit writes. Retain discovery-root locks for their own project state.

## Out of scope

Stop files and continuation guidance, plan discovery and selector precedence, lock recovery and cleanup policy, new lock types, non-Git-only cross-root locking, and writers outside plan-tool.

## Allowed behavior changes

A competing writer to the same Git worktree can receive the existing lock refusal, even through a different discovery view. Independent Git worktrees retain separate markers.

## Allowed reorganization

None beyond wiring the existing mutation marker through the resolved plan write boundary.

## Scope guardrails

- Keep the selected manifest and discovery root authoritative for their
  existing discovery and output responsibilities.
- Reuse the existing marker and refusal. No waiting, stale-marker reclaim,
  or persistent ownership record.
- Apply the common lock only to Git-backed plan write targets. Keep existing
  detection and lock behavior for other destinations.

## Audit guardrails

Judge whether overlapping supported CLI writers reach the same marker before
mutating the shared plan or its artifacts. Preserve independent worktrees and
the existing discovery-root protection.

## Expected placement

CLI mutation lock orchestration and the existing plan target resolution seam,
with the marker mechanism owned by `plan_tool/repo_lock.py`. Document the
operator-visible refusal in `docs/OPERATIONS.md`.

## Risks

A write route that locks only its discovery root can bypass a writer holding
the shared marker. The smallest proof must cross those two entry routes and
test refusal before any shared write.

## Testing

A locked outer checkout blocks a nested-view writer of the same plan, and the reverse direction also holds. Refusal occurs before any plan or artifact mutation. After release the writer proceeds. Independent worktrees still proceed separately.

## Acceptance criteria

- Both discovery views contend for the same existing marker when they resolve
  the same Git-backed plan, and the refused invocation leaves its artifacts
  untouched.
- The current discovery-root lock and manual recovery contract still apply.
- The originating bug entry is reconciled when the fix ships.

## Deferred

Part 03 consumes the shared writer guarantee after this prerequisite ships.

## Stop / defer

File adjacent defects separately. If a supported write route cannot be covered with the existing Git worktree marker, surface that scope decision before expanding the lock protocol.

## References

- `plan_tool/locator.py:build_plan_tool_context` and `resolve_plan_for_context`.
- `plan_tool/cli/app.py` repository lock lifetime.
- `plan_tool/repo_lock.py:mutation_lock_path`.
- `docs/OPERATIONS.md` and `docs/history/backlog-decisions.md`, repository mutation locking.
