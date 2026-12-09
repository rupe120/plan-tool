> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Relay round summaries and handle stop requests in the driving session

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A driving session relays each repair-round summary as it arrives and the closing summary when the command finishes. It handles user stop requests using the command’s announced path and reports whether the command honored the request. When asked to pause every N rounds, it reviews the summaries with the user after N completed audit runs and waits for permission to continue. Put the procedure in `integrations/shared/DIRECTIVES.md` and route Claude, Codex, and Cursor to it from their authoring and auditing checklists.

## Table of Contents

- [Summary](#summary) — What the driving session delivers.
- [Table of Contents](#table-of-contents) — Where to find each section.
- [Why](#why) — What the current guidance leaves unclear.
- [Input](#input) — Which command output and operator contracts the session reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — The shared directives and three routers to edit.
- [Implementation](#implementation) — How to relay summaries, request a stop, and pause between audits.
- [Tests](#tests) — Router checks and headless scenarios to verify.
- [Acceptance criteria](#acceptance-criteria) — Observable results for each session action.
- [References](#references) — The plan and operator procedures.
- [Applicable guardrails](#applicable-guardrails) — The limits of the documentation change.

## Why

The phase tables under “Read these `DIRECTIVES.md` sections before acting in a phase” route sessions to authoring and audit rules, but omit the procedure for relaying live summaries and acting on stop requests. `docs/ITERATION.md` already explains how a headless operator requests a stop and checks saved work. A driving session needs that same procedure because it may be the only place the user sees command output, and the announced path can belong to a different checkout.

## Input

- **Command output.** Step 2 supplies create repair summaries. Step 3 supplies detail repair summaries, including those reached through split and merge. Step 5 supplies the completeness audit closing summary, including on stderr under `--json`. Read the summaries and stop messages in the landed output and tests. Use the landed wording and stream placement if they differ from the earlier details.
- **Stop procedure.** `docs/ITERATION.md` under “Request a graceful stop” and “Check the saved work and continue” defines the active-path announcement, the wait for the safe boundary and required saves, and the evidence to check afterward. `plan_tool/convergence.py:StopRequest.start()` emits `Graceful stop request path:` when the request is enabled.
- **Audit cadence.** The plan counts each completed audit run once for a requested pause. The distinct-revision numbers described in `docs/how-to/pipeline/audit.md` under “Round number — display only” serve the closing display.
- **Verification limits.** Stubbed headless cases establish the command behavior the instructions describe. Check the session’s decisions by walking those cases through the written procedure.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `integrations/shared/DIRECTIVES.md` — Add the session procedure and connect the requested pause to “Trajectory, stopping, and the three exits.”
  - `integrations/claude/SKILL.md` — Link to the procedure from the authoring and auditing rows.
  - `integrations/codex/SKILL.md` — Add the same links and checklist guidance.
  - `integrations/cursor/SKILL.md` — Add the same links and checklist guidance.

## Implementation

**Foundational logic** — Relay command facts and honor user-directed stops and review pauses.

- **Relay output while the user can act on it.** Keep stderr observable during the command. Pass along each completed repair-round summary as it arrives, any summary explaining why an enabled loop applied nothing, and the closing summary when emitted. Include the command’s findings, advisories, and stop availability where reported. Under `--json`, read the human summary from stderr.
- **Use the active invocation’s exact path.** On a user stop request, follow `docs/ITERATION.md` and create the request file at the path announced by that invocation, even when it points to another checkout. If the path announcement is still pending, watch for it or for the command to finish. If the invocation reports that graceful stop is unavailable, tell the user and leave the process running.
- **Wait and verify the outcome.** After creating the file, keep monitoring until the command finishes its existing safe boundary and required saves. Check its final output for explicit stop evidence, such as `stop_requested` where emitted. Tell the user whether the command reported the request as honored. If it ends without confirmation, say so. A successful file creation or exit status alone gives insufficient evidence, since a request can arrive after the last check or be left pending on error.
- **Pause between audit runs when asked.** Count one per completed audit invocation, including a completed re-audit of the same revision. Count internal repair rounds and sampler passes only as progress within that invocation. After N completed audits, review the summaries with the user and wait for explicit direction before starting another audit or advancing the workflow. Begin the next group on continuation. Treat the pause as a session checkpoint within the existing convergence procedure.
- **Keep the routers short.** One option is a shared section linked from both phase rows in each router. Adapt the operator procedure into a short sequence that works in an installed copy of the directives, with `docs/ITERATION.md` as the source reference. The installed routers link to their sibling `DIRECTIVES.md`, so the session can act even in a consuming repository that lacks the source guide. A separate command control or pause counter inside the tool would add machinery to a procedure the session can already carry out.
- **Answer at once when no stop is possible.** Use the command-mode table in `docs/ITERATION.md` to tell an invocation that accepts no stop request, such as a one-shot audit, from an eligible one still starting up. For the former, tell the user immediately; never wait for a path it will not print. Verify this with a one-shot audit walkthrough.

## Tests

### Verification (non-code step)

The test-authoring gate applies to `feature` and `refactor` steps. Step 6 uses the following non-code verification.

1. **Router links and parity** — Run `tests/test_skill_router_phase_rules.py` and the installed-link case `test_installed_router_links_resolve_against_the_installed_directives` in `tests/cli/test_skill_cmd.py`. Check that both phase rows in all three routers lead to the shared procedure.
2. **Headless create and another checkout** — Use `tests/test_create.py:test_headless_create_announces_under_checkout_lock_and_keeps_published_plan` as the proof that the announced path can be outside the selected project directory. Walk the procedure with the session in a different checkout and confirm it targets the announced file and waits for plan publication before reporting the honored stop.
3. **Headless audit and required saves** — Use `tests/cli/test_completeness_cmd.py:test_apply_stop_finishes_round_and_keeps_edits` and `test_failed_commit_after_an_honored_stop_leaves_the_request_pending` to check that the instructions relay stderr under `--json`, wait for the command’s final outcome, and distinguish stop evidence from save or commit success.
4. **Unavailable or unconfirmed stop** — Walk a run that cannot accept a stop and confirm the instructions leave it running. Walk a late request or an error with the request still pending and confirm the session reports the lack of confirmation without inferring success.
5. **Requested pause cadence** — Walk two completed audits of the same revision with N set to 2 and at least one internal repair round. Confirm the session relays all emitted summaries, pauses after the second audit, and advances only on explicit user direction. Repeat the walkthrough without a cadence request to verify the normal convergence procedure applies.

## Acceptance criteria

- All three router phase tables link to the same shared procedure from authoring and auditing, and the links resolve in the installed layout.
- The directives require live round relays and a closing relay, including human audit output on stderr under `--json`.
- A supported stop request targets the exact path announced by the active command, including a path in another checkout. The session waits for completion and reports whether the command confirmed the stop.
- When graceful stop is unavailable, the session reports that fact and leaves the process running.
- A requested N-round pause counts completed audit runs and blocks further session-driven work until the user directs continuation.

## References

- [Graceful stop procedure](../../../../../docs/ITERATION.md#request-a-graceful-stop) — Follow the announcement, request, and wait sequence.
- [Check the saved work and continue](../../../../../docs/ITERATION.md#check-the-saved-work-and-continue) — Verify what the command preserved before continuing.
- [Round number — display only](../../../../../docs/how-to/pipeline/audit.md#round-number--display-only) — Read the audit display’s revision-count contract.
- [Loop 01 Round Summary](../../../../../docs/implementation-plans/2-loop-01-round-summary.md) — Read the session pause decision and Step 6 scope.

## Applicable guardrails

- **The plan’s “Scope guardrails” and “Audit guardrails,” factual reporting** — Relay the command’s existing evidence and keep continuation decisions with the user and the existing workflow. Verify that the facts reach the operator.
- **The plan’s “Expected placement,” renderer ownership** — Consume the output from the earlier steps. The directives and routers own session guidance.
- **The plan’s “Out of scope,” runtime and command boundaries** — Keep the edits in the four named Markdown files and apply the procedure only to the command surfaces covered by the plan.
