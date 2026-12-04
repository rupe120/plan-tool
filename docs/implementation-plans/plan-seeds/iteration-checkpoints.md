# Iteration checkpoints

## Outcome

Reaching the round cap in an `--iterate` loop pauses the loop with a summary of
its rounds and a convergence outlook, and the operator decides whether it
continues, instead of the cap ending the loop.

## Problem statement

`convergence.py:should_continue` returns `max_iterations` once a loop has run
`DEFAULT_MAX_ITERATIONS` (3) rounds with findings open. `detail` lowers that to
1 or 2 for low- and medium-complexity steps
(`detail.py:_scaled_detail_budget_for_step`). The loop then ends with a resume
command that starts a new loop with a larger cap. The operator gets no account of
how the rounds went, so cannot tell a loop that was about to converge from one
that was not going to.

## Overview

The round cap becomes a checkpoint interval for the three loops that use it:
`create`, `detail --iterate` and `completeness-audit --iterate`. At each
checkpoint the tool prints a summary computed from the rounds so far. With a
terminal it asks whether to continue. Without one it stops as it does today, with
the same resume command.

## Architecture

Settled by the owner on 2026-12-03:

- With a terminal, ask; without one, stop cleanly with a resume command.
- Only the round cap becomes a checkpoint, including `detail`'s per-complexity
  values.
- The outlook is computed from data the loop holds. No model call.

Design decisions:

- **Interval.** `--max-iterations N` keeps its name, default and `detail`
  scaling, and means "rounds between checkpoints". Continuing grants one more
  interval.
- **Precedence.** A checkpoint happens only when the loop would otherwise run
  another round. Every other stop (converged, no blocking findings, marginal, no
  progress, deadline, time budget) is decided first, reports its own reason and
  stays a hard stop. This is what bounds a continued loop.
- **When it can ask.** Only when stdin and stderr are terminals, `-y` is not set,
  and a single thread owns the console. Every other run stops. `-y` never
  continues a loop, so an unattended run stays bounded.
- **Prompt.** The default answer is stop. End of input is stop. Time spent
  waiting does not count toward the no-progress deadline; it does count toward
  `--time-budget`.
- **Stopping** at a checkpoint, by answer or because it cannot ask, ends the loop
  exactly as the cap does today: reason `max_iterations`, same hints, same exit
  code.
- **Summary.** For the current invocation only: each round's open findings by
  severity where the finding carries one; counts resolved, new and carried over
  between rounds; and one outlook line naming the open count as shrinking, flat
  or growing, from a fixed rule. It is advice: nothing reads it to decide
  anything.
- **One owner.** The three loops share one checkpoint decision and one summary
  renderer.

## In scope

The shared stop decision and per-round bookkeeping in `convergence.py`; the three
loop call sites; the help text and iteration documentation that describe the cap.

## Out of scope

- `--audit-passes` and any other limit inside a single audit.
- The marginal, no-progress, no-blocking-findings, deadline and time-budget
  stops.
- Session limits written for assistants in `integrations/shared/DIRECTIVES.md`,
  including the reconcile sweep stop rule.
- The reconcile loop in `cli/reconcile.py`; no documented command accepts
  `--iterate` for it.
- A model-written review, history across invocations, a new saved artifact or a
  new flag.

## Allowed behavior changes

- A terminal run asks at the cap and can continue.
- A run at the cap prints the summary.
- When another stop condition holds at the same round as the cap, that condition's
  reason is reported instead of `max_iterations`, with whatever exit code it
  already produces.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- A run without a terminal, or with `-y`, never runs more rounds than it does
  today.
- No exit code, `--fail-on-findings` or `--json` rule changes, apart from the
  reported reason named under Allowed behavior changes.
- The summary and outlook gate nothing.

## Audit guardrails

- Do not ask for a judgment of the outlook's accuracy or a predictive model.
- Do not ask for another limit to become a checkpoint.

## Expected placement

The decision and the summary data in `plan_tool/convergence.py`; prompting at the
CLI-facing loop sites in `create.py`, `detail.py` and
`cli/completeness_phases.py`; documentation in `docs/ITERATION.md`.

## Risks

- A prompt in a run an agent or CI drives would hang it. The terminal test and
  the `-y` rule guard this.
- Reordering the stop checks changes which reason is reported at the cap.
- `detail`'s interval of 1 for low-complexity steps can ask once per step in a
  batch.

## Testing

With stubbed invokers and an injected input function: each of the three loops
asks at the cap, continues one interval on yes, and stops on no or end of input;
without a terminal, or with `-y`, it never asks and its rounds, reason and exit
code match today's; a stop condition that coincides with the cap wins; waiting at
the prompt does not trip the no-progress deadline; the summary's counts match the
rounds that ran.

## Acceptance criteria

- At the cap, a terminal run prints the summary and continues only on an explicit
  yes.
- A run that cannot ask runs no more rounds than today and prints the summary and
  resume command.
- `docs/ITERATION.md` and the `--max-iterations` help describe a checkpoint
  interval, and a `changelog.d` fragment names the change.

## Deferred

- An outlook that reads earlier invocations' rounds.
- A model-written review at a checkpoint.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `docs/ITERATION.md`: flags, defaults and how a loop terminates.
- `plan_tool/convergence.py`: `IterativeBudget`, `ConvergenceState`,
  `should_continue`, `loop_resume_command`.
- `plan_tool/create.py`, `plan_tool/detail.py`,
  `plan_tool/cli/completeness_phases.py`: the three `should_continue` call sites.
- `plan_tool/cli/context.py`: `--max-iterations` resolution.
