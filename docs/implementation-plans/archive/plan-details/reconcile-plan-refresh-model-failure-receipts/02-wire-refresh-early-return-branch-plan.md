> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Wire `--refresh` CLI branch to a lazy `run_logger_opener`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`reconcile-plan --refresh` today calls `refresh_plan` with no logger, so drift `detail-reconcile` work never lands in a run log and cannot pick up the receipts `run_step` already emits. After step 1’s spend gate exists on `refresh_plan`, this step wires `plan_tool/cli/review_cmd.py:cmd_review` so the early `--refresh` branch passes a lazy `run_logger_opener` that opens `RunLogWriter.start` only when step 1 invokes it, closes the log in `finally` like `_run_logged_audit`, and still returns through `_render_refresh` unchanged. The main design choice is a **standalone** open/`finally` block for refresh—not `_run_logged_audit`—because `--refresh --dry-run` must still reconcile on drift and must still open a log when the opener fires, unlike the audit helper’s dry-run no-log rule. Tests update `TestCmdReviewRefreshBranch::test_refresh_calls_entry_point_with_repo_root` to expect the opener keyword argument.

## Table of Contents

- [Summary](#summary) — outcome, files, and why refresh does not use `_run_logged_audit`
- [Why](#why) — the gap this step closes at the CLI boundary
- [Input](#input) — contracts from step 1 and existing CLI helpers this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — refresh-branch wiring, log fields, and invariants
- [Tests](#tests) — cases this step adds or changes
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — plan pointers and code precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly later work

## Why

Step 1 keeps the “will we spend Claude?” decision inside `refresh_plan` and exposes `run_logger_opener` so the CLI does not duplicate drift branches or open an empty log on no-drift, footprint-only restamp, or a reconcile tail with no mapped steps. Step 2 is the only `refresh_plan` production caller that should attach logging for operator-driven `reconcile-plan --refresh` (and `reconcile` / `review` aliases). Without this wiring, BACKLOG #176’s no-log behavior stays true even when refresh reconcile spends, and step 3 cannot prove receipts on the real CLI path.

## Input

- **Step 1 outcome** — `plan_tool/refresh.py:refresh_plan` gains keyword-only `run_logger_opener: Optional[Callable[[], object]] = None`. The opener runs at most once per call, only when a `detail-reconcile` `run_step` is imminent (at least one drifted path maps to a step), and is ignored when explicit `run_logger` is set. Direct callers with neither parameter keep silent behavior.
- **`plan_tool/cli/review_cmd.py:_run_logged_audit`** — reference for `RunLogWriter.start` arguments, `run_end` in `finally`, and `KeyboardInterrupt` → `rc=130` / `err_msg="interrupted"` / `raise SystemExit(130)`. Refresh must mirror the **close** semantics, not the dry-run early return at the top of `_run_logged_audit`.
- **`plan_tool/cli/review_cmd.py:_render_refresh`** — takes `RefreshOutcome` and `plan_name`; exit code is always `0` on completed refresh (findings do not flip rc). This step must not change it.
- **`plan_tool/run_log.py:RunLogWriter.start`** — already imported in `review_cmd`; `command` must be the canonical string `reconcile-plan`, not `args.command` (alias-safe grepping, same rule as `_run_logged_audit` docstring).
- **At HEAD before step 1** — `run_logger_opener` is absent from `plan_tool/refresh.py`; confirm with `rg run_logger_opener plan_tool/refresh.py`. This step assumes step 1 has landed.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/cli/review_cmd.py` — replace the one-line `--refresh` return with opener wiring, `try`/`except KeyboardInterrupt`/`finally` log close, and update the stale comment that claims refresh opens no log.
  - `tests/cli/test_review_cmds.py` — update `TestCmdReviewRefreshBranch::test_refresh_calls_entry_point_with_repo_root`; add focused cases for opener forwarding and spend-gated log side effects as listed under [Tests](#tests).

## Implementation

### Behavior that must hold when done

- **Branch ordering unchanged** — `getattr(args, "refresh", False)` still runs immediately after `path = resolve_plan_for_context(...)`, still before `_prompt_reuse_saved_review` and `_run_logged_audit` / `review_plan_full`. Existing tests that assert audit paths never run on `--refresh` must stay green without edits to their assertions.
- **`run_logger_opener` only** — Pass a zero-argument callable into `refresh_plan(..., run_logger_opener=...)`. Do **not** pass `run_logger=` from the CLI unless tests choose to assert a pre-opened logger; production wiring uses the lazy opener so step 1’s spend gate decides when `RunLogWriter.start` runs.
- **Log open parameters** — When the opener runs, `RunLogWriter.start` must use:
  - `repo_root=ctx.repo_root`
  - `slug=args.name` (run-log directory slug, not `outcome.plan_slug`)
  - `command="reconcile-plan"` (literal canonical verb)
  - `argv=list(sys.argv[1:])` (same as `_run_logged_audit`)
  - `plan_path=path` (resolved plan path)
  - `flags` at minimum `{"refresh": True, "dry_run": bool(getattr(args, "dry_run", False))}` — use `getattr` for `dry_run` even though the parser defines it (hand-built `Namespace` tests elsewhere in this repo).
- **Log close** — Track `run_logger: Optional[RunLogWriter] = None`, `rc = 1`, `err_msg: Optional[str] = None`. After `refresh_plan` returns, set `rc` from `_render_refresh(outcome, args.name)` and return it. In `finally`, when `run_logger is not None`, call `run_logger.run_end(outcome=("success" if rc == 0 else "error"), rc=rc, error=err_msg)` — same shape as `_run_logged_audit`.
- **`KeyboardInterrupt`** — On interrupt during `refresh_plan` or `_render_refresh`, set `rc = 130`, `err_msg = "interrupted"`, re-raise `SystemExit(130)` after `finally` closes the log if one was opened. Match `_run_logged_audit` so POSIX 130 is preserved.
- **Dry-run is not a no-log shortcut for refresh** — Do **not** route `--refresh` through `_run_logged_audit` and do **not** copy its `if getattr(args, "dry_run", False): return body(None)` gate. `--refresh --dry-run` still reconciles on drift today; when step 1 invokes the opener, the CLI must still open a complete logger. `dry_run` belongs only in the `flags` dict for log metadata, not as a reason to pass `run_logger_opener=None`.
- **No opener call means no log file** — When step 1 never calls the opener (no-drift fast path, footprint-only restamp, zero-spend reconcile tail), `run_logger` stays `None` and `finally` must not call `run_end`. Do not eagerly open a log at the start of the refresh branch.
- **User-visible behavior frozen** — stdout/stderr text, saved findings, grounding re-stamp, walk pointer, and exit codes come only from `refresh_plan` + `_render_refresh`; opening/closing the log must not add prints or change rc. An invoker raise still propagates after the receipt; do not catch it into a zero exit.

### Recommended approach (adapt as needed)

One way: wrap the existing refresh call in a small local block beside `_run_logged_audit` rather than extending `_run_logged_audit` itself:

- Define nested `_open_run_log()` that memoizes `RunLogWriter.start` into `run_logger` (same idempotent pattern as `_run_logged_audit`’s inner opener).
- Call `outcome = refresh_plan(path, ctx.repo_root, run_logger_opener=_open_run_log)`.
- `return _render_refresh(outcome, args.name)` inside `try`.

**Rejected alternative:** call `_run_logged_audit(lambda lg: ..., flags=..., preflight=None)` for refresh. That helper unconditionally skips log open on `dry_run` and always opens the log at the start of non-dry audit work—both conflict with refresh’s spend-gated opener and the plan’s `--refresh --dry-run` rule.

**Rejected alternative:** open the log before `refresh_plan` whenever drift might occur. That duplicates step 1’s gate and risks empty JSONL on no-spend tails (BACKLOG #176).

### Call sites and zero-diff neighbors

| Location | Step 2 action |
| --- | --- |
| `plan_tool/cli/review_cmd.py:cmd_review` (`--refresh` branch) | **Edit** — only production caller that should pass `run_logger_opener`. |
| `plan_tool/refresh.py:refresh_plan` | **No edit** (step 1). |
| `plan_tool/launcher.py:run_step` / receipt emission | **No edit** — receipts stay in the shipped producer. |
| `plan_tool/cli/completeness_phases.py` drift auto-reconcile | **No edit** — still passes no logger; later slice per plan Out of scope. |
| Direct `refresh_plan(...)` in `tests/test_refresh.py` | **No edit** — silent default remains valid. |

Update the comment above the refresh branch that says refresh runs “ahead of the run log” and opens no log—that text becomes wrong once this step ships.

### Constraints the implementer must not violate

- **Must not** edit `plan_tool/launcher.py` or add receipt/sidecar writes in the CLI.
- **Must not** change `_render_refresh` signature or rendering arms.
- **Must not** re-implement drift or bucketing in the CLI; only pass the opener.
- **Must not** add new flags to the argparse surface in this step.

## Tests

### Tests for this step

Every listed test must be green before the step is done (`uv run pytest tests/cli/test_review_cmds.py::TestCmdReviewRefreshBranch -q` at minimum).

- `test_refresh_calls_entry_point_with_repo_root` — still one call with positional `(plan_path, repo_root)`; **kwargs must include callable `run_logger_opener`** (or a non-`None` `run_logger` if the implementer chose eager open—opener is preferred). Must not assert `kwargs == {}`.
- `test_refresh_forwards_run_logger_opener_on_dry_run` — `main(..., "--refresh", "--dry-run")` with a `refresh_plan` spy; assert `run_logger_opener` is passed (dry-run must not strip the kwarg). Does not require drift or a JSONL file.
- `test_refresh_no_drift_does_not_create_run_log` — no-drift stub `refresh_plan` (existing lambda style); after `main(..., "--refresh")`, `_reconcile_run_log_paths(registered_plan.root, "demo")` is empty. Pins that the CLI does not open a log when the opener never runs.
- Existing `TestCmdReviewRefreshBranch` cases (`test_refresh_no_drift_skips_claude_and_reuse`, rendering tests) — must remain green unchanged in intent (stdout/stderr/rc).

Receipt scenarios (`model_failure_receipt`, invoker stubs, alias coverage) belong to **step 3**, not this step.

## Acceptance criteria

- `cmd_review` with `args.refresh` true calls `refresh_plan(path, ctx.repo_root, run_logger_opener=<callable>)` before any reuse prompt or logged audit body.
- When step 1 invokes the opener, `RunLogWriter.start` receives `command="reconcile-plan"`, `slug=args.name`, resolved `plan_path=path`, `argv=list(sys.argv[1:])`, and `flags` containing `refresh: True` and `dry_run` from `getattr(args, "dry_run", False)`.
- When the opener never runs, no file appears under `.plan-tool/runs/<slug>/` for that invocation (`test_refresh_no_drift_does_not_create_run_log`).
- `finally` calls `run_end` with `outcome="success"` and `rc=0` on a normal completed refresh; non-zero / interrupt paths match `_run_logged_audit`’s `run_end` shape.
- `--refresh --dry-run` still forwards `run_logger_opener` (not blocked by audit dry-run logic).
- `rg 'launcher' plan_tool/cli/review_cmd.py` shows no new receipt or `run_step` changes; `plan_tool/launcher.py` has no diff in this step’s commit.
- `TestCmdReviewRefreshBranch` passes including the updated `test_refresh_calls_entry_point_with_repo_root`.

## References

- [Reconcile Plan Refresh Model Failure Receipts plan — step 2 description](docs/implementation-plans/2-reconcile-plan-refresh-model-failure-receipts.md) — authoritative step text and scope fence.
- [Step 1 detail — `run_logger_opener` spend gate](docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/01-optional-keyword-only-run-logger-opener.md) — opener contract this step consumes.
- [`plan_tool/cli/review_cmd.py` — `_run_logged_audit`, `cmd_review`, `_render_refresh`](plan_tool/cli/review_cmd.py) — log open/close precedent and refresh rendering.
- [`DATA_CONTRACT.md` — `reconcile-plan` run log notes](DATA_CONTRACT.md) — still describes `--refresh` as silent until step 4; do not edit in this step.

## Applicable guardrails

- **Plan intent (failure receipts)** — This step only attaches the logger prerequisite; it must not add receipt emission, sidecar policy, or new event fields in the CLI.
- **Step intent** — Scope is logger wiring on the logged `--refresh` path, not changing reconcile outcomes.
- **Scope guardrails — allowed behavior** — Printed outcome, saved findings, grounding re-stamp, walk pointer, and exit codes must stay as they are; a log or sidecar failure must not override the command result.
- **Scope guardrails — logging** — No log on no-drift, footprint-only restamp, or zero-spend reconcile tail; no eager open in the CLI.
- **Scope guardrails — dry-run** — Must not make `--refresh --dry-run` skip reconcile; must not apply `_run_logged_audit`’s dry-run no-log rule to refresh.
- **Out of scope** — No `launcher.py` edits, no completeness-audit drift logger, no docs/backlog updates (steps 4–5), no step 3 receipt integration tests.

## Deferred

- **`tests/cli/test_review_cmds.py` receipt integration class (plan step 3)** — `model_failure_receipt` cases, invoker stubs, alias `review --refresh`, `--dry-run` with drift spend, and sidecar ordering — depends on this step’s opener wiring.
- **`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, changelog (plan step 4)** — operator/docs still say `--refresh` is silent until that non-code step.
- **BACKLOG / BUG_BACKLOG bookkeeping (plan step 5)** — narrowed after integration proof.
- **Extracting a shared helper from `_run_logged_audit` and the refresh block** — optional consolidation; two call sites with different dry-run rules; route to reconcile/BACKLOG if duplication becomes painful, not in this step.
- **Branch-awareness `refresh_plan` consumer** — if present, remains without `run_logger_opener` unless a separate effort scopes it.
