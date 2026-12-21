# Step 2 — Pin standalone walk logging and detail-reconcile failure receipts in tests

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds deterministic tests that prove step 1’s logger wiring delivers the same redacted `model_failure_receipt` contract as logged `reconcile-plan --refresh` when a TTY `reconcile-plan-walk` applies a finding that runs follow-on `detail-reconcile`. Tests live only in `tests/test_review_walk.py`, `tests/cli/test_review_cmds.py`, and optionally `tests/cli/test_review_actions.py`; production modules do not change. The main design choice is to drive the receipt matrix through `main([..., "reconcile-plan-walk", ...])` and reuse helpers from `TestReconcilePlanRefreshCmdRunLogReceipts` (`_tuple_invoker`, `_receipts`, `_assert_no_rejected_text_in_jsonl`, `_bind_run_step_invoker_stub`) instead of duplicating launcher-level cases. No-spend paths, interrupt `rc=130`, and inline `reconcile-plan` walks must stay free of `reconcile-plan-walk` JSONL.

## Table of Contents

- [Summary](#summary) — Outcome and where tests land.
- [Why](#why) — Gap this step closes.
- [Input](#input) — Contracts step 1 and existing receipt tests provide.
- [Files (creates vs edits)](#files-creates-vs-edits) — Test-only footprint.
- [Implementation](#implementation) — What to assert and how to drive it.
- [Tests](#tests) — Roster and green gate.
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [References](#references) — Docs and precedent tests.
- [Applicable guardrails](#applicable-guardrails) — Plan fences for this step.
- [Deferred](#deferred) — Explicitly not here.

## Why

Step 1 opens `RunLogWriter` on TTY standalone `cmd_review_walk` and forwards `run_logger` into `_build_review_action_fn`; `plan_tool/launcher.py:_record_reconcile_failure_receipt` already emits receipts when a complete logger reaches `run_step(..., mode="detail-reconcile")`. Without tests, regressions could reopen the walk with no logger, emit receipts on no-spend paths, leak raw replies into JSONL, or add a second `reconcile-plan-walk` log during an inline `reconcile-plan` walk. This step pins those fences before docs claim the slice shipped.

## Input

- **Step 1 outcome** — TTY `plan_tool/cli/review_cmd.py:cmd_review_walk` opens one log with `command="reconcile-plan-walk"`, passes `run_logger` into `_build_review_action_fn`, and closes with `run_end` in `finally` (including `KeyboardInterrupt` → `rc=130`, `error="interrupted"`). Tests must assume this wiring exists; they go red at HEAD until step 1 lands.
- **Receipt contract** — `tests/test_launcher.py:TestRunStepReconcileFailureReceipts` (mode `detail-reconcile`) and `tests/cli/test_review_cmds.py:TestReconcilePlanRefreshCmdRunLogReceipts` define the shipped shape: `phase=="claude_call"`, `reason` in `invoke` / `invoker-raised` / `malformed-findings`, `sidecar_disposition` `written` / `no-response` / `write-failed`, sidecar under `.plan-tool/parse-failures/_run/<slug>/`, and no raw reply text in JSONL.
- **Walk apply seam** — `tests/test_review_walk.py:TestWalkApplyDispatchesAction` shows bare Enter apply on a rec whose `suggested_action` names `plan-tool detail … --reconcile --step N` calls `action_fn` when wired.
- **Dispatch seam** — `tests/test_review_walk.py:TestNestedReconcileWalk:test_dispatch_reconcile_runs_fresh_when_user_declines_reuse` stubs `launcher.run_step` and decline reuse; mirror that pattern with `run_logger` forwarded from the builder when asserting in `tests/cli/test_review_actions.py`.
- **Helpers** — `tests/cli/test_review_cmds.py` module-level `_reconcile_run_log_paths`, `_read_reconcile_cmd_events`, `_receipts`, `_sidecar_files`, `_tuple_invoker`, `_bind_run_step_invoker_stub`, `_MALFORMED_RECONCILE_REPLY`, `_USABLE_FINDINGS_STDOUT`.

## Files (creates vs edits)

- **New files:** none.

- **Existing files (edits only):**
  - **`tests/cli/test_review_cmds.py`** — New class (e.g. `TestReconcilePlanWalkCmdRunLogReceipts`) plus small helpers to read the walk-owned JSONL (`run_start.command == "reconcile-plan-walk"`). Extend module docstring to list the new class beside `TestReconcilePlanRefreshCmdRunLogReceipts`. Receipt matrix via `main(registered_plan.argv("reconcile-plan-walk", ...))`. One case that inline `reconcile-plan` walk leaves no `reconcile-plan-walk` log (only existing `reconcile-plan` command logger).
  - **`tests/test_review_walk.py`** — Extend `TestCliReviewWalkSubcommand:test_cmd_review_walk_tty_keeps_full_policy_and_action_setup` to assert non-`None` `run_logger` on `_build_review_action_fn`. Add run-log lifecycle cases: `run_start`/`run_end` only when the action handler is built, no-spend silence, interrupt `130`, unresolved `plan_path` (no log). Reuse `_setup_walk_repo`, `_force_tty`, `_save_direct_walk_sidecar` patterns from sibling tests.
  - **`tests/cli/test_review_actions.py`** — Only if needed: one focused case that `_build_review_action_fn(..., run_logger=writer)` forwards the same object into `run_step` for `_dispatch_detail_reconcile` (stub `plan_tool.launcher.run_step`, decline saved reuse). Prefer not duplicating `TestNestedReconcileWalk` mechanics; add the smallest seam test the CLI matrix does not already cover.

## Implementation

### Hard requirements (what must be true)

- **Receipt matrix on the walk JSONL** — For each closed rejection below, a logged TTY walk that applies one detail-reconcile dispatch must leave exactly one `model_failure_receipt` on the **walk** run log (same `run_id` as `run_start`), not on a second file:
  - **`invoke`** — non-zero invoker rc with non-empty retained reply → `reason=="invoke"`, `sidecar_disposition=="written"`, sidecar bytes match reply, hashes in JSONL only.
  - **`invoker-raised`** — invoker raises → `reason=="invoker-raised"`, `sidecar_disposition=="no-response"`, no sidecar files; walk outcome still completes via existing action exception handling (no new exit-code contract).
  - **`malformed-findings`** — rc 0 with `_MALFORMED_RECONCILE_REPLY` → `reason=="malformed-findings"`, walk command exit `0` unchanged.
  - **Length-zero reply** — Parametrize `(rc, reason)` like refresh tests: `(3, "invoke")` and `(0, "malformed-findings")` with `""` stdout → `sidecar_disposition=="no-response"`, no sidecar file, `reason` stays in that pair.
  - **Whitespace-only retained reply** — Exit-0 malformed stdout that retains whitespace bytes (for example `"   "`) → `reason=="malformed-findings"`, `sidecar_disposition=="written"`, sidecar file present. This is not `no-response`.
- **No receipt when nothing failed** — Usable findings (`_USABLE_FINDINGS_STDOUT` or `## Findings\n_(none)_\n`), saved `detail-reconcile` reuse without calling `run_step`, and validation / empty-save / non-TTY / remote skip-only / unresolved-plan paths must emit **zero** `model_failure_receipt` on any new walk log.
- **Incomplete logger** — Mirror `test_refresh_incomplete_logger_emits_no_sidecar_nor_receipt`: wrap the walk logger so `run_id` is missing; a rejecting follow-on call writes neither sidecar nor receipt.
- **Observable walk unchanged** — For usable findings, reuse, and `RunLogWriter.model_failure_receipt` `OSError` (refresh pattern: `test_refresh_receipt_oserror_leaves_exit_code_unchanged`), assert exit code and captured stdout/stderr match the baseline without receipt blocking; stderr may still carry `warning: could not record model failure receipt`.
- **JSONL redaction** — Every matrix case uses a unique sentinel substring in the stub reply and calls `_assert_no_rejected_text_in_jsonl(events, sentinel)`.
- **Run log lifecycle** — `RunLogWriter.start` and `run_end` appear only when `_build_review_action_fn` is built (`plan_path is not None` on the TTY path with non-empty recommendations). No log when `action_fn` stays `None` (unresolved plan), and no log on early exits named in the step title.
- **Interrupt** — Stub `walk_recommendations` to raise `KeyboardInterrupt` on the logged TTY path; expect `SystemExit(130)` and a `run_end` with `rc==130`, `error=="interrupted"`, `outcome=="error"`.
- **Inline reconcile-plan** — A TTY `reconcile-plan` run that walks inline (existing `run_logger`, `command=="reconcile-plan"`) must not create any JSONL whose `run_start.command` is `reconcile-plan-walk`.

### Recommended approach

- **Drive receipts through `main`, not direct `run_step`** — One way: add `_stub_walk_detail_reconcile_cli(registered_plan, monkeypatch, invoker, ...)` parallel to `_stub_refresh_cli`:
  - Seed `_save_direct_walk_sidecar` (or equivalent) with one rec whose `suggested_action` is `run \`plan-tool detail demo --reconcile --step 1\` to confirm` (match `TestWalkApplyDispatchesAction` / `TestNestedReconcileWalk` wording).
  - `_force_tty(monkeypatch)`; queue `builtins.input` or inject answers so the walk **applies** the finding (bare Enter).
  - Decline saved detail-reconcile reuse (`"n"` on reuse prompt) unless the case targets reuse-without-spend.
  - Call `_bind_run_step_invoker_stub(monkeypatch, invoker)` before `main(registered_plan.argv("reconcile-plan-walk", "demo", ...))`.
  - Read events with a helper that selects the walk log, e.g. the JSONL under `.plan-tool/runs/<slug>/` whose first event is `run_start` with `command=="reconcile-plan-walk"` (if multiple logs exist in one slug dir after inline-walk tests, filter by `command`, do not assume a single file).
- **Reuse refresh assertions verbatim** — Field-level expectations should match `TestReconcilePlanRefreshCmdRunLogReceipts` for the same invoker stubs; only the argv prefix and log `command` differ.
- **`test_review_walk.py` stays the home for log open/close fences** — Step 1’s detail already lists several cases; step 2 owns the full set including `run_logger` on the builder stub and `plan_path is None`:
  - Unresolved plan: manifest without a resolvable plan file but a saved review for `args.name` → TTY walk runs with `action_fn=None`, **no** `.plan-tool/runs` JSONL for `reconcile-plan-walk`.
- **`test_review_actions.py` optional seam** — Add only `test_build_review_action_fn_forwards_run_logger_to_run_step_on_detail_reconcile` if the CLI matrix cannot observe `kwargs["run_logger"]` without a direct builder call (split-proof: import `_build_review_action_fn` from `plan_tool.cli`, construct `PlanToolContext` like existing tests).

### Gotchas

- **Patch site** — Stub `plan_tool.launcher.run_step` (or use `_bind_run_step_invoker_stub` which already wraps the real `run_step` with injected `invoker`); do not patch a `plan_tool.cli` re-export unless a test already does for that path.
- **`registered_plan` vs `_setup_walk_repo`** — Receipt matrix fits `registered_plan` + `main(registered_plan.argv(...))`; lifecycle and remote/non-TTY cases keep using `tests/test_review_walk.py` fixtures for consistency with `TestCliReviewWalkSubcommand`.
- **Saved reuse** — Seed `kind="detail-reconcile"` save and answer reuse `"y"`; assert no `run_step` call (monkeypatch guard) and `_receipts(events)==[]`.
- **Malformed exit 0** — Do not assert walk exit non-zero; receipt is delivered, not verified (plan audit guardrails).
- **Sidecar ordering** — Optional one case mirroring `test_refresh_sidecar_store_completes_before_model_failure_receipt` with a spy on `RunLogWriter.model_failure_receipt` if cheap; not required if refresh + launcher classes already pin ordering and walk only adds CLI wiring.

### Rejected alternative

- **Copying the full `TestRunStepReconcileFailureReceipts` matrix into `test_review_walk.py`** — Duplicates launcher truth; the walk slice only needs to prove logger forwarding plus one JSONL command name. Keep launcher cases in `tests/test_launcher.py`; keep CLI refresh cases as the template for walk CLI cases.

## Tests

Green-before-done: every test below must pass before this step is done.

### Tests for this step

**`tests/cli/test_review_cmds.py` (`TestReconcilePlanWalkCmdRunLogReceipts` or equivalent)**

- `test_walk_invoke_nonzero_emits_one_claude_call_invoke_receipt_with_written_sidecar` — `main` + stub invoker rc 3; walk log receipt shape matches refresh invoke case; sentinel absent from JSONL.
- `test_walk_invoker_raised_emits_invoker_raised_no_response_without_jsonl_secret` — raising invoker; one receipt; no sidecar; sentinel absent.
- `test_walk_malformed_findings_exit_zero_emits_malformed_findings_receipt` — rc 0 + `_MALFORMED_RECONCILE_REPLY`; walk rc 0.
- `test_walk_length_zero_reply_emits_no_response_without_sidecar` — parametrized `(3, invoke)` / `(0, malformed-findings)` with empty stdout.
- `test_walk_whitespace_only_reply_writes_sidecar` — exit-0 malformed whitespace-only retained stdout; `sidecar_disposition=="written"`; sidecar file present.
- `test_walk_incomplete_logger_emits_no_sidecar_nor_receipt` — `_IdentityOverrideLogger` drops `run_id`; rejecting follow-on call writes neither sidecar nor receipt.
- `test_walk_usable_findings_emit_no_receipt` — `_USABLE_FINDINGS_STDOUT`; empty `_receipts`.
- `test_walk_saved_detail_reconcile_reuse_emits_no_receipt` — reuse `"y"`, `run_step` not called.
- `test_walk_receipt_oserror_leaves_exit_code_unchanged` — block/unblock `model_failure_receipt`; stderr warning; rc unchanged.
- `test_reconcile_plan_inline_walk_creates_no_reconcile_plan_walk_jsonl` — TTY `reconcile-plan` with walk; any JSONL has `run_start.command=="reconcile-plan"` only; no `reconcile-plan-walk` command in repo `.plan-tool/runs`.

**`tests/test_review_walk.py` (`TestCliReviewWalkSubcommand` extensions)**

- `test_cmd_review_walk_tty_keeps_full_policy_and_action_setup` — extend: `kwargs["run_logger"]` is not `None`.
- `test_cmd_review_walk_tty_opens_run_log_only_when_action_handler_built` — resolved plan + recs: one `run_start`/`run_end`, `command=="reconcile-plan-walk"`.
- `test_cmd_review_walk_unresolved_plan_tty_opens_no_run_log` — `plan_path` unresolved, TTY walk: no walk JSONL; `action_fn` not built (stub builder or forbid call).
- `test_cmd_review_walk_non_tty_opens_no_run_log` — alongside existing report-only test; assert no `.plan-tool/runs` JSONL.
- `test_cmd_review_walk_remote_skip_opens_no_run_log` — remote skip-only; no JSONL.
- `test_cmd_review_walk_validation_failure_opens_no_run_log` — invalid `--id`; rc 2; no JSONL.
- `test_cmd_review_walk_empty_recommendations_opens_no_run_log` — rc 0; no JSONL.
- `test_cmd_review_walk_interrupt_emits_run_end_error_130` — `KeyboardInterrupt`; `SystemExit(130)`; `run_end` fields pinned.

**`tests/cli/test_review_actions.py` (if added)**

- `test_build_review_action_fn_forwards_run_logger_to_run_step_on_detail_reconcile` — builder called with `run_logger=writer`; `run_step` receives the same object on fresh detail-reconcile dispatch.

## Acceptance criteria

- `uv run pytest tests/cli/test_review_cmds.py -k ReconcilePlanWalkCmdRunLogReceipts -q` passes (class name may differ slightly but must be discoverable by `-k reconcile_plan_walk` and receipt behavior).
- `uv run pytest tests/test_review_walk.py::TestCliReviewWalkSubcommand -q` passes including new/extended run-log cases.
- If `test_review_actions.py` gains a case, `uv run pytest tests/cli/test_review_actions.py -q` passes.
- Walk receipt tests fail at HEAD before step 1 and pass with step 1 wired.
- No test file introduces runtime dependencies beyond existing dev deps.
- `rg 'reconcile-plan-walk' tests/cli/test_review_cmds.py` shows the new receipt class driving `main(..., "reconcile-plan-walk", ...)`.
- No production file under `plan_tool/` is modified in this step’s commit.

## References

- [DATA_CONTRACT.md](DATA_CONTRACT.md) — `model_failure_receipt` and sidecar disposition vocabulary (read-only; no edits in this step).
- [docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/01-cmd-review-walk-open-runlogwriter-when.md](docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/01-cmd-review-walk-open-runlogwriter-when.md) — Logger wiring step 2 assumes shipped.
- [docs/implementation-plans/plan-seeds/archive/completeness-audit-drift-model-failure-receipts.replaced.md](docs/implementation-plans/plan-seeds/archive/completeness-audit-drift-model-failure-receipts.replaced.md) — Settled receipt/sidecar decisions reused here.
- `tests/test_launcher.py:TestRunStepReconcileFailureReceipts` — Ground truth for `detail-reconcile` receipt fields at the launcher seam.
- `tests/cli/test_review_cmds.py:TestReconcilePlanRefreshCmdRunLogReceipts` — Template for CLI `main` receipt tests and shared helpers.

## Applicable guardrails

- **Plan intent** — Tests cover only follow-on `detail-reconcile` under a logged standalone walk; they must not require changing walk printed results, saved findings, apply annotations, or exit codes except the existing interrupt `130` contract from step 1.
- **Step intent** — Test-only proof before docs; no production edits in this step.
- **Scope guardrails** — Tests must assert JSONL never contains raw reply text; must not expect new receipt fields, retry behavior, or exit-code gates on receipts.
- **Out of scope (plan)** — No tests demanding walk `apply_finding` receipts, completeness paths, `jira` logs, or changes to already-logged `reconcile-plan` / `detail --reconcile` producers beyond the inline-walk negative check.
- **Audit guardrails** — Missing receipts on producers listed in plan Out of scope is not a failure mode for this step’s suite.

## Deferred

- **Production logger wiring** — `plan_tool/cli/review_cmd.py:cmd_review_walk`; owned by step 1, not this step.
- **Docs and backlog updates** — `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, `BACKLOG.md`, `changelog.d/`; later plan steps.
- **Walk `apply_finding` receipts** — Separate backlog/plan slice.
- **Consolidating walk vs refresh CLI helpers into one module** — Nice-to-have; out of scope unless duplication becomes painful (route to reconcile/BACKLOG).
