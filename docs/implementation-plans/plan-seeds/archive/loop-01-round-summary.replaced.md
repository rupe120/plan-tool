> **Replaced**: this file has been superseded by `docs/implementation-plans/2-loop-01-round-summary.md`.
> Preserved here for history; do not edit.

# Loop rounds tell the operator enough to continue or stop

## Outcome

At the end of every iteration round or audit run, the operator can decide whether to continue or stop from one short summary, and knows how to stop.

## Overview

The repair loops in `create`, `detail`, `completeness-audit`, `split` and `merge` print one shared round summary. A session driving these commands relays it and stops on request. `split` and `merge` reach these through their detail and completeness loops. A session also pauses for review every N rounds when the user asks.

## Problem statement

Loops no longer have a default round cap, so continuing is more often the operator's call, and the facts for that call are uneven. `completeness-audit` prints open, resolved and new counts. `detail` prints a severity banner per iteration. A `create` loop with nothing to apply ends without saying that it ran. Warnings that bear on the decision, such as edit drift (new findings that match what was just fixed), print apart from the closing summary and are easy to miss. The skill and shared directives do not tell a session how to request a graceful stop.

## In scope

- What each enabled repair loop reports after a round and when it ends.
- The closing summary of a `completeness-audit` run.
- The shared directives and skill router for sessions that drive a loop.

## Architecture

- Pausing is a session rule only (owner, 2026-12-08). When the user asks to pause every N rounds, the session counts the audit runs it completes (each is one round, even on an unchanged revision, whatever round number the tool prints), stops after N to review the round summaries with the user, and continues only when told. Without that request nothing changes.
- The summary states facts: round number, open findings by severity, resolved, new and carried over, elapsed time, how close the automatic stall stop is, and how to request a graceful stop.
- A loop that ends without applying anything says so and why, including when a graceful stop ends it before its first edit.
- In a repair round, resolved, new and carried over compare with the previous repair round. In the audit's closing summary they compare with the previous audit, using the existing trend's counts, and read as unavailable when there is no comparable audit, including a plan's first audit. The closing summary's open findings by severity are those of the final audit result, which can include findings the trend does not compare.
- A re-audit names its stage and counts rounds within that stage, beside the existing total. The stage count is the distinct revisions with evidence for that stage, including the current audit even when it saves no final result, as the total already does; a reused audit takes its stage from the reused result. A revision with no recorded stage still counts in the total.
- Round summaries show the announced stop path with a fixed note (owner, 2026-12-08): a request takes effect at the next safe point, and one made too late or after an error may not be honored. The tool does not track whether a given moment can still honor it. When graceful stop is disabled for the run, the summary says it is unavailable. The closing summary gives no stop instruction. A session that requests a stop checks whether the command reported it as honored and tells the user. For an invocation that accepts no stop request, such as a one-shot audit, it says so at once (`docs/ITERATION.md` lists the modes).
- Under `--json`, the human summary goes to stderr and the JSON on stdout is unchanged. Existing advisories follow their current evidence checks and appear in that stderr summary too.
- The audit's closing summary is add-only (owner, 2026-12-08): a short block printed last. Existing output, saved reports and JSON stay as they are, so the result and some advisories appear twice on screen. The block repeats the advisories that already exist, edit drift among them. No new advisory or classifier is added.
- A driving session reports each audit round to the user, and when told to stop it creates the stop file at the path the command announced. It does not kill the process.

## Allowed behavior changes

Console text for loop rounds and closing summaries, and the session directives.

## Allowed reorganization

One shared renderer for the round summary, because the loops format it separately today.

## Out of scope

- A recommendation or verdict on whether to continue.
- Any change to stop rules, exit codes, findings, or saved report and JSON shapes.
- A pause flag, stored round count or prompt inside the tool (BACKLOG #552).
- `run` and the reconcile commands.

## Risks

- A longer summary can bury the facts it is meant to surface.
- A count that is not available for a loop must say so rather than show zero.

## Testing

Drive each enabled loop with stubbed model calls through a round that changes findings and through one with nothing to apply, and check that the summary reports the same facts in the same order.

## Acceptance criteria

- Every enabled repair loop prints the shared summary, including when it applies nothing.
- Each round summary names the stop request path with the fixed note, or says graceful stop is unavailable when it is disabled for the run.
- Iterative and one-shot `--json` audits print the closing summary, with any advisory that qualifies, on stderr and emit unchanged JSON on stdout.
- An edit-drift warning that fires appears in the closing summary, and no existing output line is removed or moved.
- Exit codes and saved artifacts are unchanged.
- The directives tell a session to report each round, how to stop one, and to pause every N rounds when asked.

## Deferred

None.

## Stop / defer

Record anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## Scope guardrails

Report existing facts only. Do not change when a loop continues or stops, and do not add judgments about plan quality.

## Audit guardrails

Judge whether the listed facts reach the operator from every listed loop. Wording and layout are outside the audit.

## Expected placement

The shared renderer lives beside the existing convergence state in `plan_tool/convergence.py`, which keeps no runtime first-party imports, since `plan_tool/review.py` (home of the severity banner) imports it.

## References

- Owner request, 2026-12-08: communicate loop progress well enough to judge continuation, and allow graceful cancel in headless and skill-driven work.
- `plan_tool/cli/completeness_phases.py`: the per-iteration header and "done" line.
- `plan_tool/detail.py`: the `detail-quality` iteration banner.
- `plan_tool/create.py`: the create loop's break when nothing is apply-eligible, and its stop banner.
- `plan_tool/convergence_diagnosis.py`: `classify_edit_drift`.
- `docs/how-to/pipeline/audit.md` § "Round number — display only".
- `docs/ITERATION.md` § "Request a graceful stop".
- `integrations/shared/DIRECTIVES.md`, `integrations/claude/SKILL.md`.
