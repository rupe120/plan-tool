> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — CLI integration tests for `--refresh` `detail-reconcile` failure receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

After steps 1–2 attach a spend-gated run log to `reconcile-plan --refresh`, this step adds `TestReconcilePlanRefreshCmdRunLogReceipts` in `tests/cli/test_review_cmds.py` beside `TestReconcilePlanCmdRunLogReceipts`. The class drives real `main([...])` for `reconcile-plan <slug> --refresh` (and one `review --refresh` case) on a registered plan with code drift, stubbing the `invoker` that reaches `run_step(..., mode="detail-reconcile")` the same way verify-all tests stub `plan_tool.launcher.run_step`. It reuses the existing JSONL helpers and mirrors `tests/test_launcher.py::TestRunStepReconcileFailureReceipts` for `phase` `claude_call`, step-scoped reasons, sidecars under `.plan-tool/parse-failures/_run/<slug>/`, redaction, unchanged exit codes (`0` for `invoke` / `malformed-findings`, non-zero for `invoker-raised`), and no-log paths. No production code and no edits to `tests/test_launcher.py`.

## Table of Contents

- [Summary](#summary) — outcome, file, and reuse of existing CLI test harness
- [Why](#why) — gap between unit refresh tests and operator-facing proof
- [Input](#input) — contracts from steps 1–2 and receipt producer at HEAD
- [Files (creates vs edits)](#files-creates-vs-edits) — single test file
- [Implementation](#implementation) — fixture shape, stubs, and invariants
- [Tests](#tests) — cases and green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — plan pointers and test precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step
- [Deferred](#deferred) — work explicitly not in this step

## Why

`tests/test_refresh.py` calls `refresh_plan` directly and mostly stubs `run_auto_reconcile_on_drift` or `run_step`, so it cannot show that the CLI opens a logger, forwards it into `detail-reconcile`, or writes receipts to `.plan-tool/runs/<slug>/`. `tests/test_launcher.py::TestRunStepReconcileFailureReceipts` already pins the producer contract for `run_step`; this slice needs the end-to-end path from `cmd_review`'s `--refresh` branch through `refresh_plan` into that producer without re-proving launcher mechanics.

## Input

- **Step 1 outcome** — `plan_tool/refresh.py:refresh_plan` accepts keyword-only `run_logger_opener` and invokes it only when at least one drifted path maps to a plan step before the first `run_auto_reconcile_on_drift` → `run_step(..., mode="detail-reconcile")` call. No opener call on no-drift, footprint-only restamp, or a reconcile tail that will not spend on `run_step`.
- **Step 2 outcome** — `plan_tool/cli/review_cmd.py:cmd_review` passes `run_logger_opener` into `refresh_plan`, opens `RunLogWriter.start` with `command="reconcile-plan"` when the opener runs, and closes the log in `finally`. `--refresh --dry-run` still reconciles on drift and still opens a log when the opener fires (not `_run_logged_audit`'s dry-run no-log rule).
- **Receipt producer (unchanged)** — `plan_tool/launcher.py:_record_reconcile_failure_receipt` / `_record_step_failure_receipt` emit `model_failure_receipt` with `phase` `claude_call`, reasons `invoke`, `invoker-raised`, and `malformed-findings`, and sidecars via `plan_tool/model_response_sidecar.py` under `parse-failures/_run/<slug>/` when disposition is `written`.
- **Existing CLI harness** — `tests/cli/test_review_cmds.py` helpers `_reconcile_run_log_paths`, `_read_reconcile_cmd_events`, `_receipts`, `_assert_no_rejected_text_in_jsonl`, `_tuple_invoker`, `_IdentityOverrideLogger`, and ordering pattern in `test_sidecar_store_completes_before_model_failure_receipt_on_semantic_and_lessons_paths`.
- **Drift fixture precedent** — `tests/test_refresh.py` helpers `_VALID_FRONTMATTER`, `_seed_plan`, `_ground`, and cases `test_footprint_rewrite_restamps_without_reconcile` / `test_no_drift_returns_clean_outcome` for no-log paths; adapt the same plan body and grounding flow onto `registered_plan`'s `1-demo.md` (manifest slug argv `demo`).

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `tests/cli/test_review_cmds.py` — module docstring note for the new class; small helpers to prepare a drift-capable `demo` plan on `CliRepo`; `_bind_run_step_invoker_stub` and `_stub_refresh_cli`; new class `TestReconcilePlanRefreshCmdRunLogReceipts` with the cases listed under [Tests](#tests).

## Implementation

### Outcome when this step is done

Integration tests prove that logged `reconcile-plan --refresh` (and one alias) exercises the same redacted `detail-reconcile` receipt contract as `TestRunStepReconcileFailureReceipts`, while paths that never call `run_step` create no JSONL under `.plan-tool/runs/`.

### Drift-capable `demo` plan setup

`registered_plan` ships a minimal plan with no `files:` — insufficient for refresh drift. Add a shared helper (one way: `_prepare_refresh_drift_demo`) that:

- Replaces `registered_plan.plans[0]` text with a parseable frontmatter matching `tests/test_refresh.py`’s two-file step (`src/foo.py`, `src/bar.py`, optional `detail` path under the repo).
- Writes matching source files and a minimal detail file on disk.
- Calls `write_grounding` with current fingerprints so a subsequent edit to `src/foo.py` (or a declared delete) triggers the reconcile tail.

Keep the manifest entry pointed at `1-demo.md`; drive commands with `registered_plan.argv("reconcile-plan", "demo", "--refresh", ...)`.

**Content drift** — mutate `src/foo.py` after grounding to enter `run_auto_reconcile_on_drift` with mapped buckets.

**Footprint-only restamp** — after grounding, remove `src/bar.py` from the plan `files:` list only (no code edit), matching `test_footprint_rewrite_restamps_without_reconcile`.

**Zero-spend reconcile tail** — call path where `run_auto_reconcile_on_drift` runs but `if not buckets: return 0` (no `run_step`). One way: induce drift only on paths that appear in the drift list but do not map to any step; mirror the shape of `tests/test_auto_reconcile.py` unmapped drift cases and confirm step 1 does **not** invoke the opener when no step owns the drift. If that scenario is awkward on a real plan footprint, document the chosen fixture in a short comment on the test.

### Stubbing `detail-reconcile` invocations

Semantic reconcile tests use `_bind_shell_review_invoker_stub` on `shell_review_invoker`. Refresh spend goes through `plan_tool.auto_reconcile.run_auto_reconcile_on_drift` → lazy `plan_tool.launcher.run_step`, not `review_plan_full`.

Add `_bind_run_step_invoker_stub(monkeypatch, invoker, *, logger_wrapper=None)` modeled on `_bind_launcher_invoker_stub`:

- Capture the real `plan_tool.launcher.run_step` and replace it with a wrapper that sets `kwargs["invoker"] = invoker` and, when `logger_wrapper` is provided, wraps `kwargs.get("run_logger")` before the call.
- Patch on `plan_tool.launcher.run_step` (the symbol `auto_reconcile` imports), not a `review_cmd` re-export.

Add `_stub_refresh_cli(registered_plan, monkeypatch, invoker, *, command="reconcile-plan", extra_argv=None)` that prepares drift (unless the test prepares its own), binds the run-step stub, and returns `main(registered_plan.argv(command, "demo", "--refresh", *(extra_argv or [])))`.

### Assertions every failure case must share

- **`main` exit code** — `rc == 0` for `invoke` and `malformed-findings`, including unusable findings (refresh does not treat those as command failure). `invoker-raised` still exits non-zero after the receipt, matching today's `--refresh` path and `TestReconcilePlanCmdRunLogReceipts::test_semantic_invoker_raised_emits_receipt_without_exception_text_in_jsonl`.
- **Receipt cardinality** — exactly one `model_failure_receipt` per closed rejection on the spend path; filter with `_receipts` and, if needed, `phase == "claude_call"`.
- **Phase and reason** — `phase` `claude_call`; `reason` one of `invoke`, `invoker-raised`, `malformed-findings` (not semantic-review phases `reconcile_plan` / `reconcile_plan_lessons`).
- **Sidecar** — when `sidecar_disposition` is `written`, `sidecar_path` starts with `.plan-tool/parse-failures/_run/demo/` (slug from run logger / producer), file bytes match the stubbed reply, and hash/size fields match `tests/test_launcher.py` patterns.
- **Length-zero reply** — `sidecar_disposition` `no-response`, no file under `_sidecar_files`, reasons still `invoke` or `malformed-findings` per parametrize (mirror `test_reconcile_empty_reply_is_no_response_without_sidecar_file`).
- **Usable findings** — use stdout shaped like `_USABLE_FINDINGS_STDOUT` / `tests/test_launcher.py`’s `_USABLE_REPLY`; assert `_receipts(events) == []` and no sidecar files.
- **Redaction** — `_assert_no_rejected_text_in_jsonl(events, sentinel)` for every failure stub that embeds a secret marker in the reply.
- **Do not edit** `tests/test_launcher.py` — producer contract stays there.

### No JSONL paths

After `main`, assert `_reconcile_run_log_paths(registered_plan.root, "demo") == []` (or `.plan-tool/runs` absent) for:

- no-drift (grounded, no code change);
- footprint-only restamp;
- zero-spend reconcile tail (opener never runs).

Optionally assert the invoker stub was not called on no-drift when the stub raises on use.

### Dry-run, incomplete logger, receipt `OSError`

- **`--refresh --dry-run`** — With drift and a failing invoker, a log must still exist and receipts must still emit when reconcile spends (`auto_reconcile` passes `dry_run=False` into `run_step`). Contrast `TestReconcilePlanCmdRunLogReceipts::test_dry_run_creates_no_run_log`, which covers the audit path only.
- **Incomplete logger** — Wrap the opened `RunLogWriter` with `_IdentityOverrideLogger(..., "run_id")` (or `slug`) via `logger_wrapper` on the run-step stub so `_record_reconcile_failure_receipt` no-ops; assert no receipt and no sidecar, and compare printed outcome to a baseline run without the wrapper (pattern from `test_rollup_deep_incomplete_logger_emits_no_bullet_receipts`).
- **Receipt `OSError`** — Monkeypatch `RunLogWriter.model_failure_receipt` to raise `OSError` on the second call after a baseline run with the patch restored; assert `rc` matches baseline and stderr still contains `warning: could not record model failure receipt` (same pattern as `test_invoke_nonzero_semantic_review_emits_reconcile_plan_receipt_and_written_sidecar`).

### Sidecar-before-receipt ordering

At least one test monkeypatches `RunLogWriter.model_failure_receipt` with a spy that records `_sidecar_files(registered_plan.root)` contents before delegating to the real method, mirroring `TestRunStepReconcileFailureReceipts::test_reconcile_sidecar_is_on_disk_before_receipt_is_written` and `test_sidecar_store_completes_before_model_failure_receipt_on_semantic_and_lessons_paths`.

### Alias coverage

One failure case (for example invoke non-zero) must use `command="review"` with `--refresh` so argv proves alias routing still hits the same logging and receipt path.

### Constraints

- **Single file** — only `tests/cli/test_review_cmds.py` unless a helper must be imported from elsewhere (prefer local helpers).
- **No production edits** — failing tests before steps 1–2 land is expected; this step ships after them.
- **Hermetic** — no real backend; stubs only.

## Tests

Green-before-done: full new class passes under `uv run pytest tests/cli/test_review_cmds.py::TestReconcilePlanRefreshCmdRunLogReceipts -q` (and does not regress sibling classes in the same file).

### Tests for this step

- `test_refresh_invoke_nonzero_emits_one_claude_call_invoke_receipt_with_written_sidecar` — drift + `invoker` rc≠0; one receipt, `phase` `claude_call`, `reason` `invoke`, sidecar under `_run/demo/`, `rc == 0`, sentinel absent from JSONL.
- `test_refresh_invoker_raised_emits_invoker_raised_no_response_without_jsonl_secret` — raising invoker; one receipt, `reason` `invoker-raised`, `no-response`, no sidecar files, exception text absent from JSONL, `rc != 0`.
- `test_refresh_malformed_findings_exit_zero_emits_malformed_findings_receipt` — rc 0 with unusable body; `reason` `malformed-findings`, written sidecar, `rc == 0`.
- `test_refresh_length_zero_reply_emits_no_response_without_sidecar` — parametrize `(rc, reason)` `(3, invoke)` and `(0, malformed-findings)` with empty stdout; `no-response`, no sidecar.
- `test_refresh_usable_findings_emit_no_receipt` — parseable `## Findings` block; zero receipts, no sidecar, `rc == 0`.
- `test_review_refresh_alias_emits_same_receipt_shape_as_reconcile_plan` — `review --refresh` with invoke failure; same receipt fields as primary command.
- `test_refresh_no_drift_creates_no_run_log_jsonl` — grounded plan, no edits; no runs dir or empty paths list; invoker must not run if stub raises.
- `test_refresh_footprint_only_restamp_creates_no_run_log_jsonl` — files-list churn only; no JSONL.
- `test_refresh_zero_spend_reconcile_tail_creates_no_run_log_jsonl` — reconcile tail without `run_step` / opener; no JSONL.
- `test_refresh_dry_run_with_drift_still_emits_receipt_when_reconcile_spends` — `--dry-run` plus failing invoker; JSONL exists with receipt (proves refresh dry-run is not audit dry-run).
- `test_refresh_incomplete_logger_emits_no_sidecar_nor_receipt` — `run_id` (or `slug`) stripped; no receipt; user-visible outcome matches complete logger baseline.
- `test_refresh_receipt_oserror_leaves_exit_code_unchanged` — blocked `model_failure_receipt`; `rc` unchanged vs baseline; warning on stderr.
- `test_refresh_sidecar_store_completes_before_model_failure_receipt` — spy ordering assert on sidecar bytes before receipt write.

## Acceptance criteria

- New class `TestReconcilePlanRefreshCmdRunLogReceipts` lives in `tests/cli/test_review_cmds.py` adjacent to `TestReconcilePlanCmdRunLogReceipts` and reuses `_reconcile_run_log_paths`, `_read_reconcile_cmd_events`, `_receipts`, and `_assert_no_rejected_text_in_jsonl`.
- Each closed `detail-reconcile` rejection on `--refresh` produces exactly one `model_failure_receipt` with `phase` `claude_call` and the matching step-scoped `reason`; usable findings produce zero receipts.
- `main` return value stays `0` for `invoke` and `malformed-findings`; `invoker-raised` still exits non-zero after the receipt; rejected reply text never appears in JSONL events.
- Written sidecars live under `.plan-tool/parse-failures/_run/demo/`; length-zero replies use `sidecar_disposition` `no-response` with no sidecar file.
- No-drift, footprint-only restamp, and zero-spend reconcile tail leave no `*.jsonl` under `.plan-tool/runs/demo/`.
- `--refresh --dry-run` still emits receipts when refresh reconcile spends.
- Incomplete logger and receipt `OSError` cases match the semantic-review CLI tests' non-gating behavior.
- At least one test asserts sidecar bytes are on disk before `model_failure_receipt` is recorded.
- `tests/test_launcher.py` is untouched; `uv run pytest tests/cli/test_review_cmds.py::TestReconcilePlanRefreshCmdRunLogReceipts -q` is green with steps 1–2 landed.

## References

- [BUG_BACKLOG — model failure receipt slice list](BUG_BACKLOG.md) — scope for `--refresh` as first remaining producer
- [BACKLOG #176](BACKLOG.md) — no log on no-spend refresh paths; log opens only when reconcile spends
- `plan_tool/launcher.py` — `_record_reconcile_failure_receipt`, `REASON_*` constants, `RECONCILE_RECEIPT_MODES`
- `plan_tool/auto_reconcile.py` — `run_auto_reconcile_on_drift` buckets and `run_step(..., mode="detail-reconcile", run_logger=...)`
- `plan_tool/cli/review_cmd.py` — `cmd_review` `--refresh` branch, `_render_refresh`
- `tests/test_launcher.py::TestRunStepReconcileFailureReceipts` — receipt field contract to mirror (not duplicate)
- `tests/test_refresh.py` — drift / restamp fixtures for grounding and footprint behavior
- `docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/02-wire-refresh-early-return-branch-plan.md` — CLI opener wiring this step assumes

## Applicable guardrails

- **Plan intent** — Tests only observe receipts on logged `--refresh` `detail-reconcile`; they must not require new receipt fields, phases, or reasons.
- **Scope guardrails** — No raw reply or exception text in JSONL assertions beyond negative sentinels; receipt/write failures must not be modeled as command failure; no edits outside `tests/cli/test_review_cmds.py`.
- **Out of scope** — No coverage for completeness drift auto-reconcile, walk follow-ons, or other producers; missing receipts there are not failures here.
- **Audit guardrails** — Tests deliver evidence only; no exit-code or finding gates keyed on receipts.

## Deferred

- `tests/test_launcher.py` changes — producer contract already pinned in `TestRunStepReconcileFailureReceipts`; this step adds CLI integration only.
- `tests/test_refresh.py` opener/log cases — stay direct-unit scoped; spend-gated opener forwarding remains step 1’s file unless a gap appears during step 3.
- Documentation and backlog bookkeeping (`DATA_CONTRACT.md`, `BUG_BACKLOG.md`, …) — owned by later plan steps, not this test step.
- `plan_tool/cli/completeness_phases.py` drift auto-reconcile logging — separate slice per plan Out of scope.
