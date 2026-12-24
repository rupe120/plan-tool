> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Thread `run_logger` and `receipt_phase` into the deep bullet path

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step extends `plan_tool/launcher.py:_run_deep_for_step` with optional keyword-only `run_logger` and `receipt_phase` parameters (default `None`) and updates `verify_plan` to pass through the values it already receives from the logged verify-all CLI when it runs the deep pass after a zero-exit rollup reconcile. Runtime behavior stays the same: no rejection classification, no `model_failure_receipt` events, and no change to verdicts or bullet results. `tests/test_launcher.py` gains a monkeypatch capture test on the deep path plus keeps the existing default-`None` verdict regression test.

## Table of Contents

- [Summary](#summary) — Outcome and files at a glance.
- [Why](#why) — Why the deep loop needs the same hooks as rollup before step 2 emits receipts.
- [Input](#input) — What `verify_plan` already gets from the CLI and what this step must not use yet.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Signature, forwarding site, and what must stay unchanged.
- [Tests](#tests) — New capture test and preserved regression.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Contracts and call-chain docs.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Work intentionally left to later steps.

## Why

Logged `verify-all --rollup --deep` already opens a run log in `plan_tool/cli/review_cmd.py` and passes `run_logger` and `receipt_phase="verify_rollup"` into `verify_plan`, which forwards them to `run_all_done_steps` for each reconcile call. Per-bullet deep work lives in `_run_deep_for_step`, which today never sees those arguments, so step 2 cannot emit receipts on bullet failures without this plumbing. This step only makes the parameters reachable inside the deep helper; it does not change how failures are classified or what the operator sees on stdout or exit code.

## Input

- **`verify_plan` signature** (`plan_tool/launcher.py:verify_plan`) already declares `run_logger: Optional[RunLogWriter] = None` and `receipt_phase: Optional[str] = None` and documents that defaults mean no model-failure receipt emission on paths that use them.
- **Logged verify-all caller** (`plan_tool/cli/review_cmd.py:_cmd_verify_body`) wraps the rollup in `_audit_sink(run_logger, "verify_rollup")` and calls `verify_plan(..., deep=args.deep, run_logger=run_logger, receipt_phase="verify_rollup")`. Aliases that share this body inherit the same kwargs when `--deep` is set.
- **Deep entry condition inside `verify_plan`**: deep runs only when `deep and not dry_run` and the per-step reconcile `RunResult` has `exit_code == 0` (the loop skips deep for non-zero reconcile exits).
- **This step must not call** `_verify_all_failure_receipt_enabled`, `_record_verify_all_failure_receipt`, `store_model_response_sidecar`, or any run-log event writer from `_run_deep_for_step` — those are step 2’s job.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/launcher.py` — extend `_run_deep_for_step`; pass `run_logger` and `receipt_phase` from the deep branch in `verify_plan`.
  - `tests/test_launcher.py` — add a capture test in the verify/deep test area; leave `test_verify_plan_default_run_logger_and_receipt_phase_preserve_verdicts` in place (extend only if the deep-forwarding case needs the same invoker/fixture pattern).

## Implementation

### What changes

- **`_run_deep_for_step`** gains two keyword-only parameters after the existing keyword parameters (one way: `run_logger: Optional["RunLogWriter"] = None` and `receipt_phase: Optional[str] = None`, mirroring `verify_plan` / `run_all_done_steps`).
- **`verify_plan`** passes its own `run_logger` and `receipt_phase` into `_run_deep_for_step` on the `deep and not dry_run` path for steps whose reconcile exit was 0.

### What does not change

- **Bullet loop body** — `render_prompt` with `mode="reconcile-deep"`, `invoker(prompt)`, `parse_deep_verdict`, `UNKNOWN` when parse returns `None` or exit code is non-zero, and rollup of `status` / `passed` / `verdict_line` from bullet results.
- **No new imports or calls** into receipt helpers in this step. At completion, `_run_deep_for_step` must not reference `_record_verify_all_failure_receipt` or `_verify_all_failure_receipt_enabled` (grep check in acceptance criteria).
- **Parameters are plumbing only** for step 2: the deep function may accept `run_logger` and `receipt_phase` without reading them yet (underscore-prefix locals are unnecessary if the signature alone satisfies the linter; unused parameters are acceptable when the next step will use them).

### Call sites (closed set)

- **Production:** only `verify_plan` calls `_run_deep_for_step` (`plan_tool/launcher.py`). No other module needs edits; keyword defaults keep the signature backward compatible.
- **Tests:** `tests/test_launcher.py` calls `_run_deep_for_step` directly in `TestVerifyDeep::test_deep_reconcile_refuses_an_unsupported_detail_marker` — that call must keep working with no new required arguments.

### Design choice

- **Chosen:** forward the same `run_logger` and `receipt_phase` object/str values `verify_plan` already holds, without opening a new run log inside the launcher.
- **Rejected:** having `_run_deep_for_step` open its own `RunLogWriter` when `run_logger` is missing — the plan’s “Out of scope” forbids new library entrypoints that create run logs on direct API use; silence stays the default when callers omit the logger.

### Gotchas

- **Forwarding is only on the deep path** — reconcile-only `verify_plan` calls already forward to `run_all_done_steps` via `test_verify_plan_forwards_run_logger_and_receipt_phase_to_run_all_done_steps`; this step adds the parallel proof for `deep=True`.
- **Do not treat “parameters present” as “emit receipts”** — `tests/test_run_log_call_coverage.py:CALLER_BOUND_SITES` already binds `_run_deep_for_step` under `verify_rollup`; this step satisfies the binding for kwargs only, not for new JSONL lines.
- **Preserve `test_contract_miss_treated_as_unknown`** and the rest of `TestVerifyDeep` — deep verdict semantics must remain green with and without explicit `run_logger=None`.

## Tests

Green-before-done: every test listed here must pass before the step is done.

### Tests for this step

- **`test_verify_plan_forwards_run_logger_and_receipt_phase_to_run_all_done_steps`** (existing in `TestVerifyPlan`) — unchanged; still pins reconcile forwarding.
- **`test_verify_plan_default_run_logger_and_receipt_phase_preserve_verdicts`** (existing in `TestVerifyPlan`) — unchanged; omitted vs explicit `None` for `run_logger` / `receipt_phase` yields identical verdict tuples.
- **`test_verify_plan_deep_forwards_run_logger_and_receipt_phase_to_run_deep_for_step`** (new) — monkeypatch `plan_tool.launcher._run_deep_for_step` with a capture wrapper; call `verify_plan(..., deep=True, run_logger=<sentinel>, receipt_phase="verify_rollup", ...)` with a fixture plan that triggers at least one deep bullet (reuse `_setup_deep_plan` / patterns from `TestVerifyDeep`); assert captured kwargs include the same sentinel and `"verify_rollup"`. The wrapper should delegate to the real function (or return a fixed outcome) so the test primarily asserts kwargs, not receipt side effects.
- **All existing `TestVerifyDeep` cases** — must stay green without passing `run_logger` / `receipt_phase`, proving defaults preserve today’s deep verdict behavior.

## Acceptance criteria

- `_run_deep_for_step` accepts keyword-only `run_logger` and `receipt_phase`, each defaulting to `None`.
- When `verify_plan` runs the deep branch (`deep=True`, not `dry_run`, reconcile `exit_code == 0`), its `_run_deep_for_step` call passes the same `run_logger` and `receipt_phase` values `verify_plan` received.
- `rg '_record_verify_all_failure_receipt|_verify_all_failure_receipt_enabled' plan_tool/launcher.py` shows no references inside `_run_deep_for_step` (those calls remain only on existing rollup paths).
- `test_verify_plan_deep_forwards_run_logger_and_receipt_phase_to_run_deep_for_step` passes.
- `test_verify_plan_default_run_logger_and_receipt_phase_preserve_verdicts` still passes.
- Full deep verdict matrix in `TestVerifyDeep` (including `test_contract_miss_treated_as_unknown`) passes with no changes to expected `status`, `passed`, or bullet verdict tokens.
- No edits outside `plan_tool/launcher.py` and `tests/test_launcher.py`.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt`](../../DATA_CONTRACT.md) — Receipt shape and the note that `_run_deep_for_step` is not yet a producer; read for step 2, not implemented here.
- [`plan_tool/launcher.py`](../../../plan_tool/launcher.py) — `verify_plan`, `_run_deep_for_step`, `parse_deep_verdict`; rollup receipt helpers exist but stay unused on the deep path in this step.
- [`plan_tool/cli/review_cmd.py`](../../../plan_tool/cli/review_cmd.py) — `_cmd_verify_body` shows `receipt_phase="verify_rollup"` and logged `verify_plan` invocation.
- [`tests/test_run_log_call_coverage.py`](../../../tests/test_run_log_call_coverage.py) — `CALLER_BOUND_SITES` entry for `_run_deep_for_step` / `verify_rollup`.
- [`plan_tool/prompts/reconcile-deep.md`](../../../plan_tool/prompts/reconcile-deep.md) and [`plan_tool/response_contract.py`](../../../plan_tool/response_contract.py) — deep bullet contract unchanged this step.

## Applicable guardrails

- **Plan scope guardrails — allowed behavior** — Rollup verdicts, bullet results, `--fail-on-findings`, and exit codes must not change; this step only adds unused parameters and forwarding.
- **Plan scope guardrails — prohibitions** — No raw model text in run-log JSONL, no new receipt fields/phases, no retry loop, no new classification of bullet failures, no coercion of `is_error`, no `malformed-findings` on deep replies.
- **Plan audit guardrails** — Do not add gates or exit-code changes keyed on receipts; do not treat parseable `PASS`/`FAIL`/`UNKNOWN`, skipped deep, or `--dry-run` as receipt gaps (this step emits none anyway).
- **Plan “Out of scope”** — No receipt emission from bullet calls yet; no changes to `tests/cli/test_review_cmds.py` (step 3); no doc updates in this step.

## Deferred

- **Receipt emission inside `_run_deep_for_step`** — step 2; requires `_verify_all_failure_receipt_enabled`, `_record_verify_all_failure_receipt`, and sidecar writes.
- **CLI run-log receipt tests for deep bullet failures** — step 3 (`tests/cli/test_review_cmds.py:TestVerifyAllCmdRunLogReceipts`).
- **Documentation and backlog bookkeeping** — later plan steps (`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, `changelog.d/`).
