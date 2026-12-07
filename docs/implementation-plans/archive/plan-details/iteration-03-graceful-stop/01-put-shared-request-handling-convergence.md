> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Handle graceful-stop requests at successful round boundaries

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A command using the shared helper can honor a headless stop request after it finishes and saves its current round. Add the request lifecycle to `plan_tool/convergence.py` and prove it at a simulated boundary in `tests/test_convergence.py`. Keep one stop state per lock-holding invocation so nested phases share the same decision. Use the existing resume formatter when the caller can identify a safe continuation.

## Table of Contents

- [Summary](#summary) — The shared behavior this step delivers.
- [Table of Contents](#table-of-contents) — Find the contract, implementation, and checks.
- [Why](#why) — The gap in the current loop policy.
- [Input](#input) — What the helper needs from its caller.
- [Files (creates vs edits)](#files-creates-vs-edits) — The implementation and test files.
- [Implementation](#implementation) — Request ownership, boundary order, and continuation safety.
- [Tests](#tests) — Temporary-directory cases and compatibility checks.
- [Acceptance criteria](#acceptance-criteria) — Observable outcomes for review.
- [References](#references) — The plan contract and existing code.
- [Applicable guardrails](#applicable-guardrails) — Limits on this step’s behavior.
- [Deferred](#deferred) — Command wiring, Git handling, and operator documentation.

## Why

`plan_tool/convergence.py:should_continue()` already decides whether a loop needs another round, and `tests/test_convergence.py:test_every_stop_reason_should_continue_returns_is_documented` pins its existing reasons. The predicate has no operator request or request lifecycle. A shared helper gives callers a way to finish and keep their current work before stopping, including when that same round would naturally end the loop.

## Input

- **Request root.** The caller supplies the checkout root containing the selected project, or the project root outside Git, after acquiring the corresponding mutation lock. The marker returned by `plan_tool/repo_lock.py:mutation_lock_path()` can live under Git metadata, so use the lock’s repository root to locate the request.
- **Successful boundary.** The caller knows when the current unit and its required bookkeeping have succeeded. The shared helper receives that boundary through its call site. It does not infer success from the iteration count or findings.
- **Continuation context.** `plan_tool/convergence.py:loop_resume_command()` accepts a base command, reason, budget, and optional loop flags. The caller knows the saved plan path, checkout, pending work, and overwrite authorization. Formatting a command alone cannot establish that it resolves to the right target.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/convergence.py` — Add the invocation-scoped request lifecycle and shared continuation output.
  - `tests/test_convergence.py` — Exercise the lifecycle with temporary request paths and cover stop-specific resume formatting.

## Implementation

**Foundational logic** — Honor one checkout-scoped request at the first successful boundary that observes it.

1. **Initialize once under the mutation lock.** Use the fixed `.plan-tool/stop` entry under the supplied root. Create the `.plan-tool` directory under that root when absent, so a caller can touch the announced path; if it cannot be made, warn and run without stop support. Clear a stale regular request before announcing the path once on flushed stderr. Decide Git eligibility (not tracked or staged) here, before the stale clear, and carry the decision in the state. A boundary latches the stop and halts further work; only the owning command consumes it, after its required bookkeeping succeeds. Pass the same in-memory state through nested work so entering a phase cannot clear a fresh request or announce the path again.
2. **Check after successful bookkeeping.** At the simulated round boundary, finish the work and its required saves before checking the request. Consume a fresh regular request and latch `stop_requested` before returning a natural stop or starting more work. A later boundary using the same state must still see the honored stop without consuming another file. A failed unit or failed required bookkeeping keeps its failure outcome and bypasses request consumption.
3. **Guard the final entry at startup and at consumption.** A symlink, including a dangling one, or a directory must produce a warning on stderr and disable support for that invocation. Leave the entry and any target untouched. One way to classify the entry is a non-following metadata check such as `Path.lstat()`. Treat absence as no request and keep the request path available for the next boundary.
4. **Format only a safe continuation.** Apply the plan’s **Continuation safety** rule to the caller’s saved state. When the caller can establish that an existing command selects only unfinished work in the same plan and checkout, use `plan_tool/convergence.py:loop_resume_command()` with the caller’s base and flags. `stop_requested` needs no budget adjustment. Otherwise output manual guidance naming the plan path, checkout, and pending targets or audit, with no runnable command. A saved detail body with unfinished quality rounds needs manual guidance unless the operator authorized replacement. Command steps own route-specific selector and flag decisions.

A small state object with startup and successful-boundary operations is enough. Keep filesystem access in those operations and use standard-library runtime dependencies. Putting filesystem polling into `plan_tool/convergence.py:should_continue()` would give a budget predicate responsibility for lock ownership and save timing. Keep the predicate and its reason ordering intact, and let participating callers opt in at their own success boundaries.

## Tests

Use `tests/test_convergence.py` with `tmp_path`, a recording stderr stream where flush order matters, and a simulated boundary. Run `uv run pytest tests/test_convergence.py -q`. Every case below and the existing suite must be green before this step is finished.

### Tests for this step

- `test_stale_request_is_cleared_before_the_single_flushed_announcement` — Starts with a regular request, verifies it is gone by the announcement, and observes no stop at the first boundary.
- `test_fresh_request_is_consumed_after_bookkeeping_even_on_natural_stop` — Posts a request after startup, verifies it survives until bookkeeping succeeds, and observes `stop_requested` ahead of the simulated natural result.
- `test_failure_before_successful_boundary_preserves_failure_and_request` — Simulates failed work or bookkeeping and verifies that the failure stays visible and the request stays pending.
- `test_repeated_boundary_keeps_honored_stop_without_consuming_again` — Reuses one state as nested work would, observes the latched stop, and verifies that a later file at the path stays untouched and stderr carries no second announcement.
- `test_invalid_request_entry_disables_stop_support_without_touching_entry_or_target` — Covers a directory, a symlink to an existing file, and a dangling symlink both at startup and after announcement. Checks the warning, preserved entry and target, and normal boundary outcome.
- `test_stop_continuation_formats_safe_pending_work_or_gives_manual_guidance` — Checks that an approved base and flags survive without extra budget flags, while ambiguous or unauthorized replacements receive manual guidance with no executable command.
- `test_every_stop_reason_should_continue_returns_is_documented` — Keep the existing reason-set regression green alongside the existing budget and natural-stop precedence cases.

## Acceptance criteria

- A stale regular request must be absent before the single flushed stderr announcement. A request posted after that announcement must survive until the simulated successful boundary.
- The successful boundary must consume a fresh request and return `stop_requested` even when the loop would otherwise stop naturally. A failed boundary must retain its failure outcome and leave the request pending.
- Repeated checks with the same state must preserve the honored result without consuming a second request.
- A symlink or directory at the final entry must cause a warning and disable stop support for the invocation. The entry and any target must stay intact.
- A safe continuation must use the existing formatter. An unsafe or ambiguous continuation must identify the pending work in manual guidance and contain no executable command.
- The shared helper must use standard-library runtime dependencies. Existing `should_continue()` callers must keep their current decisions and reason codes.

## References

- [Graceful-stop plan](../../2-iteration-03-graceful-stop.md#architecture) — Read the request lifetime, successful-boundary, and continuation-safety rules.
- [Shared loop policy](../../../../plan_tool/convergence.py) — Read `should_continue()` and `loop_resume_command()` for the existing decision and formatting contracts.
- [Repository mutation lock](../../../../plan_tool/repo_lock.py) — Read `acquire_repo_mutation_lock()` and `mutation_lock_path()` for the lock and root contract.
- [Iteration guide](../../../ITERATION.md#how-the-loop-terminates) — Read “How the loop terminates” for the existing reason codes.

## Applicable guardrails

- The plan’s **Scope guardrails**, mutation-lock ownership — The startup and boundary operations require the caller to hold the lock for the supplied root.
- The plan’s **Scope guardrails**, headless operation and model calls — The helper uses filesystem checks and stderr without prompting or invoking a backend.
- The plan’s **Audit guardrails**, request ownership and active work — Observe the checkout entry at caller-owned boundaries. Plan identity belongs to continuation selection.
- The plan’s **Out of scope**, path and loop boundaries — Guard only the request’s final entry and keep the existing loop policies and interruption routes outside this helper.

## Deferred

- Git handling — Step 2 owns tracked and staged path eligibility, cleanliness and commit exclusions, and backend mutation comparisons. The shared helper relies on callers to establish eligibility before startup.
- Command wiring — Steps 3–6 own the real boundaries and continuation selection, starting from `plan_tool/create.py:_converge_create_plan()`, `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()`, `plan_tool/detail.py:_converge_run_grade_step_detail()`, and the structural command routes.
- Reconcile — `plan_tool/cli/reconcile.py:_iterate_reconcile_loop()` continues to use the existing predicate under the plan’s scope fence.
- Operator documentation — Step 7 owns the headless example in `docs/ITERATION.md`.
