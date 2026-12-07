> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Keep `.plan-tool/stop` out of Git bookkeeping

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A pending `.plan-tool/stop` request stays on disk while `--commit` saves the operator’s edits. `plan_tool/cli/gitcommit.py` applies the exclusion from the clean-tree check through staging, commit selection, and final verification. `plan_tool/cli/commit_footprint.py` keeps the existing ignore-file creation and rollback rules. `plan_tool/git_state.py` and `plan_tool/shell.py` give participating batch calls the same single-path exclusion when deciding whether a failed attempt can retry.

## Table of Contents

- [Summary](#summary) — What the operator can observe.
- [Table of Contents](#table-of-contents) — Where to find the contract and checks.
- [Why](#why) — How the request can interfere with saving edits.
- [Input](#input) — Which paths and Git results the step uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files.
- [Implementation](#implementation) — Where to apply the exclusion and which behavior to preserve.
- [Tests](#tests) — Temporary-repository cases for commits and retries.
- [Acceptance criteria](#acceptance-criteria) — What a reviewer can verify.
- [References](#references) — The plan and existing contracts.
- [Applicable guardrails](#applicable-guardrails) — Who owns the request and when backend work can stop.
- [Deferred](#deferred) — Command wiring and consumers outside this step.

## Why

`plan_tool/cli/commit_footprint.py:plan_commit_footprint()` includes the `.plan-tool` directory, so a request created during staging can enter a commit and one created later can fail verification or trigger a residual commit. An ignore rule alone leaves existing repositories exposed because `plan_tool/cli/commit_footprint.py:ensure_state_ignore()` leaves their ignore files alone. `plan_tool/shell.py:claude_invoke_outcome()` also passes the ordinary working-tree snapshot to the retry guard, so an operator request created during a failed attempt can look like a partial backend edit.

## Input

- **Request identity.** The reserved path is `.plan-tool/stop` relative to the checkout root. Git status reports paths relative to the Git top level, which can sit above the project or backend working directory. Match the path in that coordinate system without resolving the request’s final entry.
- **Commit selection.** `plan_tool/cli/gitcommit.py:commit_all()` accepts explicit files and directory entries. `plan_tool/cli/gitcommit.py:CommitOutcome` distinguishes a clean no-op, a failed commit, and a commit that landed but failed verification.
- **Retry evidence.** `plan_tool/git_state.py:status_records_or_none()` supplies a path and, for a rename or copy, an origin. `plan_tool/git_state.py:make_partial_mutation_retry_guard()` compares a pre-attempt snapshot with the state before a proposed retry. An unreadable snapshot is distinct from an empty one.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/git_state.py` — Provide request-aware retry evidence while preserving default readers.
  - `plan_tool/shell.py` — Select that evidence when a participating batch call opts in.
  - `plan_tool/cli/commit_footprint.py` — Keep the state-directory coverage and clarify how it interacts with the reserved path and ignore bootstrap.
  - `plan_tool/cli/gitcommit.py` — Apply the exclusion to commit preflight, staging, selection, and verification.
  - `tests/test_git_state.py` — Pin the exact path, retry delta, and read-failure behavior.
  - `tests/test_shell.py` — Drive the opt-in through a simulated retryable backend failure.
  - `tests/cli/test_commit_footprint.py` — Verify ignore-file preservation and rollback with a pending request.
  - `tests/cli/test_gitcommit.py` — Verify commit results, the index, and the request on disk.

## Implementation

**Foundational logic** — Exclude the single checkout-root request path wherever the participating Git operation interprets or selects changes.

**Required behavior**

- **Keep other dirt visible.** Apply the exception at `plan_tool/cli/gitcommit.py:working_tree_dirty()` for commit preflight, including the call from `plan_tool/cli/commit_footprint.py:commit_state_ignore()`. Keep read errors blocking. When a status record mentions both the request and an ordinary path, retain the ordinary side wherever the consumer checks rename or copy evidence.
- **Carry the retry opt-in.** Participating commands pass the explicit request-aware opt-in to the batch invokers they use (`create.py:shell_claude_invoker`, `detail.py:shell_detail_invoker`, `review.py:shell_plan_audit_invoker`), nested routes included. Verify through a command entry point that a request alone allows the existing retry while a simultaneous ordinary edit still blocks it.
- **Enforce the exclusion when Git acts.** In `plan_tool/cli/gitcommit.py:_commit_footprint()`, cover both staging groups (`-A` and `-u`), staged-change selection, and the path-limited commit. A request can arrive after the footprint is built. A directory entry or explicit path must never select an eligible request, one that is untracked and unstaged when stop support starts. A path already tracked or staged at startup is not stop support (the plan's Architecture), so it is ordinary Git dirt: selection, staging and commit treat it like any other path. Preserve existing index entries outside the selected paths.
- **Carry the rule through the end of saving.** Apply it in `plan_tool/cli/gitcommit.py:_dirty_footprint_paths()` so a request created after a commit does not turn success into a verification failure. The residual `_commit_if_dirty()` call in `plan_tool/cli/authoring.py:cmd_detail()` uses the same `commit_all()` path. A request arriving after the last per-step commit must yield a clean no-op when it is the only pending path. Ordinary residual edits still follow the normal commit and verification rules.
- **Preserve the ignore bootstrap.** Keep `plan_tool/cli/commit_footprint.py:ensure_state_ignore()` create-only. In `plan_tool/cli/commit_footprint.py:commit_state_ignore()`, retain the rollback of the generated ignore file and its index entry when its commit fails to land. A failure reported after the commit lands retains the file. Git bookkeeping leaves the request on disk in either case.
- **Scope retry treatment to participation.** At `plan_tool/shell.py:claude_invoke_outcome()`, give participating calls request-aware evidence from `plan_tool/git_state.py:make_partial_mutation_retry_guard()`. Apply the same view before attempt one and before a proposed retry. A request alone leaves the existing retry policy in charge. An ordinary path newly dirtied during the same attempt still stops retry. Preserve the initial unreadable-tree behavior and refusal when a tree that was readable at baseline becomes unreadable. Calls without participation keep the existing reader and retry behavior.

**Suggested approach**

- Keep `plan_tool/cli/commit_footprint.py:plan_commit_footprint()` directory-based so ordinary state files remain eligible. Apply the fixed exception in the shared Git operations. One option is to use Git pathspec exclusions alongside the positive selections, checking how they interact with `plan_tool/cli/gitcommit.py:_git_literal()`, explicit entries, and the NUL-delimited pathspec input. Verify the resulting Git operations in a temporary checkout. Filtering a status snapshot alone leaves the staging race open, and relying on a generated ignore pattern leaves existing ignore files uncovered.
- Use the existing retry reader seam or a default-off option for the batch path. Keep raw Git readers available to existing callers. Let command wiring supply participation explicitly, since a spawn directory or the presence of a request does not establish that the command owns the stop lifecycle.

## Tests

Use temporary Git repositories and the existing backend doubles. Create requests at controlled points in Git or backend execution so the tests do not depend on timing. Inspect the commit, index, and request file separately.

### Tests for this step

- `tests/cli/test_gitcommit.py:test_commit_preflight_excludes_only_checkout_stop` — From a nested project, the root request alone passes preflight. A similarly named path or unrelated dirt still fails it.
- `tests/cli/test_gitcommit.py:test_stop_arriving_during_staging_stays_out_of_index_and_commit` — With an existing ignore file that does not cover the request, create it as staging begins. The intended edit reaches `HEAD`, the request is absent from the index and commit, and unrelated dirt outside the selected paths remains.
- `tests/cli/test_gitcommit.py:test_a_staged_stop_path_is_ordinary_git_dirt` — Stage `.plan-tool/stop` before the command starts: stop support is unavailable and ordinary selection rules apply to the path. With an eligible request instead, explicit and directory selections, including tracked-only staging, never select it.
- `tests/cli/test_gitcommit.py:test_stop_after_commit_does_not_fail_verification_or_trigger_residual_commit` — Create the request after Git commits and before verification, then run the same footprint again as a residual save. Verification succeeds, the second save leaves `HEAD` unchanged, and the request survives. Pair this with an ordinary in-scope path changed after commit to verify that it still reports a verification failure.
- `tests/cli/test_gitcommit.py:test_stop_exclusion_keeps_the_other_side_of_a_rename` — A rename involving the reserved path still exposes its ordinary path side to the applicable dirt check.
- `tests/cli/test_commit_footprint.py:test_existing_state_ignore_stays_byte_identical_with_pending_stop` — The bootstrap leaves existing ignore bytes and `HEAD` intact and preserves the request.
- `tests/cli/test_commit_footprint.py:test_a_failed_default_commit_is_reported` — Extend the existing reject and rewrite cases with a pending request. Rejection rolls back only the generated ignore file and its staged entry. A landed commit with a verification failure keeps the file. Both preserve the request.
- `tests/test_git_state.py:test_request_aware_retry_guard_excludes_only_stop_from_new_changes` — Cover request-only and request-plus-edit cases. Confirm that the default guard still reports an unignored request and that request-aware reads preserve refusal after Git becomes unreadable.
- `tests/test_shell.py:test_batch_retry_excludes_stop_only_for_participating_calls` — Use a simulated retryable first attempt that writes a request in a temporary checkout. Count backend invocations with participation enabled, with a simultaneous ordinary edit, and without participation. Check that the request survives every case.

All listed cases and the existing tests in the four affected test modules must be green before this step is done.

## Acceptance criteria

- A pending checkout-root request alone passes commit preflight. Unrelated dirt and unreadable Git still block the applicable checks.
- A request created during staging stays outside the staged and committed changes. Selected ordinary edits reach `HEAD`. A request already tracked or staged at startup is ordinary Git dirt.
- A request created after the last per-step commit neither fails verification nor produces a residual commit on its own. Ordinary in-scope dirt still counts.
- Existing ignore files retain their bytes. A failed bootstrap commit rolls back only its generated ignore file and staged entry. Every Git path leaves the request on disk.
- A participating batch call can retry a retryable failure accompanied only by a request. A simultaneous new ordinary edit blocks retry. The streaming `plan_tool/launcher.py:shell_invoker()` (used by `apply_finding`) takes the same exclusion inside the opt-in scope. Nonparticipating batch and streaming callers keep their existing retry behavior.

## References

- [Iteration 03 Graceful Stop](../../2-iteration-03-graceful-stop.md#steps) — Step 2 owns the Git exception and the batch retry seam.
- [Commit footprint](../../../how-to/pipeline/run.md#commit-footprint) — The path-limited commit and verification contract.
- [Iteration termination](../../../ITERATION.md#how-the-loop-terminates) — Where a graceful stop fits in the iteration lifecycle.

## Applicable guardrails

- **The plan’s “Scope guardrails”, request ownership** — Keep request consumption with the lock-holding command. The Git and retry paths only classify the path.
- **The plan’s “Scope guardrails”, headless operation and model calls** — The exclusion requires no prompt or extra backend attempt beyond what the existing retry policy allows.
- **The plan’s “Audit guardrails”, in-flight calls** — Apply the exception when checking a completed attempt for retry. Leave the active call alone.
- **The plan’s “Out of scope”, path ownership and reconcile** — Use the fixed checkout-relative identity. Leave redirected parents and reconcile behavior outside this step.

## Deferred

- Request lifecycle and command participation — Step 1 owns the lifecycle. The command-wiring steps supply participation at their existing invocation boundaries.
- Other Git evidence and retry consumers — the test-authoring readers in `plan_tool/launcher.py`, `plan_tool/cli/run_cmd.py:_step_footprint()` and its `--accept` use of `plan_tool/cli/gitcommit.py:unexpected_dirty_paths()`, and `plan_tool/scenario_capture.py:working_tree_dirty()` retain their existing evidence rules. Commit selection still enforces the reserved-path exception when a caller supplies a candidate path.
