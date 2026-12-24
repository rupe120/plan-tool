> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — CLI end-to-end tests for logged verify-all `--rollup --deep` bullet receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds integration coverage in `tests/cli/test_review_cmds.py` so logged `plan-tool verify-all --rollup --deep` (and the `verify` alias with the same flags) records one redacted `model_failure_receipt` per failing acceptance-bullet model call, matching what steps 1–2 implement in `plan_tool/launcher.py`. The work stays in the existing `TestVerifyAllCmdRunLogReceipts` class and reuses its helpers (`_bind_launcher_invoker_stub`, `_SequenceInvoker`, `_read_reconcile_cmd_events`, `_receipts`, `_assert_no_rejected_text_in_jsonl`). The key replacement retires the assertion that successful rollup plus failing bullets emit zero receipts. `plan_tool/cli/review_cmd.py` must not change; it already passes `run_logger` and `receipt_phase="verify_rollup"` into `verify_plan` via `_cmd_verify_body` and `_run_logged_audit`.

## Table of Contents

- [Summary](#summary) — Outcome and touch list at a glance.
- [Why](#why) — Gap between launcher unit tests and how operators invoke verify-all.
- [Input](#input) — What steps 1–2 must have shipped and which CLI seams exist at HEAD.
- [Files (creates vs edits)](#files-creates-vs-edits) — Single test file only.
- [Implementation](#implementation) — Replace one test, add cases, helpers, and invariants.
- [Tests](#tests) — Full roster and green-before-done gate.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Contracts and patterns to mirror.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Work intentionally left elsewhere.

## Why

`tests/test_launcher.py` can pin bullet receipt classification on direct `_run_deep_for_step` and `verify_plan` calls, but operators run `main()` through `plan_tool/cli/review_cmd.py`. The class docstring in `tests/cli/test_review_cmds.py` still describes rollup receipts only; `test_rollup_deep_bullet_failures_do_not_emit_receipts_when_reconcile_succeeds` actively pins the old contract (zero receipts when rollup succeeds and three bullets fail with non-zero exit). After step 2, that test must flip to expect three `verify_rollup` receipts with reason `invoke` while command exit code and printed rollup report stay the same as today. Without these CLI cases, a regression in the `review_cmd` → `verify_plan` forwarding path or in logged `--deep` argv wiring could ship while launcher-only tests stay green.

## Input

- **Step 1 outcome** — `_run_deep_for_step` accepts keyword-only `run_logger` and `receipt_phase`, and `verify_plan` forwards them on the `deep and not dry_run` branch when the per-step rollup `RunResult` has `exit_code == 0`. If those parameters are missing on HEAD, land step 1 before expecting bullet receipts in CLI tests.
- **Step 2 outcome** — `_run_deep_for_step` emits receipts gated by `_verify_all_failure_receipt_enabled`; bullet failures use `_record_verify_all_failure_receipt` with optional `bullet_index`; reasons are `invoke`, `invoker-raised`, and `parse` (not `malformed-findings`); parseable `PASS` / `FAIL` / `UNKNOWN` emit nothing. Sidecar identity for bullets is `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`; rollup-only failures keep `{run_id}-verify-all-step{NN}-attempt1` without a `-bullet` segment.
- **CLI wiring (do not edit)** — `_cmd_verify_body` wraps rollup work in `_audit_sink(run_logger, "verify_rollup")` and calls `verify_plan(..., deep=args.deep, run_logger=run_logger, receipt_phase="verify_rollup")`. `cmd_verify` and `cmd_verify_all` with `--rollup` share this body through `_run_logged_audit`. Aliases `verify`, `reconcile-all`, and `review-all` dispatch to the same handlers per `review_cmd` registration.
- **Existing test harness** — `_register_sweep_plan(..., deep=True)` writes the sweep plan, a temp-repo source fixture, and `details/01.md` with three acceptance bullets (`_DEEP_SWEEP_DETAIL`). `_bind_launcher_invoker_stub` monkeypatches `plan_tool.cli.review_cmd.run_all_done_steps` and `verify_plan` to inject a stub `invoker` without skipping CLI bodies. `_SequenceInvoker` supplies ordered `(rc, stdout)` pairs (rollup call first, then one per bullet). `_stub_verify_all_rollup_cli` runs `--rollup` only; deep cases call `main(registered_plan.argv(..., "--rollup", "--deep"))` explicitly, matching existing deep tests in this class.
- **Baseline stdout contract** — `_cmd_verify_body` prints separators, per-step markers (`[OK]` / `[WARN]` / `[FAIL]`), optional indented bullet lines, and a pass/warn/fail summary; rollup completion exits `0` even when steps warn or fail unless `--fail-on-findings` is set (not required for these tests).

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `tests/cli/test_review_cmds.py` — update the module comment for `TestVerifyAllCmdRunLogReceipts`; replace `test_rollup_deep_bullet_failures_do_not_emit_receipts_when_reconcile_succeeds`; add new methods in the same class; add small local helpers or fixtures only if the new cases need them (for example a two-bullet detail variant or a logger wrapper mirroring `tests/test_launcher.py:_IdentityOverrideLogger`).

## Implementation

### What changes

- **Replace the retired test** — Rename or rewrite `test_rollup_deep_bullet_failures_do_not_emit_receipts_when_reconcile_succeeds` so the sequence stays: one successful rollup (`(0, _NONE_FINDINGS_STDOUT)`), then three bullet calls each `(3, sentinel + "\n")`. Assert `main(..., "verify-all", "sweep", "--rollup", "--deep")` returns `0`, `seq.call_count == 4`, exactly three `model_failure_receipt` events, each `phase == "verify_rollup"` and `reason == "invoke"`, sidecar paths containing `verify-all-step01-bullet01` through `bullet03` (zero-padded stems per step 2), and `_assert_no_rejected_text_in_jsonl` for the sentinel. Optionally capture stdout once and assert `[WARN]` bullet lines and summary counts still match the pre-receipt behavior (three unknown bullets → step `warn`, exit `0`).

- **Parse (`parse`)** — After a successful rollup, return exit `0` with a body that lacks a parseable `## Verdict` (for example `PARSE-MISS-SENTINEL\n` without a verdict heading). Expect one receipt with `reason == "parse"`, command exit `0`, no `## Verdict` requirement on stdout, and redaction via `_assert_no_rejected_text_in_jsonl`.

- **Invoker raised (`invoker-raised`)** — Sequence: successful rollup, then a bullet invoker that raises `RuntimeError(secret)`. Expect command exit `1` (exception propagates through `verify_plan` / `_run_logged_audit`), one receipt with `reason == "invoker-raised"` and `sidecar_disposition == "no-response"`, no sidecar files under `.plan-tool/parse-failures`, and no secret in JSONL. Mirror the spirit of `test_rollup_invoker_raised_emits_verify_rollup_invoker_raised` but on the bullet call index.

- **Parseable bullets emit no bullet receipt** — After successful rollup, return parseable deep replies (`## Verdict\n\nPASS\n`, `FAIL`, `UNKNOWN`) for every bullet. Expect `_receipts(events) == []` and no sidecar files, while stdout still shows the per-bullet markers the CLI prints today. One parametrized test or three short cases is fine.

- **Two bullets, distinct `-bullet` identities** — Use a detail fixture with exactly two acceptance bullets (one way: add `_DEEP_SWEEP_DETAIL_TWO_BULLETS` and register it from a test-only branch in `_register_sweep_plan`, or write `details/01.md` inside the test). Fail both bullets with non-zero exit. Assert two receipts whose `sidecar_path` values differ by `bullet01` vs `bullet02`, and that neither path is the rollup-only stem (`verify-all-step01-attempt1` without `-bullet`). A separate case can assert a failed rollup still yields a single receipt whose path has `-attempt1` but not `-bullet` — extend or keep `test_rollup_deep_failed_reconcile_emits_one_verify_rollup_receipt_only` and assert `seq.call_count == 1` so no bullet invocations ran.

- **Failed rollup, zero bullet receipts** — Keep `test_rollup_deep_failed_reconcile_emits_one_verify_rollup_receipt_only` (adjust only if step 2 changes call counts). Must still show exactly one rollup receipt and no `-bullet` sidecar paths.

- **Missing or incomplete logger** — The real CLI always opens a complete `RunLogWriter`. To exercise the gate end-to-end at the orchestrator boundary, extend `_bind_launcher_invoker_stub` with an optional hook (one way: wrap `kwargs["run_logger"]` in a small delegate like `tests/test_launcher.py:_IdentityOverrideLogger` with `run_id=None` or `receipt_phase=None` before calling real `verify_plan`). Run `--rollup --deep` with bullet failures; assert zero receipts and zero sidecars while exit code and stdout remain the same as an unlogged baseline for that scenario. Parametrize one missing identity field if cheap; step 2 already owns exhaustive launcher parametrization, so one representative CLI case is enough.

- **No rejected text in JSONL** — Every new failure case must call `_assert_no_rejected_text_in_jsonl(events, sentinel)` with a unique pragma-allowlist secret string, matching rollup tests in the same class.

- **Receipt `OSError` leaves exit code and printed report stable** — Follow `test_receipt_write_oserror_leaves_verify_all_exit_code_and_report_unchanged`: run `--rollup --deep` twice with the same invoker sequence (successful rollup + at least one failing bullet), toggling a monkeypatch on `RunLogWriter.model_failure_receipt` that raises `OSError`. Assert blocked and unblocked runs share the same exit code and `capsys` stdout; stderr on the blocked run contains `warning: could not record model failure receipt`; the successful unblocked run still records the expected bullet receipts.

- **`verify` alias** — At least one deep bullet receipt case (for example the three-`invoke` replacement test) passes `command="verify"` into `main(registered_plan.argv("verify", "sweep", "--rollup", "--deep"))`, matching `test_verify_alias_rollup_emits_verify_rollup_receipt` for rollup-only failures.

### What does not change

- **`plan_tool/cli/review_cmd.py`** — no edits.
- **`plan_tool/launcher.py`** — no edits in this step; fix launcher gaps in steps 1–2, not here.
- **Rollup-only receipt tests** — mode sweep and rollup failure cases outside the retired deep assumption stay as they are unless a shared helper rename forces a mechanical update.
- **Invoker seam** — keep patching `review_cmd.run_all_done_steps` and `review_cmd.verify_plan` via `_bind_launcher_invoker_stub`; do not patch `shell` or skip `_run_logged_audit`.

### Design choices

- **Mirror rollup CLI patterns, not launcher internals** — Assert on JSONL events and sidecar paths under `.plan-tool/runs/sweep/` and `.plan-tool/parse-failures/sweep/`, not on private launcher call order (ordering is pinned in `tests/test_launcher.py`).
- **Rejected alternative: only extend `tests/test_launcher.py`** — that leaves the `main()` → `_cmd_verify_body` → `verify_plan` path unproven and keeps a test that contradicts the new contract; the plan explicitly routes CLI proof here.

### Gotchas

- **`_stub_verify_all_rollup_cli` does not pass `--deep`** — deep tests must include `--deep` in argv.
- **Bullet phase is still `verify_rollup`** — bullet receipts use the same `receipt_phase` string the CLI passes for the whole rollup phase, not a new phase name.
- **Exit code vs bullet UNKNOWN** — non-zero bullet exit and parse misses become bullet `UNKNOWN` and usually step `warn`; they must not flip the command to non-zero unless the invoker raises or `--fail-on-findings` applies.
- **Do not import test modules** — if you need `_IdentityOverrideLogger`, copy the small delegate into `test_review_cmds.py` rather than importing from `tests/test_launcher.py`.

## Tests

Green-before-done: every test listed below must pass, and the full `TestVerifyAllCmdRunLogReceipts` class must stay green without weakening existing rollup or mode assertions.

### Tests for this step

- **`test_rollup_deep_bullet_invoke_failures_emit_three_verify_rollup_receipts_while_exit_and_report_unchanged`** (replaces `test_rollup_deep_bullet_failures_do_not_emit_receipts_when_reconcile_succeeds`) — three bullet non-zero exits after successful rollup → three receipts (`verify_rollup` / `invoke`), distinct `bullet01`–`bullet03` sidecar stems, exit `0`, sentinel absent from JSONL.
- **`test_rollup_deep_bullet_parse_miss_emits_verify_rollup_parse`** — exit `0` bullet reply without parseable `## Verdict` → one `parse` receipt, command exit `0`, sentinel redacted from JSONL.
- **`test_rollup_deep_bullet_invoker_raised_emits_verify_rollup_invoker_raised`** — raise on a bullet call → exit `1`, one `invoker-raised` receipt, `no-response`, no sidecar files, secret not in JSONL.
- **`test_rollup_deep_parseable_bullet_verdicts_emit_no_bullet_receipt`** — parseable `PASS` / `FAIL` / `UNKNOWN` on every bullet → zero receipts and zero sidecars after logged `--rollup --deep`.
- **`test_rollup_deep_two_bullet_failures_produce_distinct_bullet_sidecar_stems`** — two failing bullets → two receipts; paths contain `-bullet01` and `-bullet02` and not the rollup-only `-attempt1`-without-bullet pattern.
- **`test_rollup_deep_failed_reconcile_emits_one_verify_rollup_receipt_only`** — keep (existing) — failed rollup with `--deep` → one rollup receipt, `call_count == 1`, no `-bullet` paths.
- **`test_rollup_deep_incomplete_logger_emits_no_bullet_receipts`** — wrapper strips a required logger identity field at the `verify_plan` forwarder → zero receipts/sidecars for bullet failures; stdout/exit match baseline.
- **`test_verify_alias_rollup_deep_emits_bullet_receipts`** — `verify` subcommand with `--rollup --deep` → at least one bullet failure produces `verify_rollup` receipt (can be combined with the three-invoke case via `command="verify"`).
- **`test_rollup_deep_receipt_oserror_leaves_exit_code_and_printed_report_unchanged`** — `OSError` from `model_failure_receipt` during deep run → same rc and stdout as unblocked run; warning on stderr; receipts present when unblocked.

Also update the file header comment (lines describing `TestVerifyAllCmdRunLogReceipts`) so it mentions `--rollup --deep` bullet receipts, not only rollup `run_all_done_steps`.

## Acceptance criteria

- `uv run pytest tests/cli/test_review_cmds.py::TestVerifyAllCmdRunLogReceipts -q` passes.
- No test in `TestVerifyAllCmdRunLogReceipts` asserts zero receipts for successful rollup plus failing deep bullets.
- Logged `verify-all --rollup --deep` with three bullet invoke failures produces exactly three `model_failure_receipt` events with `phase == "verify_rollup"` and `reason == "invoke"`, command exit code `0`, and sentinel strings absent from JSONL.
- Parse-miss bullet (exit `0`, no parseable verdict) produces `reason == "parse"` without changing the command-failure semantics (exit `0` unless other flags apply).
- Bullet invoker raise produces `invoker-raised`, exit `1`, and no raw exception text in JSONL.
- Parseable bullet verdicts produce zero receipts and zero sidecars on the logged CLI path.
- Two failing bullets produce two sidecar paths distinguishable by `-bullet01` vs `-bullet02`; failed rollup with `--deep` still produces exactly one rollup receipt and no bullet receipts.
- Incomplete logger at the `verify_plan` boundary produces no bullet receipts on a logged CLI invocation exercise.
- Receipt `OSError` during `--rollup --deep` does not change exit code or captured stdout versus the unblocked run.
- `git diff --name-only` for this step touches only `tests/cli/test_review_cmds.py`.
- `plan_tool/cli/review_cmd.py` is byte-identical to pre-step HEAD.

## References

- [`docs/implementation-plans/2-verify-all-deep-model-failure-receipts.md`](docs/implementation-plans/2-verify-all-deep-model-failure-receipts.md) — Step 3 description, deep reason table, and sidecar identity rules.
- [`docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/02-emit-verify-all-bullet-receipts-plan.md`](docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/02-emit-verify-all-bullet-receipts-plan.md) — Launcher behavior this step assumes landed in step 2.
- [`DATA_CONTRACT.md`](DATA_CONTRACT.md) — `ModelFailureReceipt` redaction and disposition rules for assertions on JSONL fields.
- [`plan_tool/cli/review_cmd.py`](plan_tool/cli/review_cmd.py) — `_run_logged_audit`, `_cmd_verify_body`, `cmd_verify`, `cmd_verify_all` (read-only for this step).
- [`plan_tool/launcher.py`](plan_tool/launcher.py) — `verify_plan`, `_run_deep_for_step`, `_record_verify_all_failure_receipt`, `parse_deep_verdict` (behavior under test, not edited here).
- [`tests/cli/test_review_cmds.py`](tests/cli/test_review_cmds.py) — `TestVerifyAllCmdRunLogReceipts`, `_bind_launcher_invoker_stub`, `_SequenceInvoker`, `_register_sweep_plan`.
- [`tests/test_launcher.py`](tests/test_launcher.py) — `TestRunAllDoneStepsVerifyAllFailureReceipts` and the planned `TestRunDeepForStepVerifyAllFailureReceipts` patterns for reasons and identities.

## Applicable guardrails

- **Plan scope guardrails — behavior** — Tests must not require changes to rollup verdict lines, bullet result tokens, `--fail-on-findings`, or exit code; they only add receipt expectations and stability checks around existing stdout.
- **Plan scope guardrails — content** — Every case uses `_assert_no_rejected_text_in_jsonl`; do not assert raw model stdout in JSONL.
- **Plan out of scope** — No receipts from other producers; no edits to `review_cmd.py`, launcher, or docs in this step.
- **Plan audit guardrails** — Do not add tests that fail the command when `parse_deep_verdict` returns `None` or when bullets are `UNKNOWN`; do not treat parseable verdicts as missing receipts.

## Deferred

- **Producer documentation and backlog closure** — `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, `changelog.d/` — step 4 of the plan.
- **Consolidating `_IdentityOverrideLogger` into a shared test helper** — optional follow-up; copying the small delegate locally keeps this step inside one file.
- **Launcher unit coverage** — remains owned by steps 1–2 in `tests/test_launcher.py`; this step does not duplicate every parametrized launcher case at the CLI layer.
