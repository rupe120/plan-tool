> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Document fresh-create contention and close the publication bug

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Update `docs/OPERATIONS.md` so operators know when fresh `plan-tool create` shares a checkout’s worktree marker with existing-plan commands and what to do when publication is refused. Add `changelog.d/create-publication-lock.md` to record the user-visible fix. Remove the narrow publication entry from `BUG_BACKLOG.md` once step 1’s regression tests pass, and retain the follow-ups for replacement, source archives, and normalized cleanup.

## Table of Contents

- [Summary](#summary) — Operator guidance, release note, and backlog closure.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — Why fresh create needs its own wording.
- [Input](#input) — Landed behavior and regression evidence from step 1.
- [Files (creates vs edits)](#files-creates-vs-edits) — The three files this step changes.
- [Implementation](#implementation) — What to document and when to close the bug.
- [Tests](#tests) — Checks for the documentation, fragment, and backlog diff.
- [Acceptance criteria](#acceptance-criteria) — Observable completion checks.
- [References](#references) — Existing lock and changelog guidance.
- [Applicable guardrails](#applicable-guardrails) — Limits on the claims this step makes.
- [Deferred](#deferred) — Work that remains tracked.

## Why

The “Repository mutation lock” note under “Caveats” in `docs/OPERATIONS.md` describes commands that select an existing plan. Those commands can use `plan_tool/cli/context.py:_lock_selected_plan_checkout` because the plan path is already known. Fresh create discovers its destination during preparation, and `BUG_BACKLOG.md` records how a nested manifest-only project can publish while an existing-plan writer holds the enclosing checkout’s marker. Step 1 closes that gap at publication, so operators need to know which checkout controls the write and how to respond to a refusal.

## Input

- **Step 1’s landed behavior.** Read `plan_tool/cli/authoring.py:cmd_create` and `plan_tool/create.py:_prepare_create_plan` and `_publish_create_plan`. Use the landed code for operator-facing diagnostics and the scope of the guarantee. If wording or symbols differ from the step 1 detail, the landed names and diagnostics govern the documentation. A mismatch with the agreed behavior needs resolution in step 1 before the bug can close.
- **Step 1’s passing regressions.** Use the landed cases in `tests/cli/test_app_lock.py` and `tests/test_create.py` to verify the publication contract. The early-lock case `tests/cli/test_app_lock.py:test_fresh_create_locks_the_seed_selected_checkout` covers refusal before preparation. Closure also needs the new cases that reach prepared publication.

## Files (creates vs edits)

**New files**

- `changelog.d/create-publication-lock.md` — Add a user-facing fix entry for fresh publication.

**Existing files (edits only)**

- `docs/OPERATIONS.md` — Extend the existing “Repository mutation lock” note under “Caveats” with the fresh-create rule and refusal guidance.
- `BUG_BACKLOG.md` — Remove the complete entry titled “New-plan publication can use a different lock from the target checkout” after verification.

## Implementation

**Foundational logic** — Close the publication bug only when the tests prove fresh create uses the receiving checkout’s existing marker.

1. **Describe who shares the marker.** For one-shot and iterative fresh create without approved collision replacement, the prepared destination’s parent identifies the receiving checkout. Inside the selected project’s Git checkout, fresh create shares that worktree’s Git marker with cooperating existing-plan writers, even when a caller starts from a nested manifest-only project. The marker covers the first plan write, registration, and any create iterations through command exit. Use `plan_tool/repo_lock.py:mutation_lock_path` for marker terminology and retain the guide’s distinction between independent linked worktrees.
2. **Explain what to do on refusal.** A busy receiving marker stops publication before the plan is written or registered. Reuse the existing advice to retry after the holder exits and the existing instructions for a leftover marker. For a destination owned by another Git checkout, tell the operator to run create from the owning checkout named in the diagnostic. Cover refusal when create cannot verify that it holds the receiving worktree’s Git marker. Keep this guidance scoped to the publication check after preparation so the existing early project lock and outside-project validation still make sense.
3. **Record the fix and close only its entry.** Add a short `### Fixed` bullet in `changelog.d/create-publication-lock.md` using `changelog.d/README.md`, “Name and format.” Describe the user-visible contention fix across discovery roots. Once step 1’s tests pass, remove the named bug entry up to the next peer heading. Check the diff against the neighboring entries so their scope, evidence, and dependency notes stay intact.

A short addition to the existing caveat is enough. Adding `create` to the existing-plan command list would imply that it selects an existing plan’s checkout and would hide the separate early project lock. Reuse the existing recovery guidance and release-fragment format.

## Tests

### Verification (non-code step)

`plan_tool/launcher.py:_step_requires_test_authoring` exempts `non-code` steps. Verify the three artifacts using the landed step 1 regressions and the existing release tests.

1. **Fresh-create contention and lifetime** — Run the landed cases in `tests/cli/test_app_lock.py`. Confirm that different discovery roots contend for the same receiving worktree marker, refusal precedes writing and registration, release permits progress, and successful one-shot and iterative runs hold the marker through exit. Check wrong-checkout and unverifiable-marker refusals against the operator text.
2. **Publication boundary** — Run the landed cases in `tests/test_create.py` for destination and collision rechecks and a lost exclusive claim, together with `tests/test_create.py:test_publish_create_plan_preserves_collision_to_manifest_order`. Compare the guide’s scope with those cases and the CLI coverage for the early lock, output validation, linked worktrees, and non-Git publication.
3. **Fragment format** — Check the actual fragment against `changelog.d/README.md`, “Name and format,” and the checked-in example `changelog.d/shared-plan-writer-lock.md`. `tests/test_release.py:test_fragment_sections_reads_level_three_headings` covers the category syntax. Confirm the new fragment contains a `### Fixed` heading and a user-facing bullet.
4. **Backlog and links** — Review the diff for the single heading-bounded removal and confirm that the neighboring replacement and source-archive entry and normalized cleanup entry retain their full text. Verify any new links and check that the existing “Caveats” anchor still works.

## Acceptance criteria

- `docs/OPERATIONS.md` identifies the receiving worktree from the prepared destination’s parent, explains contention across discovery roots and lock lifetime through exit, and gives the operator the appropriate next action for a busy marker or a destination in another checkout.
- The operator note describes refusal before plan write or registration when create cannot verify the required Git marker. Its claims match the landed one-shot and iterative paths.
- `changelog.d/create-publication-lock.md` contains a `### Fixed` bullet scoped to fresh-create publication.
- The step 1 regressions pass before the narrow publication entry is removed. The replacement and source-archive entry and the normalized cleanup entry remain present with their scope and evidence intact.

## References

- [Existing-plan checkout selection](../../../../plan_tool/cli/context.py) — Read `_lock_selected_plan_checkout` for the existing-plan side of contention.
- [Worktree marker paths](../../../../plan_tool/repo_lock.py) — Read `mutation_lock_path` for Git, linked-worktree, and project-local marker selection.
- [Create preparation and publication](../../../../plan_tool/create.py) — Read `_prepare_create_plan` and `_publish_create_plan` for the boundary this step documents.
- [Repository mutation locks use manual recovery](../../../history/backlog-decisions.md#repository-mutation-locks-use-manual-recovery) — Read the settled operator policy for leftover markers.
- [Changelog fragment format](../../../../changelog.d/README.md#name-and-format) — Read the naming and category rules for the release note.

## Applicable guardrails

- **Plan “## Scope guardrails” and “## Out of scope”** — Limit the operator note and release claim to the publication route covered by step 1. Keep broader recovery, ownership, and writer policy in their existing contracts.
- **Plan “## Audit guardrails”** — Tie backlog closure to the tested refusal boundary, contention across discovery roots, and marker lifetime.
- **Plan “## Expected placement”** — Ground the wording in the landed CLI and publication boundary. This step’s edits belong in the three declared documentation and tracking files.

## Deferred

- Approved replacement and source-chain archival — Keep `BUG_BACKLOG.md`’s “Create replacement and source archives cross the publication lock boundary” entry.
- Normalized artifact cleanup — Keep `BUG_BACKLOG.md`’s “Normalized create cleanup can change an existing plan outside publication locking” entry.
- Recovery safety and stop-request ownership — Follow the separate work named in the plan’s “Deferred” section.
