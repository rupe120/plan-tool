> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Honor one stop request across the iterative completeness audit

<!-- plan-tool:detail-format-version: 1 -->

## Summary

An iterative completeness audit honors a stop request after the active sampler pass, apply round, or per-step purity check finishes. Use one request state across `plan_tool/cli/completeness_cmd.py`, `plan_tool/cli/completeness_phases.py`, and `plan_tool/review.py`, including when an authoring parent supplies it. Offer sampler continuation only when the current pass has a confirmed resumable save. Report unfinished work as incomplete and preserve the evidence’s verdict when all requested work finishes.

## Table of Contents

- [Summary](#summary) — What the operator gets when an audit stops.
- [Table of Contents](#table-of-contents) — Where to find the contract and checks.
- [Why](#why) — Where the current control flow starts more work.
- [Input](#input) — The request lifecycle, checkpoint identity, and parent result channels.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files.
- [Implementation](#implementation) — Stop boundaries, continuation, and final reporting.
- [Tests](#tests) — Headless cases for sampling, applying, and reporting.
- [Acceptance criteria](#acceptance-criteria) — Observable results for review.
- [References](#references) — The plan and audit contracts.
- [Applicable guardrails](#applicable-guardrails) — Lock ownership, headless operation, and model calls.
- [Deferred](#deferred) — Parent command wiring and operator documentation.

## Why

`plan_tool/review.py:audit_plan_until_stable()` saves continuing passes and cleans up sampler checkpoints on terminal completion. `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()` can then enter deterministic apply rounds, and `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` can start purity checks or sample when the loop returns without audit evidence. A stop at one boundary needs to reach the later phases so they keep the work already done, avoid starting another model call, and report which work is still pending.

## Input

- **Shared request.** Step 1 supplies the lock-owned request lifecycle and continuation formatter. Step 2 keeps the request out of participating Git bookkeeping. Use the landed interfaces from those steps.
- **Sampler recovery.** `plan_tool/review.py:_sampler_resume_identity()` matches the audit input fingerprint, effective pass cap, dry rounds, novelty threshold, counting rule, backend, and resolved model. Use the existing writer and restore path to establish what can resume.
- **Parent result.** `plan_tool/cli/authoring.py:_run_completeness_tail()` passes sinks for next steps, the final qualified result, and the blocking verdict. The audit supplies a consistent disposition through those channels, including when the parent supplies the request.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/review.py` — Observe the request at sampler boundaries and report whether the current boundary is resumable.
  - `plan_tool/cli/completeness_phases.py` — Carry the stop through iteration, apply, purity, and result presentation.
  - `plan_tool/cli/completeness_cmd.py` — Own standalone request setup, accept a parent request, and use the resulting completion state in finalization.
  - `tests/test_review.py` — Exercise the sampler save, restore, and terminal paths.
  - `tests/cli/test_completeness_cmd.py` — Exercise the command boundaries and verify text, JSON, and parent advice.

## Implementation

**Foundational logic** — Honor one request at a completed work boundary, then report from the evidence available at that boundary.

### Required behavior

- **Use one request under the selected checkout’s lock.** In `plan_tool/cli/completeness_cmd.py:cmd_completeness()`, initialize the standalone request after `_lock_selected_plan_checkout()` (outside Git, after taking the selected project root's existing mutation lock, which that helper does not acquire) and before audit work. A parent-supplied request must pass through by identity without another initialization, stale-file clear, or announcement. The one-shot route must leave request state alone.
- **Finish the sampler pass before stopping.** In `plan_tool/review.py:audit_plan_until_stable()`, finish pass accounting and determine whether the sampler has reached its existing terminal condition. If another pass is due, attempt the existing in-progress checkpoint save and observe the request at that boundary. When honored, retain the in-progress checkpoint, return the accumulated evidence as unfinished, and skip terminal checkpoint cleanup, further sampling, and entry to the apply loop.
- **Use the save result to decide whether to offer continuation.** Base the hint on confirmation that the current boundary produced a resumable checkpoint. A checkpoint already on disk or a telemetry event is insufficient. If the save fails or the checkpoint cannot be restored, keep the stop and its diagnostic and omit a sampler resume command.
- **Preserve the exact recovery selection.** A sampler resume command must target the same plan and checkout, reproduce the effective backend, resolved model, and sampling settings used by `_sampler_resume_identity()`, and include `--no-reuse-audit`. Preserve requested work such as `--purity` so resuming sampling can still finish the audit the caller requested. `plan_tool/cli/completeness_cmd.py:_resolve_audit_reuse()` runs before fresh sampling, so the opt-out matters even when an older final still matches the plan.
- **Keep natural sampler completion terminal.** When the pass reaches an existing terminal condition, preserve terminal checkpoint transition and cleanup and carry the actual sample result into finalization. Honor the request before any further audit work and derive guidance from the saved result. Whether the sample qualifies still depends on its evidence and freshness.
- **Finish the active apply round.** In `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop()`, use the boundary around `record_iteration()` after the existing apply, validation, and required bookkeeping. Honor the request before dispatching another round and retain completed edits through normal report, commit, and lock cleanup. Existing apply failures retain their failure outcome.
- **Finish the active purity check.** In `plan_tool/cli/completeness_phases.py:_collect_purity_split_findings()`, keep the current step’s results and existing cache bookkeeping, then stop before beginning another eligible check. Track whether requested eligible checks remain so a request on the last check preserves the completed evidence’s verdict. Existing scan failures and budget skips still use their coverage rules.
- **Make finalization respect the work left.** In `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()`, an honored request must suppress a new purity scan and the `_sample_conceptual_audit()` fallback, including when the outcome carries no fresh recommendations. Keep local checks, reporting, and normal cleanup. An unfinished conceptual sample must remain ineligible as a completed audit. If purity work is still pending, retain the conceptual sample and mark the whole audit incomplete in the saved and rendered text, JSON, and parent advice. When all requested work finishes, apply the existing evidence, freshness, and finding rules regardless of the stop reason.
- **Use the existing result channels.** Feed the same disposition into qualification, blocking verdict, `_render_completeness_json()`, and `_persist_and_present_report()`. Use the parent sinks for the incomplete verdict and any valid continuation. With an unfinished audit, guidance must not advance the authoring pipeline as though the audit were complete.

### Recommended approach

- Extend the existing boundary results with the minimum facts the next phase needs. `_IterateOutcome` already carries audit evidence into finalization, and the sampler already has a coverage output and a save path. Use those seams so the finalizer can tell whether sampling ended, whether a sampler continuation is usable, and whether requested purity work remains. Inferring all three from a single stop reason would lose the distinction between a failed save, a natural sampler finish, and a partially completed purity scan.
- Keep the fallback sampler call in `plan_tool/cli/completeness_phases.py:_sample_conceptual_audit()` compatible with callers that supply no request. Keep the purity cache boundary in `plan_tool/detail.py:_cached_purity_findings()` and place the stop check in the completeness phase that owns the per-step loop.

## Tests

Use temporary checkouts, fake invokers, and request creation at controlled boundaries. In `tests/test_review.py`, extend `TestAuditSamplerCheckpoints`. In `tests/cli/test_completeness_cmd.py`, exercise the iterative command path and extend `TestFinalizeCompletenessRun` for finalization cases.

### Tests for this step

- `test_sampler_stop_saves_current_pass_and_restores_at_next_pass` — A request during a continuing pass keeps that pass’s evidence, skips the next call, and restores the real checkpoint at the next pass.
- `test_sampler_stop_with_failed_current_save_omits_resume` — A failed save still stops sampling, even with an older checkpoint on disk, and yields no sampler resume command.
- `test_sampler_stop_on_natural_finish_keeps_terminal_cleanup` — A request on the terminal pass uses normal checkpoint cleanup and preserves the sample’s actual coverage.
- `test_iterative_audit_uses_one_lock_owned_request` — Standalone setup announces once under the selected lock, and an injected parent request is used without resetting or announcing it again.
- `test_stopped_sampler_bypasses_apply_and_finalizer_calls` — After a continuing sampler pass stops, no apply round, purity check, or fallback sample starts, and the partial evidence does not qualify as completed.
- `test_sampler_resume_bypasses_older_final_with_matching_settings` — The emitted continuation preserves effective backend, model, sampling settings, and requested purity, and reaches checkpoint restoration despite a reusable final.
- `test_apply_stop_finishes_round_and_keeps_edits` — A request during an apply round keeps that round’s edits and normal bookkeeping without starting another round or finalization model work.
- `test_apply_failure_keeps_failure_with_request_pending` — An apply failure follows its existing failure and recovery route when a request is pending.
- `test_pending_purity_reports_incomplete_to_every_consumer` — A request before or during the scan keeps available evidence, skips pending checks, and reports incompleteness in text, JSON, and the parent result and advice.
- `test_stop_after_all_requested_work_preserves_evidence_verdict` — A stop on the last eligible purity check or at a terminal boundary with no work pending preserves the evidence’s verdict, including when the evidence contains findings.
- `test_one_shot_audit_leaves_request_untouched` — The one-shot audit keeps its normal sampling and reporting behavior with a request present.

Every listed case must pass before this step is finished. Verify the new tests by temporarily breaking the boundary or reporting behavior they pin and confirming they fail.

## Acceptance criteria

- One lock-owned request covers an iterative audit from sampling through finalization, whether the command starts it or receives it from a parent.
- A request during a continuing sampler pass retains the confirmed checkpoint and stops before another pass or an apply round. A failed checkpoint save reports the stop without advertising sampler resume.
- The sampler continuation restores the same audit with an older final present. A naturally terminal sampler follows normal cleanup and uses its saved result for guidance.
- A request during apply or purity preserves the active unit’s completed work and prevents another unit from starting.
- Text, JSON, and parent advice report incomplete work consistently. A partial sample never qualifies as completed, and pending purity leaves the conceptual evidence available.
- With all requested work finished, the evidence determines the verdict. An honored stop starts neither a finalization purity scan nor fallback sampling. One-shot audits retain their existing behavior.

## References

- [Iteration 03 Graceful Stop](../../2-iteration-03-graceful-stop.md) — Step 4’s contract and the handoff to parent authoring steps.
- [Iteration](../../../../ITERATION.md#how-the-loop-terminates) — Existing loop stop and exit behavior.
- [Audit recovery](../../../../how-to/recovery/audit.md#sampler-resume-decline-and-discard) — Final reuse precedence, checkpoint identity, and terminal cleanup.
- [Qualified audit results](../../../../how-to/pipeline/audit.md#reading-the-final-qualified-result) — How final evidence drives the verdict and operator guidance.

## Applicable guardrails

- **The plan’s Scope guardrails, mutation lock** — Initialize and consume the request only under the selected checkout’s mutation lock. Nested phases use the state already owned by the invocation.
- **The plan’s Scope guardrails, headless operation** — Observe the request without prompting and preserve existing confirmation routes.
- **The plan’s Audit guardrails, model calls** — Observe the request at the caller’s work boundary. Let an active backend call finish and use the evidence already collected for reporting.
- **The plan’s Out of scope, request ownership and stop rules** — Use step 1’s checkout-scoped request and the audit’s existing continuation policy.

## Deferred

- Parent command wiring — Steps 5 and 6 own passing the parent request into the audit and using the returned disposition in their authoring flows.
- Operator documentation — The plan’s documentation step owns the user-facing procedure.
