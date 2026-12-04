> **Replaced**: this file has been superseded by `docs/implementation-plans/2-iteration-outlook.md`.
> Preserved here for history; do not edit.

# Uncapped iteration with a convergence outlook

## Outcome

An audit loop runs until it converges, stops progressing, or the operator asks it
to stop, and the operator sees how the findings are moving after every round and
every audit run, instead of a fixed round count ending the work.

## Problem statement

`convergence.py:should_continue` ends an `--iterate` loop after
`DEFAULT_MAX_ITERATIONS` (3) rounds with findings open, and
`detail.py:_scaled_detail_budget_for_step` lowers that to 1 or 2 for low- and
medium-complexity steps.

Real convergence work goes well past three. In this repository's saved
`completeness-audit` reports (measured 2026-12-04, approximate: reports within 90
seconds counted as one run), 47 of 103 plans ran the bare-plan audit more than
three times and 45 of 93 ran the detail-grounded audit more than three times. The
operator judges the trend by reading reports, because no command states it.
`plan-tool convergence` reports `converging` for any series of three or more runs
(`convergence_diagnosis.py:_series_verdict`), so it cannot serve as that
statement.

## Overview

The three loops (`create`, `detail --iterate`, `completeness-audit --iterate`)
lose their default round cap. Each prints round-by-round movement and an outlook.
Every `completeness-audit` run also ends with an outlook over the plan's saved
reports, so it covers separate invocations. A running loop can be asked to stop
cleanly. Nothing pauses or prompts.

## Architecture

Settled by the owner on 2026-12-03 and 2026-12-04:

- No pause and no prompt in any of these commands.
- No default round cap. The loop runs until it converges or the tool or the
  operator stops it.
- The outlook is computed from findings the tool already holds. No model call.
- The operator can stop a loop gracefully at any time.
- Every behavior here works headless: no terminal, closed stdin, driven by an
  agent or CI job.

Design decisions:

- **Round cap.** `--max-iterations N` stays as an opt-in limit with today's stop
  reason and resume hint. Unset means no cap. `detail`'s per-complexity scaling
  is removed.
- **Termination.** The stall stop counts rounds without a **new lowest**
  open-finding count, in place of rounds without a drop from the previous round.
  It keeps its default of 2 and the reason `no_progress`. A count that
  oscillates therefore ends the loop, and an uncapped loop always terminates.
  `--max-stall-rounds 0` turns the stop off and with it that guarantee. The other
  stops are unchanged.
- **Graceful stop.** The request is a file at
  `.plan-tool/stop/<plan-slug>`, a fixed path a caller can compute without
  reading output; the loop also prints it when it starts. Creating the file ends the loop at the
  next round boundary, the seam `--time-budget` uses: the round in progress
  finishes, its edits are kept, the summary prints, and the resume command is
  shown. The stop reason is `stop_requested`, and exit codes follow the
  `time_budget_exceeded` stop. The loop deletes a leftover request when it starts
  and the one it honors. A request ends the whole command, including remaining
  `detail` steps. Ctrl-C keeps its current behavior.
- **Movement.** For each round or saved run: open findings by severity where the
  finding carries one, and counts of new, recurring and resolved findings.
  Matching reuses the existing finding identity in `convergence_diagnosis.py`.
- **Outlook.** One of these values, first match wins:

  | Value | When | What the operator does next |
  | --- | --- | --- |
  | `converged` | The latest result meets the shipped clean or confirmed-low-yield condition | Stop |
  | `recurring` | A blocking finding is present in each of the last three results | Look at that finding before another round |
  | `too-early` | Fewer than three results | Run another |
  | `open` | Anything else | Judge from the movement |

- **Self-seeded findings.** Whether findings describe the previous round's edits
  is a judgment. Where the existing `edit_drift` advisory applies, its evidence
  is shown; no outlook value claims it.
- **Headless.** Nothing depends on a terminal. Movement, outlook and the stop
  path are plain lines readable in a captured log. `completeness-audit --json`
  carries the movement, the outlook value and the stop reason as fields, so a
  caller does not parse prose.
- **Series.** The `completeness-audit` outlook reads the plan's saved final
  reports for the stage just audited; bare and detail runs are separate series.
