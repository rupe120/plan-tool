# Uncapped iteration

## Outcome

An `--iterate` loop runs until it converges, stops progressing, or the operator
asks it to stop, instead of a fixed round count ending the work.

## Problem statement

`convergence.py:should_continue` ends an `--iterate` loop after
`DEFAULT_MAX_ITERATIONS` (3) rounds with findings open, and
`detail.py:_scaled_detail_budget_for_step` lowers that to 1 or 2 for low- and
medium-complexity steps.

## Overview

The loops of `create`, `detail --iterate`, `completeness-audit --iterate`,
`split` and `merge` lose their default round cap, print round-by-round movement,
and can be asked to stop cleanly. This is the second of two efforts and builds on
`audit-outlook`.

## Architecture

Settled by the owner on 2026-12-03 and 2026-12-04: no pause or prompt; no default
round cap; a graceful stop is available at any time; works headless.

Design decisions:

- **Cap.** `--max-iterations N` stays as an opt-in limit with today's reason and
  resume hint. `detail`'s per-complexity scaling is removed. `split` and `merge`
  share the `detail` loop and follow the same rules.
- **Termination.** The stall stop counts rounds without a new lowest open count.
  Default 2, reason `no_progress`. No loop is left uncapped under the old rule.
  `--max-stall-rounds 0` removes the guarantee, so the `no_progress` resume hint
  keeps a bound: it pairs stall-off with an explicit cap.
- **Reconcile** keeps its cap and old stall rule.
- **Stop request.** The file `.plan-tool/stop/<plan-slug>` ends the whole command
  at the next round boundary with reason `stop_requested`; the round in progress
  finishes and its edits are kept; exit codes follow `time_budget_exceeded`. A
  leftover request is cleared once, at command entry before any model call, so a
  request made later, including between `detail` steps, is honored. The file is
  ignored runtime state: it never blocks a `--commit` gate and is never committed.
- **Round output.** After each round, movement using `audit-outlook`'s
  computation. `create` and `detail` also print an outlook. `completeness-audit`
  rounds re-check only deterministic findings, so they print counts only and the
  end-of-run outlook stands.

## In scope

The stop decision and bookkeeping, the loop call sites and progress labels, the
stop-request file, and every help string, hint and live doc that states the old
default or scaling.

## Out of scope

- `--audit-passes`, and the marginal, no-blocking-findings, deadline and
  time-budget stops.
- A signal handler, a new subcommand, applying design findings, a model review.

## Allowed behavior changes

Loops may run more rounds and spend more model calls; the stall rule changes; new
output, stop file and stop reason.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- With the default stall setting, an uncapped loop terminates for any sequence of
  finding counts.
- Round output gates nothing.
- No command waits for input, and nothing needs a terminal.

## Audit guardrails

- Do not ask for interrupting a model call in progress.

## Expected placement

`plan_tool/convergence.py`, `create.py`, `detail.py`,
`cli/completeness_phases.py`, `cli/commit_footprint.py`; `docs/ITERATION.md`.

## Risks

- Unattended runs can spend many calls; the docs tell them to set
  `--max-iterations` or `--time-budget`.
- The stricter stall rule can end a slow loop that would have converged.

## Testing

With stubbed invokers and no terminal: each loop passes three rounds while the
lowest count falls; an oscillating count ends with `no_progress`; an explicit cap
stops as today; reconcile is unchanged; a stop request made before the first loop
or between steps is honored; a leftover request is not; a pending request does not
block `--commit`.

## Acceptance criteria

- With no `--max-iterations`, no loop stops because of a round count.
- A stop request ends a running command cleanly.
- Help, `docs/ITERATION.md` and other live docs state the new behavior, and a
  `changelog.d` fragment names it.

## Deferred

- A graceful first Ctrl-C.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `docs/ITERATION.md`.
- `plan_tool/convergence.py`: `should_continue`, `record_iteration`,
  `loop_resume_command`.
- `plan_tool/cli/authoring.py`: `iterate_parent`.
- `plan_tool/cli/commit_footprint.py`: `RUNTIME_STATE_PATTERNS`.
