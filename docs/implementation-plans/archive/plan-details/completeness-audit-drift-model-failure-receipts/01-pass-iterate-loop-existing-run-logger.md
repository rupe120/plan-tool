> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Thread iterate `run_logger` into drift auto-reconcile

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Logged standalone `completeness-audit --iterate` already opens one run log and passes that logger into `apply_finding`, but the pre-apply and post-apply drift branches call `_run_auto_reconcile_on_drift` without it, so drift `detail-reconcile` cannot write `model_failure_receipt` events. This step adds `run_logger=run_logger` on both call sites inside `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop`, matching `plan_tool/cli/reconcile.py:_iterate_reconcile_loop`, `plan_tool/create.py`, and `plan_tool/detail.py`. No new log, no changes to halt text, saved findings, or exit codes. Receipt production stays in the existing `run_step` / `_record_reconcile_failure_receipt` path.

## Table of Contents

- [Summary](#summary) — outcome and scope in one pass
- [Input](#input) — where `run_logger` comes from and when it is `None`
- [Why](#why) — gap this step closes
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths only
- [Implementation](#implementation) — what to change and what not to touch
- [Tests](#tests) — regression gate for this step; receipt tests are step 2
- [Acceptance criteria](#acceptance-criteria) — checkable done state
- [References](#references) — plan and code anchors
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this edit
- [Deferred](#deferred) — intentionally later work

## Why

`plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` already accepts `run_logger` and passes it to `plan_tool/launcher.py:run_step`, which emits step-scoped reconcile receipts through `_record_reconcile_failure_receipt` when the logger is complete. The completeness iterate loop receives the same logger and uses it for `apply_finding`, but both drift auto-reconcile calls omit the keyword, so even a logged `--iterate` run leaves drift reconcile failures without receipts. Wiring the existing parameter through closes that gap with a two-argument change and no new machinery.

## Input

- **`run_logger` on `_run_iterate_convergence_loop`** — keyword-only parameter (`run_logger=None`) already on `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop`. The loop uses it for `apply_finding_dispatch` / `apply_finding`; this step extends the same value to auto-reconcile.
- **Who sets it** — `plan_tool/cli/completeness_cmd.py:cmd_completeness` opens `RunLogWriter.start(..., command="completeness")` into `_iter_run_logger` when `budget.enabled` and `_suppress_run_log` is false, then passes `run_logger=_iter_run_logger` into the qualified `completeness_phases._run_iterate_convergence_loop(...)` call. Nested tails from `plan_tool/cli/authoring.py:_run_completeness_tail` set `_suppress_run_log`, so the logger stays `None` by design.
- **Downstream contract** — `plan_tool/cli/reconcile.py:_run_auto_reconcile_on_drift` is a thin re-export of `run_auto_reconcile_on_drift`; adding `run_logger=` on the completeness calls is enough — no wrapper signature change.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `plan_tool/cli/completeness_phases.py` — in `_run_iterate_convergence_loop`, add `run_logger=run_logger` to:
    - the pre-apply drift branch: `_run_auto_reconcile_on_drift(...)` guarded by `auto_reconcile_on_drift` immediately after `_emit_drift_halt_warning` with `phase="before"`
    - the post-apply drift branch: the matching call after post-apply drift detection (same guard and kwargs shape as pre-apply, different `drifted=` list)

## Implementation

**Behavior change:** when `run_logger` is a complete iterate logger, drift auto-reconcile `detail-reconcile` calls use that same log for failure receipts; when `run_logger` is `None`, behavior matches today (no receipts from this path, stderr summaries unchanged).

**Recommended approach (smallest proof):**

- Locate the two `_run_auto_reconcile_on_drift(` invocations inside the `while` convergence loop in `_run_iterate_convergence_loop` (pre-apply drift halt and post-apply drift halt).
- On each call, add **`run_logger=run_logger`** alongside the existing keyword args (`drifted`, `file_to_step`, `plan_path`, `plan_slug`, `repo_root`).
- **Do not** rename the import, switch to `plan_tool.auto_reconcile.run_auto_reconcile_on_drift` directly, or wrap the helper — the module already imports `_run_auto_reconcile_on_drift` from `plan_tool/cli/reconcile.py` at top level; keep that seam for existing monkeypatches and `tests/test_cli.py` patterns.

**Match siblings (intent, not a line copy):**

- `plan_tool/cli/reconcile.py:_iterate_reconcile_loop` passes `run_logger=run_logger` into body-local `run_auto_reconcile_on_drift` on pre/post drift branches.
- `plan_tool/create.py` and `plan_tool/detail.py` pass the loop’s `run_logger` the same way on their drift branches.

**Hard requirements (must hold):**

- **Same logger instance** — pass the loop parameter `run_logger`, not a new `RunLogWriter.start`, so drift reconcile shares the `completeness` command log opened in `cmd_completeness`.
- **No second run log** — must not call `RunLogWriter.start` anywhere in this step.
- **Silent when `None`** — do not synthesize a logger when the caller suppressed or omitted one; `run_auto_reconcile_on_drift` and `_record_reconcile_failure_receipt` already no-op without a complete logger.
- **Leave producers untouched** — no edits to `plan_tool/launcher.py`, `plan_tool/auto_reconcile.py`, `plan_tool/run_log.py`, or `plan_tool/model_response_sidecar.py`; receipts appear only because `run_logger` finally reaches `run_step`.
- **Leave halt semantics untouched** — do not change `_emit_drift_halt_warning`, `HALT_PRE_APPLY_DRIFT` / `HALT_POST_APPLY_DRIFT`, early `return _halt(...)`, exit code `2`, or `getattr(args, "auto_reconcile_on_drift", True)` / `--no-auto-reconcile-on-drift` behavior.
- **File scope** — only `plan_tool/cli/completeness_phases.py`; zero-diff everywhere else.

**Rejected alternative:** opening a child logger or a per-drift `RunLogWriter` inside the loop — duplicates slug/run_id, breaks the plan’s “one command log” contract, and risks double `run_end`.

**Gotchas:**

- Both branches must be updated; updating only pre-apply leaves post-apply drift without receipts.
- The post-apply call sits inside the post-apply drift handling block (after `check_drift` / collision refresh logic), not next to the pre-apply call — grep `_run_auto_reconcile_on_drift` in this file and confirm **exactly two** call sites each gain `run_logger=`.

## Tests

Step 2 adds receipt-focused tests. For step 1, rely on regression: the change must not break existing drift auto-reconcile or iterate wiring tests.

### Tests for this step

- **Green-before-done:** run `uv run pytest tests/test_cli.py::TestCmdCompletenessConceptWiring -q` and `uv run pytest tests/test_auto_reconcile.py -q` (and any other completeness iterate tests you touched while verifying) — all must pass before the step is done.
- **No new tests in step 1** — the plan assigns `run_logger` forwarding assertions and `model_failure_receipt` integration to step 2 (`tests/test_cli.py`, `tests/test_auto_reconcile.py`, `tests/cli/test_completeness_cmd.py`).

## Acceptance criteria

- Both `_run_auto_reconcile_on_drift(` call sites inside `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop` include `run_logger=run_logger` in their keyword arguments.
- `rg '_run_auto_reconcile_on_drift\(' plan_tool/cli/completeness_phases.py` shows exactly two invocations, each with `run_logger`.
- `git diff` for this step touches only `plan_tool/cli/completeness_phases.py` (no other production or test files in the same commit if this step is committed alone).
- Existing tests `tests/test_cli.py::TestCmdCompletenessConceptWiring::test_auto_reconcile_on_drift_runs_reconcile_per_affected_step` and `test_no_auto_reconcile_on_drift_flag_suppresses_reconcile` pass unchanged.
- No new `RunLogWriter.start` in `plan_tool/cli/completeness_phases.py`.

## References

- [Completeness Audit Drift Model Failure Receipts plan](docs/implementation-plans/2-completeness-audit-drift-model-failure-receipts.md) — step 1 intent, scope guardrails, and step 2 test ownership
- [BUG_BACKLOG.md](BUG_BACKLOG.md) — “Model-backed commands do not share one complete terminal failure receipt”; this slice is the completeness drift auto-reconcile line
- `plan_tool/cli/completeness_cmd.py:cmd_completeness` — where `_iter_run_logger` is opened and passed into `_run_iterate_convergence_loop`
- `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` — `run_logger` parameter forwarded to `run_step`
- `plan_tool/launcher.py:_record_reconcile_failure_receipt` — receipt emission when `mode` is reconcile-family and the logger has `repo_root`, `slug`, and `run_id`

## Applicable guardrails

- **Plan intent — receipts without changing operator outcome** — this step only attaches the logger; it must not change printed halt, saved findings, drift-halt exit codes, or treat unusable exit-0 replies as command failure.
- **Scope guardrails — no second log** — must not open another run log or log nested completeness tails; passing through `None` preserves today’s silent path.
- **Scope guardrails — no producer/schema churn** — must not add receipt fields, sidecar disposition, retries, or edit `plan_tool/launcher.py` / sidecar writers; reuse the shipped producer unchanged.
- **Out of scope** — walk `detail-reconcile`, walk `apply_finding`, non-iterate audit, `plan_audit` conceptual receipts, create/detail/reconcile iterate wiring (already correct), BACKLOG #176, and docs/backlog updates (later plan steps).

## Deferred

- Step 2 test coverage for `run_logger` on stubbed `run_step` and full `model_failure_receipt` integration — depends on this wiring landing first.
- Step 3 docs (`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, changelog) — documents behavior after tests pin it.
- Step 4 `BUG_BACKLOG.md` slice bookkeeping — after steps 2–3.
- All other receipt producers listed in the plan’s **Out of scope** — separate efforts.
