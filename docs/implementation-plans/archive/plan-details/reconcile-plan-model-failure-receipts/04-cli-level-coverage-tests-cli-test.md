> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — CLI reconcile-plan run-log receipt coverage

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds an end-to-end CLI test class in `tests/cli/test_review_cmds.py` that drives `plan_tool.cli.main` on the real `reconcile-plan` path with a stubbed `plan_tool.review.shell_review_invoker` (no live backend). The tests read the operator-facing JSONL under `.plan-tool/runs/<plan-slug>/` and assert redacted `model_failure_receipt` rows plus sidecar dispositions for semantic review (`reconcile_plan`) and optional `--lessons` (`reconcile_plan_lessons`), including I/O failure and ordering cases. They also pin `--dry-run` (no run log) and saved-review reuse (no model path). Unit-level receipt rules and partial-logger silence stay in steps 2–3; this step only proves CLI wiring and the on-disk run log.

## Table of Contents

- [Summary](#summary) — outcome, file, and approach
- [Input](#input) — what steps 1–3 must land first
- [Why](#why) — gap after unit tests
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — helpers, seams, and invariants
- [Tests](#tests) — case roster and green gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — contracts and precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step
- [Deferred](#deferred) — explicitly not this step

## Input

**Steps 1–3** (`depends_on: 2, 3`, and step 1 for wiring) must be on disk before these tests can pass:

- **Step 1** — keyword-only `run_logger=None` on `plan_tool.review.review_plan_full` and `extract_and_append_review_lessons`, and `plan_tool.cli.review_cmd._cmd_review_body` passes `run_logger=run_logger` into `review_plan_full` inside `_audit_sink(run_logger, "reconcile_plan")`.
- **Step 2** — semantic-review receipts in `review_plan_full` with `phase="reconcile_plan"`, reasons `invoke` / `empty` / `invoker-raised`, and sidecar identity `{run_id}-reconcile-plan-attempt1`.
- **Step 3** — lesson receipts in `extract_and_append_review_lessons` with `phase="reconcile_plan_lessons"`, reasons `invoke` / `parse` / `invoker-raised`, and identity `{run_id}-reconcile-plan-lessons-attempt1`.

Confirm emission behavior against the step 2 and step 3 detail files under `docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/`; this step does not redefine classification.

**Logger completeness** — production runs use a full `RunLogWriter` from `plan_tool.cli.review_cmd._run_logged_audit`. Partial-logger silence is owned by steps 2–3 unit tests, not repeated here.

**No-duplication boundary** — `tests/test_review.py` (`TestCmdReviewSaveByDefault` and related) already pins generic run-log open/close, alias naming, and `--dry-run` without a log via `cli_module.main`. This step adds **receipt-specific** CLI proof on the `tests/cli/` split-proof fixture (`registered_plan`); it does not copy the full run-log matrix from `tests/test_review.py`.

## Why

Steps 2–3 pin receipt classification at `review_plan_full` and `extract_and_append_review_lessons` with fakes at the orchestrator boundary. Operators consume `.plan-tool/runs/<slug>/*.jsonl` after `plan-tool reconcile-plan`, not unit-test loggers. Without CLI tests, a broken `run_logger` pass-through in `_cmd_review_body`, a wrong shell sink phase, or a regression that skips emission on the logged path could ship while `tests/test_review.py` stays green. This step closes that gap with stub invokers and real `main(argv)` dispatch.

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `tests/cli/test_review_cmds.py` — add JSONL helpers and a test class (for example `TestReconcilePlanCmdRunLogReceipts`) after the existing reconcile flag/parser tests; extend the module docstring with a one-line pointer to this class and to `tests/test_launcher.py` / `tests/cli/test_annotate_cmd.py` as receipt-reading precedents. No production code changes.

## Implementation

### Design choice

**One way:** drive `plan_tool.cli.main` through `registered_plan.argv(...)` and stub **`plan_tool.review.shell_review_invoker`** (split-proof per `tests/cli/conftest.py` — patch the domain owner, not a `plan_tool.cli` re-export). **Rejected:** patching `plan_tool.cli.review_cmd.review_plan_full` for receipt cases — that bypasses the wiring this step must prove (logger pass-through and `_run_logged_audit`).

For each failure scenario, assert **command outcomes match a no-receipt baseline**: same exit code, same saved-review payload when `--no-save` is off, and the same high-level success/error shape as a run where receipt I/O fails or is absent. Mirror `TestRunStepReconcileFailureReceipts._run` in `tests/test_launcher.py` (compare logged vs unlogged orchestrator result), adapted to `main()` and optional `plan_tool.review_persistence.save_review` artifacts under `plan-details/<slug>/reports/`.

### JSONL helpers (local to the test module)

Add a short annotated block (same style as `tests/cli/test_annotate_cmd.py` “annotate command run-log failure receipts”):

- **`_reconcile_run_log_paths(repo_root, slug)`** — `sorted((repo_root / ".plan-tool" / "runs" / slug).glob("*.jsonl"))`.
- **`_read_reconcile_cmd_events(repo_root, slug)`** — assert exactly one `*.jsonl` for the command run; parse with `plan_tool.run_log.read_run_events`.
- **`_receipts(events)`** — filter `event == "model_failure_receipt"`.
- **`_assert_no_rejected_text_in_jsonl(events, sentinel)`** — `assert sentinel not in json.dumps(events)` (same idea as `tests/cli/test_annotate_cmd.py`).
- **`_sidecar_files(repo_root)`** — `list((repo_root / ".plan-tool" / "parse-failures").rglob("*.txt"))` when a file is expected.

Use plan slug **`demo`** with the `registered_plan` fixture (`1-demo` plan, name `demo` on the CLI).

### Stub invoker patterns

- **Tuple invoker** — `lambda _prompt: (rc, stdout)` for transport failures.
- **Semantic success stdout** — non-empty exit-0 text that yields at least one recommendation today (for example a minimal `## Findings` bullet); reuse shapes from `tests/test_review.py` around `extract_recommendations` / reconcile lane examples.
- **Lessons two-call invoker** — counter or `iter([...])`: first prompt returns semantic success; second returns the lesson failure under test. Lesson success JSON can follow `tests/test_lessons.py` / `tests/test_detail.py` `_LESSONS_JSON` style (`{"general": [], "project": []}`).
- **Raise invoker** — `RuntimeError("RECONCILE-CLI-SECRET")` for `invoker-raised`; use a unique sentinel string for JSONL redaction asserts.

Default argv flags for most cases: `"reconcile-plan", "demo", "--no-walk"` plus `--no-save` when saved artifact comparison is unnecessary; omit `--no-save` when comparing persisted reports.

Patch **`shell_review_invoker`** with `monkeypatch.setattr(plan_tool.review, "shell_review_invoker", ...)`. Stub **`_prompt_reuse_saved_review`** to return `None` unless testing reuse.

### Hard requirements

- **Surfaces** — cover `main` → `cmd_review` → `_run_logged_audit` → `_cmd_review_body` → `review_plan_full` / `extract_and_append_review_lessons` without calling those functions directly for receipt assertions.
- **Semantic phase `reconcile_plan`** — assert receipts for:
  - **`invoke`** — non-zero exit with reply bytes in sidecar (`sidecar_disposition=="written"`), digest fields present, no sentinel in raw JSONL text.
  - **`empty`** — exit `0` with whitespace-only stdout (`reason=="empty"`, `written` sidecar retaining bytes); separate case for length-zero stdout (`reason` per step 2 table — `empty` vs `invoke` on zero length is defined in step 2; assert `sidecar_disposition=="no-response"`, no sidecar file, no reply in JSONL).
  - **`invoker-raised`** — receipt with `invoker-raised` / `no-response`, no exception text in JSONL; exit code must match the same command **without** a completing logger (baseline `main` run with identical invoker before receipts existed, or same invoker with `model_failure_receipt` no-op stub) — do not invent a new rc policy.
- **Lessons phase `reconcile_plan_lessons`** (with `--lessons`) — assert receipts for:
  - **`invoke`** with length-zero stdout on the lesson call — `no-response`, no sidecar, redacted JSONL.
  - **Whitespace-only** lesson stdout — `written` sidecar, reason stays `invoke` per step 3.
  - **`parse`** — non-empty stdout that `plan_tool.lessons.parse_lessons_extract_response` rejects, `written` sidecar, command still exits **0** and review saved report unchanged vs success path.
  - **`invoker-raised` on the lesson call only** — command still exits **0** (swallowed by `review_plan_full` today); exactly one lessons receipt; no semantic receipt if the first call succeeded.
- **Success paths** — non-empty successful semantic review and parseable lessons reply emit **no** `model_failure_receipt` rows and create no parse-failure sidecars for those identities.
- **Sidecar `OSError`** — monkeypatch `plan_tool.model_response_sidecar.durable_write_bytes` to raise; receipt has `sidecar_disposition=="write-failed"`; exit code, saved review (when saved), and stdout report content match a baseline run without working sidecar storage.
- **Receipt-write `OSError`** — monkeypatch `plan_tool.run_log.RunLogWriter.model_failure_receipt` to raise `OSError`; stderr contains the same warning substring used elsewhere (`warning: could not record model failure receipt`); outcomes unchanged vs baseline.
- **Ordering** — on both owners, spy `RunLogWriter.model_failure_receipt` so the parse-failures file content is already on disk (or `no-response` settled) before the receipt runs; mirror `test_reconcile_sidecar_is_on_disk_before_receipt_is_written` in `tests/test_launcher.py`.
- **Redaction** — every failure case with a distinctive stdout marker must use `_assert_no_rejected_text_in_jsonl`.
- **Out of scope for this file** — direct `review_plan_full(..., run_logger=None)` cases, parametrized partial `run_logger` stubs, completeness audit / verify / refresh producers, and `--fail-on-findings` behavior.

### Suggested notes

- Import `plan_tool.review as review` and `plan_tool.cli.review_cmd as review_cmd` only where reuse tests need `save_review` or `_prompt_reuse_saved_review` patching; keep invoker stubs on `review.shell_review_invoker`.
- Reuse saved review: write a sidecar with existing `_save_direct_walk_sidecar`, set `_prompt_reuse_saved_review` to return that path, assert `shell_review_invoker` was never called (wrap stub that raises `AssertionError`), and assert the JSONL holds no `model_failure_receipt` rows. `_run_logged_audit` still opens a run log on this non-`--dry-run` path, including when reuse is chosen after `before_prompt` opens the log; do not require the `runs` tree to be absent.
- `--dry-run`: `main(registered_plan.argv("reconcile-plan", "demo", "--dry-run"))`; assert `(registered_plan.root / ".plan-tool" / "runs").exists()` is false (or no `runs` tree), matching `tests/test_review.py` `test_dry_run_opens_no_run_log` but via `tests/cli/` fixtures.
- Optional: parametrize `reconcile` alias once if it shares `cmd_review` — not required for every receipt case.

### Foundational logic

The property under test is: **when reconcile-plan runs with an open run log, terminal model failures on the two in-scope producers appear once in the slug’s JSONL with correct phase, reason, disposition, and redaction, without changing command results.** Shared receipt mechanics live in `plan_tool.model_response_sidecar.store_model_response_sidecar` and `plan_tool.run_log.RunLogWriter.model_failure_receipt`; this step **does not** re-test leaf semantics beyond what the CLI path exercises.

## Tests

**Green-before-done:** every new test in this class passes before the step is done, for example:

`uv run pytest tests/cli/test_review_cmds.py::TestReconcilePlanCmdRunLogReceipts -q`

### Tests for this step

- `test_invoke_nonzero_semantic_review_emits_reconcile_plan_receipt_and_written_sidecar` — stub `(3, "SECRET-SEMANTIC")`; one receipt `phase=="reconcile_plan"`, `reason=="invoke"`; sidecar under `.plan-tool/parse-failures/demo/`; JSONL redacted; rc/report baseline unchanged vs failing invoker without receipt emission.
- `test_empty_strip_semantic_review_emits_empty_reason_with_whitespace_sidecar` — `(0, " \t\n")`; `reason=="empty"`, `written` sidecar bytes preserved.
- `test_length_zero_stdout_semantic_review_emits_no_response_without_sidecar` — `(0, "")` (and/or non-zero with `""` per step 2 invoke table); `no-response`; no `*.txt` sidecar; marker absent from JSONL.
- `test_semantic_invoker_raised_emits_receipt_without_exception_text_in_jsonl` — raise on semantic call; `invoker-raised` / `no-response`; rc matches baseline.
- `test_successful_semantic_review_emits_no_model_failure_receipt` — valid findings stdout; receipts empty; no parse-failures files.
- `test_lessons_invoke_empty_stdout_emits_reconcile_plan_lessons_no_response` — `--lessons`, two-call stub, lesson `(0, "")`; `phase=="reconcile_plan_lessons"`, `reason=="invoke"`, `no-response`; rc `0`.
- `test_lessons_whitespace_only_stdout_retains_written_sidecar` — lesson `(0, " \n")`; `invoke` + `written`; rc `0`.
- `test_lessons_parse_failure_emits_parse_reason_with_written_sidecar` — lesson `(0, "not json")`; `reason=="parse"`; rc `0`; review artifact matches success baseline when first call succeeds.
- `test_lessons_invoker_raised_still_exits_zero_with_lessons_receipt` — first call success, second raises; one lessons receipt; rc `0`.
- `test_successful_semantic_and_parseable_lessons_emit_no_receipts` — two-call success; receipts empty.
- `test_sidecar_write_failed_emits_write_failed_without_changing_saved_review` — `durable_write_bytes` raises; disposition `write-failed`; saved review / rc match baseline.
- `test_receipt_write_oserror_warns_without_changing_saved_review` — `model_failure_receipt` raises `OSError`; warning on stderr; outcomes match baseline.
- `test_sidecar_store_completes_before_model_failure_receipt_on_semantic_and_lessons_paths` — spy ordering for one semantic failure and one lessons failure (two tests or parametrized).
- `test_jsonl_never_contains_rejected_reply_text_semantic_and_lessons` — distinct sentinels on both phases in one or two cases.
- `test_dry_run_creates_no_run_log` — `--dry-run`; no `.plan-tool/runs` tree.
- `test_saved_review_reuse_does_not_call_shell_review_invoker` — reuse path wired; invoker call count zero; no semantic/lessons receipts.

Name tests so intent is obvious (for example `test_length_zero_stdout_semantic_review_emits_no_response_without_sidecar`, not `test_empty_stdout`).

## Acceptance criteria

- New tests live only in `tests/cli/test_review_cmds.py` and pass under pytest.
- Driving `main(registered_plan.argv("reconcile-plan", "demo", ...))` with stubbed `shell_review_invoker` produces `model_failure_receipt` events in `.plan-tool/runs/demo/*.jsonl` for semantic and `--lessons` failures per steps 2–3 reason tables, including `no-response` for length-zero stdout where the contract says so.
- Successful semantic + lessons runs produce zero `model_failure_receipt` rows in that JSONL.
- Forced sidecar and receipt `OSError` cases leave exit code and saved review/report outcomes identical to the same command without durable receipt I/O.
- JSONL never contains stub reply sentinels; lesson `invoker-raised` still exits 0.
- `--dry-run` leaves no run log; saved-review reuse never invokes the review invoker.
- No tests added that call `review_plan_full` directly for receipt asserts; no partial-logger parametrization in this file.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — JSONL fields, dispositions, redaction
- [plan_tool/cli/review_cmd.py — `cmd_review`, `_cmd_review_body`, `_run_logged_audit`, `_audit_sink`](plan_tool/cli/review_cmd.py) — logged reconcile path
- [plan_tool/review.py — `review_plan_full`, `extract_and_append_review_lessons`, `shell_review_invoker`](plan_tool/review.py) — producers exercised through CLI
- [plan_tool/run_log.py — `read_run_events`, `RunLogWriter.model_failure_receipt`](plan_tool/run_log.py) — JSONL parsing API
- [tests/test_launcher.py — `TestRunStepReconcileFailureReceipts`, `TestRunStepPostFlight.test_failed_step_receipt_carries_reason_and_sidecar_not_reply_text`](tests/test_launcher.py) — receipt + sidecar + ordering patterns
- [tests/cli/test_annotate_cmd.py — `TestAnnotateCmdRunLogReceipts`](tests/cli/test_annotate_cmd.py) — CLI run-log helper layout and redaction assert
- [tests/cli/conftest.py — `registered_plan`, `CliRepo.argv`](tests/cli/conftest.py) — hermetic `main()` driver
- [docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/02-review-plan-full-when-run-logger.md](docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/02-review-plan-full-when-run-logger.md) — semantic reason table (step 2)
- [docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/03-extract-append-review-lessons-when-run.md](docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/03-extract-append-review-lessons-when-run.md) — lessons reason table (step 3)

## Applicable guardrails

- **Plan intent** — tests verify observability only; they must not require changes to report text, walk behavior, lessons append policy, or exit codes beyond parity with today’s baselines.
- **Scope guardrails** — no raw reply/prompt/report/exception strings in JSONL asserts beyond “sentinel absent”; no new receipt vocabulary or producers.
- **Audit guardrails** — completeness-audit silence is not this step's test contract. These CLI tests **do** assert zero `model_failure_receipt` rows on `--dry-run` and saved-review reuse, and that reuse never calls the review invoker. `--refresh` is a later slice and is not tested here. Do not gate command success on receipt presence on a normal spend path. Do not require `findings_output_is_valid` on reconcile review replies.
- **Out of scope** — other commands’ receipts, bench wiring, and unit-level partial-logger silence (steps 2–3).

## Deferred

- Receipt classification and partial-logger matrices in `tests/test_review.py` — owned by steps 2–3; this step only end-to-end CLI proof.
- Passing `run_logger` into `review_plan_full` — step 1 production change; step 4 assumes it when tests are run.
- Duplicating `tests/test_review.py` `TestCmdReviewSaveByDefault` run-log open/alias coverage — stay a cross-reference in the module docstring unless a reconcile-specific regression needs a thin duplicate (`--dry-run` only).
- Consolidating JSONL helper utilities across `tests/cli/test_annotate_cmd.py`, `tests/cli/test_run_cmd.py`, and this file — follow-up if duplication becomes painful; not required for this slice.
