# Step 1 — Open a run log on TTY standalone reconcile-plan-walk

<!-- plan-tool:detail-format-version: 1 -->

## Summary

TTY `reconcile-plan-walk` (and aliases) will open one `RunLogWriter` for the interactive walk, pass that logger into `_build_review_action_fn`, and close the log in `finally` with the real exit code. Follow-on `detail-reconcile` calls through `run_step` can then emit the same `model_failure_receipt` events as other logged reconcile paths. Only `plan_tool/cli/review_cmd.py:cmd_review_walk` changes in production code; validation, empty saves, remote skip-only, non-TTY report-only, and unresolved `plan_path` stay log-free. The pattern mirrors `_run_logged_audit` in the same module rather than adding a new helper.

## Table of Contents

- [Summary](#summary) — Outcome and main touchpoint.
- [Why](#why) — Gap this step closes.
- [Input](#input) — Contracts the step reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — What to change on disk.
- [Implementation](#implementation) — Behavior, approach, and gotchas.
- [Tests](#tests) — Cases and green gate.
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [References](#references) — Where to read more.
- [Applicable guardrails](#applicable-guardrails) — Plan fences for this step.
- [Deferred](#deferred) — Explicitly not here.

## Why

`plan_tool/cli/review_actions.py:_dispatch_detail_reconcile` already passes `run_logger` into `run_step(..., mode="detail-reconcile")`, and `plan_tool/launcher.py:_record_reconcile_failure_receipt` writes receipts when the logger is complete. `cmd_review` and `plan_tool/cli/reconcile.py` already pass a logger into `_build_review_action_fn`, but `cmd_review_walk` builds the same action handler on a TTY with no logger, so nested detail-reconcile failures leave no `model_failure_receipt` in a walk-owned run log. This step adds logging only on the one standalone path that can spend follow-on Claude without opening a log today.

## Input

- **`RunLogWriter.start` / `run_end`** (`plan_tool/run_log.py`) — `start` takes `repo_root`, `slug`, `command`, `argv`, optional `plan_path`, optional `flags`. `run_end` takes `outcome` (`"success"` only when `rc == 0`, else `"error"`), `rc`, and optional `error`.
- **`_run_logged_audit`** (`plan_tool/cli/review_cmd.py`) — Reference for `try` / `finally`, initial `rc = 1`, `KeyboardInterrupt` → `rc=130`, `error="interrupted"`, `raise SystemExit(130)`, and `run_end` in `finally`.
- **`_build_review_action_fn`** (`plan_tool/cli/review_actions.py`) — Optional `run_logger`; forwards it to nested builders and `_dispatch_detail_reconcile` → `run_step`.
- **`cmd_review_walk` early exits** — All validation and selection returns, empty recommendations, `_is_remote_non_tty_input()` skip-only walk, and `not sys.stdin.isatty()` report-only path run before any logger; they must stay outside the logged region.

## Files (creates vs edits)

- **New files:** none.

- **Existing files (edits only):**
  - **`plan_tool/cli/review_cmd.py`** — In `cmd_review_walk`, after the TTY check and when `plan_path is not None`, open `RunLogWriter`, pass `run_logger` into `_build_review_action_fn`, wrap the walk in `try`/`finally`, track `rc` on every return from that region.
  - **`tests/test_review_walk.py`** — Extend the TTY policy test; add cases that the log opens only on the logged path and stays closed on excluded paths.
  - **`tests/cli/test_review_cmds.py`** — Optional small class mirroring `TestVerifyAllRunLog` for `reconcile-plan-walk` `run_start` / `run_end` JSONL (if not fully covered in `test_review_walk.py`).
  - **`tests/cli/test_review_actions.py`** — Only if a CLI-level assertion is needed that `run_logger` is non-`None` at the builder; prefer concentrating walk log tests in `test_review_walk.py`.

Add the test paths to the step frontmatter `files:` list before implementation if plan validation requires the list to match every edited path.

## Implementation

### What changes

- **Logged region starts** only after every early exit in `cmd_review_walk` and only when:
  - `sys.stdin.isatty()` is true (full walk, not report-only),
  - not `_is_remote_non_tty_input()` (that branch already returned),
  - `saved.recommendations` is non-empty (empty save already returned),
  - `plan_path is not None` (when `None`, `action_fn` stays `None` and no log opens — same as today, and this path cannot dispatch detail-reconcile).

- **Open the writer** immediately before `_build_review_action_fn` (one way: inline, matching `plan_tool/cli/reconcile.py` around `RunLogWriter.start` for single-step detail-reconcile):
  - `repo_root=ctx.repo_root`
  - `slug=args.name`
  - `command="reconcile-plan-walk"` (canonical verb, not the alias argv spelling — same rule as `_run_logged_audit` using `"reconcile-plan"` not `"review"`)
  - `argv=list(sys.argv[1:])`
  - `plan_path=plan_path`
  - `flags`: bounded dict of walk-relevant values, e.g. `rewalk`, `include_info` (or `skip_info` if that matches nearby handlers — keep the dict small per `RunLogWriter.start` docstring), plus structural remedy flags read via `getattr` on `args`: `apply_structural`, `merge_remedy`, `reground_remedy`, `reground_rebaseline` (and `--id` if other walk logs include it — only add keys that are real flags on this parser).

- **Pass `run_logger=run_logger`** into `_build_review_action_fn` on the same keyword set as `cmd_review` uses in `_cmd_review_body` (structural flags, `saved_plan_fingerprint`, `state`, etc.). Do not change `review_actions.py` or `launcher.py` in this step.

- **Lifecycle** (hard — match `_run_logged_audit`):
  - `rc = 1` and `err_msg: Optional[str] = None` before `try`.
  - Set `rc` to the value returned on each success path (today the walk path returns `0`).
  - `except KeyboardInterrupt`: set `rc = 130`, `err_msg = "interrupted"`, re-raise `SystemExit(130)`.
  - `finally`: call `run_logger.run_end(outcome=("success" if rc == 0 else "error"), rc=rc, error=err_msg)`.

- **Rejected alternative:** Routing this path through `_run_logged_audit` — that helper assumes an audit `body(run_logger)` and optional `dry_run` / `preflight`; the walk is not an audit body and has no dry-run arm. Inlining the same `try`/`finally` shape keeps the change local and matches reconcile’s detail-reconcile handler.

### What must not change

- **No second log** on paths that already log (`cmd_review`, `reconcile.py` iterate / save-and-walk).
- **No log** on validation failures, missing/ambiguous `--id`, ineligible saves, remote skip-only, non-TTY listing, empty recommendations, or `plan_path is None`.
- **No change** to walk stdout/stderr, saved reviews, annotations, walk exit codes, or `walk_recommendations` behavior.
- **No new** receipt fields, sidecar layout, retry logic, or raw model text in JSONL (plan scope guardrails).
- **Do not** treat exit-0 malformed findings as command failure.

### Gotchas

- **`plan_path is None` on TTY:** Walk may still run with `action_fn=None`; do not open a log (step fence).
- **Aliases** (`reconcile-walk`, `review-walk`) dispatch to the same `cmd_review_walk`; logged `command` stays `reconcile-plan-walk`.
- **`SystemExit(130)`** must propagate; do not swallow it in `finally` before `run_end` — call `run_end` in `finally`, then let interrupt exit stand (same as `_run_logged_audit`).
- **Side effects:** Opening the log may append JSONL under `.plan-tool/runs/<slug>/` and existing `run_step` / sidecar code may write on detail-reconcile failure; failed sidecar writes must not override the walk’s real result (plan guardrail).

## Tests

Green-before-done: every test listed here must pass before the step is done.

### Tests for this step

- **`test_cmd_review_walk_tty_keeps_full_policy_and_action_setup`** (`tests/test_review_walk.py`) — Extend to assert `_build_review_action_fn` receives a non-`None` `run_logger` (and existing policy kwargs unchanged).
- **`test_cmd_review_walk_tty_opens_run_log_with_canonical_command`** (`tests/test_review_walk.py`) — TTY walk with resolved plan: one `run_start` with `command=="reconcile-plan-walk"`, one `run_end` with `rc==0`, log under `.plan-tool/runs/<slug>/`.
- **`test_cmd_review_walk_non_tty_opens_no_run_log`** (`tests/test_review_walk.py`) — Reuse or add alongside `test_cmd_review_walk_non_tty_without_exact_remote_mode_remains_report_only`: no `.plan-tool/runs` JSONL after report-only exit.
- **`test_cmd_review_walk_remote_skip_opens_no_run_log`** (`tests/test_review_walk.py`) — Remote skip-only path: no run log (align with existing remote non-TTY tests).
- **`test_cmd_review_walk_validation_failure_opens_no_run_log`** (`tests/test_review_walk.py` or `tests/cli/test_review_cmds.py`) — e.g. invalid `--id`: exit `2`, no run log.
- **`test_cmd_review_walk_empty_recommendations_opens_no_run_log`** (`tests/test_review_walk.py`) — Exit `0`, no run log.
- **`test_cmd_review_walk_interrupt_emits_run_end_error_130`** (`tests/test_review_walk.py`) — Stub `walk_recommendations` to raise `KeyboardInterrupt`; expect `SystemExit(130)` and a `run_end` with `rc==130` and `error=="interrupted"` if a log was opened (only on the TTY + `plan_path` path).

Pin intent in names (e.g. `opens_no_run_log`, `run_logger` is not `None`) so audits can tell deliberate behavior from regression.

## Acceptance criteria

- On TTY `reconcile-plan-walk` with resolved `plan_path` and non-empty recommendations, exactly one new JSONL run log is created with `run_start.command == "reconcile-plan-walk"` and a matching `run_end` for the same run.
- `_build_review_action_fn` on that path receives the same `RunLogWriter` instance passed to `run_step` when a test stubs detail-reconcile dispatch (indirect check via builder kwargs is enough for this step).
- Validation exit `2`, empty-save exit `0`, remote skip-only exit `0`, non-TTY report exit `0`, and `plan_path is None` TTY walk produce **no** new run log file.
- `KeyboardInterrupt` during the logged walk yields exit `130` and `run_end` with `outcome="error"`, `rc=130`, `error="interrupted"`.
- Walk exit codes and stubbed `walk_recommendations` kwargs (`rewalk`, `skip_info`, `response_policy`) stay unchanged from current tests except for added `run_logger` on the builder.
- `rg 'RunLogWriter.start' plan_tool/cli/review_cmd.py` shows a `start` on the `cmd_review_walk` TTY path in addition to existing audit helpers — and not inside early-exit branches.
- Full targeted pytest modules for the new/changed tests pass (`tests/test_review_walk.py` at minimum).

## References

- [BUG_BACKLOG.md — model failure receipt slice](BUG_BACKLOG.md) — Motivation for walk follow-on detail-reconcile logging gap.
- [DATA_CONTRACT.md](DATA_CONTRACT.md) — Run log and `model_failure_receipt` shape (read-only for this step; no contract edits here).
- [docs/OPERATIONS.md](docs/OPERATIONS.md) — Operator-facing run-log expectations (later doc step may name this verb).
- [RUNBOOK.md](RUNBOOK.md) — Verb table; note `reconcile-plan-walk` may still say no Claude until a doc step updates it.
- [docs/implementation-plans/plan-seeds/archive/completeness-audit-drift-model-failure-receipts.replaced.md](docs/implementation-plans/plan-seeds/archive/completeness-audit-drift-model-failure-receipts.replaced.md) — Prior slice receipt decisions.

## Applicable guardrails

- **Plan intent** — Receipts for follow-on `detail-reconcile` from a logged standalone walk only; walk printed results and exit codes stay the same.
- **Step intent** — Attach a complete logger only on the TTY standalone path that can spend follow-on detail-reconcile without one today.
- **Scope guardrails** — No raw reply/prompt/findings text in JSONL; no behavior or exit-code change for the walk; no new receipt schema; no second log; no log when the walk cannot spend Claude; no retry; no gate on receipts.
- **Out of scope (plan)** — No changes to `launcher.py` receipt emission, walk `apply_finding` receipts, completeness paths, already-logged walks, `jira` logging, or parser help that says the walk spends no Claude.
- **Audit guardrails** — Audits judge only follow-on `detail-reconcile` under this new log; missing receipts on other producers are not gaps for this step.

## Deferred

- **Docs and backlog bookkeeping** (`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, `BACKLOG.md`, `changelog.d/`) — Named in plan expected placement; separate step(s) in the plan.
- **End-to-end `model_failure_receipt` assertion via real `run_step` failure** — Depends on launcher/sidecar fixtures; optional integration test or a later plan step once logger wiring is proven.
- **Logging when `plan_path is None` on TTY** — Cannot dispatch detail-reconcile; out of scope per plan audit guardrails.
- **Extracting shared “open walk log” helper with `_run_logged_audit`** — Would widen refactor surface without a requirement; duplicate the small `try`/`finally` block instead.
