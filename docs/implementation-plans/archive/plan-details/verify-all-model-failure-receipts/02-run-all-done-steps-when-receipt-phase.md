> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Emit verify-all `model_failure_receipt` from `run_all_done_steps`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

When step 1 has threaded `run_logger` and `receipt_phase` into `plan_tool/launcher.py:run_all_done_steps`, this step classifies each per-step model rejection (non-zero exit, invoker raise, or exit 0 without a usable findings block) and records one terminal redacted `model_failure_receipt` per rejection on the logged verify-all path. Sidecars use `plan_tool/model_response_sidecar.py:store_model_response_sidecar` with `producer_slug` equal to the run log’s plan slug and identity `{run_id}-verify-all-step{NN}-attempt1` under `.plan-tool/parse-failures/<plan-slug>/`; receipts use the caller’s `receipt_phase` and `attempt` 1. The work lives in `plan_tool/launcher.py` only (plus unit tests in `tests/test_launcher.py`). It must not route through `plan_tool/launcher.py:_record_reconcile_failure_receipt` (that path uses `_run/` and `claude_call` for `run_step`). Per-step `RunResult` lists, rollup handling, reports, and exit codes stay as they are today.

## Table of Contents

- [Summary](#summary) — outcome, files, and the main design choice
- [Why](#why) — gap today and why this step follows step 1
- [Input](#input) — contracts and parameters this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — paths that change
- [Implementation](#implementation) — classification, sidecar, receipt, and invariants
- [Tests](#tests) — cases and green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — docs and precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly later work

## Why

`plan-tool verify-all` (including `review-all`, `reconcile-all`, and rollup via `verify`) already opens a `RunLogWriter` and binds `plan_tool/cli/review_cmd.py:_audit_sink` so shell traffic lands in JSONL, but `run_all_done_steps` still drops rejected replies on the floor: no sidecar, no `model_failure_receipt`. Step-scoped reconcile and `reconcile-plan` already persist terminal receipts; verify-all is the missing producer named in the plan and BUG_BACKLOG. Step 1 only forwards `run_logger` and `receipt_phase`; this step adds the classification and persistence inside the sweep loop without changing what operators see in reports or exit codes.

## Input

- **Step 1 — threaded parameters** — `run_all_done_steps` and `verify_plan` expose keyword-only `run_logger=None` and `receipt_phase=None`. The logged CLI passes `receipt_phase="review_sweep"` from `plan_tool/cli/review_cmd.py:_cmd_review_all_body` and `receipt_phase="verify_rollup"` from `_cmd_verify_body` through `verify_plan`. Defaults mean no receipt lane; this step must not open its own run log.
- **`RunLogWriter` identity** — emission requires `getattr(run_logger, "repo_root", None)`, `slug`, and `run_id` all present (same completeness bar as `plan_tool/launcher.py:_record_reconcile_failure_receipt` for slug/run_id, plus `repo_root` as in `plan_tool/launcher.py:_record_step_failure_receipt`). Missing any field is a silent no-op.
- **`receipt_phase`** — copied verbatim into `RunLogWriter.model_failure_receipt`’s `phase` argument so receipts align with the `_audit_sink` phase for that command (`review_sweep` or `verify_rollup`).
- **Closed reasons (module constants)** — reuse `plan_tool/launcher.py:REASON_INVOKE`, `REASON_INVOKER_RAISED`, and `REASON_MALFORMED_FINDINGS` already defined beside the reconcile helpers; do not add new reason strings.
- **Validity** — `plan_tool/launcher.py:findings_output_is_valid` judges only the `stdout` string returned from `invoker(prompt)`, not `plan_tool/launcher.py:_invoker_stats(invoker).final_text` (mirror `run_step`’s non-mutating branch comment at the malformed-findings call site).
- **Retained reply** — `reply = _invoker_stats(invoker).final_text or stdout` for sidecar bytes; pass `None` to `store_model_response_sidecar` when `len(reply) == 0` (`no-response`, no sidecar file). A whitespace-only reply is non-empty length and must be retained (same rule as `plan_tool/roadmap.py:record_model_failure_receipt`).
- **Sidecar and receipt API** — `store_model_response_sidecar` then `RunLogWriter.model_failure_receipt` per `DATA_CONTRACT.md` global ordering; disposition values come from `ModelResponseSidecarOutcome` via `ModelResponseSidecarResult`.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/launcher.py` — inside `run_all_done_steps`, after each real invoker call (`not dry_run`), classify rejections and optionally write sidecar + receipt; add a small private helper if it keeps the loop readable. Do not change `verify_plan` rollup logic, `summarize_findings`, or CLI modules in this step’s file list.
  - `tests/test_launcher.py` — new test class (or extend `TestRunAllDoneSteps`) covering receipt emission through `run_all_done_steps` with stub invoker and a complete `RunLogWriter`; reuse helpers near `TestRunStepReconcileFailureReceipts` (`_replying`, `_raising`, `_writer`, `_receipts`, `_sidecar_files`, `_USABLE_REPLY`, `_ALL_DONE_PLAN`) where practical.

## Implementation

### Behavior change (hard requirements)

- **Emission gate** — record a receipt only when all hold:
  - `receipt_phase is not None`
  - `run_logger` is not `None` and carries `repo_root`, `slug`, and `run_id`
  - `dry_run` is false (dry-run still fills `stdout` with the rendered prompt and must not write sidecars or receipts)
  - the invocation is a **rejection** under the closed rules below (not a usable exit-0 findings block)
- **Closed rejection reasons (pick exactly one per invocation):**
  - **`invoker-raised`** — `invoker(prompt)` raises; write receipt (empty reply → `no-response`), then re-raise the **same** exception object (do not wrap or substitute).
  - **`invoke`** — invoker returns `exit_code != 0` (no `is_error` synthesis on this path; do not read `ClaudeRunStats.is_error` to change exit code or reason).
  - **`malformed-findings`** — `exit_code == 0` and `findings_output_is_valid(stdout)` is false.
- **No receipt** when `exit_code == 0` and findings are usable (`_(none)_` or severity-labelled bullets per `findings_output_is_valid`), when the gate fails, or on `dry_run`.
- **Sidecar contract** — `store_model_response_sidecar(repo_root=Path(repo_root), producer_slug=run_logger.slug, receipt_identity=f"{run_id}-verify-all-step{step.id:02d}-attempt1", raw_response=...)`. Path shape: `.plan-tool/parse-failures/<plan-slug>/<identity>.txt`. Do **not** use `_run/` prefix or time-based identity (that is `_record_step_failure_receipt` / reconcile `run_step` behavior).
- **Receipt contract** — `run_logger.model_failure_receipt(phase=receipt_phase, attempt=1, reason=..., response_bytes=..., response_sha256=..., sidecar_result=...)`.
- **Ordering** — classify → `store_model_response_sidecar` → `model_failure_receipt` → append `RunResult` and continue the sweep (or propagate after `invoker-raised` receipt). Sidecar write failures surface as `write-failed` on the receipt via the sidecar result, not by aborting the sweep.
- **Receipt-write `OSError`** — catch around the receipt emit (or the combined best-effort block), print exactly `warning: could not record model failure receipt: …` to stderr (match `plan_tool/launcher.py:_record_step_failure_receipt`), and leave the `RunResult` you were already going to append unchanged.
- **`ValueError` from `model_failure_receipt`** — do not catch; invariant failure propagates (same stance as reconcile receipts in tests).
- **JSONL** — run log must never contain raw reply text; only redacted receipt fields per `DATA_CONTRACT.md`.
- **Sweep semantics** — non-zero exit and malformed exit-0 steps still append one `RunResult` per step and continue to the next done step, as today. Invoker exceptions still abort the whole `run_all_done_steps` call after the receipt attempt.

### Suggested approach

- **One private helper in `launcher.py`** (one way, not mandatory) — e.g. `_record_verify_all_failure_receipt(run_logger, *, receipt_phase, step_id, reason, reply)` that performs the gate checks, maps empty reply to `raw_response=None`, calls sidecar then receipt, and swallows receipt `OSError` with the warning. Keeps the `for step in done_steps` loop readable and isolates verify-all identity from `_record_step_failure_receipt`.
- **Invoke path** — wrap `invoker(prompt)` in `try` / `except Exception` only to emit `invoker-raised` when the gate passes, then `raise` again. Non-raise path: use returned `exit_code, stdout` without touching `_invoker_stats(...).is_error`.
- **Classify after return** — if `exit_code != 0`: `invoke`; elif not `findings_output_is_valid(stdout)`: `malformed-findings`; else: no receipt.
- **Do not call** `_record_reconcile_failure_receipt` or `_record_step_failure_receipt` from this path — wrong namespace, phase, and identity rules even when `mode="detail-reconcile"` on rollup.

### Rejected alternatives

- **Reuse `_record_reconcile_failure_receipt`** — forbidden: `_run/<slug>` sidecar dir and `phase="claude_call"` belong to `run_step` reconcile modes, not verify-all’s `receipt_phase`.
- **Factor a shared “classify findings failure” helper with `run_step` today** — reasonable follow-up, but not required to ship; duplicating the small classify branch inside `run_all_done_steps` matches the plan’s single emission site and keeps the diff bounded.
- **Import `plan_tool/roadmap.py:record_model_failure_receipt`** — wrong identity pattern and roadmap `_roadmap/` slug prefix; verify-all uses plain plan slug and the `verify-all-step{NN}` identity literal.

### Shared logic elsewhere (reuse unchanged)

- **`findings_output_is_valid` / `_invoker_stats`** — already owned by `launcher.py`; call them, do not fork validity rules.
- **`store_model_response_sidecar` / `RunLogWriter.model_failure_receipt`** — shared owners; create-only writes under `.plan-tool/parse-failures/` via `plan_tool/fileio.py:durable_write_bytes` (no deletes or overwrites in this step).
- **`run_step` reconcile receipts** — parallel precedent for test shapes and reason strings; behavior must remain on `_record_reconcile_failure_receipt` for `detail-reconcile` / `run-reconcile` when invoked through `run_step`, including verify-all’s unrelated `--deep` bullets (`plan_tool/launcher.py:_run_deep_for_step`) — out of plan scope.

### Invariants to preserve

- **No `is_error` coercion** on verify-all sweep subprocess results.
- **Malformed exit 0 is not a command failure** — still `RunResult(exit_code=0, …)`; receipt is diagnostic only.
- **No retry loop** — one attempt, `attempt` 1 everywhere.
- **Default kwargs** — `run_all_done_steps(...)` without `run_logger` / `receipt_phase` behaves as HEAD aside from new optional parameters from step 1.

## Tests

Mirror `TestRunStepReconcileFailureReceipts` patterns but drive `run_all_done_steps` with `receipt_phase="review_sweep"` (or `"verify_rollup"`) and assert byte-identical `RunResult` lists against a baseline call without logging when testing receipt-write failures. Use `_ALL_DONE_PLAN` for multi-step sweeps. Stub invoker only; no real backend.

### Tests for this step

- `test_verify_all_nonzero_exit_records_invoke_with_sidecar_under_plan_slug_not_run_namespace` — `exit_code != 0` → one receipt, `reason` `invoke`, `phase` equals passed `receipt_phase`, `attempt` 1, sidecar under `.plan-tool/parse-failures/plan/` (not `_run/plan/`), identity contains `verify-all-step` and `attempt1`, reply not in JSONL.
- `test_verify_all_malformed_exit_zero_records_malformed_findings` — exit 0 without usable findings → `malformed-findings` receipt and sidecar body matches retained reply.
- `test_verify_all_invoker_raised_records_no_response_and_reraises_same_exception` — raised exception → `invoker-raised`, `no-response`, no sidecar files, exception identity preserved, sweep aborted.
- `test_verify_all_usable_findings_exit_zero_records_no_receipt` — `_USABLE_REPLY` and `_(none)_` variants → zero receipts, no sidecar files.
- `test_verify_all_without_receipt_phase_or_incomplete_logger_writes_nothing` — `receipt_phase=None`, `run_logger=None`, or `_IdentityOverrideLogger` missing `repo_root` / `slug` / `run_id` → no receipts on failure paths.
- `test_verify_all_dry_run_emits_no_receipt` — `dry_run=True` with logger and phase set → no receipts.
- `test_verify_all_empty_reply_is_no_response_without_sidecar_file` — `invoke` and `malformed-findings` with `""` stdout → `no-response`, no `.txt` sidecar.
- `test_verify_all_whitespace_only_reply_is_retained_in_sidecar` — reply `" \n"` → `written` sidecar with that bytes content (proves length-zero rule does not drop whitespace).
- `test_verify_all_validity_is_judged_on_returned_stdout_not_final_text` — same matrix as reconcile: usable `stdout` → no receipt even if `final_text` differs; unusable `stdout` → receipt even if `final_text` is usable.
- `test_verify_all_two_steps_distinct_sidecar_identities` — one sweep, two failing steps → two receipts, two files, identities differ by `step.id` (`verify-all-step01` vs `verify-all-step02`).
- `test_verify_all_sidecar_is_on_disk_before_receipt_is_written` — spy on `RunLogWriter.model_failure_receipt` observes sidecar content already present (ordering).
- `test_verify_all_sidecar_write_error_records_write_failed_keeping_digest` — monkeypatch `durable_write_bytes` to fail → `write-failed` disposition, digest/bytes preserved, no `sidecar_path`.
- `test_verify_all_receipt_write_oserror_warns_and_run_results_unchanged` — monkeypatch `model_failure_receipt` to raise `OSError` → warning on stderr, `RunResult` list matches unlogged baseline.
- `test_verify_all_sidecar_keeps_final_text_over_verbose_stdout` — `final_text` wins for sidecar bytes on failure.

**Green-before-done gate:** `uv run pytest tests/test_launcher.py::<new class> -q` (and existing `TestRunAllDoneSteps` regressions) must pass before the step is done.

## Acceptance criteria

- When `receipt_phase` is set and `run_logger` has `repo_root`, `slug`, and `run_id`, each rejecting invocation in `run_all_done_steps` appends exactly one `model_failure_receipt` with `attempt` 1 and the given `phase`, using only reasons `invoke`, `invoker-raised`, or `malformed-findings`.
- Sidecars for those receipts live at `.plan-tool/parse-failures/<run_logger.slug>/{run_id}-verify-all-step{step.id:02d}-attempt1.txt` with `producer_slug=<run_logger.slug>`; no `_run/` segment in the path.
- Usable exit-0 findings, `dry_run=True`, `receipt_phase=None`, or incomplete logger produce zero receipts and zero new sidecar files.
- `findings_output_is_valid` is evaluated on invoker `stdout` only; retained bytes use `_invoker_stats(invoker).final_text or stdout`, with `len==0` → `no-response` and no sidecar file.
- `run_all_done_steps` does not coerce exit codes from `is_error` on this path.
- Receipt-write `OSError` prints `warning: could not record model failure receipt` and does not change per-step `RunResult` entries or prevent continuing the sweep after non-raise failures.
- `grep` of the run-log JSONL for a distinctive marker string present only in the model reply returns no matches on receipt tests.
- `rg '_record_reconcile_failure_receipt' plan_tool/launcher.py` shows no new call sites inside `run_all_done_steps` (helper may still serve `run_step` only).
- All tests listed under [Tests for this step](#tests-for-this-step) pass.

## References

- [`DATA_CONTRACT.md` — `ModelFailureReceipt` and global sidecar/receipt ordering](DATA_CONTRACT.md) — redaction, disposition values, and “sidecar then receipt” rules this producer must follow.
- [`plan_tool/model_response_sidecar.py` — `store_model_response_sidecar`](plan_tool/model_response_sidecar.py) — create-only path layout and `write-failed` / `no-response` outcomes.
- [`plan_tool/run_log.py` — `RunLogWriter.model_failure_receipt`](plan_tool/run_log.py) — receipt fields and invariant `ValueError` behavior.
- [`plan_tool/launcher.py` — `run_all_done_steps`, `findings_output_is_valid`, `_invoker_stats`, reconcile helpers](plan_tool/launcher.py) — validity definition and the reconcile precedent tests copy from `run_step`.
- [`plan_tool/cli/review_cmd.py` — `_run_logged_audit`, `_audit_sink`, `_cmd_review_all_body`, `_cmd_verify_body`](plan_tool/cli/review_cmd.py) — where `receipt_phase` literals are set (step 1 wiring; this step consumes them).
- [`docs/implementation-plans/plan-seeds/archive/reconcile-model-failure-receipts.replaced.md`](docs/implementation-plans/plan-seeds/archive/reconcile-model-failure-receipts.replaced.md) — step-scoped reconcile slice decisions contrasted with verify-all identity here.
- [`docs/implementation-plans/plan-details/verify-all-model-failure-receipts/01-optional-keyword-only-run-logger-none.md`](docs/implementation-plans/plan-details/verify-all-model-failure-receipts/01-optional-keyword-only-run-logger-none.md) — parameter threading this step depends on.

## Applicable guardrails

- **Plan intent** — receipts are delivered for verify-all rejections; reports, rollup verdicts, `--fail-on-findings`, and exit codes must not change.
- **Step intent** — only retain redacted receipt + sidecar when a sweep/rollup step call is rejected; no new producers.
- **Scope guardrails** — no raw reply or parse text in JSONL; no new reason vocabulary or receipt schema fields; no retries; no treating malformed exit 0 as failure; no `is_error` coercion; no emission from `_run_deep_for_step` or other out-of-scope producers.
- **Audit guardrails** — receipts are not a gate; missing receipt on success/dry-run/incomplete logger is not a defect; do not require `--deep` bullets to emit.
- **Expected placement** — emission stays in `run_all_done_steps`; sidecar and event writers stay in their existing modules; this step’s tests stay in `tests/test_launcher.py` per the step file list.

## Deferred

- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, and `changelog.d/` updates naming verify-all as a `ModelFailureReceipt` producer — owned by later plan steps in “Expected placement”, not this launcher-only step.
- `tests/cli/test_review_cmds.py` end-to-end verify-all log assertions — step 3 owns those `main()` JSONL proofs. Step 1 only makes `run_logger` and `receipt_phase` reachable. This step proves emission at the launcher boundary with a stub invoker.
- Extracting a shared “record classified reconcile-style failure” helper shared with `run_step` and `_record_step_failure_receipt` — would touch multiple producers; file separately if consolidation is wanted (BACKLOG/reconcile), not required for verify-all parity.
- `plan-tool verify-all --rollup --deep` per-bullet receipts via `plan_tool/launcher.py:_run_deep_for_step` — explicitly out of scope for the plan.
