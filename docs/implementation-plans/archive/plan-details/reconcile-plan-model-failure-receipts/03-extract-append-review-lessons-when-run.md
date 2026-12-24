> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Lessons extraction `model_failure_receipt` in `extract_and_append_review_lessons`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

When `plan-tool reconcile-plan --lessons` runs with a complete run logger, a failed or unparseable lesson-distillation call leaves one redacted `model_failure_receipt` in the run log and a matching sidecar under `.plan-tool/parse-failures/<plan-slug>/`, without changing the review report, recommendations, walk, lesson files (except the existing success-only append), or exit code. This step implements that emission only inside `plan_tool/review.py:extract_and_append_review_lessons` at the existing `invoker(prompt)` site. It reuses `store_model_response_sidecar` and `RunLogWriter.model_failure_receipt`, mirrors the guard, ordering, and `OSError` handling from step 2 and `check_plan_audit`, and uses phase `reconcile_plan_lessons`, attempt `1`, and reasons `invoke`, `parse`, and `invoker-raised`. Unit coverage lives in `tests/test_review.py`; CLI proof stays in step 4.

## Table of Contents

- [Summary](#summary) — outcome, files, and key design choice
- [Input](#input) — upstream steps and logger contract
- [Why](#why) — missing observability on the `--lessons` call
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — classification, sidecar, receipt, invariants
- [Tests](#tests) — unit cases and green gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — contracts and precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step
- [Deferred](#deferred) — later work and rejected extractions

## Input

**Step 1** (`depends_on: 1`) must land keyword-only `run_logger=None` on `extract_and_append_review_lessons` and forward the same object from `review_plan_full` when the existing lesson-extraction guard passes. At HEAD the step 1 detail is authored; confirm the parameter and forward are on disk before adding emission.

**Step 2** (`depends_on: 2`) is the parallel receipt pattern in `review_plan_full` (phase `reconcile_plan`, reasons `invoke` / `empty` / `invoker-raised`). Step 3 copies its *shape*, not a shared helper — different phase, identity, and reason set. Step 2 lands first; copy its logger-completeness gate (`repo_root`, `slug`, and `run_id`) rather than `check_plan_audit`'s two-field skip.

**Logger completeness gate** — emission runs only when `run_logger` is not `None` and carries all of:

- `repo_root` (passed to `store_model_response_sidecar` as `repo_root`)
- `slug` (passed as `producer_slug`)
- `run_id` (embedded in sidecar identity `{run_id}-reconcile-plan-lessons-attempt1`)

Use `getattr` checks and **silent skip** when any field is missing — no receipt, no sidecar, and the same `AppendLessonsResult` / raise behavior as today.

**Shared owners (unchanged APIs)**

- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — `raw_response=None` → `no-response`, no file; non-`None` `""` → zero-byte `written` file.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` — redacted JSONL; `sidecar_disposition` from `ModelResponseSidecarResult.outcome`.

## Why

`reconcile-plan` can run lesson distillation as a second model call after a successful semantic review. Failures and bad JSON already return `(0, 0)` and leave the review intact, but operators get no durable, redacted row tied to digest and sidecar disposition. Step 1 threads the writer into this owner; this step records terminal evidence for that call only.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `plan_tool/review.py` — in `extract_and_append_review_lessons`, add classify → sidecar → receipt around the lesson `invoker(prompt)` call; add keyword-only `run_logger=None` only if step 1 has not landed yet (otherwise emission-only edits). Do not emit from `review_plan_full`'s first model call (step 2) or change `append_lessons` success semantics.
  - `tests/test_review.py` — new test class (for example `TestReconcilePlanLessonsFailureReceipts`) calling `extract_and_append_review_lessons` with stub invokers and fake loggers, plus one `review_plan_full` case for `invoker-raised` swallowing.

## Implementation

### Design choice

**One way:** a small nested closure inside `extract_and_append_review_lessons` (same idea as `check_plan_audit`'s `_record_rejection` and step 2's `review_plan_full` closure) keeps this step local. **Rejected:** extracting a shared cross-producer helper — the plan forbids a new helper module and a new shared reason vocabulary.

### Hard requirements

- **Emission site** — only the lesson-distillation `invoker(prompt)` inside `extract_and_append_review_lessons`. No receipts from deterministic review checks, semantic review (step 2), or guards that skip the call entirely.
- **Precedence (closed reasons for this producer)** — single attempt, no retry loop:
  - **`invoker-raised`** — `invoker` raises any exception; record with `raw_response=None`, then **re-raise the same exception unchanged** so `review_plan_full`'s existing `try` / `except` can log and swallow.
  - **`invoke`** — non-zero exit code **or** `stdout.strip()` is empty (includes `""` and whitespace-only strings). No separate `empty` reason on this path (unlike step 2's semantic review).
  - **`parse`** — exit `0`, non-empty after `strip()`, and `plan_tool/lessons.py:parse_lessons_extract_response(stdout)` returns `None`.
  - **No receipt** — parse succeeds and `append_lessons` runs, or `run_logger` is `None`, or the logger fails the completeness gate.
- **`raw_response` handed to the leaf**
  - **`len(stdout) == 0`** → pass `None` → `no-response`, no sidecar file (applies on `invoke` paths with truly empty stdout).
  - **Whitespace-only, non-zero length** → pass the string unchanged → `written` sidecar retaining whitespace bytes; reason remains **`invoke`** (because `stdout.strip()` is empty).
  - **Non-zero exit with non-empty stdout** → pass stdout for `written` (or `write-failed` if disk fails).
  - **`parse` failures** → pass stdout (the reply was non-empty and reached the parser).
- **Sidecar identity** — `receipt_identity=f"{run_id}-reconcile-plan-lessons-attempt1"`; `producer_slug=slug` from the logger; path under `.plan-tool/parse-failures/<slug>/`.
- **Receipt fields** — `phase="reconcile_plan_lessons"`, `attempt=1`. Pass `response_bytes`, `response_sha256`, and `sidecar_result` from the leaf into `model_failure_receipt`.
- **Outcome invariants after recording**
  - **`invoke` and `parse`** — still return `AppendLessonsResult(0, 0)` (destructures to `(0, 0)`); still call `handle.fail` with today's messages; **do not** call `append_lessons`.
  - **`invoker-raised`** — receipt first, then re-raise; no change to `review_plan_full`'s swallow message contract.
  - **Success** — unchanged path through `append_lessons` (`plan_tool/lessons.py`); lesson file updates happen only on success today and must stay that way.
- **Ordering** — classify failure → `store_model_response_sidecar` → `model_failure_receipt` → then existing `handle.fail` / `handle.complete` / `return` / `raise` branches. Sidecar store must finish (or settle `no-response` / `write-failed`) before the receipt callback runs.
- **Best-effort I/O** (match step 2 / `check_plan_audit`)
  - Sidecar `write-failed` — still emit receipt with that disposition; lesson outcome unchanged.
  - `model_failure_receipt` `OSError` — warn on stderr with `warning: could not record model failure receipt: {exc}` (same substring as step 2, `launcher.py`, and `annotate.py`; no exception text in JSONL); lesson outcome unchanged.
  - `ValueError` from receipt invariants — propagate; do not swallow (same precedent as `test_receipt_invariant_valueerror_is_not_swallowed`).
- **Observability** — JSONL must never contain raw reply, prompt, report, lessons-parse text, or exception strings. With `run_logger=None` or an incomplete logger, behavior matches HEAD: same `(0, 0)` / raise paths, same stderr progress lines, no `.plan-tool` artifacts from this step.
- **No vocabulary expansion** — no new disposition values, receipt fields, phases, or shared reason tokens beyond this producer's three reasons.

### Suggested implementation notes

- Wrap `exit_code, stdout = invoker(prompt)` in `try` / `except` for the raise path; compute `reason` and `raw_response` once, then call the nested record helper only for the three failure reasons.
- `store_model_response_sidecar` is already imported at module level in `plan_tool/review.py` for `check_plan_audit`; reuse that import.
- For the completeness gate, require all three identity fields on `run_logger`; parametrized tests use partial stubs omitting `repo_root`, `slug`, or `run_id` one at a time.
- Keep `NullReporter` / `StderrReporter` behavior; receipt work is orthogonal to `handle.fail` strings (`exit …`, `unparseable JSON`).
- Callers such as `plan_tool/bench.py` that never pass a logger remain silent.

### Foundational logic and shared reach

The rule being added is: **one terminal redacted receipt per captured `--lessons` rejection when the run logger is complete.** The only production owner is `extract_and_append_review_lessons`. `check_plan_audit` and step 2's `review_plan_full` block implement the same *pattern* with different phase, identity, and reasons — **reuse the pattern in a local closure; do not merge implementations.**

## Tests

Add cases under `tests/test_review.py`, patterned on `TestPlanAuditFailureReceipts` (`_stub_logger`, `_events`, `SECRET-*` leakage guards, sidecar path assertions). Drive `extract_and_append_review_lessons` directly with minimal kwargs (`plan_name`, `plan_title`, `report_md`, empty or tiny `recommendations`, `repo_root`, `invoker`, `run_logger`, `NullReporter`). Use valid JSON from `tests/test_lessons.py` patterns for the parseable success case.

**Green-before-done:** every new test passes before the step is done (`uv run pytest tests/test_review.py::<new-class> -q`).

### Tests for this step

- `test_invoke_nonzero_exit_records_receipt_with_written_sidecar` — `(1, "SECRET-partial")`; `reason=="invoke"`, `phase=="reconcile_plan_lessons"`, `attempt==1`; sidecar identity contains `reconcile-plan-lessons-attempt1`; returns `(0, 0)`.
- `test_invoke_empty_stdout_is_invoke_no_response_without_sidecar_file` — `(0, "")` or `(127, "")`; `reason=="invoke"`; `sidecar_disposition=="no-response"`; no file under `.plan-tool/parse-failures`.
- `test_invoke_whitespace_only_stdout_retains_written_sidecar` — `(0, " \t\n")`; `reason=="invoke"`; sidecar bytes match payload; `response_bytes` > 0; returns `(0, 0)`.
- `test_parse_failure_records_receipt_with_reply_bytes` — `(0, "not json at all")`; `reason=="parse"`; sidecar holds stdout; returns `(0, 0)`.
- `test_invoker_raised_records_receipt_then_reraises_for_review_plan_full_to_swallow` — invoker raises `RuntimeError("SECRET")`; receipt `invoker-raised` / `no-response`; `pytest.raises` with same type and message; JSONL has no `SECRET`. Optional second case: drive `review_plan_full` with `extract_lessons=True` and an invoker that succeeds on the review prompt then raises on the lesson prompt; assert `ReviewResult` unchanged vs no-raise failure and stderr still shows the existing lesson-extraction failure line.
- `test_parseable_reply_emits_no_receipt` — `(0, '{"general": [], "project": []}')` with `append_lessons` stubbed or empty dedupe; no `model_failure_receipt` events.
- `test_run_logger_none_writes_nothing_on_failure` — failure invoker; default logger; no `.plan-tool` artifacts; same `(0, 0)` as today.
- `test_logger_missing_repo_root_slug_or_run_id_emits_nothing` — parametrized partial stubs; failure invoker; result matches run with `run_logger=None`; no sidecar/receipt.
- `test_sidecar_store_completes_before_model_failure_receipt` — stub `on_receipt` records order; sidecar readable (or `no-response` settled) before receipt callback (mirror `test_receipt_is_emitted_after_sidecar_and_before_reprompt`).
- `test_receipt_write_oserror_leaves_append_result_unchanged` — `model_failure_receipt` raises `OSError`; compare return value and `append_lessons` call count to a run with `run_logger=None`; warning on stderr if applicable.
- `test_review_still_succeeds_when_lessons_invoke_failure_records_receipt` — full `review_plan_full` with complete logger and lesson invoke failure; `ReviewResult` matches logger-less run; exactly one lessons-phase receipt present.

## Acceptance criteria

- On a captured lesson failure with a complete `run_logger`, exactly one `model_failure_receipt` with `phase="reconcile_plan_lessons"`, `attempt=1`, and `reason` in `{invoke, parse, invoker-raised}` per the precedence table.
- Written sidecar path: `.plan-tool/parse-failures/<plan-slug>/{run_id}-reconcile-plan-lessons-attempt1.txt`.
- `len(stdout)==0` on an `invoke` path yields `no-response` and creates no sidecar file; whitespace-only stdout on `invoke` yields `written` with preserved bytes.
- Parseable JSON response produces no receipt; `append_lessons` still runs on that path only.
- `invoke` and `parse` failures return `AppendLessonsResult(0, 0)`; review report and recommendations unchanged when exercised through `review_plan_full`.
- `run_logger=None` or incomplete logger: no receipt or sidecar; parity with pre-step failure behavior.
- Invoker raise: receipt emitted, then the original exception propagates unchanged.
- Receipt-write `OSError` does not change lesson capture outcome or review outcome.
- Run-log JSONL contains no reply, prompt, or exception prose.
- All new tests in `tests/test_review.py` pass.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — redacted fields, disposition values, and `no-response` precedence
- [plan_tool/review.py — `extract_and_append_review_lessons`, `check_plan_audit`](plan_tool/review.py) — owner to extend; `_record_rejection` precedent
- [plan_tool/lessons.py — `parse_lessons_extract_response`](plan_tool/lessons.py) — parse success vs `None`
- [plan_tool/model_response_sidecar.py — `store_model_response_sidecar`](plan_tool/model_response_sidecar.py) — `None` vs `""` semantics
- [plan_tool/run_log.py — `RunLogWriter.model_failure_receipt`](plan_tool/run_log.py) — event emission API
- [docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md](docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md) — `run_logger` threading
- [docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/02-review-plan-full-when-run-logger.md](docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/02-review-plan-full-when-run-logger.md) — parallel receipt pattern for the first reconcile model call
- [docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md](docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md) — plan-level architecture and `--lessons` row

## Applicable guardrails

- **Plan intent and scope guardrails** — deliver receipt and sidecar only; do not change reconcile-plan report, saved review, walk, exit code, or success-path lesson append; never put raw reply, prompt, report, or parse errors in JSONL.
- **Plan "## Out of scope"** — no receipts for other producers, no retry loop, no `findings_output_is_valid` on review or lesson replies, no new shared reason vocabulary or receipt fields, no opening a run log inside this owner when the caller passed none.
- **Plan "## Audit guardrails"** — receipt is delivered, not verified; do not add gates or exit-code changes keyed on receipts.
- **Destructive operations** — use the existing sidecar leaf only; do not add sidecar overwrite/cleanup policy beyond today's atomic write per unique `receipt_identity`; `append_lessons` file mutations remain success-only.

## Deferred

- CLI wiring, real JSONL on disk, `--dry-run`, saved-review reuse, and command outcome vs `write-failed` — step 4 (`tests/cli/test_review_cmds.py`).
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, and `changelog.d/` producer row for `reconcile_plan_lessons` — later plan steps (not this step's `files:` list).
- Shared `_record_rejection` extraction across `check_plan_audit`, `review_plan_full`, and `extract_and_append_review_lessons` — plan forbids a new helper; keep parallel closures unless a separate refactor plan lands.
- Bench and direct library callers without a run logger — remain silent by design.
