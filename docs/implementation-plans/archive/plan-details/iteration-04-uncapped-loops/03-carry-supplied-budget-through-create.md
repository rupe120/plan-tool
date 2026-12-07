> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Honor the supplied budget in create’s repair loop

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Create can complete a fourth improving repair round after publishing a plan and stops with `no_progress` when the supplied stall limit is reached. In `plan_tool/create.py`, use the shared convergence policy at the existing round boundary and keep the current `plan-tool create <slug>` base for loop-ending hints. Graceful stop keeps its separate audit continuation and verifies that it selects the published plan. Cover the round boundaries and both forms of guidance with stubbed backend tests in `tests/test_create.py`.

## Table of Contents

- [Summary](#summary) — See what changes for create operators.
- [Table of Contents](#table-of-contents) — Find each section of this detail.
- [Why](#why) — See where the default cap and missing hint affect create.
- [Input](#input) — Identify the supplied budget, finding set, and saved plan identity.
- [Files (creates vs edits)](#files-creates-vs-edits) — Find the two files this step edits.
- [Implementation](#implementation) — Apply the shared policy and preserve the two guidance paths.
- [Tests](#tests) — Verify repair calls, stop reasons, and continuation selection.
- [Acceptance criteria](#acceptance-criteria) — Check the observable results.
- [References](#references) — Find the shared policy and operator guide.
- [Applicable guardrails](#applicable-guardrails) — Apply the plan’s boundaries to create.
- [Deferred](#deferred) — Find the work owned by other steps or the backlog.

## Why

`plan_tool/create.py:_converge_create_plan()` already passes the supplied budget to the shared convergence state, but the current default cap can end the run after three repairs even while the open count keeps falling. The loop prints the stop reason and has command hints for caps and time limits, but it has no command hint for `no_progress`. Create can use step 1’s policy and hint formatter at this existing boundary.

## Input

- Step 1 supplies an optional round cap, the new-low stall policy, and the two flags for a bounded retry after a stall. Use the contract in `plan_tool/convergence.py:IterativeBudget`, `should_continue()`, `record_iteration()`, and `loop_resume_command()`.
- `plan_tool/create.py:_converge_create_plan()` seeds the state with the distinct IDs from `collect_deterministic_findings()` on the published plan. Its completed-round rescans provide the IDs for subsequent progress checks.
- `plan_tool/create.py:_create_stop_continuation()` uses the published path, manifest, repository root, checkout, and slug to check which plan an audit would select.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/create.py` — Keep the supplied budget on the post-publication path and extend the stop guidance.
  - `tests/test_create.py` — Cover uncapped progress, the stall boundary, explicit-cap guidance, and graceful-stop selection.

## Implementation

**Foundational logic — let the supplied convergence budget decide whether create starts another repair round.**

- **Keep create’s current progress input.** Follow `plan_tool/create.py:create_plan()` through `_CreatePlanConvergence.budget` to `ConvergenceState` in `_converge_create_plan()`. Pass the budget through with its cap and stall policy intact. Keep the initial ID set and both existing `record_iteration()` sites, after the rescan on the prose-only path and after the rescan on the reproposal path. The shared policy already owns progress tracking, so the existing handoff is sufficient.
- **Stop at the existing boundary.** Use the result of `should_continue()` before another apply or reproposal begins. Keep the current rewrite and finalization paths through `plan_tool/create.py:_converge_create_plan()`, `_publish_create_plan()`, and `_finalize_create_plan()`, including collision archival, checkpoint and manifest writes, protected-evidence restoration, and stop-request consumption. Treat `no_progress` as an ordinary loop ending so the published plan proceeds through normal finalization.
- **Print the loop-ending command directly.** Add the `no_progress` hint alongside the existing reason-specific hints in `plan_tool/create.py:_converge_create_plan()`. Use `plan_tool/convergence.py:loop_resume_command()` with the `plan-tool create <slug>` base. The stall hint must include `--max-stall-rounds 0` and a positive `--max-iterations` value. An explicit cap still produces `max_iterations` and its larger-cap hint. Run the published-plan selection checks only for graceful-stop guidance.
- **Verify the graceful-stop audit target.** Reuse `plan_tool/create.py:_create_stop_continuation()` after finalization and stop-request consumption. Keep its manifest uniqueness or explicit plans-directory checkout checks, plus the published-path and controlling-checkout comparison. When they pass, keep the selector-qualified `completeness-audit --iterate` command. When verification fails, keep the existing manual guidance naming the saved plan, checkout and pending audit, with no runnable command targeting an unverified plan. The paired budget flags belong to the `no_progress` hint only.

## Tests

Use `tests/test_create.py:TestCreatePlanIterationLoop` and its `_iter_invoker()` and `_stub_apply_result()` seams. Drive `create_plan()` with stubbed backend replies and controlled deterministic findings. Use fresh, apply-eligible IDs for the stall cases so repeated-ID or triage exits cannot stand in for the stall policy. Count repair calls separately from initial authoring calls.

### Tests for this step

- `test_uncapped_create_completes_four_improving_repairs` — Drive the open count from `4` to `0` across four repairs and verify the fourth round reaches the published plan, which still parses.
- `test_uncapped_create_stops_on_stall_before_another_repair_call` — Use two consecutive completed rounds without a new low and fresh IDs. Verify `no_progress`, the bounded `plan-tool create <slug>` hint, a readable published plan, and no subsequent apply or reproposal. Make the audit selection check fail the test if called.
- `test_create_plan_stops_on_max_iterations` — Extend the existing case to assert the explicit cap, `max_iterations`, and the larger-cap `plan-tool create <slug>` hint. Use improving counts with findings still open at the cap so the cap is the deciding condition.
- `test_create_stop_keeps_completed_round_and_takes_precedence_over_natural_stop` — Exercise graceful stop with an uncapped budget and retain assertions that the round is saved, the request is consumed, and the audit command selects the published plan.
- `test_create_stop_with_ambiguous_audit_target_gives_manual_guidance` — Extend the existing ambiguous-selection case to assert the saved plan, checkout and pending audit work without an executable continuation, and that the budget flags are absent from it.

Every added or changed case must pass before the step is done. Run `uv run pytest tests/test_create.py -q` to check the surrounding publication, recovery, and stop-request regressions.

## Acceptance criteria

- An uncapped create run completes four improving repair rounds through the existing post-publication path.
- At the stall boundary, create prints `no_progress` and a `plan-tool create <slug>` hint with both bounded retry flags. It starts no further repair and performs no continuation selection check.
- An explicit cap still produces `max_iterations` and a hint with a larger cap.
- An honored graceful stop leaves a readable published plan and consumes the request through the existing finalization path. Verified selection yields the audit command. Failed verification yields the existing manual guidance.
- The targeted create suite passes.

## References

- [Iteration guide](../../../../../docs/ITERATION.md) — Read the create checkpoint and graceful-stop sections for the operator flow.
- [Shared convergence policy](../../../../../plan_tool/convergence.py) — Find the budget, continuation decision, round recording, and command formatter.

## Applicable guardrails

- **The plan’s “Scope guardrails”, model calls** — Keep the existing repair entry points and use the completed-round scan for the next stop decision.
- **The plan’s “Scope guardrails” and “Audit guardrails”, termination** — Preserve the shared stall guarantee with the default setting and leave cap selection to the supplied budget.
- **The plan’s “Out of scope”, stop behavior and command forms** — Keep the existing stop boundaries, output format, and command bases. Graceful-stop availability leaves create on its existing execution path.

## Deferred

- Default budget selection and argument help — Step 5 owns the public entry points in `plan_tool/cli/authoring.py` and `plan_tool/cli/context.py`.
- Detail and completeness repair loops — Steps 2 and 4 own `plan_tool/detail.py` and `plan_tool/cli/completeness_phases.py`. The reconcile caller in `plan_tool/cli/reconcile.py` keeps its existing policy.
- Changing the create loop-ending command to act on the published plan — The plan’s “Out of scope” section tracks this separately in `BUG_BACKLOG.md`.
