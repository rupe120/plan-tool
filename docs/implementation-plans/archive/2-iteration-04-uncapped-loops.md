> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Iteration 04 Uncapped Loops
intent: An `--iterate` loop runs until it converges, stops progressing or is asked
  to stop, instead of a fixed round count ending it.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/iteration-04-uncapped-loops.md
steps:
- id: 1
  intent: Give the selected loops a finite stall rule without imposing a default round
    limit.
  files:
  - plan_tool/convergence.py
  - tests/test_convergence.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/iteration-04-uncapped-loops/01-opt-uncapped-budget-existing.md
  status: done
  description: Add an opt-in uncapped budget to the existing convergence owner. The
    smallest end-to-end proof is an existing detail --iterate run with stubbed backend
    responses that improves through a fourth repair round, then stops after two rounds
    without a new lowest open count. Part 03 is a prerequisite, and its graceful-stop
    handling is present for the named routes. The current policy cannot express an
    absent cap or remember the lowest count, so extend its existing in-memory state
    and keep the capped, previous-round policy for reconcile. Count from the initial
    scan without charging it as a stall. With the default stall setting, every reset
    requires a strictly lower nonnegative count, so even oscillating counts eventually
    stop. Stop guidance consults the round cap only for the max_iterations reason,
    so an uncapped budget still produces its stall, deadline, time-budget and graceful-stop
    hints. Preserve explicit positive caps, their stop reason and larger-cap hint,
    and the existing precedence of other stops. Pair --max-stall-rounds 0 in the no_progress
    hint with a positive explicit cap. Add unmarked unit tests for improving, flat,
    and oscillating counts, explicit caps, both hint forms, disabled stall detection,
    and legacy reconcile behavior. Keep graceful-stop marker deletion limited to an
    honored request. This needs no new dependency, persisted state, prompt, or model
    call.
- id: 2
  intent: Let detail and its split and merge callers use the requested budget without
    a hidden complexity cap.
  files:
  - plan_tool/detail.py
  - plan_tool/convergence.py
  - tests/test_detail.py
  - tests/test_convergence.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies the uncapped budget and bounded stall hint.
  detail: docs/implementation-plans/plan-details/iteration-04-uncapped-loops/02-use-supplied-budget-directly-detail.md
  status: done
  description: Use the supplied budget directly in the detail-quality loop and remove
    _scaled_detail_budget_for_step. Show the round number when uncapped and retain
    capped and final-scan labels when a limit is supplied. Use the bounded no_progress
    hint on the existing detail continuation path, with its current command form,
    and say that --force replaces and reauthors the current body. Preserve detail
    writes, forced replacement, archive and orphan cleanup, apply rollback, cache
    refresh, and split and merge migration and archival behavior. Replace the tests
    for complexity scaling in `tests/test_detail.py` and `tests/test_convergence.py`
    (the hinted-cap-survives-scaling case) with a check that an explicit cap of 3
    applies even to a low-complexity step, keeping the larger-cap hint check; update
    the scaling rationale in `larger_max_iterations`'s docstring. Use the existing
    class-marked integration seam with a stubbed backend to prove that the loop can
    pass round three, stops on an oscillation, and still honors a graceful stop at
    a round boundary.
- id: 3
  intent: Let create keep repairing a published plan while the number of open findings
    reaches new lows.
  files:
  - plan_tool/create.py
  - tests/test_create.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies the new stop policy and the flags for a bounded continuation.
  detail: docs/implementation-plans/plan-details/iteration-04-uncapped-loops/03-carry-supplied-budget-through-create.md
  status: done
  description: Carry the supplied budget through create's existing post-publication
    repair loop and handle no_progress in its stop guidance. Reuse the existing published-plan
    selection checks for the graceful-stop continuation only, giving the existing
    manual guidance (saved plan, checkout and pending audit) when selection cannot
    be verified; the loop-ending hints print their current command without that check.
    Preserve the explicit max_iterations reason and hint; the loop-ending hints keep
    their current `plan-tool create <slug>` base command. Keep plan rewrites, collision
    archival, checkpoint and manifest writes, protected-evidence restoration, and
    stop-request consumption on their current paths. Use stubbed backend integration
    coverage for improving beyond round three and stopping on a stall without another
    repair call.
- id: 4
  intent: Let completeness-audit continue repairing deterministic findings while preserving
    its saved audit result.
  files:
  - plan_tool/cli/completeness_phases.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies the new stop policy and bounded resume command.
  detail: docs/implementation-plans/plan-details/iteration-04-uncapped-loops/04-update-completeness-repair-loop-show.md
  status: done
  description: Update the completeness repair loop to show an iteration number without
    a denominator when uncapped and to explain the lowest-count stall and bounded
    resume command. Keep conceptual sampling and --audit-passes, final disposition
    and exit behavior, deterministic apply writes, checkpoint and report replacement,
    and commit and stop cleanup on their current paths. Use the existing class-marked
    completeness integration tests with stubbed backend calls to confirm the loop
    can pass round three, stops at the stall boundary before another apply, and saves
    the expected result.
