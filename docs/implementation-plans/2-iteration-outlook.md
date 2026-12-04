---
format_version: 1
title: Iteration Outlook
intent: An audit loop runs until it converges, stops progressing, or the operator
  asks it to stop, and the operator sees how the findings are moving after every round
  and every audit run, instead of a fixed round count ending the work.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/iteration-outlook.md
steps:
- id: 1
  intent: Guarantees that an uncapped loop always ends, by stopping it once the open-finding
    count stops reaching new lows.
  files:
  - plan_tool/convergence.py
  - tests/test_convergence.py
  complexity: medium
  change_type: feature
  status: current
  description: 'Add a "new lowest" stall rule to `plan_tool/convergence.py` and let
    each loop choose it. Today `record_iteration` counts a stall whenever the open-finding
    count fails to drop below the previous round. Under the new rule a stall is any
    round that does not set a new lowest open count for the loop. The default stays
    at `DEFAULT_MAX_STALL_ROUNDS` (2) and the stop reason stays `no_progress`, so
    a count that goes up and down now ends the loop. Add the rule as a small opt-in
    field on `IterativeBudget` or `ConvergenceState` that defaults to today''s rule.
    The reconcile loop in `plan_tool/cli/reconcile.py` builds its own `ConvergenceState`
    and calls `record_iteration` without the new field, so its cap and stall behavior
    stay exactly as they are (out of scope). `--max-stall-rounds 0` still turns the
    stop off. Update the `IterativeBudget`/`record_iteration`/`should_continue` docstrings
    to describe both rules in a line or two. Tests in `tests/test_convergence.py`:
    falling counts keep going; an oscillating sequence such as 5,3,4,3,4 stops with
    `no_progress`; with the new rule and default settings, any generated sequence
    of counts ends within a bounded number of rounds; `0` turns it off; the default
    (old) rule gives the same results as today, pinned with its own case so reconcile
    cannot drift without a red test.'
- id: 2
  intent: Lets the three audit loops run until they converge or stop progressing,
    instead of a fixed round count ending the work.
  files:
  - plan_tool/convergence.py
  - plan_tool/cli/context.py
  - plan_tool/cli/authoring.py
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/create.py
  - plan_tool/detail.py
  - plan_tool/cli/completeness_phases.py
  - docs/cli/create.md
  - docs/cli/detail.md
  - docs/cli/completeness-audit.md
  - tests/test_convergence.py
  - tests/test_detail.py
  - tests/test_create.py
  - tests/cli/test_completeness_cmd.py
  - tests/cli/test_context_helpers.py
  - tests/cli/test_reconcile_engine.py
  complexity: high
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: the new-lowest stall rule that keeps an uncapped loop from running forever
  description: 'Remove the default round cap from the `create`, `detail --iterate`
    and `completeness-audit --iterate` loops, and turn on step 1''s new-lowest stall
    rule for those three loops. Make `IterativeBudget.max_iterations` optional, with
    unset meaning no cap. `should_continue` then returns `max_iterations` only when
    a cap was set explicitly; that stop keeps today''s reason and resume hint from
    `loop_resume_command`. In the parsers (`plan_tool/cli/authoring.py` `iterate_parent`,
    `plan_tool/cli/completeness_cmd.py` `iterate_parent`), change the `--max-iterations`
    default to unset, and update the help text to say it is an opt-in limit and that
    unattended callers should set it or `--time-budget`. `plan_tool/cli/context.py:_resolve_iterative_budget`
    keeps rejecting an explicit value below 1. It also has to keep the reconcile routes
    (`detail --reconcile`, `run --reconcile` through `plan_tool/cli/run_cmd.py`) at
    `DEFAULT_MAX_ITERATIONS` with today''s stall rule, because reconcile shares this
    resolver and must keep its cap. Retire, without replacement, the per-complexity
    scaling in `plan_tool/detail.py:_scaled_detail_budget_for_step` (low=1, medium=2)
    and its call site. Every step then gets the operator''s budget. Update `larger_max_iterations`''s
    docstring, which refers to that scaling. Change the progress labels that print
    `≤N iterations` / `iter i-of-N` (`detail.py:_iteration_prefix` and its callers,
    the `completeness_phases.py` headers at about lines 2035 and 2503, the `create.py`
    loop banner) so an uncapped loop prints the round number with no `of N`. Regenerate
    `docs/cli/create.md`, `docs/cli/detail.md` and `docs/cli/completeness-audit.md`
    with `python -m plan_tool.cli_reference --write`. Tests: in each of the three
    loops, with stubbed invokers, a run goes past three rounds while the lowest count
    keeps falling, and an explicit `--max-iterations 2` stops as it does today with
    the same resume hint. Replace the `_scaled_detail_budget_for_step` cases in `tests/test_detail.py`
    with a case showing that low- and medium-complexity steps get the uncapped budget.
    Add resolver cases in `tests/cli/test_context_helpers.py` showing reconcile still
    resolves to cap 3 and the old stall rule. Keep a reconcile regression in `tests/cli/test_reconcile_engine.py`
    green.'
