> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Emit verify-all bullet failure receipts in `_run_deep_for_step`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Logged `verify-all --rollup --deep` runs one model call per acceptance bullet inside `plan_tool/launcher.py:_run_deep_for_step`. Today those calls leave no `model_failure_receipt` when the invoker fails, raises, or returns an unparseable `## Verdict`. This step adds the same closed rejection handling the rollup loop in `run_all_done_steps` already uses: gate on `_verify_all_failure_receipt_enabled`, classify with fixed precedence, write the shared sidecar, then emit the receipt through `_record_verify_all_failure_receipt` extended with an optional keyword-only `bullet_index`. Parseable `PASS` / `FAIL` / `UNKNOWN` still emit nothing; rollup lines, bullet verdict tokens, and exit code stay unchanged. Work stays in `plan_tool/launcher.py` and `tests/test_launcher.py` only.

## Table of Contents

- [Summary](#summary) — Outcome and files at a glance.
- [Why](#why) — Gap today and why it ships now.
- [Input](#input) — What step 1 must have landed and what contracts apply.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Classification, identity, ordering, and invariants.
- [Tests](#tests) — Unit cases to add beside existing rollup receipt tests.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Contracts and precedents.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Later steps and rejected shapes.

## Why

Rollup reconcile calls on logged verify-all already record `invoke`, `invoker-raised`, and `malformed-findings` through `run_all_done_steps`. When `--deep` is set and rollup exits 0, `verify_plan` calls `_run_deep_for_step` once per bullet; failures there only become `UNKNOWN` or continued `FAIL`/`PASS` in the verdict tuple with no redacted sidecar or JSONL receipt. Operators cannot diagnose bullet-level transport or contract misses the way they can for rollup. Step 1 threads `run_logger` and `receipt_phase` into the deep helper without emitting; this step is the emission layer on that path only.

## Input

- **Step 1 outcome** — `_run_deep_for_step` accepts keyword-only `run_logger: Optional[RunLogWriter] = None` and `receipt_phase: Optional[str] = None`, and `verify_plan` forwards them on the `deep and not dry_run` branch when reconcile `exit_code == 0`. If those parameters are not on HEAD yet, land step 1 before this behavior.
- **Gate** — `plan_tool/launcher.py:_verify_all_failure_receipt_enabled(run_logger, receipt_phase=..., dry_run=...)` returns true only when `receipt_phase` and a complete logger (`repo_root`, `slug`, `run_id`) are present and `dry_run` is false. On the deep path, always treat dry-run as false: `verify_plan` does not call deep when `dry_run` is true.
- **Shared recorder** — `plan_tool/launcher.py:_record_verify_all_failure_receipt` today builds sidecar identity `{run_id}-verify-all-step{step_id:02d}-attempt1` and calls `plan_tool/model_response_sidecar.py:store_model_response_sidecar` then `RunLogWriter.model_failure_receipt`. Length-zero reply uses `raw_response=None` (`no-response` disposition via the leaf).
- **Rollup precedent** — The per-step loop in `run_all_done_steps` (same file, around the `record_receipts = _verify_all_failure_receipt_enabled` block) is the ordering and classification template. Deep bullets use reason `parse` instead of `malformed-findings` and judge parseability with `parse_deep_verdict(stdout)` on returned stdout only.
- **Verdict contract** — `plan_tool/launcher.py:parse_deep_verdict` and `plan_tool/response_contract.py:DEEP_VERDICT_RESPONSE_CONTRACT` define parseable tokens; `None` means contract miss → bullet `UNKNOWN`, not command failure.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/launcher.py` — extend `_record_verify_all_failure_receipt` with optional keyword-only `bullet_index`; add receipt emission inside `_run_deep_for_step`'s bullet loop (no new shared helper for the sidecar sequence).
  - `tests/test_launcher.py` — new test class for deep bullet receipts (reuse `_setup_deep_plan`, `_writer`, `_receipts`, `_replying`, `_raising`, `_sidecar_files` from rollup receipt tests).

## Implementation

### Foundational behavior

- **Producer surface** — Only `_run_deep_for_step` bullet invocations when the caller passed a logger that passes `_verify_all_failure_receipt_enabled(..., dry_run=False)`. Direct calls with default `run_logger=None` stay silent; this step must not open a `RunLogWriter` inside the launcher.
- **Closed rejection set** — Emit a receipt only when:
  - **Invoker raises** — reason `REASON_INVOKER_RAISED` (`invoker-raised`); reply `""` → `no-response`; re-raise the same exception after the receipt attempt.
  - **Non-zero exit** — reason `REASON_INVOKE` (`invoke`); retain `_invoker_stats(invoker).final_text or stdout`.
  - **Exit 0 and `parse_deep_verdict(stdout)` is `None`** — reason literal `"parse"` (not `REASON_MALFORMED_FINDINGS`); same retained reply rule as invoke.
- **No receipt** — Parseable `PASS`, `FAIL`, or `UNKNOWN` from `parse_deep_verdict`; skipped deep (`None` return); callers without gate; usable rollup (deep never runs).

### Precedence (must match rollup raise / exit / content ordering)

1. Exception from `invoker(prompt)` → `invoker-raised`, then re-raise.
2. Else `exit_code != 0` → `invoke`, then continue bullet loop as today (`BulletResult` verdict `UNKNOWN`).
3. Else `parse_deep_verdict(stdout) is None` → `parse`, then continue as today (`verdict or "UNKNOWN"`).
4. Else parse succeeded → no receipt; append `BulletResult` with parsed token.

**Classification uses returned `stdout`; sidecar bytes use `_invoker_stats(invoker).final_text or stdout`** so verbose-stream chatter does not replace the retained payload (same split as `TestRunAllDoneStepsVerifyAllFailureReceipts` rollup cases).

### Identity extension on `_record_verify_all_failure_receipt`

- Add optional keyword-only `bullet_index: Optional[int] = None`.
- **`bullet_index is None`** — keep today's stem `{run_id}-verify-all-step{step_id:02d}-attempt1` (rollup callers unchanged).
- **`bullet_index` set** — use `{run_id}-verify-all-step{step_id:02d}-bullet{bullet_index:02d}-attempt1`, with `bullet_index` the 1-based index from the bullet loop (`enumerate(..., start=1)`).

Pass `step_id` from the deep helper's `step_id` argument; pass `bullet_index=idx` only from the bullet loop.

### In-loop wiring in `_run_deep_for_step`

- One way: compute `record_receipts = _verify_all_failure_receipt_enabled(run_logger, receipt_phase=receipt_phase, dry_run=False)` once before the bullet loop (or once per bullet — same result on this path).
- Wrap each `invoker(prompt)` in `try` / `except` like `run_all_done_steps`: on raise, if `record_receipts`, call `_record_verify_all_failure_receipt(..., step_id=step_id, bullet_index=idx, reason=REASON_INVOKER_RAISED, reply="")`, then re-raise.
- After a normal return, if `record_receipts`, branch on exit code and `parse_deep_verdict(stdout)` per precedence; call `_record_verify_all_failure_receipt` with `reply=_invoker_stats(invoker).final_text or stdout` for `invoke` and `parse`.
- **Do not extract** a new helper that duplicates `store_model_response_sidecar` + `model_failure_receipt`; `_record_verify_all_failure_receipt` remains the only owner besides the inline classify gate.

### Invariants (must not change)

- **Verdict tuple** — Return shape `(bullet_results, status, passed, verdict_line)` and per-bullet `BulletResult.verdict` semantics unchanged for the same invoker outcomes (receipt writes are best-effort side effects).
- **Progress reporting** — `reporter` `handle.fail` / `handle.complete` timing and messages stay on the existing branches.
- **Run log content** — No raw reply, prompt, or exception text in JSONL; only digest, byte count, disposition, and sidecar path per `DATA_CONTRACT.md`.
- **`OSError` on receipt write** — `warning: could not record model failure receipt` on stderr only; bullet continuation, rollup aggregation, and exit code unchanged (mirror rollup test `test_verify_all_receipt_write_oserror_warns_and_run_results_unchanged`).

### Rejected alternative

- **Shared “emit verify-all receipt” helper** used by both rollup and deep — would deduplicate ten lines but violates the plan rule to mirror the rollup loop without a parallel abstraction; keep two call sites calling the same `_record_verify_all_failure_receipt`.

## Tests

Green-before-done: every new test below must pass, and existing `TestVerifyDeep` and `TestRunAllDoneStepsVerifyAllFailureReceipts` must stay green.

### Tests for this step

Add a class such as `TestRunDeepForStepVerifyAllFailureReceipts` next to the rollup receipt class. Use `_setup_deep_plan`, direct `_run_deep_for_step(...)` with `run_logger` and `receipt_phase="verify_rollup"`, and compare deep outcomes to an unlogged baseline where tests assert verdict tuples do not change.

- **`test_deep_bullet_nonzero_exit_records_invoke_with_bullet_sidecar_stem`** — invoker returns non-zero once → one receipt `reason == "invoke"`, sidecar path contains `verify-all-step01-bullet01-attempt1`, secret not in JSONL.
- **`test_deep_bullet_invoker_raised_records_no_response_and_reraises_same_exception`** — raise `RuntimeError(marker)` on first bullet → `invoker-raised`, `no-response`, no sidecar files, same exception object re-raised.
- **`test_deep_bullet_unparseable_exit_zero_records_parse`** — exit 0 with body lacking parseable verdict → `reason == "parse"`, bullet verdict still `UNKNOWN` in returned tuple.
- **`test_deep_bullet_parseable_verdict_emits_no_receipt`** — parametrize `## Verdict\n\nPASS`, `FAIL`, `UNKNOWN` → `_receipts(writer) == []`, no sidecar files.
- **`test_deep_bullet_without_logger_writes_nothing`** — `_run_deep_for_step` with default `run_logger` and failing invoker → no receipts/sidecars; verdict tuple matches baseline.
- **`test_deep_bullet_incomplete_logger_writes_nothing`** — parametrize missing `receipt_phase`, `repo_root`, `slug`, `run_id` (reuse `_IdentityOverrideLogger` pattern from rollup tests).
- **`test_deep_bullet_empty_reply_is_no_response`** — parametrize non-zero (`invoke`) and parse-miss exit 0 (`parse`) with `""` stdout → `no-response`, no sidecar file.
- **`test_deep_bullet_whitespace_only_unparseable_reply_retained_in_sidecar`** — exit 0, ` \n`, parse miss → `parse`, sidecar bytes equal whitespace payload.
- **`test_deep_bullet_parse_classification_uses_stdout_final_text_retained_in_sidecar`** — mirror rollup parametrized case: usable verdict token in `stdout` with unusable `final_text` → no receipt; unusable `stdout` with usable `final_text` in sidecar only when `parse` fires; when `parse` fires, classification follows `stdout`, sidecar keeps `final_text or stdout`.
- **`test_deep_bullet_two_failures_distinct_sidecar_identities`** — two bullets both reject → two receipts whose paths differ by `bullet01` vs `bullet02`.
- **`test_deep_bullet_sidecar_on_disk_before_receipt_event`** — monkeypatch spy on `RunLogWriter.model_failure_receipt` asserts sidecar file content exists before receipt call.
- **`test_deep_bullet_receipt_oserror_leaves_deep_outcome_unchanged`** — monkeypatch `model_failure_receipt` to raise `OSError`; deep return tuple equals unlogged baseline; stderr warning present.
- **`test_deep_bullet_sidecar_write_error_records_write_failed_keeping_digest`** — monkeypatch `plan_tool.model_response_sidecar.durable_write_bytes` to raise `OSError` on a gated failing bullet; receipt `sidecar_disposition == "write-failed"`, digest and byte count present, `sidecar_path` absent; deep return tuple equals unlogged baseline.
- **`test_deep_bullet_with_complete_logger_emits_under_gate`** — positive smoke: one failing bullet with full writer → exactly one receipt under `verify_rollup` phase.

Keep **`test_contract_miss_treated_as_unknown`** and the rest of **`TestVerifyDeep`** green without weakening assertions; receipts are additive.

## Acceptance criteria

- `_record_verify_all_failure_receipt` accepts optional keyword-only `bullet_index`; rollup call sites produce unchanged sidecar identity strings (no `-bullet` segment).
- Bullet failures with gate enabled use identity `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1` with zero-padded `NN` / `MM`.
- Each closed reason (`invoke`, `invoker-raised`, `parse`) has a dedicated unit test; parseable `PASS`/`FAIL`/`UNKNOWN` emit no receipt.
- Direct `_run_deep_for_step` without logger or with incomplete logger writes neither sidecar nor receipt.
- Length-zero retained reply → `no-response` and no sidecar file; whitespace-only rejected reply is written when length is non-zero.
- `parse` classification uses invoker-returned `stdout`; sidecar stores `_invoker_stats(invoker).final_text or stdout`.
- Sidecar file exists on disk before `model_failure_receipt` runs for a failing bullet.
- `OSError` on receipt write prints the standard warning and does not change the deep outcome tuple or bullet verdict list.
- Sidecar durable-write `OSError` records `write-failed` with digest, omits `sidecar_path`, and does not change the deep outcome tuple.
- `rg 'malformed-findings' plan_tool/launcher.py` inside `_run_deep_for_step` shows no use for deep bullet replies.
- No new helper module or duplicated sidecar sequence outside `_record_verify_all_failure_receipt`.
- Edits only in `plan_tool/launcher.py` and `tests/test_launcher.py`.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt`](../../DATA_CONTRACT.md) — Disposition rules, `no-response`, and the note that per-bullet `_run_deep_for_step` is not yet listed as a producer (step 4 docs will update).
- [`docs/implementation-plans/2-verify-all-deep-model-failure-receipts.md`](../../2-verify-all-deep-model-failure-receipts.md) — Architecture table for deep `reason` values and sidecar identity.
- [`plan_tool/launcher.py`](../../../plan_tool/launcher.py) — `verify_plan`, `_run_deep_for_step`, `run_all_done_steps`, `_verify_all_failure_receipt_enabled`, `_record_verify_all_failure_receipt`, `parse_deep_verdict`, `REASON_INVOKE`, `REASON_INVOKER_RAISED`.
- [`plan_tool/model_response_sidecar.py`](../../../plan_tool/model_response_sidecar.py) — `store_model_response_sidecar`.
- [`plan_tool/prompts/reconcile-deep.md`](../../../plan_tool/prompts/reconcile-deep.md) — `## Verdict` contract bullets must satisfy.
- [`tests/test_launcher.py`](../../../tests/test_launcher.py) — `TestRunAllDoneStepsVerifyAllFailureReceipts` patterns to mirror for deep bullets.

## Applicable guardrails

- **Plan scope guardrails — behavior** — Do not change rollup verdicts, bullet results, `--fail-on-findings`, or exit code; receipt and sidecar failures are warn-only.
- **Plan scope guardrails — content** — No raw model text in JSONL; no new phase, disposition, or shared reason vocabulary; do not use `malformed-findings` on deep bullet replies.
- **Plan out of scope** — No receipt from other producers; no CLI test or doc edits in this step; do not open a run log when the caller passed none.
- **Plan audit guardrails** — Receipt is delivered, not verified; do not treat parseable verdicts or skipped deep as gaps; do not fail the command because `parse_deep_verdict` returned `None`.

## Deferred

- **`tests/cli/test_review_cmds.py:TestVerifyAllCmdRunLogReceipts`** — step 3; retire assertions that bullet calls emit no receipt when rollup succeeds.
- **Producer documentation** — `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, `changelog.d/` — later plan steps.
- **Extracting a shared classify-and-record helper** for rollup and deep — rejected here to keep one explicit loop copy per plan rule; reconcile separately if duplication becomes costly.
