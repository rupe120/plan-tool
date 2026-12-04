> **Replaced**: this file has been superseded by `docs/implementation-plans/2-iteration-03-graceful-stop.md`.
> Preserved here for history; do not edit.

# Graceful stop

## Outcome

The operator or a headless caller can end a running `--iterate` loop cleanly,
keeping its edits.

## Problem statement

A loop ends only on its own stop rules or a signal. Ctrl-C also reaches the
running model call, so it is not a clean way out.

## Overview

Creating a stop-request file ends the command at the next round boundary.

This is part 3 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It depends on nothing; 04 depends on it.

## Architecture

Settled by the owner: a graceful stop is available at any time and works
headless.

- The request is `.plan-tool/stop/<plan-slug>`, a path a caller can compute; the
  command also prints it.
- It is honored at the next round boundary: the round in progress finishes, edits
  are kept, the summary and resume command print. Reason `stop_requested`; exit
  codes follow `time_budget_exceeded`.
- It ends the whole command, including remaining `detail` steps and follow-on
  audits.
- A request made at any time after the path is printed is honored. One left over
  from an earlier command is not.
- A request is consumed when honored, and never blocks or enters a commit.
- Applies to `create`, `detail --iterate`, `completeness-audit --iterate`,
  `split` and `merge`.

## In scope

The stop decision, those loops, commit handling of the request and
`docs/ITERATION.md`.

## Out of scope

- Round caps and other stop rules (`iteration-04`).
- Signal handling, a new subcommand, interrupting a model call.
- The reconcile loop.

## Allowed behavior changes

A new stop reason, one printed line and the request file.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- No command waits for input, and nothing needs a terminal.
- Only the request file for the command's own plan is ever deleted.

## Audit guardrails

Do not ask for interrupting a model call in progress.

## Expected placement

`plan_tool/convergence.py`, `create.py`, `detail.py`,
`cli/completeness_phases.py`, `cli/commit_footprint.py`, `docs/ITERATION.md`.

## Risks

- A round can take many minutes, so the stop is not immediate.

## Testing

A headless caller stops each listed command between rounds and between steps,
keeps the edits, and no commit refuses on or includes the request.

## Acceptance criteria

- A request ends each listed command cleanly, without a signal or prompt.
- A `changelog.d` fragment names the change.

## Deferred

- A graceful first Ctrl-C.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `plan_tool/convergence.py`: `should_continue`.
- `plan_tool/cli/commit_footprint.py`: what `--commit` includes.
- `docs/ITERATION.md`.