- id: 3
  intent: Lets an operator or a headless caller stop a long uncapped loop cleanly,
    without a signal, a prompt or lost edits.
  files:
  - plan_tool/convergence.py
  - plan_tool/create.py
  - plan_tool/detail.py
  - plan_tool/cli/completeness_phases.py
  - plan_tool/cli/completeness_cmd.py
  - tests/test_convergence.py
  - tests/test_create.py
  - tests/test_detail.py
  - tests/cli/test_completeness_cmd.py
  complexity: high
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: the uncapped loops and progress labels that the stop request ends and reports
      on
  description: 'Add the stop-request file. A caller creates `.plan-tool/stop/<plan-slug>`
    to end a running `create`, `detail --iterate` or `completeness-audit --iterate`
    loop at the next round boundary, which is the same point `--time-budget` uses.
    The round in progress finishes, its edits are kept, the summary prints, and the
    resume command is shown. Add a path helper and a `stop_requested` reason in `plan_tool/convergence.py`.
    The reason is checked where `time_budget_exceeded` is checked, and only when the
    loop''s state carries a stop path, so reconcile (which passes none) is unaffected.
    When each of the three loops starts, it prints the path. Destructive operations:
    deleting the file is new and narrow. Each loop deletes a leftover request for
    its own slug when it starts, and deletes the request it honors. Nothing else under
    `.plan-tool/` is touched. In `detail`, an honored request ends the whole command,
    so remaining steps are skipped and reported as not run. Exit codes and finalize/clean
    eligibility follow the `time_budget_exceeded` stop: check `completeness_cmd.py`''s
    `_HAND_APPLY_STOP_REASONS` / `_stop_reason_is_clean_eligible` and `completeness_phases.py`''s
    stop-reason branches. `stop_requested` lands in the existing `--json` `stop_reason`
    field. Ctrl-C behavior does not change, and no signal handler or prompt is added.
    Tests run with stdin closed and no TTY: in each loop a request ends the loop after
    the current round, edits are kept, the summary and resume command are printed,
    and the file is removed; a leftover request does not stop a new run; the exit
    code matches the time-budget stop; `detail` with a request mid-plan skips the
    remaining steps; `--json` reports `stop_requested`.'
- id: 4
  intent: Gives the loops and the audit command a single owner for how findings are
    moving and what the operator should do next.
  files:
  - plan_tool/convergence_diagnosis.py
  - tests/test_convergence_diagnosis.py
  complexity: medium
  change_type: feature
  description: 'Add one shared function that computes movement and outlook in `plan_tool/convergence_diagnosis.py`.
    `convergence.py` cannot hold it, because `convergence_diagnosis.py` already imports
    `convergence.py`. Movement covers one round or saved run: open findings by severity
    where the finding carries one, and counts of new, recurring and resolved findings
    against the previous result. Matching reuses the existing finding identity (`_matches`
    over `RunFinding`), and live loop recommendations go through the existing `_finding_from_recommendation`
    normalizer. The outlook takes the ordered results plus a per-result converged
    fact supplied by the caller (the loop''s clean or confirmed-low-yield condition,
    or the saved report''s coverage confirmation), and returns the first match in
    this order: `converged`, then `recurring` (a blocking finding, judged with the
    existing blocking predicate, present in each of the last three results), then
    `too-early` (fewer than three results), then `open`. It makes no model call and
    reads no files beyond what callers pass in. Keep it inside the module''s existing
    import fence (no `plan_tool.cli`). Tests in `tests/test_convergence_diagnosis.py`:
    one fixture for each outlook value; precedence cases (converged beats recurring,
    recurring with exactly three results); new/recurring/resolved counts across rephrased
    findings that `_matches` treats as the same; severity buckets skip findings with
    no severity.'
