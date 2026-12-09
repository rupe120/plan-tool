> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Loop 01 Round Summary
intent: At the end of every iteration round or audit run, the operator can decide
  whether to continue or stop from one short summary, and knows how to stop.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/archive/loop-01-round-summary.replaced.md
steps:
- id: 1
  intent: Give operators the same decision facts in the same order across repair loops.
  files:
  - plan_tool/convergence.py
  - tests/test_convergence.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/loop-01-round-summary/01-shared-round-summary-renderer-plan-tool.md
  status: done
  description: Add a shared round summary renderer in plan_tool/convergence.py. Use
    the existing finding ID delta, elapsed time, and stall counters where they describe
    the displayed round. Show the round number, open findings by severity, resolved,
    new and carried-over counts, elapsed time, stall progress, and graceful-stop instructions
    in a fixed order. The stop instructions carry the fixed note that a late request,
    or one made after an error, may not be honored. Distinguish unavailable facts
    from zero and a disabled stall limit from a limit that is about to fire. The existing
    severity banner only covers open findings, so it cannot supply the full summary.
    Expose the active announced path through a read-only view of the existing stop
    request, since a request object can exist even when stop is disabled. Preserve
    stale-file removal and honored-request consumption at their current boundaries.
    Unit-test the summary and stop-path availability. Use the standard library and
    existing dependencies.
- id: 2
  intent: Make it clear what create changed and why an enabled repair loop ended.
  files:
  - plan_tool/create.py
  - tests/test_create.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  detail: docs/implementation-plans/plan-details/loop-01-round-summary/02-prove-reporting-path-headless-create.md
  status: done
  description: Prove the reporting path with a headless create --iterate using stubbed
    model calls. After a completed repair and rescan, print the shared summary with
    the findings the next iteration sees and the stop path already announced by create.
    Cover both completed-round branches, including the prose-only branch that skips
    step reproposal. When an enabled loop ends without applying anything, report the
    existing reason, including a clean initial scan, deferral, or exhausted eligible
    retries. Keep the existing plan refresh and write-back, apply rollback, replacement
    archival and cleanup, checkpoint cleanup, and stop-file consumption at their current
    boundaries. Extend the create tests for a changed round, a no-apply ending, and
    a stop posted to the announced path.
- id: 3
  intent: Show what each detail repair round accomplished, including rounds reached
    through split and merge.
  files:
  - plan_tool/detail.py
  - tests/test_detail.py
  - tests/cli/test_authoring_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  detail: docs/implementation-plans/plan-details/loop-01-round-summary/03-use-shared-summary-existing-detail.md
  status: done
  description: Use the shared summary in the existing detail quality loop, replacing
    its separate round totals while retaining the individual finding messages. Label
    the step and report both completed repair rounds and enabled endings with nothing
    applied. Use the full scan for displayed findings and the existing apply-eligible
    counter for stall progress. Reuse the parent batch's stop request. Split and merge
    already reach this loop through detail authoring, so prove both routes in the
    existing CLI integration suite without adding wrapper summaries. Cover changed
    and no-apply rounds with stubbed calls. Preserve detail writes and overwrites,
    stale-file archival, split and merge file moves, apply rollback, and request cleanup
    at their current boundaries.
- id: 4
  intent: Show what the completeness loop repaired and why any remaining work stayed
    open.
  files:
  - plan_tool/cli/completeness_phases.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  detail: docs/implementation-plans/plan-details/loop-01-round-summary/04-replace-completeness-repair-loop.md
  status: done
  description: Replace the completeness repair loop's iteration-done line with the
    shared summary. Use the existing before-and-after finding evidence and report
    the current reason when the loop ends with no automatic edits, including when
    conceptual findings remain for session review. Keep the internal repair iteration
    distinct from the audit run's revision count. Test a changed deterministic round
    and a no-apply ending with stubbed calls. Preserve checkpoint writes, apply and
    rollback behavior, and the existing stop observation and cleanup boundaries.
- id: 5
  intent: Give the operator the audit result, its stage history, and the warnings
    that bear on the next round in one place.
  files:
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/cli/completeness_phases.py
  - plan_tool/completeness_report.py
  - tests/cli/test_completeness_cmd.py
  - tests/test_completeness_report.py
  complexity: medium
  change_type: feature
  depends_on:
  - 4
  depends_on_notes:
    4: Establishes the audit loop's round summary before adding the separate run-closing
      summary.
  detail: docs/implementation-plans/plan-details/loop-01-round-summary/05-put-shared-summary-closing-console.md
  status: done
  description: Put the shared summary in the closing console output for iterative
    and one-shot completeness audits. Show the audited stage and its distinct revision
    count beside the existing total. Extend the existing read-only revision count
    to use stage evidence already stored in final sidecars, since the total alone
    cannot tell how many revisions belong to a stage. Keep the total's identity rules
    and report unavailable when the current audited stage or revision cannot be established.
    Add the closing block after the existing output and repeat the existing advisories
    in it, including edit drift when it fires, without removing or moving any existing
    line. Preserve their current eligibility and read them after the final sidecar
    write where required. Keep stdout machine-readable under --json. Preserve report
    writes, sidecar replacement, commits, request consumption, saved content, and
    exit codes. Test stage transitions, unchanged re-audits, missing evidence, advisories
    in the closing block with existing output unchanged, and standalone and inherited
    audit tails with stubbed calls.
- id: 6
  intent: Let users follow repair progress and request a graceful stop through the
    session driving the command.
  files:
  - integrations/shared/DIRECTIVES.md
  - integrations/claude/SKILL.md
  - integrations/codex/SKILL.md
  - integrations/cursor/SKILL.md
  complexity: low
  change_type: non-code
  depends_on:
  - 2
  - 3
  - 5
  detail: docs/implementation-plans/plan-details/loop-01-round-summary/06-update-shared-directives-claude-codex.md
  status: done
  description: Update the shared directives and the Claude, Codex, and Cursor skill
    routers so a driving session relays each round and the closing summary. On a user
    stop request, create the file at the exact active path the command announced and
    wait for the command's existing safe boundary and required saves. If graceful
    stop is unavailable, relay that fact and leave the process running. After requesting
    a stop, check whether the command reported it as honored and say so. When the
    user asks to pause every N rounds, count completed audit runs (one run is one
    round), stop after N to review the round summaries with the user, and continue
    only when told. Reuse the procedure in docs/ITERATION.md and verify the router
    links and the instructions against the headless create and completeness audit
    cases, including a path in a different checkout.
---
# Loop 01 Round Summary

## Overview

The repair loops in `create`, `detail`, `completeness-audit`, `split` and `merge` print one shared round summary. A session driving these commands relays it and stops on request. `split` and `merge` reach these through their detail and completeness loops. A session also pauses for review every N rounds when the user asks.

## Problem statement

Loops no longer have a default round cap, so continuing is more often the operator's call, and the facts for that call are uneven. `completeness-audit` prints open, resolved and new counts. `detail` prints a severity banner per iteration. A `create` loop with nothing to apply ends without saying that it ran. Warnings that bear on the decision, such as edit drift (new findings that match what was just fixed), print apart from the closing summary and are easy to miss. The skill and shared directives do not tell a session how to request a graceful stop.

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

## Steps

See the `steps:` block in the frontmatter.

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
