> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Semantic-review `model_failure_receipt` in `review_plan_full`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

When `plan-tool reconcile-plan` runs a logged audit, a failed or empty semantic review call leaves one redacted `model_failure_receipt` in the run log and a matching sidecar under `.plan-tool/parse-failures/<plan-slug>/`, without changing the review report, recommendations, walk, lessons, or exit code. This step implements that emission only inside `plan_tool/review.py:review_plan_full` at the existing `invoker(prompt)` site. It reuses `store_model_response_sidecar` and `RunLogWriter.model_failure_receipt`, mirrors the guard and ordering patterns from `check_plan_audit`, and pins the closed reconcile-plan reason set (`invoke`, `empty`, `invoker-raised`). Unit coverage lives in `tests/test_review.py`; CLI proof stays in step 4.

## Table of Contents

- [Summary](#summary) — outcome, files, and key design choice
- [Input](#input) — what step 1 must land before this step runs
- [Why](#why) — missing observability today
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — classification, sidecar, receipt, invariants
- [Tests](#tests) — unit cases and green gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — contracts and precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step
- [Deferred](#deferred) — later steps and rejected extractions

## Input

**Step 1** (`depends_on: 1`) must land keyword-only `run_logger=None` on `review_plan_full` (and forward through `review_plan`), and `plan_tool/cli/review_cmd.py:_cmd_review_body` must pass the open `RunLogWriter` into `review_plan_full` inside `_audit_sink(run_logger, "reconcile_plan")`. At HEAD the detail file for step 1 is authored; verify the parameter and CLI pass are on disk before implementing emission.

**Logger completeness gate** — emission runs only when `run_logger` is not `None` and carries all of:

- `repo_root` (used as `store_model_response_sidecar`'s `repo_root`)
- `slug` (used as `producer_slug` — the plan slug for this reconcile run)
- `run_id` (used in sidecar identity `{run_id}-reconcile-plan-attempt1`)

Silent-skip with `getattr` on `repo_root`, `slug`, and `run_id`: if any is missing, write neither receipt nor sidecar. `check_plan_audit` is precedent for ordering and I/O only, not for which logger fields are required — that producer gates on `slug` and `run_id` and takes `repo_root` from the function argument.

**Shared owners (unchanged APIs)**

- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — leaf write under `.plan-tool/parse-failures/<producer_slug>/`; `raw_response=None` → `no-response`, no file; `""` → zero-byte `written` file.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` — redacted JSONL event; `sidecar_disposition` comes from `ModelResponseSidecarResult.outcome`.

## Why

`reconcile-plan` already opens a run log and binds the shell sink, but `review_plan_full` does not record terminal evidence when the semantic review invoker fails, exits non-zero, returns empty stripped stdout, or raises. Operators see skip notes in the report with no durable, redacted row tied to digest and sidecar disposition. Step 1 threads the writer; this step adds the same receipt pattern `check_plan_audit` already uses for completeness audit, with reconcile-plan-specific phase, identity, and reasons.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/review.py` — in `review_plan_full`, wrap the semantic review `invoker(prompt)` call (the block that sets `claude_review`, `claude_note`, and `claude_stdout_for_recs`) with classify → sidecar → receipt → existing progress skip/note logic. Import `store_model_response_sidecar` at module level or lazily beside other sidecar callers; do not add a new shared helper module.
  - `tests/test_review.py` — new test class (or extend an existing `review_plan_full` group) stubbing `invoker` and a fake `run_logger`, patterned on `TestCheckPlanAudit` receipt cases.

## Implementation

### Design choice

**One way:** a small nested closure inside `review_plan_full` (like `check_plan_audit`'s `_record_rejection`) keeps this step local and avoids a new shared abstraction. **Rejected:** extracting a cross-producer helper — the plan's architecture section forbids a new helper and a new shared reason vocabulary; reconcile reasons stay closed to this call site.

### Hard requirements

- **Emission site** — only the first model call in `review_plan_full` (semantic review via `shell_review_invoker` / test doubles). Do not emit from `extract_and_append_review_lessons` (step 3), deterministic checks, or `invoker is None` skip paths.
- **Precedence (closed reasons for this producer only)** — after the invoker returns or raises:
  - **`invoker-raised`** — invoker raises any exception; write receipt with `raw_response=None`, then **re-raise the same exception unchanged** (unlike `check_plan_audit`, which swallows).
  - **`invoke`** — non-zero exit code, **including 127**; no plan-quota branch on this path.
  - **`empty`** — exit `0` and `stdout.strip()` is empty.
  - **No receipt** — exit `0` and `stdout.strip()` is non-empty, even if `_claude_recommendations` yields nothing. Do not call `plan_tool/launcher.py:findings_output_is_valid`.
- **`raw_response` handed to the leaf**
  - Length **zero** (`stdout` is `""`) → pass `None` → `no-response`, **no sidecar file** (same as `check_plan_audit` invoke with empty stdout).
  - **Whitespace-only** non-zero length → pass the string → `written` zero-or-more-byte file retaining whitespace.
  - Non-zero exit with non-empty stdout → pass stdout for `written` (or `write-failed` if disk fails).
- **Sidecar identity** — `receipt_identity=f"{run_id}-reconcile-plan-attempt1"`; `producer_slug=slug` from the logger; path prefix `.plan-tool/parse-failures/<slug>/`.
- **Receipt fields** — `phase="reconcile_plan"`, `attempt=1` (single try, no retry loop). Pass `response_bytes`, `response_sha256`, and `sidecar_result` from the leaf result into `model_failure_receipt`.
- **Ordering** — classify failure → `store_model_response_sidecar` → `model_failure_receipt` → then run today's `handle.fail` / `handle.complete` branches and set `claude_note` / `claude_review` exactly as now. Receipt work must not reorder deterministic checks or `extract_recommendations` / `assemble_report`.
- **Best-effort I/O**
  - Sidecar `OSError` (via leaf `write-failed` outcome) — still emit receipt with `write-failed` disposition; review outcome unchanged.
  - `model_failure_receipt` `OSError` — warn on stderr with `warning: could not record model failure receipt: {exc}` (same substring as `launcher.py` and `annotate.py`; no exception text in JSONL); review outcome unchanged.
  - `ValueError` from receipt invariants — propagate; do not swallow (see `test_receipt_invariant_valueerror_is_not_swallowed` precedent).
- **Observability invariants** — `ReviewResult`, report markdown, recommendations list, and exception types/paths for `invoker-raised` stay byte-for-behavior identical to HEAD when compared with `run_logger=None`. JSONL must never contain raw reply, prompt, report, or exception strings.
- **No schema or vocabulary expansion** — no new disposition values, receipt fields, or shared reason tokens beyond this producer's three reasons.

### Suggested implementation notes

- Wrap `exit_code, stdout = invoker(prompt)` in `try` / `except` for the raise path.
- Compute `reason` once, then call the nested record helper only for the three failure reasons; success bypasses it entirely.
- For the completeness gate on the logger, require `repo_root`, `slug`, and `run_id` — `RunLogWriter` normally has all three; parametrized tests use partial stubs.
- Keep the progress reporter (`StderrReporter` / `NullReporter`) behavior; receipt writes are orthogonal to `handle.fail` messages.
- `dry_run=True` returns before the invoker block — no receipt (unchanged).

### Foundational logic and shared reach

The rule being added is: **one terminal redacted receipt per captured semantic-review rejection on the reconcile-plan path when the run logger is complete.** The only production call site is `review_plan_full`'s semantic review invoke. `check_plan_audit` implements the same *pattern* with different reasons and identity — **reuse the pattern, do not import or merge implementations** (orchestrator module, plan forbids new shared helper). `extract_and_append_review_lessons` gets the same pattern in step 3 with different phase/reasons.

## Tests

Add cases under `tests/test_review.py`, reusing `_write_review_fixture` (or a minimal plan fixture) and patterns from `TestCheckPlanAudit` (`_stub_logger`, `_events`, sidecar path assertions, `SECRET-*` leakage guards).

**Green-before-done:** every new test passes before the step is done (`uv run pytest tests/test_review.py::<new-class> -q` or the focused node names you add).

### Tests for this step

- `test_invoke_nonzero_exit_records_receipt_with_written_sidecar` — invoker returns `(1, "partial BODY")`; asserts `reason=="invoke"`, `phase=="reconcile_plan"`, `attempt==1`, sidecar under `.plan-tool/parse-failures/<slug>/`, identity contains `reconcile-plan-attempt1`.
- `test_empty_exit_zero_strip_empty_records_empty_reason` — `(0, "")` only; whitespace-only coverage is exclusively `test_empty_exit_zero_whitespace_only_retains_written_sidecar`.
- `test_empty_exit_zero_length_zero_is_no_response_without_sidecar_file` — `(0, "")`; `sidecar_disposition=="no-response"`; `.plan-tool/parse-failures` absent or no new file.
- `test_empty_exit_zero_whitespace_only_retains_written_sidecar` — `(0, " \t\n")`; `reason=="empty"`; sidecar bytes match whitespace payload; `response_bytes` > 0.
- `test_invoke_exit_127_empty_stdout_invoke_reason_no_sidecar` — `(127, "")`; `reason=="invoke"`; no parse-failures tree.
- `test_invoker_raised_writes_receipt_then_reraises_unchanged` — invoker raises `RuntimeError("SECRET")`; receipt `invoker-raised` / `no-response`; `pytest.raises` same type/message; JSONL has no `SECRET`.
- `test_non_empty_exit_zero_success_emits_no_receipt` — `(0, "valid-looking review prose")`; no `model_failure_receipt` events; no parse-failures writes.
- `test_run_logger_none_writes_nothing` — same failure invoker as above with default logger; no `.plan-tool` artifacts.
- `test_logger_missing_repo_root_slug_or_run_id_emits_nothing` — parametrized partial stubs (`repo_root`, `slug`, `run_id` each omitted once); failure invoker; `ReviewResult` matches a run with `run_logger=None`; no sidecar/receipt.
- `test_jsonl_never_contains_reply_text` — stdout contains `SECRET-REPLY`; assert not in log file text.
- `test_sidecar_store_completes_before_model_failure_receipt` — stub logger `on_receipt` records order; sidecar file readable (or `no-response` settled) before receipt callback (mirror `test_receipt_is_emitted_after_sidecar_and_before_reprompt`).
- `test_receipt_write_oserror_leaves_review_result_unchanged` — `model_failure_receipt` raises `OSError`; compare `report` and `recommendations` to a run with `run_logger=None`; warning visible on stderr if applicable.
- `test_sidecar_write_failed_still_emits_receipt` — monkeypatch `durable_write_bytes` to fail; `sidecar_disposition=="write-failed"`; review report unchanged.

Optionally pin: `rg 'findings_output_is_valid' plan_tool/review.py` stays empty after the change.

## Acceptance criteria

- On a failed semantic review with a complete `run_logger`, exactly one `model_failure_receipt` appears with `phase="reconcile_plan"`, `attempt=1`, and `reason` in `{invoke, empty, invoker-raised}` per the precedence table.
- Sidecar path when written: `.plan-tool/parse-failures/<plan-slug>/{run_id}-reconcile-plan-attempt1.txt`.
- Length-zero stdout on a recorded failure yields `no-response` and creates no sidecar file; whitespace-only stdout on `empty` yields `written`.
- Non-empty exit-zero stdout produces no receipt and does not invoke `findings_output_is_valid`.
- `run_logger=None` or incomplete logger produces no receipt and no sidecar; `ReviewResult` matches pre-step behavior for the same invoker fixture.
- Invoker raise: receipt emitted, then the original exception propagates unchanged.
- Receipt-write `OSError` does not change `ReviewResult`; sidecar-write failure yields `write-failed` receipt, not a changed review outcome.
- Run-log JSONL contains no reply, prompt, or exception prose.
- All new tests in `tests/test_review.py` pass.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — redacted fields, disposition values, and `no-response` precedence
- [plan_tool/review.py — `review_plan_full`, `check_plan_audit`](plan_tool/review.py) — invoke site to extend; nested `_record_rejection` precedent
- [plan_tool/model_response_sidecar.py — `store_model_response_sidecar`](plan_tool/model_response_sidecar.py) — sidecar path and `None` vs `""` semantics
- [plan_tool/run_log.py — `RunLogWriter.model_failure_receipt`](plan_tool/run_log.py) — event emission API
- [docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md — Architecture / semantic-review table](docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md) — settled reconcile-plan reason and identity contract
- [docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md](docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md) — `run_logger` threading this step depends on

## Applicable guardrails

- **Plan intent and scope guardrails** — deliver receipt and sidecar only; do not change reconcile-plan report, saved review, walk, lessons append, or exit code; never put raw reply or prompt text in JSONL.
- **Plan "## Out of scope"** — no receipts for other producers, no retry loop, no `findings_output_is_valid` gate on review stdout, no new shared reason vocabulary or receipt fields.
- **Plan "## Audit guardrails"** — receipt is delivered, not verified; do not require gates or exit-code changes keyed on receipts; non-empty exit-zero remains success without receipt.
- **Destructive operations** — only create new files under `.plan-tool/parse-failures/` via the leaf helper; no deletes, overwrites, or truncations on that path.

## Deferred

- Lessons-call receipts in `extract_and_append_review_lessons` — step 3 (different `phase`, reasons, and sidecar identity).
- CLI wiring, real JSONL on disk, `--dry-run`, saved-review reuse, and command-outcome versus `write-failed` — step 4 (`tests/cli/test_review_cmds.py`).
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, and `changelog.d/` updates — later plan steps.
- Shared `_record_rejection` extraction across `check_plan_audit` and `review_plan_full` — plan forbids a new helper; keep parallel closures unless a separate refactor plan lands.
- Bench / direct `review_plan_full` callers without a run logger — remain silent by design.