- **One owner.** The loops and the audit command share one movement and outlook
  computation.

## In scope

The stop decision and per-round bookkeeping in `convergence.py`; the three loop
call sites and their progress labels; the end-of-run output of
`completeness-audit`; the stop-request file; the help text, `docs/ITERATION.md`
and the audit how-to.

## Out of scope

- `--audit-passes` and other limits inside a single audit.
- The marginal, no-blocking-findings, deadline and time-budget stops.
- Applying design findings automatically.
- The reconcile loop in `cli/reconcile.py`, which keeps its current cap and stall
  rule.
- The `plan-tool convergence` verdict. Its three-run `converging` rule is a
  separate fix.
- Session rules for assistants in `integrations/shared/DIRECTIVES.md`.
- A signal handler, a new subcommand, or a model-written review.

## Allowed behavior changes

- The three loops may run more rounds than today, including `detail` on low- and
  medium-complexity steps. This spends more model calls.
- The stall stop uses the new-lowest rule, so it can end a loop that today
  continues.
- New output: movement, outlook and the stop-request path.
- New `completeness-audit --json` fields; existing fields are unchanged.
- The `stop_requested` stop reason.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- An uncapped loop with the default stall setting terminates for any sequence of
  finding counts.
- The outlook and movement gate nothing: no exit code, `--fail-on-findings` or
  `--json` gate reads them.
- No command waits for input.
- No behavior is available only with a terminal.

## Audit guardrails

- Do not ask for a judgment of the outlook's accuracy or a predictive model.
- Do not ask for interrupting a model call that is in progress.

## Expected placement

Stop decision and bookkeeping in `plan_tool/convergence.py`; matching reused from
`plan_tool/convergence_diagnosis.py`; loop output in `create.py`, `detail.py` and
`cli/completeness_phases.py`; documentation in `docs/ITERATION.md` and
`docs/how-to/pipeline/audit.md`.

## Risks

- An unattended run that keeps finding a new lowest count spends many calls.
  `--max-iterations` and `--time-budget` bound it; the documentation tells
  unattended callers to set one.
- The stricter stall rule can end a slow loop that would have converged.
- A round can take many minutes, so a stop request is not immediate.
- `convergence_diagnosis.py` may not be importable from every loop site without a
  cycle; the movement computation must respect the leaf rules.

## Testing

With stubbed invokers: each loop runs past three rounds while the lowest count
keeps falling; an oscillating count ends with `no_progress`; an explicit
`--max-iterations` stops as today; a stop request ends the loop after the current
round with edits kept, the summary and resume command printed, and the request
removed, all with stdin closed and no terminal; `--json` carries the new
fields; a leftover request does not stop a new run; each outlook value is
produced by one fixture and precedence holds; the audit outlook spans saved
reports of one stage only; exit codes and gates match runs without the outlook.

## Acceptance criteria

- With no `--max-iterations`, none of the three loops stops because of a round
  count.
- An uncapped loop with default settings terminates on an oscillating sequence.
- A stop request ends a running loop cleanly without a signal or a prompt.
- A headless caller can run a loop, stop it and read its outlook without a
  terminal or parsing prose from `completeness-audit`.
- Every `completeness-audit` run ends with movement and an outlook for its stage.
- `docs/ITERATION.md`, the audit how-to and the flag help describe the behavior,
  and a `changelog.d` fragment names it.

## Deferred

- Fixing the `plan-tool convergence` verdict.
- A graceful first Ctrl-C.
- A model-written review.

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `docs/ITERATION.md`: flags, defaults and how a loop terminates.
- `docs/how-to/pipeline/audit.md`: coverage and low-yield confirmation.
- `integrations/shared/DIRECTIVES.md` § "Trajectory, stopping, and the three
  exits": the manual process the outlook supports.
- `plan_tool/convergence.py`: `should_continue`, `record_iteration`,
  `loop_resume_command`.
- `plan_tool/convergence_diagnosis.py`: `_matches`, `load_report_history`,
  `classify_edit_drift`.
- `plan_tool/create.py`, `plan_tool/detail.py`,
  `plan_tool/cli/completeness_phases.py`: the three `should_continue` call sites.
