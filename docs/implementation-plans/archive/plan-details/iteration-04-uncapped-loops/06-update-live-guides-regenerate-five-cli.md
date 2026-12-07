> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Document uncapped repair loops and regenerate CLI references

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can tell which repair loops have no default round cap, what makes them stop, and how to bound an unattended run. Use `docs/ITERATION.md` for the shared rules and update the workflow guides where operators choose flags or interpret stop messages. Regenerate the five command references from the parser help delivered by step 5. Add a changelog fragment that explains the user-visible change and the flags available to scripts.

## Table of Contents

- [Summary](#summary) — See what operators can learn from the updated docs.
- [Table of Contents](#table-of-contents) — Find each section of this detail.
- [Why](#why) — See which current instructions conflict with the new defaults.
- [Input](#input) — Check the landed behavior and parser help before writing.
- [Files (creates vs edits)](#files-creates-vs-edits) — Find the guides, generated pages, and changelog fragment.
- [Implementation](#implementation) — Explain the stopping rules and regenerate the reference pages.
- [Tests](#tests) — Verify the prose and check the generated pages for drift.
- [Acceptance criteria](#acceptance-criteria) — Check what an operator can learn and what the build verifies.
- [References](#references) — Find the guides and code that own the rules.
- [Applicable guardrails](#applicable-guardrails) — Keep the work within the documentation scope.

## Why

The `Defaults` and `How the loop terminates` sections of `docs/ITERATION.md` already give the policy a home. They still describe a default cap of three and a stall rule based on whether the count shrinks from the preceding round. `docs/how-to/pipeline/detail.md` also tells operators that step complexity can reduce the cap. Those instructions would give scripts the wrong expectations about how long an improving run can continue and give operators the wrong explanation for why an oscillating count stops.

## Input

- Step 5 supplies the final defaults and help for the five command routes. Read the `iterate_parent` groups in `plan_tool/cli/authoring.py:register()` and `plan_tool/cli/completeness_cmd.py:register()` before regenerating the reference. Use the landed parser and runtime behavior to resolve wording differences with earlier details.
- Step 1 supplies the shared stop rule. Steps 2–4 supply the caller behavior and output. Check the counts at `plan_tool/detail.py:_apply_eligible_ids()`, `plan_tool/create.py:_converge_create_plan()`, and `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()` before explaining a banner or stop reason.
- The generated-reference test verifies that the pages match argparse. Reviewing the live guides against the landed code verifies the operating instructions.

## Files (creates vs edits)

**New files**

- `changelog.d/iteration-uncapped-loops.md` — Record the round-cap change, the default stall protection, and how operators can set an explicit limit.

**Existing files (edits only)**

- `docs/ITERATION.md` — Update `Defaults`, `How the loop terminates`, and `Headless`, including graceful-stop availability and the meaning of the displayed open total.
- `RUNBOOK.md` — Update the create budget, loop termination, and budget-stop recovery guidance.
- `docs/how-to/common-workflows.md` — Update the create flag guidance and point unattended operators to the shared budget instructions from the relevant workflows.
- `docs/how-to/pipeline/detail.md` — Update the scan/apply/rescan explanation and remove the complexity-based cap table or prose.
- `docs/how-to/pipeline/audit.md` — Update the deterministic repair-loop description and retain the conceptual sampling limits.
- `docs/cli/create.md` — Regenerate the create options from argparse.
- `docs/cli/detail.md` — Regenerate the detail options and iteration help from argparse.
- `docs/cli/completeness-audit.md` — Regenerate the repair-loop options from argparse and check the sampling options.
- `docs/cli/split.md` — Regenerate the inherited iteration options from argparse.
- `docs/cli/merge.md` — Regenerate the inherited iteration options from argparse.

## Implementation

**Foundational logic — explain what bounds an enabled repair loop when the operator omits a round cap.**

- **Name the affected routes and their defaults.** In `docs/ITERATION.md`, cover create, `detail --iterate`, `completeness-audit --iterate`, split, and merge where their repair loops are enabled. State that omitting `--max-iterations` leaves the round cap absent and that a positive value sets an explicit cap. In `docs/how-to/pipeline/detail.md`, explain that the same supplied cap applies per step at every complexity, including an explicit cap of three.
- **Explain what resets the stall streak.** Using `plan_tool/convergence.py:record_iteration()` and `should_continue()` as anchors, describe the initial scan as the starting low and each completed repair round as a comparison against the lowest count seen so far. Only a strict new low resets the streak. For example, `3 → 4 → 3` reaches `no_progress` after two repair rounds because neither count beats the initial three. This rule applies whether or not the operator sets an explicit cap.
- **Describe what the guarantee covers.** The default rule bounds the number of completed repair rounds because the tracked count is a nonnegative integer and can reach a strict new low only finitely many times. The rule still applies when graceful stop is unavailable, such as when the request path is tracked or staged or a filesystem error prevents its use. With `--max-stall-rounds 0`, that termination guarantee is gone. Keep the graceful-stop instructions tied to the request path the command actually announces.
- **Explain the banner count.** An open total can include findings outside the set the caller uses for stall tracking, such as deferred detail findings or conceptual audit findings shown with deterministic results. Describe the distinction at the relevant guide sections and verify it against the caller that produces each display.
- **Scope the budgets accurately.** State that the round cap applies per repair loop, and that a completeness tail started by `detail`, `split` or `merge` begins its own cooperative elapsed-time budget; correct `docs/ITERATION.md`'s "shared across the whole command" wording to match, without changing runtime behavior.
- **Give unattended operators a copyable budget choice.** Show how to set a positive repair-round cap with `--max-iterations N` or a cooperative elapsed-time budget with `--time-budget SECONDS`. Explain that the time budget is checked at a round boundary and an in-flight model call can finish after the requested time. Keep `--iteration-budget` described as the debounced no-progress deadline. Point budget-stop recovery in `RUNBOOK.md` to the guidance for the reported stop reason.
- **Keep adjacent limits in their own context.** Preserve the reconcile route restrictions and the existing capped, previous-round policy where the reconcile loop is documented. In `docs/how-to/pipeline/audit.md`, keep the conceptual sampler’s existing `--audit-passes` limit and describe the new rule only for the deterministic repair loop.
- **Use the existing generator.** Run `uv run python -m plan_tool.cli_reference --write` after step 5 lands. `plan_tool/cli_reference.py:render_reference()` reads argparse and `write_reference()` writes the pages. Inspect the diff for the five declared outputs. One way to keep the prose small is to explain the full policy in `docs/ITERATION.md` and link to it from the workflow guides where readers choose a budget. Use the release-note format in `changelog.d/README.md` for the fragment.

## Tests

### Verification (non-code step)

The test-authoring gate applies to `feature` and `refactor` steps. This `non-code` step uses the existing drift suite and a focused documentation review.

1. **Generated reference drift** — Run `uv run pytest tests/cli/test_cli_reference.py -q`. `TestCliReferenceDrift.test_every_generated_file_matches_disk` compares the checked-in pages with argparse output.
2. **Defaults and compatibility sweep** — Search the five guides and five generated pages for `--max-iterations`, `--max-stall-rounds`, `--time-budget`, complexity scaling, and language about counts shrinking. Check each surviving limit against its route, including reconcile and conceptual sampling.
3. **Operator walkthrough** — Follow the headless instructions with a positive round cap and with a time budget. Read the `3 → 4 → 3` example, then check that the prose also explains `--max-stall-rounds 0`, unavailable graceful stop, and why the displayed total can differ from the stall count.
4. **Artifact review** — Check the guide links, confirm the generated diff is limited to the five declared pages, and check the fragment against `changelog.d/README.md`.

## Acceptance criteria

- The live guides identify the five affected routes, explain the absent default cap, and state that detail complexity does not scale an explicit cap.
- The termination guide explains the two-round lowest-count rule, why it still bounds repair rounds when graceful stop is unavailable, and why `--max-stall-rounds 0` removes that guarantee.
- The guides explain that a displayed open total can include findings outside the stall count. An unattended operator can find and use either budget flag and understand when the cooperative time limit takes effect.
- Reconcile and conceptual sampling retain their existing documented limits. The five generated references match argparse and the drift suite passes.
- `changelog.d/iteration-uncapped-loops.md` records the user-visible change and how to opt into a budget.

## References

- [Iteration guide](../../../ITERATION.md) — Read `Defaults`, `How the loop terminates`, and `Headless` for the shared operator guidance.
- [Convergence policy](../../../../plan_tool/convergence.py) — Read `record_iteration()`, `should_continue()`, and `loop_resume_command()` for progress, termination, and retry guidance.
- [Authoring parser](../../../../plan_tool/cli/authoring.py) — Read the `iterate_parent` group in `register()` for create, detail, split, and merge help.
- [Completeness parser](../../../../plan_tool/cli/completeness_cmd.py) — Read the `iterate_parent` group in `register()` for audit repair help.

## Applicable guardrails

- **Scope guardrails, model calls and termination** — Verify the guides and generated output with local checks. Describe the termination guarantee at completed repair boundaries under the settings the plan names.
- **Audit guardrails, replacement limit** — Use the existing budget flags in operator guidance.
- **Out of scope, stopping policies and output** — Ground the prose in the landed stop behavior and preserve the documented boundaries for the adjacent routes.
- **Out of scope, unavailable graceful stop and retry commands** — Document the behavior the operator sees and use the landed hints as the source for any recovery instructions.
