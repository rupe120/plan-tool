> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Thread `run_logger` into reconcile-plan model owners

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds an optional keyword-only `run_logger=None` on `review_plan_full`, `review_plan`, and `extract_and_append_review_lessons` in `plan_tool/review.py`, forwards the reference through those call chains, and passes the open writer from `plan_tool/cli/review_cmd.py:_cmd_review_body` into `review_plan_full`. No `model_failure_receipt` rows, sidecar writes, or run-log behavior change yet — the parameter exists so steps 2–3 can emit receipts without another signature pass. `tests/test_review.py` must show the logger reaches `extract_and_append_review_lessons` when `--lessons` runs and that calls with the default `None` still produce the same report as today. `plan_tool/bench.py` and other callers stay unchanged via the default.

## Table of Contents

- [Summary](#summary) — outcome and primary files at a glance
- [Why](#why) — what is missing today and why this step comes first
- [Files (creates vs edits)](#files-creates-vs-edits) — which paths change
- [Implementation](#implementation) — signatures, forwarding, and constraints
- [Tests](#tests) — cases and the green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — docs and precedents to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly later work

## Why

`plan-tool reconcile-plan` already opens a `RunLogWriter` in `plan_tool/cli/review_cmd.py:_run_logged_audit` and binds `plan_tool/cli/review_cmd.py:_audit_sink` around the audit, but `plan_tool/review.py:review_plan_full` never receives that writer. The upcoming receipt work must classify failures and call `run_logger.model_failure_receipt` inside the two model-call owners — the semantic review invoke and the optional `extract_and_append_review_lessons` second call — not in the CLI. Threading `run_logger` first keeps step 2–3 diffs focused on emission logic and lets unit tests stub a fake logger at the orchestrator boundary without driving the full CLI.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/review.py` — add keyword-only `run_logger=None` on `review_plan`, `review_plan_full`, and `extract_and_append_review_lessons`; forward from wrapper → `review_plan_full` → `extract_and_append_review_lessons` when lesson extraction runs. Do not call receipt or sidecar APIs in this step.
  - `plan_tool/cli/review_cmd.py` — in `_cmd_review_body`, pass `run_logger=run_logger` into the `review_plan_full(...)` call inside `_audit_sink` (the block around the reconcile audit path, not the saved-review reuse branch).
  - `tests/test_review.py` — add coverage for forwarding and default-`None` report parity.

## Implementation

### Hard requirements

- **`run_logger` is keyword-only with default `None`** on all three public entry points: `review_plan`, `review_plan_full`, and `extract_and_append_review_lessons`. Place it with the other keyword-only options (same style as `extract_lessons`, `walk_will_run`, etc.).
- **Forward the same object, do not open a new log** inside `review_plan_full` or `extract_and_append_review_lessons`. When the caller passes `None`, behavior must match HEAD: same `ReviewResult`, report text, recommendations, exceptions, and stderr lines.
- **`review_plan` forwards** every existing keyword, including the new `run_logger`, into `review_plan_full` unchanged.
- **`review_plan_full` forwards** `run_logger` into the `extract_and_append_review_lessons(...)` call when the existing lesson-extraction guard passes (`extract_lessons`, invoker present, `claude_stdout_for_recs`, non-empty recommendations).
- **`_cmd_review_body` passes** the `run_logger` argument it already receives into `review_plan_full`. Leave `_audit_sink(run_logger, "reconcile_plan")` as-is — shell sink binding for `claude_call_end` stays caller-owned per `tests/test_run_log_call_coverage.py` `CALLER_BOUND_SITES`.
- **No receipt emission in this step** — must not call `RunLogWriter.model_failure_receipt`, `plan_tool/model_response_sidecar.py:store_model_response_sidecar`, or add JSONL fields. A non-null `run_logger` may be accepted and forwarded only; steps 2–3 add the guards that read `repo_root`, `slug`, and `run_id`.

### Suggested approach

- **Typing:** mirror `plan_tool/roadmap.py` and `plan_tool/create.py` — add a module-local `RunLoggerLike = object` alias in `plan_tool/review.py` and annotate `run_logger: Optional[RunLoggerLike] = None`. Do **not** import `RunLoggerLike` from `plan_tool/create.py` (`create` already imports `review` at load time and would create a cycle).
- **Body of `review_plan_full` / `extract_and_append_review_lessons`:** accepting and forwarding the parameter is enough; no `if run_logger is not None` branches unless needed to satisfy forwarding tests. Avoid touching the invoker block, `assemble_report`, or lesson swallow logic.
- **Docstrings:** one short line on `review_plan_full` that `run_logger` is optional, defaults to no run-log emission, and is forwarded to lesson extraction when enabled — enough for a later reader to find the seam.

### Call sites (zero-diff unless listed)

| Caller | Action |
| --- | --- |
| `plan_tool/cli/review_cmd.py:_cmd_review_body` | **Edit** — pass `run_logger` into `review_plan_full`. |
| `plan_tool/bench.py:_run_reconcile` | **No change** — keep external `bind_shell_sink`; default `None` inside `review_plan_full`. |
| Library tests, `review_plan` wrapper callers | **No change** — default preserves behavior. |

**Rejected alternative:** opening a `RunLogWriter` inside `review_plan_full` when `run_logger is None`. That would change bench and test semantics and conflicts with the plan's "do not open a run log on a direct `review_plan_full` call" fence.

### Invariants to preserve

- **Lesson capture remains best-effort** — `extract_and_append_review_lessons` failures are still swallowed in `review_plan_full`; threading must not add receipt writes or alter that contract in this step.
- **`dry_run=True`** still returns before deterministic checks complete the Claude path; `run_logger` must not change dry-run output.
- **Invoker / progress behavior** — non-zero exit, empty stdout, and missing invoker still produce the same `claude_note` / recommendation set as today when `run_logger` is omitted.

### Foundational logic

The focused property is **reachability**: the reconcile-plan CLI's open `RunLogWriter` must be the same object visible inside `review_plan_full` and `extract_and_append_review_lessons` before any failure classification runs. Shared evidence: `plan_tool/cli/review_cmd.py:_audit_sink` already documents that the open writer alone does not log Claude calls; emission in steps 2–3 will use both the threaded logger and the existing sink bind. No other reconcile producers (`verify-all`, `refresh_plan`, walks) are in scope for this step.

## Tests

Green-before-done gate: every test listed under [Tests for this step](#tests-for-this-step) must pass before the step is done (`uv run pytest tests/test_review.py::<class>::<name> -q` for the new cases, then the plan's `test_command` when convenient).

### Tests for this step

- `test_review_plan_forwards_run_logger_to_review_plan_full` — monkeypatch `review_plan_full` to capture kwargs; call `review_plan(..., run_logger=<sentinel>)`; assert `run_logger` is the sentinel. (Add only if you implement forwarding in `review_plan`; skip if wrapper is deemed thin enough to cover via full-path test.)
- `test_review_plan_full_forwards_run_logger_to_extract_and_append_review_lessons` — drive `review_plan_full` with `extract_lessons=True`, a fake invoker that returns minimal valid review stdout, and a stub `run_logger`; monkeypatch `extract_and_append_review_lessons` to record `run_logger` from kwargs and return `(0, 0)`; assert the stub received the same `run_logger` instance passed to `review_plan_full`.
- `test_review_plan_full_default_run_logger_matches_prior_report` — one fixed fixture plan + fake invoker: call `review_plan_full` without `run_logger` and assert `result.report` and `result.recommendations` match a stored baseline (or a second call with explicit `run_logger=None`) byte-for-byte on report and equal recommendations list. Name the test so it states **default `None` preserves today's output**, not merely "call succeeds".
- `test_review_plan_full_with_run_logger_still_matches_default_none_report_when_invoker_succeeds` — same fixture and invoker as the parity test, but pass a no-op stub `run_logger`; assert report and recommendations still match the `run_logger=None` run (threading must not change success-path output in step 1).

Use existing `tests/test_review.py` plan fixtures and `NullReporter` / fake invoker patterns near other `review_plan_full` cases; override `shell_review_invoker` as those tests already do.

## Acceptance criteria

- `review_plan_full`, `review_plan`, and `extract_and_append_review_lessons` each expose keyword-only `run_logger=None` at HEAD after the change.
- `_cmd_review_body` passes its `run_logger` into `review_plan_full` on the fresh-audit path (inside `_audit_sink`, not on saved-review reuse).
- With `run_logger=None`, `review_plan_full` output matches pre-step behavior for the parity test fixture (report string and recommendations).
- When `review_plan_full` is called with a non-`None` `run_logger` and lesson extraction runs, `extract_and_append_review_lessons` receives that same object.
- No `model_failure_receipt` events are written by these functions in this step (parity and forwarding tests may use stubs that fail if `model_failure_receipt` is called).
- `rg 'model_failure_receipt' plan_tool/review.py` shows no new calls inside `review_plan_full` or `extract_and_append_review_lessons` (existing `check_plan_audit` / `audit_plan_until_stable` paths may still reference receipts).
- `plan_tool/bench.py` has no diff from this step unless an unrelated edit is in flight.

## References

- [BUG_BACKLOG.md — model-backed commands terminal failure receipt entry](BUG_BACKLOG.md) — backlog item this plan closes when shipped
- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — receipt shape steps 2–3 will emit (read for field names; do not implement here)
- [plan_tool/review.py — `review_plan_full`, `extract_and_append_review_lessons`, `check_plan_audit`](plan_tool/review.py) — prior `run_logger` precedent on the completeness-audit path
- [plan_tool/cli/review_cmd.py — `_cmd_review_body`, `_audit_sink`, `_run_logged_audit`](plan_tool/cli/review_cmd.py) — where the writer is opened and the sink is bound
- [tests/test_run_log_call_coverage.py — `CALLER_BOUND_SITES`](tests/test_run_log_call_coverage.py) — documents caller-bound logging for `review_plan_full` and nested lessons call
- [docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md — steps 2–3](docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md) — emission behavior that consumes this parameter

## Applicable guardrails

- **Plan intent / scope guardrails** — this step only threads a reference; it must not change reconcile-plan report, saved review, walk, lessons append, or exit code, and must not put raw reply or prompt text in run-log JSONL.
- **Plan "## Out of scope"** — no receipt emission, no sidecar disposition logic, no retry loop, no `findings_output_is_valid` gate, and no work on other reconcile producers (`verify-all`, `--refresh`, walks, completeness drift reconcile).
- **Plan "## Audit guardrails"** — detail and tests must not require receipts, gates, or reply-quality checks in this step; a successful non-empty review reply stays success with no receipt.
- **Plan "## Expected placement"** — CLI already opens the logger; this step completes the missing pass into `review_plan_full` and through to `extract_and_append_review_lessons`.

## Deferred

- Semantic-review `model_failure_receipt` and sidecar writes in `review_plan_full` — step 2 (`depends_on` this step).
- Lessons-call receipts in `extract_and_append_review_lessons` — step 3.
- CLI JSONL/redaction/`write-failed` versus command outcome tests — step 4 (`tests/cli/test_review_cmds.py`).
- Passing `run_logger` from `plan_tool/bench.py:_run_reconcile` into `review_plan_full` — not required; bench keeps caller-bound sink only unless a later change explicitly wants receipt coverage there.
- Consolidating `RunLoggerLike` into a shared leaf module — would cross the `create`↔`review` cycle; mirror the local alias pattern unless a dedicated refactor plan lands.
