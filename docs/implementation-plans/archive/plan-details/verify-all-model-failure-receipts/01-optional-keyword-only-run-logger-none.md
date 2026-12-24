> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Thread `run_logger` and `receipt_phase` into verify-all orchestrators

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds optional keyword-only `run_logger=None` and `receipt_phase=None` to `plan_tool/launcher.py:run_all_done_steps` and `plan_tool/launcher.py:verify_plan`, and forwards both from the verify-all CLI bodies that already open a run log. `_cmd_review_all_body` passes them into `run_all_done_steps` with `receipt_phase="review_sweep"`; `_cmd_verify_body` passes them into `verify_plan` with `receipt_phase="verify_rollup"`, and `verify_plan` must forward both into its internal `run_all_done_steps` call. No `model_failure_receipt` events, sidecar writes, or change to per-step results, rollup lines, or exit codes — only references are threaded so step 2 can emit receipts without another signature pass. Existing `tests/test_launcher.py` call sites stay unchanged on defaults.

## Table of Contents

- [Summary](#summary) — outcome and primary files at a glance
- [Why](#why) — what is missing today and why this step comes first
- [Input](#input) — contracts this step reads from callers
- [Files (creates vs edits)](#files-creates-vs-edits) — which paths change
- [Implementation](#implementation) — signatures, forwarding, and constraints
- [Tests](#tests) — cases and the green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — docs and precedents to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly later work

## Why

`plan-tool verify-all` (including `review-all`, `reconcile-all`, and `verify` / `--rollup`) already opens a `RunLogWriter` through `plan_tool/cli/review_cmd.py:_run_logged_audit` and binds `plan_tool/cli/review_cmd.py:_audit_sink` around each audit with phases `review_sweep` or `verify_rollup`. That binding records `claude_call_end` / token fields via the shell sink, but `run_all_done_steps` and `verify_plan` never receive the writer or a stable phase label for terminal failure receipts. Step 2 will classify rejections and call `RunLogWriter.model_failure_receipt` inside `run_all_done_steps`; threading `run_logger` and `receipt_phase` first keeps that work a behavior add in one function and lets unit tests stub a fake logger at the launcher boundary without driving the full CLI.

## Input

- **`run_logger` from `_cmd_review_all_body` / `_cmd_verify_body`** — same optional `RunLogWriter` instance `_run_logged_audit` opens when the command is logged. The CLI already wraps the invoker with `_audit_sink(run_logger, …)`; this step passes the same object into launcher so step 2 can emit receipts on the same `run_id` / slug. Do not open a second log inside launcher when the CLI already passed a writer.
- **`receipt_phase` literals** — fixed strings that must match the `_audit_sink` phase for that command path: `"review_sweep"` for `--mode` sweeps (`_cmd_review_all_body`), `"verify_rollup"` for rollup (`_cmd_verify_body` → `verify_plan`). Step 2 will copy this value into `model_failure_receipt`'s `phase` field per `DATA_CONTRACT.md`; alignment with `_audit_sink` keeps receipt rows consistent with the bound shell sink for the same subprocess.
- **Defaults mean “no receipt lane”** — `run_logger=None` and `receipt_phase=None` together tell step 2’s gate to skip emission (library callers, tests, and any path without an explicit phase). This step does not implement that gate; it only makes the values reachable.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/launcher.py` — add keyword-only `run_logger=None` and `receipt_phase=None` on `run_all_done_steps` and `verify_plan`; forward both from `verify_plan` into its `run_all_done_steps(...)` call. Do not call receipt or sidecar APIs in this step.
  - `plan_tool/cli/review_cmd.py` — in `_cmd_review_all_body`, pass `run_logger=run_logger` and `receipt_phase="review_sweep"` into `run_all_done_steps`; in `_cmd_verify_body`, pass `run_logger=run_logger` and `receipt_phase="verify_rollup"` into `verify_plan`.
  - `tests/test_launcher.py` — add forwarding and no-emission cases; leave existing `run_all_done_steps` / `verify_plan` invocations unchanged so default kwargs preserve behavior.

## Implementation

### Hard requirements

- **Both parameters are keyword-only with defaults `None`** on `run_all_done_steps` and `verify_plan`. Place them with the existing keyword-only options (`invoker`, `max_steps`, `dry_run`, `reporter`, and on `verify_plan` also `deep`).
- **`verify_plan` forwards** `run_logger` and `receipt_phase` into its internal `run_all_done_steps` call together with today’s arguments (`mode="detail-reconcile"`, etc.). Do not thread them into `plan_tool/launcher.py:_run_deep_for_step` in this step.
- **`_cmd_review_all_body`** passes `run_logger` and `receipt_phase="review_sweep"` into `run_all_done_steps` inside the existing `_audit_sink(run_logger, "review_sweep")` block.
- **`_cmd_verify_body`** passes `run_logger` and `receipt_phase="verify_rollup"` into `verify_plan` inside the existing `_audit_sink(run_logger, "verify_rollup")` block.
- **No receipt emission** — must not call `RunLogWriter.model_failure_receipt`, `plan_tool/model_response_sidecar.py:store_model_response_sidecar`, or `_record_reconcile_failure_receipt` / `_record_step_failure_receipt` from `run_all_done_steps` or `verify_plan` in this step. A non-null `run_logger` may be accepted and forwarded only.
- **Behavior parity when defaults are used** — `run_all_done_steps` and `verify_plan` with omitted `run_logger` and `receipt_phase` must return the same `RunResult` / `VerifyVerdict` lists, exit handling, progress reporting, and exceptions as HEAD. No change to `summarize_findings`, rollup status rules, `--fail-on-findings`, or CLI printing.

### Suggested approach

- **Typing:** reuse the existing `run_step` pattern — `run_logger: Optional["RunLogWriter"] = None` (forward reference already used in `plan_tool/launcher.py`). Type `receipt_phase` as `Optional[str] = None`; step 2 owns interpretation, not validation, in this step.
- **Bodies of `run_all_done_steps` / `verify_plan`:** signature + forward from `verify_plan` is enough. Avoid new branches on `run_logger` or `receipt_phase` except what forwarding requires. Do not set `_run_logger_var` from these parameters (that context var remains `run_step`-owned).
- **Docstrings:** add one line on each public function that `run_logger` and `receipt_phase` are optional, default to no failure-receipt emission, and exist for the logged verify-all CLI path — enough for step 2 to find the seam.

### Call sites (zero-diff unless listed)

| Caller | Action |
| --- | --- |
| `plan_tool/cli/review_cmd.py:_cmd_review_all_body` | **Edit** — pass `run_logger` and `receipt_phase="review_sweep"`. |
| `plan_tool/cli/review_cmd.py:_cmd_verify_body` | **Edit** — pass `run_logger` and `receipt_phase="verify_rollup"` into `verify_plan`. |
| `plan_tool/launcher.py:verify_plan` | **Edit** — forward both into `run_all_done_steps`. |
| `tests/test_launcher.py` (all existing invocations) | **No change** — defaults preserve behavior. |
| `plan_tool/__init__.py` / `plan_tool/cli/app.py` re-exports | **No change** — signatures are backward compatible. |
| Direct library use | **No change** — defaults preserve behavior. |

**Rejected alternative:** opening a `RunLogWriter` inside `run_all_done_steps` when `run_logger is None`. Conflicts with the plan fence against opening a run log on direct launcher calls and duplicates `_run_logged_audit`.

### Invariants to preserve

- **`_audit_sink` stays caller-owned** — do not move shell sink binding into `run_all_done_steps`; `tests/test_run_log_call_coverage.py` `CALLER_BOUND_SITES` already maps `run_all_done_steps` to `review_sweep` and `verify_plan` (plus `_run_deep_for_step` under `verify_rollup`).
- **`dry_run=True`** — still returns rendered prompts in `stdout` with no subprocess; threaded parameters must not change dry-run output.
- **`MUTATING_MODES` guard** — unchanged; invalid `mode` still raises `LauncherError` before any loop.
- **Deep rollup** — `--deep` still calls `_run_deep_for_step` without new parameters; per-bullet receipts stay out of scope.

### Foundational logic

The focused property is **reachability**: the verify-all CLI’s open `RunLogWriter` and the phase string that names the audit (`review_sweep` vs `verify_rollup`) must be the same values visible inside `run_all_done_steps` before step 2’s failure classification runs. `verify_plan` is a thin wrapper; forwarding through it is required so rollup and `--mode` share one emission site in step 2. No other producers (`_run_deep_for_step`, `reconcile-plan`, walks) are in scope for this step.

## Tests

Green-before-done gate: every test under [Tests for this step](#tests-for-this-step) must pass before the step is done, then run the plan’s `test_command` when practical. Existing `TestRunAllDoneSteps` and `TestVerifyPlan` cases must stay green without editing their call sites.

### Tests for this step

- `test_verify_plan_forwards_run_logger_and_receipt_phase_to_run_all_done_steps` — monkeypatch `plan_tool.launcher.run_all_done_steps` to capture kwargs; call `verify_plan` with a sentinel `run_logger` and `receipt_phase="verify_rollup"`; assert both keyword arguments match what was passed to `verify_plan`.
- `test_run_all_done_steps_with_run_logger_and_receipt_phase_emits_no_model_failure_receipt` — fake invoker returning a fixed stdout; pass a stub `run_logger` whose `model_failure_receipt` raises if called, plus `receipt_phase="review_sweep"`; assert results match the no-logger call and the stub was never invoked (step 1 must not emit).
- `test_verify_plan_default_run_logger_and_receipt_phase_preserve_verdicts` — one small done-step fixture and fake invoker: compare `verify_plan(...)` with omitted kwargs versus explicit `run_logger=None, receipt_phase=None`; assert equal verdict lists (status, `verdict_line`, `exit_code`). Name the test so it states **defaults preserve today’s rollup output**, not only that the call succeeds.

Reuse patterns from `tests/test_launcher.py:TestRunAllDoneSteps` and `TestVerifyPlan` (fake invoker, `tmp_path` plan fixtures).

## Acceptance criteria

- `run_all_done_steps` and `verify_plan` each expose keyword-only `run_logger=None` and `receipt_phase=None`.
- `_cmd_review_all_body` passes `run_logger` and `receipt_phase="review_sweep"` into `run_all_done_steps`.
- `_cmd_verify_body` passes `run_logger` and `receipt_phase="verify_rollup"` into `verify_plan`, and `verify_plan` forwards both into `run_all_done_steps`.
- With default `None` kwargs, launcher outputs match pre-step behavior for the parity fixture in the new test and all unmodified tests in `tests/test_launcher.py` still pass.
- `rg 'model_failure_receipt|store_model_response_sidecar' plan_tool/launcher.py` shows no new calls inside `run_all_done_steps` or `verify_plan` (helpers like `_record_step_failure_receipt` may already exist for `run_step` only).
- No edits to `tests/test_launcher.py` that add `run_logger=` or `receipt_phase=` to pre-existing test invocations unless a test’s purpose is explicitly to cover the new kwargs.

## References

- [BUG_BACKLOG.md — model-backed commands terminal failure receipt entry](BUG_BACKLOG.md) — backlog item the plan closes when shipped
- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — `phase` and `attempt` fields step 2 will set (read only; do not implement here)
- [plan_tool/launcher.py — `run_all_done_steps`, `verify_plan`, `findings_output_is_valid`, `_run_deep_for_step`](plan_tool/launcher.py) — orchestration and step 2 classification anchor
- [plan_tool/cli/review_cmd.py — `_cmd_review_all_body`, `_cmd_verify_body`, `_audit_sink`, `_run_logged_audit`](plan_tool/cli/review_cmd.py) — where the writer is opened and phases are bound
- [tests/test_run_log_call_coverage.py — `CALLER_BOUND_SITES`](tests/test_run_log_call_coverage.py) — caller-bound logging for verify-all paths
- [docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md](docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md) — same “thread first, emit later” shape on the reconcile-plan slice
- [docs/implementation-plans/2-verify-all-model-failure-receipts.md — steps 2–3](docs/implementation-plans/2-verify-all-model-failure-receipts.md) — emission and CLI proof that consume these parameters

## Applicable guardrails

- **Plan intent and scope guardrails** — thread references only; must not change verify-all reports, rollup verdicts, `--fail-on-findings`, or exit codes, and must not put raw reply, prompt, or findings text in run-log JSONL.
- **Plan “Out of scope”** — no receipt emission, no sidecar disposition, no shared reason vocabulary, no retry loop, no `findings_output_is_valid` gate change, no `is_error` coercion, no `_run_deep_for_step` threading, and no opening a run log on direct launcher calls without a CLI parent.
- **Plan “Audit guardrails”** — detail and tests must not require receipts or outcome gates in this step; success and `dry_run` stay receipt-free.
- **Plan “Expected placement”** — CLI already opens the logger; this step completes the missing pass into `run_all_done_steps` (directly or via `verify_plan`).

## Deferred

- `model_failure_receipt` and sidecar writes inside `run_all_done_steps` — step 2 (`depends_on` this step).
- CLI JSONL / redaction / outcome parity tests on real `verify-all` commands — step 3 (`tests/cli/test_review_cmds.py`).
- Per-bullet `--deep` receipts on `plan_tool/launcher.py:_run_deep_for_step` — plan out of scope.
- Passing `run_logger` / `receipt_phase` from any non-CLI entry point — not required until a future producer explicitly opts in.
- Consolidating verify-all receipt emission with `plan_tool/launcher.py:_record_reconcile_failure_receipt` (`run_step` / `_run/` namespace) — step 2 uses the verify-all identity and phase rules from the plan body, not the run-step helper.
