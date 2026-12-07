> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Add an opt-in uncapped convergence budget

<!-- plan-tool:detail-format-version: 1 -->

## Summary

An opted-in loop can complete a fourth improving repair round and stops with `no_progress` after two consecutive rounds without a new lowest open count. Extend the existing budget and in-memory state in `plan_tool/convergence.py` so the round cap and the progress rule can be selected independently. Existing reconcile callers keep their capped, previous-round policy. Cover the shared behavior in `tests/test_convergence.py` and use step 2’s stubbed detail run as the end-to-end proof.

## Table of Contents

- [Table of Contents](#table-of-contents) — Find each section of this detail.
- [Why](#why) — See what the current round limit and progress rule prevent.
- [Input](#input) — Identify the finding counts and stop outcomes the policy uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — Review the two files this step edits.
- [Implementation](#implementation) — Add the opt-in policy and preserve existing stop behavior.
- [Tests](#tests) — Cover the new policy and its compatibility requirements.
- [Acceptance criteria](#acceptance-criteria) — Check the observable outcomes for this step.
- [References](#references) — Find the current stop contract and its code.
- [Applicable guardrails](#applicable-guardrails) — Apply the relevant plan boundaries.
- [Deferred](#deferred) — Find the steps that own caller adoption and the end-to-end proof.

## Why

`plan_tool/convergence.py:should_continue()` stops at the default cap of three even when each repair reduces the open count. `plan_tool/detail.py:_scaled_detail_budget_for_step()` can lower that cap further. Dropping the limit alone would leave the previous-round stall rule in place, so an oscillating count with fresh finding IDs could keep resetting the streak. A lowest-count rule lets improving work continue and makes that oscillation stop.

## Input

- The `current_finding_ids` field of `plan_tool/convergence.py:ConvergenceState` holds the loop’s current convergence set. Measure its distinct IDs. Detail seeds and records the apply-eligible subset through `plan_tool/detail.py:_apply_eligible_ids()`, so the count in a banner can be higher.
- Part 03 supplies graceful stop at the existing caller boundaries. `plan_tool/convergence.py:StopRequest.observe()` and `StopRequest.consume()` distinguish a pending request from an honored stop. Unit tests can verify the shared policy and command text. The stubbed detail run verifies that the caller reaches the expected repair boundaries.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/convergence.py` — Extend `IterativeBudget`, `ConvergenceState`, `record_iteration()`, `should_continue()`, and `loop_resume_command()` for the optional cap and lowest-count rule.
- `tests/test_convergence.py` — Add unmarked policy tests and extend the existing resume-command tests.

## Implementation

**Foundational logic — reset the stall streak only when the open count reaches a new low.**

- **Keep both policy choices explicit.** `IterativeBudget` must represent an absent cap and let callers opt into lowest-count tracking even when they supply a positive cap. The default construction must preserve the capped, previous-round policy used by `plan_tool/cli/reconcile.py:_iterate_reconcile_loop()`. Preserve the existing meaning of internal cap `0` and rejection of negative caps.
- **Start at the initial scan.** `record_iteration()` must compare the first repair result with the initial open count. The initial scan itself must charge zero stalls. Detail, create, and completeness seed `current_finding_ids` directly, so a small approach is to initialize the in-memory minimum from that seeded set when recording the first repair. Keep the existing finding-set roll, counter, and activity timestamp behavior.
- **Count completed rounds.** In the new mode, a strict new low resets the streak. A tie, an increase, or a drop back to an earlier low counts toward `no_progress`. For example, `3 → 4 → 3` stalls twice. Each reset lowers a nonnegative integer, so there can be only finitely many resets. A stall limit of `0` disables this guarantee.
- **Preserve stop precedence.** In `should_continue()`, skip the cap check when the cap is absent and leave the other checks in order. A clean scan after repair still wins over a cap reached on that round, and the hard time budget still comes last. Keep marker observation and deletion on Part 03’s existing paths. At a run boundary, only an honored request may be consumed. A failed round retains its pending request, and stale startup cleanup stays with `StopRequest.start()`.
- **Build only the flags for the selected reason.** In `loop_resume_command()`, use the effective round cap only to produce the larger-cap hint for `max_iterations`. For `no_progress`, pair `--max-stall-rounds 0` with a positive explicit `--max-iterations` value that works when the original cap is absent. A fixed value above `DEFAULT_MAX_ITERATIONS` also avoids detail’s current complexity scaling while that scaling is present. Preserve the deadline flag and the existing command and loop flags for time-budget and graceful-stop guidance, including the safe continuation through `stop_continuation()`.
- **Use the existing detail loop for the end-to-end proof.** The shortest path runs from the initial `_apply_eligible_ids()` set in `plan_tool/detail.py:_converge_run_grade_step_detail()` through its existing `record_iteration()` and `should_continue()` calls. Step 2 owns that wiring and the stubbed run. Extending the shared state is enough for this step. A second loop or a larger fixed default cap would miss the required behavior.

## Tests

Add or extend unmarked tests in `tests/test_convergence.py`. Use fresh IDs for the count sequences so overlap cannot trigger `marginal` first. Reuse the existing stop-request tests and the real-parser checks in `TestLoopResumeCommand`.

### Tests for this step

- `test_uncapped_progress_continues_through_four_repairs_then_stalls` — Seed at `6`, record `5 → 4 → 3 → 2 → 2 → 2`, and assert continuation through the fourth repair and `no_progress` on the second tie.
- `test_initial_scan_is_free_and_first_flat_repair_charges_stall` — Seed a nonempty initial set, verify zero stalls before repair, and assert that two flat repairs stop the loop.
- `test_return_to_previous_low_counts_as_a_stall` — Record `3 → 4 → 3` and assert `no_progress` with fresh IDs.
- `test_new_low_resets_a_nonzero_stall_streak` — Record a stall followed by a strict new low and verify the next flat round starts a fresh streak.
- `test_explicit_cap_stops_lowest_count_mode_while_progressing` — Supply a positive cap, keep decreasing the count, and assert `max_iterations` at the cap.
- `test_uncapped_budget_preserves_other_stop_reasons_and_precedence` — Exercise deadline, no blocking findings, marginal overlap, and hard time budget with no cap, including a stall that takes precedence over an expired hard time budget.
- `test_zero_stall_limit_allows_oscillation_until_explicit_cap` — Disable stall detection in lowest-count mode and verify an explicit cap still stops the loop.
- `test_legacy_policy_resets_stall_when_only_the_previous_count_shrinks` — Use the default policy with `3 → 4 → 3` and verify the last drop resets the streak. Retain the existing default-cap and internal-zero tests.
- `test_the_printed_command_enables_the_loop` — Extend the existing cases to verify that a parsed stall hint has both stall limit `0` and an explicit positive cap, and that a capped exit prints a strictly larger cap.
- `test_uncapped_resume_guidance_formats_without_a_round_cap` — Exercise stall, deadline, time-budget, and safe graceful-stop guidance with no cap and assert the expected command arguments for each.
- `test_failure_before_successful_boundary_preserves_failure_and_request` and `test_fresh_request_is_consumed_after_bookkeeping_even_on_natural_stop` — Keep the existing tests green for pending requests on failure and consumption after successful bookkeeping.

Every case must pass before this step is complete. Temporarily compare progress with the previous round in the new policy and verify that the oscillation test fails before restoring the intended rule.

## Acceptance criteria

- An enabled budget with no cap continues after four improving repair rounds. Two consecutive repairs without a new low return `no_progress` with the default stall setting.
- The initial scan supplies the baseline for the first repair and charges zero stalls. A return to an earlier low does not reset the streak.
- An explicit positive cap returns `max_iterations` when reached with findings still open and prints a larger cap. A stall hint parses with both `--max-stall-rounds 0` and an explicit positive cap.
- Deadline, time-budget, and graceful-stop guidance render with an absent cap. Existing stop precedence and stop-request tests pass.
- `uv run pytest tests/test_convergence.py -q` passes. The step’s diff is limited to `plan_tool/convergence.py` and `tests/test_convergence.py`.

## References

- [Iteration guide](../../../../ITERATION.md#how-the-loop-terminates) — Read the current stop reasons and timing rules.
- [Shared convergence policy](../../../../../plan_tool/convergence.py) — Read `should_continue()`, `record_iteration()`, and `loop_resume_command()`.
- [Iteration arguments](../../../../../plan_tool/cli/authoring.py) — Find `iterate_parent`, the command-line boundary for the flags emitted by resume guidance.

## Applicable guardrails

- The plan’s **Scope guardrails**, model-call boundary, keep progress tracking and stop selection local to the existing in-memory state.
- The plan’s **Scope guardrails**, uncapped termination, require the default stall policy to handle arbitrary nonnegative finding-count sequences.
- The plan’s **Audit guardrails**, replacement limits, keep an absent cap absent during the run. The bounded stall hint applies to a separate invocation.
- The plan’s **Out of scope**, existing stops and operator guidance, preserve the current stop order, command targets, and graceful-stop availability handling.

## Deferred

- Detail and its split and merge callers — Step 2 owns adoption in `plan_tool/detail.py`, removal of complexity scaling, and the stubbed proof in `tests/test_detail.py:TestGenerateDetailIterationLoop`. Verify four improving repairs, two subsequent stalls, and exit before a seventh repair begins.
- Create and completeness — Steps 3 and 4 own adoption in `plan_tool/create.py:_converge_create_plan()` and `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()`.
- Command defaults and documentation — Step 5 owns budget selection in `plan_tool/cli/context.py:_resolve_iterative_budget()` and the command boundaries, including `plan_tool/cli/authoring.py:cmd_split()` and `cmd_merge()`. Step 6 owns the operator documentation.
