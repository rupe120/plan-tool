> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Optional `run_logger_opener` on `refresh_plan` with a Claude spend gate

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`refresh_plan` in `plan_tool/refresh.py` already accepts keyword-only `run_logger` and forwards it to `run_auto_reconcile_on_drift`. This step adds keyword-only `run_logger_opener` and resolves which logger (if any) reaches that seam **only when** at least one drifted path buckets to a plan step—the same condition `run_auto_reconcile_on_drift` uses before its first `run_step(..., mode="detail-reconcile")`. Explicit `run_logger` wins; no opener and no logger keeps today’s silent direct-call behavior. Opener is never invoked on the no-drift fast path, footprint-only restamp, or a reconcile tail that will not call `run_step`. `tests/test_refresh.py` pins forwarding, precedence, and no-opener paths without changing grounding, saved reviews, or drift-gate telemetry.

## Table of Contents

- [Summary](#summary) — outcome, files, and the spend gate as the main design choice
- [Why](#why) — why the gate lives in `refresh_plan` instead of the CLI
- [Input](#input) — contracts at HEAD this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — resolution rules, spend predicate, and constraints
- [Tests](#tests) — new cases and green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — plan pointers and code precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly later work

## Why

Step 2 will open a `RunLogWriter` for `reconcile-plan --refresh` so `detail-reconcile` failures can use the existing `run_step` receipt path in `plan_tool/launcher.py`. Opening a log in the CLI by hand would duplicate `refresh_plan`’s drift branches (no drift, footprint-only restamp, reconcile vs not). At HEAD, `run_auto_reconcile_on_drift` can enter the reconcile tail yet return `0` without `run_step` when every drifted path is unmapped (`if not buckets: return 0` in `plan_tool/auto_reconcile.py`). Opening a log in that case would violate BACKLOG #176’s spend-only logging rule and step 2’s `finally` would close an empty log. Centralizing “will we spend Claude?” inside `refresh_plan` lets the CLI pass a lazy opener and keeps one source of truth for when side effects are allowed.

## Input

- **`plan_tool/refresh.py:refresh_plan`** — today takes `run_logger: Optional[object] = None` and passes it unchanged into `run_auto_reconcile_on_drift` on the reconcile-and-restamp tail only (not on no-drift or footprint-only early returns).
- **`plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift`** — buckets `drifted` paths through `file_to_step` (resolved absolute keys from `plan_tool.scope_guard.build_file_to_step_map`); spends Claude only inside the `for step_id in sorted(buckets):` loop via `run_step(..., mode="detail-reconcile", run_logger=run_logger)`.
- **Opener contract (minted here, consumed in step 2)** — zero-argument callable returning a logger object compatible with `run_logger`; caller owns `run_end` / `finally`. This step must not call `RunLogWriter.start` or write JSONL itself.
- **Already-implemented** — `def refresh_plan` and `run_logger` exist; **`run_logger_opener` does not** (confirm with `rg run_logger_opener plan_tool/refresh.py` → no matches at HEAD).

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/refresh.py` — add `run_logger_opener`, spend-gated resolution, cache the opened logger for the reconcile tail call; keep all branch structure and side effects for grounding and telemetry as they are.
  - `tests/test_refresh.py` — add cases for logger forwarding, opener suppression, explicit-logger precedence, and default `run_logger=None` at the reconcile seam.

## Implementation

### Behavior that must hold when done

- **`run_logger` precedence:** If the caller passes a non-`None` `run_logger`, use it for `run_auto_reconcile_on_drift` and **must not** call `run_logger_opener`, even when the spend gate would pass.
- **Spend gate:** Call `run_logger_opener` at most once per `refresh_plan` invocation, and only when `run_logger` is `None`, `run_logger_opener` is not `None`, and the reconcile tail is about to run **and** at least one entry in `drifted_files` maps to a step in `file_to_step` (same bucketing rule as `run_auto_reconcile_on_drift` before `if not buckets:`).
- **No opener on no-spend paths:** Must not call the opener on:
  - early return when `code_diff.match` (no-drift);
  - footprint-only restamp (`not code_diff.content_drifted` and not `still_declared`);
  - reconcile tail where the spend gate is false (e.g. empty `drifted_files` on no-baseline with an empty `file_to_step`, or drift scope where every path is unmapped).
- **Silent default:** If both `run_logger` and `run_logger_opener` are omitted, pass `run_logger=None` into `run_auto_reconcile_on_drift` exactly as today.
- **Unchanged outcomes:** `write_grounding` timing and arguments, findings-driven restamp vs dirty gate (`findings == 0`), `RefreshOutcome` fields, and `_emit_drift_gate` / `record_drift_gate` on every branch must stay behavior-identical; this step only changes which object is passed as `run_logger` on the reconcile tail.

### Suggested approach

- **Signature:** Add keyword-only `run_logger_opener: Optional[Callable[[], object]] = None` after `run_logger`. Mirror `plan_tool/create.py` with a module-local `RunLoggerLike = object` and annotate `run_logger` (and optionally the opener return) with `Optional[RunLoggerLike]` — do not import `RunLogWriter` (keeps `refresh.py` free of run-log filesystem deps).
- **Spend predicate (one way):** Add a small private helper in `plan_tool/refresh.py`, e.g. `_drifted_paths_map_to_steps(drifted, file_to_step, repo_root) -> bool`, that copies the bucket loop from `run_auto_reconcile_on_drift` (resolve each path, look up `file_to_step`, return whether any step bucket would be non-empty). Call it immediately before `run_auto_reconcile_on_drift` with the same `drifted_files` and `file_to_step` already computed for that tail.
- **Resolution (one way):**
  - `resolved = run_logger`
  - If `resolved is None` and `run_logger_opener is not None` and `_drifted_paths_map_to_steps(...)`: `resolved = run_logger_opener()`
  - Pass `run_logger=resolved` into `run_auto_reconcile_on_drift` (single call site on the tail).
- **Docstring:** State that `run_logger_opener` is optional, runs only when a `detail-reconcile` `run_step` is imminent, is ignored when `run_logger` is set, and that direct callers with neither parameter keep silent behavior.

### Rejected alternatives

- **Opener always at reconcile-tail entry** — violates the step intent and the bare-plan audit finding `[spend-gated-run-log]`: empty buckets still hit the tail today.
- **Open the log inside `run_auto_reconcile_on_drift`** — out of this step’s `files:` list; would also affect completeness/detail/create drift hooks that deliberately pass no logger.
- **Move bucketing into a shared exported helper in `auto_reconcile.py`** — reasonable follow-up, but not required to meet acceptance criteria; a local duplicate keeps the diff in two declared files.

### Call sites (zero-diff unless listed)

| Caller | Action |
| --- | --- |
| `plan_tool/cli/review_cmd.py` (`refresh_plan(path, ctx.repo_root)`) | **No change in step 1** — step 2 passes `run_logger_opener`. |
| `tests/test_refresh.py` | **Edit** — new assertions; optional tighten existing drift spy to assert default `run_logger=None`. |
| Branch-awareness / other imports | **No production caller** at HEAD besides `review_cmd`; default preserves behavior. |

### Foundational logic

The property is **spend-aligned logger injection**: the object passed to `run_auto_reconcile_on_drift` must be present exactly when `run_step` with `mode="detail-reconcile"` will run, and absent otherwise. The authoritative spend signal at HEAD is the bucket non-emptiness check in `run_auto_reconcile_on_drift`, not merely reaching the import of that function.

## Tests

Green-before-done gate: every test under [Tests for this step](#tests-for-this-step) must pass before the step is finished (`uv run pytest tests/test_refresh.py -q`, then the plan’s `test_command` when practical).

### Tests for this step

- `test_drift_forwards_resolved_logger_from_opener_on_content_drift` — ground plan, content-edit drift, spy reconcile; pass `run_logger_opener` returning a sentinel; assert exactly one opener call and reconcile kwargs `run_logger` is that sentinel; drift-gate / restamp behavior unchanged vs existing drift tests when reconcile returns 0.
- `test_no_baseline_forwards_resolved_logger_from_opener_when_scope_maps` — no grounding baseline, opener + spy reconcile; assert opener called once and forwarded logger is the sentinel (same pattern as content-drift spend path).
- `test_no_drift_never_calls_run_logger_opener` — ground plan, spy opener that raises; `refresh_plan` with opener; assert opener not called and outcome still clean no-drift.
- `test_footprint_only_restamp_never_calls_run_logger_opener` — reuse `test_footprint_rewrite_restamps_without_reconcile` shape (files: membership churn, no content drift); spy opener that raises; assert opener not called and reconcile spy still empty.
- `test_zero_spend_reconcile_tail_never_calls_run_logger_opener` — fixture where reconcile tail runs but buckets are empty (e.g. no-baseline plan whose steps declare no `files:` / `creates:` so `drifted_files` is empty, or drift scope that yields no `file_to_step` hits); opener spy must not run; patch reconcile or assert via opener — reconcile may still be invoked with `drifted=[]`, but opener must stay cold.
- `test_direct_refresh_without_logger_or_opener_passes_run_logger_none_to_reconcile` — content-drift path with reconcile spy only; call `refresh_plan` with no logger kwargs; assert `kwargs["run_logger"] is None`.
- `test_explicit_run_logger_wins_over_run_logger_opener` — content drift; `run_logger=<sentinel A>` and opener that raises or returns `<sentinel B>`; assert reconcile receives A and opener never called.

Existing telemetry tests (`test_no_drift_records_drift_gate_decision`, `test_drift_records_drift_gate_decision`, etc.) must remain green without modification unless a shared fixture helper changes — they guard unchanged `record_drift_gate` behavior.

## Acceptance criteria

- `refresh_plan` exposes keyword-only `run_logger_opener=None` alongside `run_logger`; existing positional and keyword callers compile without changes.
- On content-drift and no-baseline paths where the spend gate is true, the object passed to `run_auto_reconcile_on_drift` as `run_logger` equals the explicit `run_logger` if provided, otherwise the value returned by a one-time opener call.
- On no-drift, footprint-only restamp, and zero-spend reconcile tail, `run_logger_opener` is never invoked (tests use a raising spy).
- With neither `run_logger` nor `run_logger_opener`, reconcile receives `run_logger=None` on the drift tail.
- When both `run_logger` and `run_logger_opener` are supplied, opener is not called and reconcile receives the explicit logger.
- `rg 'run_logger_opener' plan_tool/refresh.py` shows the parameter, resolution logic, and no `RunLogWriter.start` in that module.
- `rg 'RunLogWriter' plan_tool/refresh.py` returns nothing (opener stays lazy; step 2 owns `start`).
- All existing `tests/test_refresh.py` cases pass unchanged in outcome (grounding restamp, findings dirty gate, telemetry verdicts).
- `plan_tool/cli/review_cmd.py` has no diff from this step.

## References

- [docs/implementation-plans/2-reconcile-plan-refresh-model-failure-receipts.md — step 1 description and step 2 `depends_on_notes`](docs/implementation-plans/2-reconcile-plan-refresh-model-failure-receipts.md) — spend-only opener contract and CLI follow-up
- [BACKLOG.md #176](BACKLOG.md) — `--refresh` logging motivation
- [BUG_BACKLOG.md — model-backed terminal failure receipt entry](BUG_BACKLOG.md) — slice this plan closes when shipped
- [plan_tool/refresh.py — `refresh_plan`, `RefreshOutcome`, `_emit_drift_gate`](plan_tool/refresh.py) — branch structure to preserve
- [plan_tool/auto_reconcile.py — `run_auto_reconcile_on_drift` bucket gate](plan_tool/auto_reconcile.py) — spend predicate source of truth
- [plan_tool/launcher.py — `run_step`, `_record_reconcile_failure_receipt`](plan_tool/launcher.py) — downstream consumer when logger is non-`None`
- [plan_tool/create.py — `RunLoggerLike`](plan_tool/create.py) — structural typing precedent for optional loggers
- [tests/test_refresh.py](tests/test_refresh.py) — existing drift / restamp / telemetry fixtures to extend

## Applicable guardrails

- **Plan step intent** — Drift gating for logging stays inside `refresh_plan`; do not wire the CLI or open JSONL in this step.
- **Plan “Out of scope”, opening logs** — Do not open a run log on direct `refresh_plan` calls with no logger; opener is optional and spend-gated only.
- **Plan scope guardrails, no-spend paths** — Opener side effects forbidden on no-drift, footprint-only restamp, and reconcile tails that will not spend Claude; tests must pin each.
- **Plan scope guardrails, observable behavior** — Do not change printed outcomes, grounding restamp rules, saved findings, or exit codes; only thread the logger reference on the spend path.
- **Plan audit guardrails** — A missing receipt when no logger was supplied remains out of scope; this step does not add receipt emission.

## Deferred

- **`plan_tool/cli/review_cmd.py` `--refresh` wiring** — step 2 passes `run_logger_opener`, `RunLogWriter.start`, and `run_end` in `finally`.
- **End-to-end receipt tests on the CLI refresh branch** — step 3; not `tests/cli/test_review_cmds.py` in this step.
- **Shared bucket helper extracted to `plan_tool/auto_reconcile.py`** — would dedupe the spend predicate but touches a third module; only needed if the duplicate drifts — reconcile or BACKLOG if it does.
- **Docs / backlog bookkeeping (`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, changelog)** — later plan steps per expected placement.
