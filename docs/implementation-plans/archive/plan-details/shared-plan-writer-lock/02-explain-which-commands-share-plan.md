> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Explain the shared checkout lock and close the verified bug

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can tell which commands share the selected plan’s Git worktree marker and why a command launched from a nested discovery project can receive a lock refusal. Update `docs/OPERATIONS.md` to explain that the marker follows the checkout containing the selected plan, while preserving the existing retry and manual recovery guidance. In `BUG_BACKLOG.md`, remove the same-plan contention entry after step 1’s verification passes and retain the separate cross-checkout follow-up.

## Table of Contents

- [Summary](#summary) — What operators learn and when the bug closes.
- [Table of Contents](#table-of-contents) — Where to find the edits and checks.
- [Why](#why) — Why the discovery root alone cannot explain the refusal.
- [Input](#input) — The behavior and verification supplied by step 1.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two documentation edits.
- [Implementation](#implementation) — What to explain and when to remove the entry.
- [Tests](#tests) — How to verify the guide and backlog edit.
- [Acceptance criteria](#acceptance-criteria) — What a reviewer can check.
- [References](#references) — Where discovery, marker identity, and recovery are defined.
- [Applicable guardrails](#applicable-guardrails) — The limits of the operator-facing guarantee.
- [Deferred](#deferred) — The follow-up that stays open.

## Why

The repository mutation lock bullet under `docs/OPERATIONS.md`’s “Caveats” tells operators how to recover from a refusal, but leaves the nested-project case unexplained. `plan_tool/locator.py:build_plan_tool_context` can choose a manifest-only project inside a Git checkout, and `plan_tool/locator.py:resolve_plan_for_context` can select the same plan file from that view and the outer checkout. An operator needs to understand why the outer checkout’s marker can appear in the diagnostic even when the command starts in the nested project.

## Input

- Step 1 supplies the shared-marker behavior and its command-level verification in `tests/cli/test_app_lock.py`. Read the landed command paths and tests before documenting the guarantee. Use the landed symbols and test names if they differ from the detail draft.
- The narrow entry’s “Verification” clause in `BUG_BACKLOG.md` defines the evidence required for removal. Check that evidence against step 1’s results before editing the entry.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `docs/OPERATIONS.md` — Expand the “Repository mutation lock” bullet under “Caveats” with the shared checkout rule and nested-project example. Keep the existing retry, manual recovery, and older-version guidance.
- `BUG_BACKLOG.md` — Remove “Different discovery roots can hold separate locks while targeting the same plan” after its verification passes. Retain “Branch switches and cross-checkout writes can bypass a plan’s mutation marker” in full.

## Implementation

**Required behavior**

- Name `detail`, `split`, `merge`, and `completeness-audit` as sharing the containing Git worktree’s marker when they select the same Git-backed plan. Explain that a busy marker triggers the existing refusal before the competing command changes the plan or its artifacts. Independent linked worktrees have separate markers.
- Explain the nested-project case with two invocations that select the same file, one through the outer checkout and one through a nested manifest-only project. Both need the containing worktree’s marker. Preserve the distinction between the shared checkout marker and existing discovery-root protection for `detail` and standalone `completeness-audit`. For `split` and `merge`, the checkout marker is the new acquisition, including when they run an automatic audit. A busy separate discovery marker alone does not block those structural commands.
- Keep the recovery sequence. Retry after the holder exits. If a crash leaves the marker behind, stop all writers for the affected checkout, inspect the interrupted work, then remove the marker at the path printed in the diagnostic. Keep the existing note about automatic reclamation in older versions.
- Remove the narrow bug entry only after step 1 demonstrates contention in both directions, refusal before plan or artifact writes, progress after release, and independence across linked worktrees. Keep the narrow entry if any of that evidence is missing or fails.

**Suggested approach**

- Add the example to the existing “Caveats” bullet so operators find the diagnosis and recovery together. Check the description against `plan_tool/cli/app.py:main` for the lock lifetime, `plan_tool/repo_lock.py:mutation_lock_path` for marker identity, and `plan_tool/repo_lock.py:acquire_repo_mutation_lock` for the refusal. The example and the current recovery text are enough to explain the behavior. A full inventory of lock-taking commands would extend beyond the same-plan guarantee and add a second list to maintain.

## Tests

### Verification (non-code step)

1. **Shared checkout contention** — Confirm the landed cases in `tests/cli/test_app_lock.py` cover all four commands, refusal in both directions before any plan or artifact write, and progress after release. Confirm the contended preview cases preserve the active in-flight snapshot.
2. **Discovery and worktree boundaries** — Check the guide against the landed discovery-lock and linked-worktree cases in `tests/cli/test_app_lock.py`, including split and merge with a busy separate discovery marker and a free plan checkout marker.
3. **Retry and recovery accuracy** — Compare the edited “Caveats” bullet with the refusal in `plan_tool/repo_lock.py:acquire_repo_mutation_lock` and the existing recovery text. Use `tests/test_repo_lock.py:test_repo_mutation_lock_preserves_existing_markers` to confirm the tool leaves existing markers for manual recovery.
4. **Backlog and document review** — Check the diff for removal of exactly the verified bug entry, no changes to the adjacent follow-up, and a working `#caveats` anchor in `docs/OPERATIONS.md`. This documentation step adds no test files.

## Acceptance criteria

- `docs/OPERATIONS.md` names the four commands, explains why two discovery views of the same plan contend, and identifies which checkout’s marker causes the refusal.
- The guide explains the distinct discovery-root behavior of the scoped commands and preserves separate markers for independent linked worktrees.
- The operator guidance retains retry after holder exit, the existing manual recovery sequence, and the older-version note.
- Once the narrow entry’s verification passes, its heading and body are gone from `BUG_BACKLOG.md` and the separate follow-up is intact.

## References

- [Discovery and plan selection](plan_tool/locator.py) — Read `build_plan_tool_context` and `resolve_plan_for_context` for how a nested project can select the same file.
- [Command lock lifetime](plan_tool/cli/app.py) — Read `main` for how the invocation holds and releases its markers.
- [Marker identity and refusal](plan_tool/repo_lock.py) — Read `mutation_lock_path` and `acquire_repo_mutation_lock` for the per-worktree marker and diagnostic.
- [Operator recovery guidance](docs/OPERATIONS.md#caveats) — Find the existing retry and manual recovery instructions under “Caveats.”

## Applicable guardrails

- **The plan’s Scope guardrails, shared target.** Limit the new claim to the plan’s named commands and same-plan guarantee. Describe discovery, artifact destinations, and recovery using their existing contracts.
- **The plan’s Audit guardrails, refusal before writes.** Require evidence from step 1 that the existing refusal precedes writes and that linked worktrees remain independent before closing the bug.
- **The plan’s Expected placement, marker ownership.** Describe the behavior supplied by the CLI and the existing marker implementation. This step edits the operator guide and backlog.
- **The plan’s Out of scope, adjacent coordination.** Keep the operator guidance within the selected-plan guarantee and leave the broader follow-up open.

## Deferred

- Branch switches and cross-checkout writes — Keep the existing “Branch switches and cross-checkout writes can bypass a plan’s mutation marker” entry in `BUG_BACKLOG.md` as the follow-up.
