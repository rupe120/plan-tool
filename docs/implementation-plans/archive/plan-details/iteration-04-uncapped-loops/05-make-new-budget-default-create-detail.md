> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Default selected CLI loops to uncapped iteration

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Create, `detail --iterate`, `completeness-audit --iterate`, split, and merge use an uncapped repair budget unless the operator supplies `--max-iterations N`. Both capped and uncapped runs on these routes count progress against the lowest open-finding count reached so far. Select the policy at the existing budget boundaries in `plan_tool/cli/context.py`, `plan_tool/cli/authoring.py`, and `plan_tool/cli/completeness_cmd.py`. Keep the existing iteration switches and verify that split and merge deliver the selected policy to detail generation and the completeness tail.

## Table of Contents

- [Summary](#summary) — See the new defaults and where they take effect.
- [Table of Contents](#table-of-contents) — Find each section.
- [Why](#why) — See where the CLI still supplies the fixed cap.
- [Input](#input) — Identify the upstream loop contracts and argument values.
- [Files (creates vs edits)](#files-creates-vs-edits) — Find the CLI and test files to update.
- [Implementation](#implementation) — Select the policy and preserve the existing command paths.
- [Tests](#tests) — Verify argument handling and command handoffs.
- [Acceptance criteria](#acceptance-criteria) — Check the budgets, help text, and compatibility.
- [References](#references) — Find the budget rules and parser groups.
- [Applicable guardrails](#applicable-guardrails) — Apply the plan’s limits at the CLI boundary.
- [Deferred](#deferred) — Find the guide and generated reference updates.

## Why

`plan_tool/cli/authoring.py:register()` and `plan_tool/cli/completeness_cmd.py:register()` each give `--max-iterations` a default of three. `plan_tool/cli/context.py:_resolve_iterative_budget()` also supplies three for a namespace without that attribute. The selected loops therefore keep getting a fixed cap after they gain support for uncapped progress. The resolver also serves run, so changing its default for every caller would change run’s budget.

## Input

- Step 2 makes detail honor the supplied budget, step 3 makes create honor it, and step 4 makes completeness use and display it. Use the landed `plan_tool/convergence.py:IterativeBudget` contract from step 1 for the optional cap and lowest-count policy.
- `plan_tool/cli/context.py:_resolve_iterative_budget()` reads iteration enablement, the round cap, the stall threshold, and both time controls. Parsed namespaces and older hand-built namespaces must work. An omitted cap and an explicit positive cap are distinct inputs, including an explicit `3`.
- `plan_tool/cli/authoring.py:_run_completeness_tail()` copies the parent namespace before dispatching the audit. Command tests can capture the budget at the repair-loop boundary with stubbed backend calls. Steps 2–4 cover what each loop does with that budget.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/cli/context.py` — Allow the selected callers to choose the new budget while keeping the existing default for other callers.
- `plan_tool/cli/authoring.py` — Select the policy at the create, detail, split, and merge boundaries and update the authoring `iterate_parent` and detail help.
- `plan_tool/cli/completeness_cmd.py` — Select the policy for the audit and update its `iterate_parent`.
- `tests/cli/test_context_helpers.py` — Cover optional caps, validation, and older namespace defaults.
- `tests/cli/test_authoring_cmds.py` — Cover both structural handoffs and the existing lifecycle behavior.
- `tests/cli/test_completeness_cmd.py` — Verify the resolved budget reaches the completeness repair loop.
- `tests/test_cli.py` — Cover parser help and defaults, create and detail forwarding, and run and reconcile compatibility.

## Implementation

**Foundational logic — select the lowest-count policy independently of whether the operator supplies a round cap.**

- **Scope selection to the existing command boundaries.** One way is to add a keyword-only policy choice to `plan_tool/cli/context.py:_resolve_iterative_budget()` with the current behavior as its default. Select the new policy in `plan_tool/cli/authoring.py:cmd_create()`, `cmd_detail()`, `cmd_split()`, and `cmd_merge()`, and in `plan_tool/cli/completeness_cmd.py:cmd_completeness()`. A global default change would also reach the two resolver calls in `plan_tool/cli/run_cmd.py` and the compatibility wrapper `plan_tool/cli/context.py:_build_run_budget()`. Keep their capped, previous-round behavior.
- **Treat omission as uncapped on the selected routes.** Both parser groups and older namespaces that lack `max_iterations` must support omission. Preserve any explicit positive value verbatim and keep the lowest-count policy with that value. Send explicit zero through the existing validation and error paths. Preserve the other argument defaults, time-budget precedence, and elapsed-time anchor in the resolver.
- **Keep loop participation where it is decided today.** `cmd_create()`, `cmd_split()`, and `cmd_merge()` default to iteration. `cmd_detail()` and `cmd_completeness()` require opt-in. Preserve the detail-only override that disables per-step repair while allowing the existing iterative completeness tail. The early `cmd_detail()` dispatch to `plan_tool/cli/reconcile.py:_cmd_detail_reconcile()` and its `--all` path keep their own budget construction and stop rules.
- **Explain the cap and stall rule in both parser groups.** In each `register()` function, describe `--max-iterations` as an optional positive cap and explain that `--max-stall-rounds` counts consecutive completed rounds without a strict new low, starting from the initial open count. Keep the default of two and the meaning of `--max-stall-rounds 0`. Remove the complexity-scaling claim from detail’s `--iterate` help and retain the one-shot default.
- **Use the two structural handoffs already in place.** `plan_tool/cli/authoring.py:cmd_split()` and `cmd_merge()` pass `budget` to `plan_tool/detail.py:split_step()` and `merge_steps()` for detail authoring. On their existing successful authoring paths, `_structural_authoring_tail()` passes the arguments through `_run_completeness_tail()` to `plan_tool/cli/completeness_cmd.py:cmd_completeness()`, which resolves the same cap and policy for its own loop. This needs neither a new tail argument nor a second budget implementation. Preserve publication, detail migration, rollback, archival, and the stop request’s existing ownership and cleanup. Keep the dry-run, no-detail, and no-completeness branches.
- **Keep create’s seed lifecycle outside budget selection.** Change the budget passed by `plan_tool/cli/authoring.py:cmd_create()` to `plan_tool/create.py:create_plan()` at the existing validation boundary. Preserve temporary normalized-seed cleanup and the published normalized artifact handling in `_archive_normalized_artifact()`.

## Tests

Keep parser and resolver cases unmarked. Use class-level `@pytest.mark.integration` for new or extended command-wiring coverage, with backend calls stubbed. Keep parser-only checks in unmarked classes.

### Tests for this step

- `tests/cli/test_context_helpers.py:test_selected_budget_handles_omitted_and_explicit_caps` — Cover a missing attribute, the parser’s omission value, explicit `3`, a different positive cap, and rejected zero. Assert that both valid cap forms select the lowest-count policy and carry through the stall and time controls.
- `tests/cli/test_context_helpers.py:TestResolveIterativeBudget.test_defaults_when_iterate_absent` — Pin the compatibility default for an older namespace, including the legacy cap and stall policy.
- `tests/test_cli.py:test_selected_iteration_help_and_defaults` — Check both parser groups for the optional cap and new-low rule, detail help for removal of scaling, all five commands for their current iteration defaults, and run for its legacy cap.
- `tests/test_cli.py:TestIterateFlagsCreate.test_iterate_flag_passes_enabled_budget` and `TestIterateFlagsCreate.test_max_iterations_propagates` — Check the default uncapped budget and the explicit cap at `create_plan()`. Retain `TestCrossCuttingIterationCLI.test_max_iterations_zero_rejected_create` to pin the existing error path.
- `tests/test_cli.py:TestIterateFlagsDetail.test_iterate_flag_passes_enabled_budget`, `TestIterateFlagsDetail.test_max_iterations_propagates`, and `TestIterateFlagsDetail.test_detail_only_disables_per_step_budget` — Check the budget at `generate_detail()`, including the detail-only disablement and the existing iterative tail in `TestIterateFlagsDetail.test_detail_only_keeps_iterating_completeness_tail`. Retain `TestCrossCuttingIterationCLI.test_max_iterations_zero_rejected_detail`.
- `tests/cli/test_completeness_cmd.py:test_iterate_passes_selected_budget_to_repair_loop` — Capture the repair-loop budget for omitted and explicit caps. Check that zero returns the existing validation error before repair starts.
- `tests/cli/test_authoring_cmds.py:TestSplitCmd.test_clean_split_authors_and_runs_completeness_tail` and `TestMergeCmd.test_clean_merge_authors_and_runs_completeness_tail` — Exercise each command with an omitted cap and an explicit positive cap. Capture the budget at the structural operation and verify the actual audit handler resolves the forwarded arguments to the equivalent cap and stall policy at the completeness loop boundary.
- `tests/cli/test_authoring_cmds.py:test_structural_stop_chooses_continuation_from_saved_state` and `test_structural_parent_returns_the_started_audits_stop_result` — Rerun existing stop coverage for split and merge, including cleanup and the parent’s handling of the tail’s stop result.
- `tests/cli/test_authoring_cmds.py:test_cmd_create_normalized_archives_source_and_normalized_artifact` — Rerun existing normalized-source archival coverage. Where the upstream create fixture exposes a temporary seed, check that it is gone when the command returns.

Every added or changed test and the affected lifecycle regressions must pass before this step is complete.

## Acceptance criteria

- Each selected repair path receives an absent cap by default and the exact positive cap supplied by the operator. Both forms use the lowest-count stall policy. An older namespace without `max_iterations` gets the selected route’s default.
- `--max-iterations 0` produces the existing validation error before repair or structural mutation on all five routes.
- The two parser groups explain the optional cap and the strict new-low rule. Detail help contains no complexity-scaled cap.
- Split and merge pass the selected cap and stall policy through both handoffs. Existing tests for publication, detail migration, rollback, archival, and stop-request cleanup pass. Create retains its normalized-seed cleanup.
- Run and detail reconcile retain their existing budget defaults and stop behavior. The implementation diff stays within the seven declared files.

## References

- [Iteration guide — Read “Defaults” and “How the loop terminates” for the operator contract.](../../../../ITERATION.md)
- `plan_tool/convergence.py:IterativeBudget`, `record_iteration()`, and `should_continue()` define the policy the CLI selects.
- `plan_tool/cli/authoring.py:register()` and `plan_tool/cli/completeness_cmd.py:register()` own the two `iterate_parent` groups.

## Applicable guardrails

- **Plan “Scope guardrails,” model calls** — Adopt the policy at the existing calls. Keep the caller’s repair and audit entry points.
- **Plan “Scope guardrails,” termination** — Preserve the default stall threshold and use the upstream progress rule with both cap forms.
- **Plan “Audit guardrails,” replacement limits** — Use the existing budget controls as exposed by the selected routes.
- **Plan “Out of scope,” other stops and output** — Keep the existing sampling, deadline, stop handling, trend output, and continuation command selection. This step changes budget selection and the help that describes it.

## Deferred

- Operator guides and generated CLI references — Step 6 updates them from the final parser defaults and help text.
