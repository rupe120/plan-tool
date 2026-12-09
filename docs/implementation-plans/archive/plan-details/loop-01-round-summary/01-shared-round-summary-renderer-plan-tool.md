> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Add a shared round summary renderer

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A shared renderer returns one short round summary with progress facts in a fixed order and the exact graceful-stop path when available. It lives beside the existing loop bookkeeping in `plan_tool/convergence.py` and formats facts supplied by the caller. A read-only view of `StopRequest` exposes the announced path while graceful stop is active. Unit tests in `tests/test_convergence.py` cover the summary and path availability.

## Table of Contents

- [Summary](#summary) — What the step delivers.
- [Table of Contents](#table-of-contents) — Where to find each part of the detail.
- [Why](#why) — What the current loop output leaves unclear.
- [Input](#input) — Which existing facts the renderer uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two files this step edits.
- [Implementation](#implementation) — The display contract and stop-path view.
- [Tests](#tests) — Unit cases and lifecycle regressions.
- [Acceptance criteria](#acceptance-criteria) — Observable completion checks.
- [References](#references) — The operator contracts for round numbers and graceful stop.
- [Applicable guardrails](#applicable-guardrails) — Limits on what the renderer owns.
- [Deferred](#deferred) — The steps that wire the renderer into commands.

## Why

The iteration-done line in `plan_tool/cli/completeness_phases.py`’s `_run_iterate_convergence_loop()` reports resolved, new, and open totals. The detail scan in `plan_tool/detail.py`’s `emit_detail_findings_summary()` reports open findings by severity and lists individual findings. An operator deciding whether to wait or request a stop needs those progress facts together with the elapsed time, stall progress, and the path the command actually announced.

## Input

- **Findings.** Use the current findings’ severities for the open tally. `plan_tool/convergence.py`’s `finding_set_delta()` returns introduced, resolved, and persisted finding IDs from comparable snapshots. An empty snapshot is valid evidence. A missing snapshot leaves the comparison unavailable.
- **Counters and timing.** `plan_tool/convergence.py`’s `ConvergenceState` tracks the repair iteration, the monotonic `started_at` used for total elapsed time, and `stall_rounds`. `IterativeBudget.max_stall_rounds` uses `0` to disable the stall limit. `last_activity_at` measures activity for the deadline and can reset during a round.
- **Graceful stop.** `plan_tool/convergence.py`’s `StopRequest.start()` clears a stale request before announcing the path when stop support is enabled. A disabled object can still have a populated `path`. `StopRequest.observe()` latches a request, and `StopRequest.consume()` honors it at the owner’s bookkeeping boundary.

## Files (creates vs edits)

- **New files:** None.
- **Existing files (edits only):**
  - `plan_tool/convergence.py` — Add the renderer and a read-only view of the active announced stop path.
  - `tests/test_convergence.py` — Add renderer tests and extend the existing stop-request cases with path availability assertions.

## Implementation

The core behavior is rendering one round’s known progress and stop facts in a stable order.

- **Render one short summary.** The fields must appear in this order: round number, open findings by severity, resolved, new, carried over, elapsed time, stall progress, and graceful stop. When the caller has an active announced path, show how to create the request file at that exact path and include the fixed note: “The request takes effect at the next safe point. A late request, or one made after an error, may not be honored.” When graceful stop is unavailable for a repair round, say so. The audit-closing use can omit the stop instruction as specified in the plan’s Architecture section.
- **Keep missing evidence distinct from measured zero.** Use the current open findings for the severity tally, including a known-empty result. Take the delta counts from `finding_set_delta()` when its two ID sets describe the displayed findings. Accept counts already computed by the caller when they come from an existing comparison, such as the audit trend. Use elapsed time and stall counters only when their scope matches what the summary describes. In particular, the stall counter may track apply-eligible findings while the severity tally describes the full scan.
- **Display stall progress without predicting the outcome.** Show the current streak against the configured positive limit, including when the streak reaches it. Give a disabled limit and unavailable stall data distinct representations. `plan_tool/convergence.py`’s `should_continue()` owns the decision and can select another stop reason before the stall check.
- **Read stop availability from the existing request.** Expose the exact path that startup announced while support is enabled and the request has yet to be consumed. The view must reflect disabling already detected by the existing lifecycle methods. Reading it must have no filesystem or output side effects. Keep stale removal and the flushed announcement in `StopRequest.start()`, request latching in `StopRequest.observe()`, and honored-request removal in `StopRequest.consume()`.
- **Keep formatting local.** One simple approach is a formatter that returns text from caller-supplied facts, with explicit values for unavailable fields. `plan_tool/review.py`’s `_render_severity_banner()` covers the open tally alone, and importing it would reverse the existing dependency from review to convergence. Plain severity data and the existing ID delta helper are enough. Leave clock sampling, output streams, and lifecycle calls with the callers.

## Tests

### Tests for this step

Add or extend these unit cases in `tests/test_convergence.py`. Every case must be green before the step is finished.

- `test_round_summary_renders_known_facts_in_order` — Uses mixed severities and comparable ID sets to verify all fields, including distinct delta counts, elapsed time, stall progress, and the exact announced path with the fixed note.
- `test_round_summary_distinguishes_unknown_facts_from_zero` — Checks that absent snapshots and timing evidence display as unavailable, while known empty findings, a valid zero delta, and measured zero elapsed time display as known facts.
- `test_round_summary_distinguishes_disabled_stall_limit_from_threshold_progress` — Checks a zero limit, a streak one round below a positive limit, and a streak at that limit.
- `test_round_summary_shows_unavailable_stop_and_supports_closing_without_instructions` — Checks the unavailable indication for a repair round and the closing display with no stop instruction.
- `test_stale_request_is_cleared_before_the_single_flushed_announcement` — Extend the existing case to check that the read-only view matches the announced path and that repeated reads produce no extra output.
- `test_fresh_request_is_consumed_after_bookkeeping_even_on_natural_stop` — Extend the existing case to check that reading the path after a request is posted leaves the file in place and that the view becomes unavailable after consumption.
- `test_invalid_request_entry_disables_stop_support_without_touching_entry_or_target` — Extend the existing startup and later-disable cases to check that the view withholds the path once support is disabled.
- `test_ineligible_request_is_preserved_without_announcing_support` — Extend the existing case to check that a populated `StopRequest.path` does not imply an available announced path.

## Acceptance criteria

- The renderer returns round facts in the prescribed order. Missing facts, measured zeros, disabled stall limits, and positive limits near or at their threshold are distinguishable.
- An active repair round’s stop instructions use the announced path and the fixed safe-point note. A repair round without stop support reports unavailability. The closing summary can omit stop instructions.
- The stop-path view returns the announced path only while support is active. Reading it leaves a posted request available for the existing owner to consume.
- `uv run pytest tests/test_convergence.py -q` passes, including the existing startup, error, and consumption tests. The production module adds only standard-library dependencies.

## References

- [Request a graceful stop](../../../../ITERATION.md#request-a-graceful-stop) — Read for the announced-path procedure and the successful boundary where a request can take effect.
- [Round number — display only](../../../../how-to/pipeline/audit.md#round-number--display-only) — Read for the audit revision count that the closing summary receives from its caller.

## Applicable guardrails

- **The plan’s Step intent and Scope guardrails, shared progress facts** — `plan_tool/convergence.py` owns display of supplied evidence. The loop owns interpretation and control flow.
- **The plan’s Audit guardrails, fact coverage** — Test that each required fact reaches the summary in order while leaving incidental wording and layout flexible. The fixed graceful-stop note is part of the step contract.
- **The plan’s Expected placement, dependency direction** — Keep `plan_tool/convergence.py` free of runtime first-party imports.
- **The plan’s Out of scope, behavior and data boundaries** — Limit the changes to console formatting and the read-only stop view within the two declared files.

## Deferred

- Create round output in `plan_tool/create.py`’s `_converge_create_plan()` — Step 2 owns that wiring.
- Detail round output in `plan_tool/detail.py`’s `emit_detail_findings_summary()` and its quality loop — Step 3 owns that wiring, including the inherited split and merge routes.
- Completeness repair output in `plan_tool/cli/completeness_phases.py`’s `_run_iterate_convergence_loop()` and audit-closing output in `plan_tool/cli/completeness_cmd.py`’s `finalize_completeness_run()` — Steps 4 and 5 own those displays, respectively.