- id: 5
  intent: Shows the operator after every round whether the findings are shrinking,
    recurring or done, without reading reports.
  files:
  - plan_tool/create.py
  - plan_tool/detail.py
  - plan_tool/cli/completeness_phases.py
  - tests/test_create.py
  - tests/test_detail.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  - 4
  depends_on_notes:
    2: the uncapped loops and round labels this output sits beside
    4: the shared movement and outlook computation
  description: 'Print per-round movement and the outlook in the `create`, `detail
    --iterate` and `completeness-audit --iterate` loops. After each round''s `record_iteration`,
    each loop calls step 4''s function with its retained round results and prints
    plain lines that are readable in a captured log. Where the loop module would form
    an import cycle with `convergence_diagnosis.py`, use a lazy import inside the
    function, as `completeness_cmd._convergence_loop_advisory_lines` already does.
    Where the existing `edit_drift` advisory applies, its current display is kept,
    and no outlook value claims findings are self-seeded. The output gates nothing:
    `should_continue`, exit codes, `--fail-on-findings` and `has_blocking_findings`
    must not read it. Tests per loop with stubbed invokers: movement and outlook lines
    appear after every round; outlook moves from `too-early` to a later value at round
    three; exit code and stop reason are the same as a run without the output.'
- id: 6
  intent: Gives the operator and headless callers the trend across separate audit
    runs, as a field they can read without parsing prose.
  files:
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/cli/completeness_phases.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 4
  depends_on_notes:
    4: the shared movement and outlook computation over normalized findings
  description: 'End every `completeness-audit` run, with or without `--iterate`, with
    movement and an outlook over the plan''s saved final reports for the stage just
    audited. Bare and detail runs are separate series. Load them with `load_report_history`
    and filter by the run''s audit stage, next to the existing `_emit_convergence_loop_advisories`
    in `plan_tool/cli/completeness_cmd.py`. Print plain lines, and add `movement`
    and `outlook` fields to the `--json` payload built in `completeness_phases.py:_render_completeness_json`
    (`stop_reason` is already there). Existing JSON fields are unchanged. The outlook
    and movement gate nothing: `has_blocking_findings`, `--fail-on-findings` and the
    returned rc ignore them. Tests in `tests/cli/test_completeness_cmd.py`: the outlook
    is printed after a single non-iterate run; the series covers saved reports of
    one stage only, even when reports of the other stage exist; `--json` carries the
    new fields; rc and `has_blocking_findings` match the same run with the fields
    removed.'
- id: 7
  intent: Lets operators and headless callers learn the new stop rules, the stop file
    and the outlook from the docs.
  files:
  - docs/ITERATION.md
  - docs/how-to/pipeline/audit.md
  creates:
  - changelog.d/uncapped-iteration-outlook.md
  complexity: low
  change_type: non-code
  depends_on:
  - 2
  - 3
  - 5
  - 6
  depends_on_notes:
    2: the landed default-cap and stall behavior
    3: the landed stop-request path and reason
    5: the per-round output format
    6: the end-of-run output and JSON field names
  description: 'Document the behavior. In `docs/ITERATION.md`: no default cap, `--max-iterations`
    as an opt-in limit, the new-lowest stall rule and how `--max-stall-rounds 0` removes
    the termination guarantee, the stop-request file path and its lifecycle, the movement
    and outlook lines and what each outlook value means, and the advice that unattended
    callers should set `--max-iterations` or `--time-budget`. Also state that the
    reconcile loop keeps its cap and its old stall rule. In `docs/how-to/pipeline/audit.md`:
    the end-of-run stage-scoped outlook and the new `--json` fields, and that they
    gate nothing. Add a `changelog.d` fragment naming the change. Sweep both docs
    for wording about the old three-round default and the detail complexity scaling,
    by number and by phrase ("default: 3", "low=1", "scales").'
---
# Iteration Outlook

## Overview

The three loops (`create`, `detail --iterate`, `completeness-audit --iterate`)
lose their default round cap. Each prints round-by-round movement and an outlook.
Every `completeness-audit` run also ends with an outlook over the plan's saved
reports, so it covers separate invocations. A running loop can be asked to stop
cleanly. Nothing pauses or prompts.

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

## Steps

See the `steps:` block in the frontmatter.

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
