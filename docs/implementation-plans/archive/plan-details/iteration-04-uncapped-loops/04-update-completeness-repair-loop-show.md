> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Show uncapped completeness rounds and explain stalls

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Completeness audit shows `iteration N` when the repair loop is uncapped and can complete a fourth round while findings keep falling. When the loop stalls, it explains that the open count has failed to reach a new low and prints a bounded retry command. Update `plan_tool/cli/completeness_phases.py` to use step 1’s shared policy at the existing round boundary and carry the outcome through normal report finalization. Verify the round boundary and saved result with stubbed backend calls in `tests/cli/test_completeness_cmd.py`.

## Table of Contents

- [Summary](#summary) — See what changes for completeness audit operators.
- [Table of Contents](#table-of-contents) — Find each section of this detail.
- [Why](#why) — See where the current output assumes a cap.
- [Input](#input) — Identify the supplied budget and the findings that count toward progress.
- [Files (creates vs edits)](#files-creates-vs-edits) — Find the two files this step edits.
- [Implementation](#implementation) — Update round and stall output at the existing loop boundary.
- [Tests](#tests) — Verify repair rounds, the stall boundary, and the saved result.
- [Acceptance criteria](#acceptance-criteria) — Check the observable outcomes.
- [References](#references) — Find the shared policy and report lifecycle.
- [Applicable guardrails](#applicable-guardrails) — Apply the plan’s limits to the repair loop.
- [Deferred](#deferred) — Find the related work owned by other steps.

## Why

`plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()` assumes a numeric cap in both its opening banner and its per-round heading. Its `no_progress` hint describes a count that stopped shrinking, which misses the case where a round shrinks the count back to an earlier low. The output needs to describe the supplied budget and explain why the loop stops even after that kind of improvement.

## Input

- Step 1 supplies the optional cap, lowest-count stall policy, and bounded stall retry through `plan_tool/convergence.py:IterativeBudget`, `should_continue()`, `record_iteration()`, and `loop_resume_command()`.
- The local `_open_findings_now()` in `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()` supplies the distinct IDs used for progress. Its set includes deterministic well-formedness and self-consistency findings, including findings that triage can defer. Conceptual recommendations travel separately to the report.
- The integration cases control finding counts and backend responses so they can verify when the loop starts another apply and what finalization saves.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/cli/completeness_phases.py` — Render the supplied cap in the opening banner and round heading, and update the `no_progress` guidance.
- `tests/cli/test_completeness_cmd.py` — Extend the class-marked integration coverage for uncapped rounds, bounded stall guidance, and the retained audit result.

## Implementation

**Foundational logic — stop before the next apply when the shared policy reports that completed rounds have failed to reach a new lowest open count.**

- **Use the supplied budget.** `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()` already passes it to `ConvergenceState`, seeds the initial distinct IDs, and calls `record_iteration()` after the post-apply rescan. Keep those boundaries and use `should_continue()` before triage or another apply. This is enough to adopt step 1’s policy without a caller-local counter or fallback cap.
- **Show a denominator only for a capped run.** The opening banner must describe an absent cap without rendering `None` as a limit or implying a total-time cap. A numbered repair heading must show `iteration N` when uncapped and retain `iteration N/M` when capped. Keep the existing counts and completed-round message.
- **Explain the stall using the tracked count.** In the existing `no_progress` branch, say that consecutive completed rounds failed to reach a new lowest open count. Use `plan_tool/convergence.py:loop_resume_command()` with the existing `plan-tool completeness-audit <name>` base and `--iterate`. The command must pair `--max-stall-rounds 0` with a positive `--max-iterations` value. Keep the manual-review guidance and the existing hints for other stop reasons.
- **Finish through the ordinary result path.** Keep deterministic triage, `apply_finding`, and post-apply checks at their current points. Preserve `plan_tool/cli/completeness_phases.py:write_pre_apply_audit_checkpoint()` and the final report replacement through `_persist_and_present_report()`. The stall must reach `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` through `_IterateOutcome`, so the completed rounds and retained findings follow the existing disposition, exit, commit, and stop-cleanup rules. Keep conceptual sampling and `--audit-passes` on their existing paths.

## Tests

### Tests for this step

Extend `tests/cli/test_completeness_cmd.py:TestIterateApplyTelemetryForwarding` for direct loop coverage and `tests/cli/test_completeness_cmd.py:TestRunGradeAuditPersistence` for saved-result coverage. For the uncapped case, pass step 1’s budget through the existing resolver seam so the test can run before step 5 changes the CLI default. Stub the conceptual and apply calls while exercising the real continuation decision and final report writer.

- `test_uncapped_repairs_reach_round_four_and_save_the_stall_result` — Drive the tracked count through `7 → 6 → 5 → 4 → 3 → 4 → 3` with fresh apply-eligible IDs and blocking findings still open. Assert denominator-free round output, six completed rounds, `no_progress` before any seventh-round apply, and a retry command with `--iterate`, disabled stall detection, and a positive cap. Verify that the selected `--audit-passes` reaches the sampler on its existing path, conceptual findings stay out of apply calls, and the final Markdown report and loaded sidecar reflect the completed rounds, stop reason, applied and open findings, and retained conceptual result without a pre-apply checkpoint marker. Check the ordinary exit and the existing `--fail-on-findings` exit against the final blocking result.
- `test_explicit_cap_keeps_the_round_denominator_and_larger_cap_hint` — Supply a positive cap and an improving finding sequence that leaves blocking work open at the cap. Assert capped headings, `max_iterations`, the existing larger-cap hint, and no apply beyond the cap.

Both cases must be green before the step is finished. Run the affected integration suite with `uv run pytest tests/cli/test_completeness_cmd.py -m integration -q`, including `tests/cli/test_completeness_cmd.py:TestGracefulCompletenessStop` for the existing report, commit, and stop-request cleanup behavior.

## Acceptance criteria

- An uncapped improving run completes a fourth repair round and shows `iteration 4` without a denominator. Its opening banner shows no numeric round limit.
- Returning to an earlier low counts toward the stall streak. At the configured boundary, the loop reports `no_progress` before another apply and prints a bounded completeness retry.
- A positive cap retains capped round labels, the `max_iterations` stop, and its larger-cap hint.
- The stalled run saves its final report and sidecar through the existing checkpoint replacement path. The saved result preserves completed repairs and open findings, and the command uses the existing final disposition and exit rules.

## References

- [docs/ITERATION.md — How the loop terminates](docs/ITERATION.md#how-the-loop-terminates) — Review the existing operator-facing stop reasons.
- [`plan_tool/convergence.py`](plan_tool/convergence.py) — Find the policy in `should_continue()` and `record_iteration()`, and the retry text in `loop_resume_command()`.
- [`docs/how-to/pipeline/audit.md`](docs/how-to/pipeline/audit.md) — Review how completeness findings and saved results are interpreted.

## Applicable guardrails

- **The plan’s “Scope guardrails,” model calls and termination.** Use the shared deterministic continuation decision at the round boundary. Keep conceptual evidence on its existing sampling path.
- **The plan’s “Audit guardrails,” replacement limits.** Keep the round cap optional and use the supplied stall policy to bound the default run.
- **The plan’s “Out of scope,” stop policies and operator output.** Limit the presentation change to the cap and stall messages. Preserve the other stop decisions and the existing graceful-stop availability behavior.

## Deferred

- CLI default selection and help text — Step 5 owns `plan_tool/cli/context.py:_resolve_iterative_budget()` and `plan_tool/cli/authoring.py:iterate_parent`.
- Other loop callers — Steps 2 and 3 own the corresponding detail and create changes in `plan_tool/detail.py:_converge_run_grade_step_detail()` and `plan_tool/create.py:_converge_create_plan()`. `plan_tool/cli/reconcile.py:_iterate_reconcile_loop()` retains its existing policy under the plan’s architecture boundary.
- Operator documentation — The later documentation step owns the defaults and examples in `docs/ITERATION.md`.
