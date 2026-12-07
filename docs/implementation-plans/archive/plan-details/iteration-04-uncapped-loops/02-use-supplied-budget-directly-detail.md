> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Honor the supplied detail iteration budget

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Detail authoring can complete more than three repair rounds when findings keep falling, and an explicit cap of three permits three rounds even for a low-complexity step. In `plan_tool/detail.py`, use the supplied budget in the shared quality loop for detail, split, and merge. Show numbered rounds without a denominator when uncapped, and offer a bounded reauthoring command when progress stalls. Use the existing integration seam in `tests/test_detail.py` to verify these outcomes and graceful stopping.

## Table of Contents

- [Summary](#summary) — See what changes for operators.
- [Table of Contents](#table-of-contents) — Find each section.
- [Why](#why) — See where complexity changes the requested cap.
- [Input](#input) — Identify the shared budget and finding set.
- [Files (creates vs edits)](#files-creates-vs-edits) — Find the two implementation files.
- [Implementation](#implementation) — Wire the budget, output, and stop guidance into the existing loop.
- [Tests](#tests) — Verify the loop with stubbed backend responses.
- [Acceptance criteria](#acceptance-criteria) — Check round counts, stop reasons, and saved work.
- [References](#references) — Find the shared policy and operator guide.
- [Applicable guardrails](#applicable-guardrails) — Apply the plan’s boundaries to the detail loop.
- [Deferred](#deferred) — Find the caller and documentation work owned elsewhere.

## Why

`plan_tool/detail.py:_scaled_detail_budget_for_step()` treats any cap equal to the default as eligible for scaling, so a low-complexity step gets one repair round even when the caller explicitly supplies three. `tests/test_detail.py:TestDetailIterationBudgetScaling` pins that behavior. Using the supplied budget directly makes the requested limit effective and lets an uncapped run keep repairing while it makes progress.

## Input

- Step 1 supplies the budget with an optional cap, the lowest-count stall policy, and the bounded `no_progress` hint. Use the contract exposed by `plan_tool/convergence.py:IterativeBudget`, `should_continue()`, `record_iteration()`, and `loop_resume_command()`.
- `plan_tool/detail.py:_apply_eligible_ids()` supplies the finding IDs that count toward progress. The initial scan seeds that set, and each completed repair round records the set from its rescan. The displayed open total can also include deferred findings.
- The stubbed integration tests control findings and apply outcomes so they can verify decisions, round boundaries, and persisted detail state.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/detail.py` — Remove complexity scaling, use the supplied budget in the quality loop, and update round labels and stall guidance.
- `tests/test_detail.py` — Replace the scaling checks with an explicit-cap regression and cover uncapped rounds and graceful stopping through the existing integration class.
- `plan_tool/convergence.py` — Update the scaling rationale in `larger_max_iterations`'s docstring: the helper no longer scales a default-valued cap.
- `tests/test_convergence.py` — Replace `TestLoopResumeCommand.test_the_hinted_cap_survives_detail_complexity_scaling`, which imports the deleted helper, with a check that the hinted cap is larger than the cap that ended the loop; keep the larger-cap hint assertion.

## Implementation

**Foundational logic — let the supplied budget govern each detail-quality run.**

- **Use the budget directly.** In `plan_tool/detail.py:_converge_run_grade_step_detail()`, give the supplied budget to `ConvergenceState` and use its cap for scan reporting. Remove `_scaled_detail_budget_for_step()` and imports made unused by its removal. A local fallback cap would turn an uncapped request into a capped run. `plan_tool/detail.py:split_step()` and `merge_steps()` already forward the budget into `generate_detail()`, and `merge_bridge()` forwards it through `merge_steps()`. Those routes can use the same quality loop without separate budget logic.
- **Keep scan labels tied to the supplied cap.** Carry the optional cap through `plan_tool/detail.py:_cached_purity_findings()` and `collect_detail_quality_findings()` to `_iteration_prefix()`. Show `iter N` for a numbered uncapped scan. With a cap, keep `iter N-of-M` through the opening scan of the last repair round and `convergence check` for the scan after that round. Keep the unnumbered one-shot probe label, and make the loop’s opening banner read correctly with either budget.
- **Use the existing continuation command.** Add `no_progress` handling alongside the other stop hints in `plan_tool/detail.py:_converge_run_grade_step_detail()`. Pass the existing `plan-tool detail <slug> --step <id>` target and `--iterate --force` flags to `plan_tool/convergence.py:loop_resume_command()`. Use step 1’s paired stall override and positive cap. Tell the operator that `--force` replaces and reauthors the current body.
- **Keep the existing write and stop boundaries.** Change budget handling and presentation within the quality loop. Keep graceful stop observation before the next repair round, with the completed body and pending-work bookkeeping available to the caller. Preserve the parse-broken apply rollback in the loop and keep the authoring scans on the `_cached_purity_findings()` write-through path.
- **Keep artifact handling on its existing paths.** `plan_tool/detail.py:generate_detail()`, `_archive_existing_detail()`, and `_archive_orphan_details()` continue to own detail writes, forced replacement, and cleanup. Keep split and merge migration and archival in the existing structural flows, including `_migrate_and_write_split()` and `_migrate_downstream_details_after_merge()`.

## Tests

### Tests for this step

Use `tests/test_detail.py:TestGenerateDetailIterationLoop`, which already has a class-level integration mark and drives `generate_detail()` with a fake invoker and stubbed applies. Replace `TestDetailIterationBudgetScaling` with the cap regression below. Use fresh, apply-eligible IDs between scans where needed to keep marginal overlap and apply deduplication from masking the stop under test. Every added or changed case must be green before the step is done.

- `test_explicit_cap_of_three_applies_to_low_complexity_step` — Drive a low-complexity step with an explicit cap of three and improving findings still open after the third repair. Assert three completed repair rounds, the final convergence check, and a `max_iterations` stop.
- `test_uncapped_detail_completes_more_than_three_repair_rounds` — Feed strictly decreasing open counts through at least four completed repairs and assert convergence when the scan comes back clean.
- `test_uncapped_detail_stops_when_counts_return_to_an_earlier_low` — Feed counts such as `3 → 4 → 3` with fresh IDs and assert `no_progress` before a third repair. Check that the hint keeps the existing command form, includes both `--max-stall-rounds 0` and a positive `--max-iterations`, and explains replacement and reauthoring.
- `test_uncapped_detail_honors_graceful_stop_after_a_repair_round` — Request a stop during a round that leaves actionable work open. Reuse the `detail_batch_stop` fixture and assert that the round finishes, the next round never starts, and the written body, plan pointer, and pending-work state survive.
- `TestIterationPrefix` — Add a numbered uncapped scan case and retain the existing one-shot, capped, and terminal-scan checks.

Run `uv run pytest tests/test_detail.py tests/test_convergence.py -q` to cover existing detail writes, forced replacement, archive and orphan cleanup, parse-broken apply rollback, purity cache refresh, and split and merge migration and archival.

## Acceptance criteria

- `plan_tool/detail.py` uses the supplied budget for run-grade detail convergence. `_scaled_detail_budget_for_step` has no definition or references in the implementation or tests.
- An uncapped run can complete a fourth repair round and display its round number without a denominator. A cap of three on a low-complexity step allows three repair rounds and retains the capped and final-scan labels.
- An oscillating finding count stops with `no_progress`. The hint retains `plan-tool detail <slug> --step <id> --iterate --force`, pairs the stall override with a positive cap, and states that `--force` replaces and reauthors the current body.
- An uncapped run honors a graceful stop at a completed round boundary, preserves the saved body and pointer, and starts no further repair round.
- The detail test module passes, including the existing write, replacement, rollback, cache, migration, and archival cases.

## References

- [Iteration guide](../../../../ITERATION.md) — Read “How the loop terminates” and “Request a graceful stop” for the operator-facing behavior.
- [Shared convergence policy](../../../../../plan_tool/convergence.py) — See `should_continue()`, `record_iteration()`, and `loop_resume_command()` for decisions and continuation guidance.

## Applicable guardrails

- The plan’s “Scope guardrails”, model calls and termination — Use the existing scan and apply calls and keep the default stall rule active when the supplied budget has no cap.
- The plan’s “Audit guardrails”, replacement limit — Use only the cap supplied by the caller.
- The plan’s “Out of scope”, stop policies and progress output — Keep the listed stop policies and limit output changes to round labels and the stall hint.
- The plan’s “Out of scope”, graceful-stop availability and command form — Keep the existing behavior when graceful stop is unavailable and preserve the detail continuation command’s target and selectors.

## Deferred

- Other loop callers and operator defaults — The plan assigns create and completeness adoption to later steps and owns shared CLI defaults through `plan_tool/cli/authoring.py:iterate_parent` and `plan_tool/cli/context.py:_resolve_iterative_budget()`. Reconcile keeps its existing policy in `plan_tool/cli/reconcile.py:_iterate_reconcile_loop()`.
- Selector-aware detail continuation — The plan’s “Out of scope” section routes changes to the command form to `BUG_BACKLOG.md`.