- id: 5
  intent: Make uncapped iteration the default on every selected route once its loop
    can handle it safely.
  files:
  - plan_tool/cli/context.py
  - plan_tool/cli/authoring.py
  - plan_tool/cli/completeness_cmd.py
  - tests/cli/test_context_helpers.py
  - tests/cli/test_authoring_cmds.py
  - tests/cli/test_completeness_cmd.py
  - tests/test_cli.py
  complexity: high
  change_type: feature
  depends_on:
  - 2
  - 3
  - 4
  detail: docs/implementation-plans/plan-details/iteration-04-uncapped-loops/05-make-new-budget-default-create-detail.md
  status: done
  description: Make the new budget the default for create, detail --iterate, completeness-audit
    --iterate, split, and merge at their existing CLI budget boundaries. Update both
    argument parent groups to explain the optional cap and the lowest-count stall
    rule, and remove detail's scaling claim. Scope budget selection so run and detail
    reconcile retain their current defaults and stop behavior. Split and merge already
    forward the budget to detail and pass their arguments to the completeness tail,
    so verify both handoffs without changing the structural operations. Preserve create's
    temporary normalized-seed cleanup and split and merge publication, detail migration,
    rollback, archival, and stop-request cleanup. Test omitted and explicit caps,
    rejection of --max-iterations 0, older hand-built namespaces, and the structural
    handoffs. Use unmarked tests for argument and budget handling and class-marked
    integration tests for command wiring.
- id: 6
  intent: Give operators accurate defaults and a clear way to bound unattended runs.
  files:
  - docs/ITERATION.md
  - RUNBOOK.md
  - docs/how-to/common-workflows.md
  - docs/how-to/pipeline/detail.md
  - docs/how-to/pipeline/audit.md
  - docs/cli/create.md
  - docs/cli/detail.md
  - docs/cli/completeness-audit.md
  - docs/cli/split.md
  - docs/cli/merge.md
  creates:
  - changelog.d/iteration-uncapped-loops.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 5
  depends_on_notes:
    5: Provides the final parser defaults and help text used to regenerate the reference
      pages.
  detail: docs/implementation-plans/plan-details/iteration-04-uncapped-loops/06-update-live-guides-regenerate-five-cli.md
  status: done
  description: Update the live guides and regenerate the five CLI reference pages
    from argparse. Explain the absent default cap, no complexity scaling, the two-round
    lowest-count stall rule, and the loss of that guarantee with --max-stall-rounds
    0. Tell unattended operators how to set --max-iterations or --time-budget, and
    that the round cap applies per repair loop while a completeness tail started by
    detail, split or merge begins its own elapsed-time budget. Say that graceful stop
    can be unavailable and the stall rule still bounds the run, and that the open
    total a banner shows can include findings outside the stall count. Keep reconcile
    and conceptual sampling documented under their existing limits. Add a changelog
    fragment and run the generated-reference drift check.
---
# Iteration 04 Uncapped Loops

## Overview

The default cap goes, and a stricter stall rule guarantees the loop ends.

This is part 4 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It needs 03: each loop accepts Part 03's stop request where that part enables it and warns where it cannot. The stall rule, not the stop request, guarantees an uncapped loop ends.

## Problem statement

`convergence.py:should_continue` ends a loop after `DEFAULT_MAX_ITERATIONS` (3)
rounds, and `detail.py:_scaled_detail_budget_for_step` lowers that to 1 or 2 for
simpler steps.

## Architecture

Settled by the owner: no default round cap, no pause or prompt.

- `--max-iterations N` stays as an opt-in limit with today's reason and hint.
  Per-complexity scaling is removed.
- The stall stop counts rounds without a **new lowest** open count. Default 2, reason `no_progress`. Each loop keeps the count it already uses for convergence and compares it with its own lowest; the open total a stop banner shows can include findings outside that count (deferred or conceptual ones), and the docs say so.
- `create`, `detail --iterate`, `completeness-audit --iterate`, `split` and
  `merge` follow these rules. No loop is left uncapped under the old rule.
- `--max-stall-rounds 0` removes the guarantee, so the `no_progress` resume hint
  pairs it with an explicit cap.
- Where graceful stop is unavailable (a tracked or staged request path, a filesystem error) the loop still runs uncapped under the stall rule; Part 03's warning is the notice, and no new refusal or prompt is added. An operator who also sets `--max-stall-rounds 0` relies on an explicit cap or time budget.
- Create's loop-ending hints keep their current base command, `plan-tool create <slug>`, and change only the stop flag; its graceful-stop continuation keeps its separate audit command.
- The reconcile loop is untouched.

## Scope guardrails

- No model call is added.
- With the default stall setting, an uncapped loop terminates for any sequence of
  finding counts.

## Audit guardrails

Do not ask for a new limit to replace the cap.

## Expected placement

`plan_tool/convergence.py`, `create.py`, `detail.py`,
`cli/completeness_phases.py`, `cli/authoring.py`, `cli/context.py`,
`docs/ITERATION.md`.

## References

- `docs/ITERATION.md`.
- `plan_tool/convergence.py`: `should_continue`, `record_iteration`,
  `loop_resume_command`.
- `plan_tool/cli/authoring.py`: `iterate_parent`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- `--audit-passes`; the marginal, no-blocking-findings, deadline and time-budget
  stops.
- Per-round trend output.
- Refusing or prompting an uncapped run because graceful stop is unavailable (owner decision: no pause or prompt).
- Changing the command a loop-ending hint prints: create's hint reruns authoring (which can offer to archive the published plan) and detail's omits the selector flags. Both are today's behavior and are filed in `BUG_BACKLOG.md`; this plan changes only the stop flag in them. The saved report's retry advice (`--max-iterations N` without the stall override) is the same kind of hint and is filed with them.

## Risks

- Unattended runs can spend many calls; the docs tell them to set
  `--max-iterations` or `--time-budget`.
- The stricter rule can end a slow loop that would have converged.

## Testing

A loop that keeps improving passes three rounds, an oscillating one still ends,
and an explicit cap behaves as today.

## Acceptance criteria

- With no `--max-iterations`, none of the listed loops stops because of a round
  count.
- Help and live docs state the new behavior.
- A `changelog.d` fragment names the change.

## Deferred

- Per-round trend output inside loops.
