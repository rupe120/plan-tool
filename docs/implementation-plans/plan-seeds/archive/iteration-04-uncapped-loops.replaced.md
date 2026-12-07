> **Replaced**: this file has been superseded by `docs/implementation-plans/2-iteration-04-uncapped-loops.md`.
> Preserved here for history; do not edit.

# Uncapped loops

## Outcome

An `--iterate` loop runs until it converges, stops progressing or is asked to
stop, instead of a fixed round count ending it.

## Problem statement

`convergence.py:should_continue` ends a loop after `DEFAULT_MAX_ITERATIONS` (3)
rounds, and `detail.py:_scaled_detail_budget_for_step` lowers that to 1 or 2 for
simpler steps.

## Overview

The default cap goes, and a stricter stall rule guarantees the loop ends.

This is part 4 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It needs 03, so no uncapped loop lacks a graceful stop.

## Architecture

Settled by the owner: no default round cap, no pause or prompt.

- `--max-iterations N` stays as an opt-in limit with today's reason and hint.
  Per-complexity scaling is removed.
- The stall stop counts rounds without a **new lowest** open count. Default 2,
  reason `no_progress`.
- `create`, `detail --iterate`, `completeness-audit --iterate`, `split` and
  `merge` follow these rules. No loop is left uncapped under the old rule.
- `--max-stall-rounds 0` removes the guarantee, so the `no_progress` resume hint
  pairs it with an explicit cap.
- The reconcile loop is untouched.

## In scope

The stop decision, those loops, progress labels, and every help string, hint and
live doc that states the old default or scaling.

## Out of scope

- `--audit-passes`; the marginal, no-blocking-findings, deadline and time-budget
  stops.
- Per-round trend output.

## Allowed behavior changes

Loops may run more rounds and spend more model calls; the stall rule changes.

## Allowed reorganization

None.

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

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `docs/ITERATION.md`.
- `plan_tool/convergence.py`: `should_continue`, `record_iteration`,
  `loop_resume_command`.
- `plan_tool/cli/authoring.py`: `iterate_parent`.
