> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — CLI integration tests for verify-all `model_failure_receipt`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds a `tests/cli/test_review_cmds.py` test class that drives `plan-tool verify-all` through `main(argv)` on the temp-repo fixtures, with a stub invoker injected so no real backend runs. After steps 1–2 land, each closed rejection reason (`invoke`, `invoker-raised`, `malformed-findings`) must produce exactly one JSONL `model_failure_receipt` with phase `review_sweep` on `--mode` sweeps and `verify_rollup` on `--rollup`, matching the sidecar identity step 2 defines. The suite also pins zero receipts on usable findings and `--dry-run`, and the same receipt rules on the `reconcile-all` / `review-all` / `verify` aliases; `--rollup --deep` receipts only the rollup `run_all_done_steps` pass, not `_run_deep_for_step` bullet calls; blocked receipt writes leave exit code and stdout reports unchanged; and run logs never contain raw rejected reply text. Only `tests/cli/test_review_cmds.py` changes — no production code.

## Table of Contents

- [Summary](#summary) — outcome and primary file at a glance
- [Why](#why) — gap today and why this step follows step 2
- [Input](#input) — contracts from upstream steps the tests must match
- [Files (creates vs edits)](#files-creates-vs-edits) — paths that change
- [Implementation](#implementation) — fixtures, stubs, helpers, and test shape
- [Tests](#tests) — cases and green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — docs and precedents to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly later work

## Why

Step 2 unit-tests `plan_tool/launcher.py:run_all_done_steps` with an injected logger and phase, but that does not prove the logged CLI actually passes `run_logger` and `receipt_phase` from `plan_tool/cli/review_cmd.py:_cmd_review_all_body` and `_cmd_verify_body` through `verify_plan`, or that `_run_logged_audit` opens the JSONL under `.plan-tool/runs/<slug>/` before emission runs. `TestReconcilePlanCmdRunLogReceipts` is the existing pattern for reconcile-plan: stub the domain invoker, call `main`, read `read_run_events`, assert redacted receipts. Verify-all needs the same end-to-end proof without changing operator-visible reports, rollup lines, or exit codes — only observability in JSONL and create-only sidecars.

## Input

- **Step 1 (landed before this step runs)** — `run_all_done_steps` and `verify_plan` accept keyword-only `run_logger` and `receipt_phase`; `_cmd_review_all_body` passes `receipt_phase="review_sweep"`; `_cmd_verify_body` passes `receipt_phase="verify_rollup"` into `verify_plan`, which forwards both into its internal `run_all_done_steps` call.
- **Step 2 (landed before this step runs)** — inside `run_all_done_steps`, when the emission gate passes, each rejecting per-step call writes one `model_failure_receipt` with `attempt` 1, `phase=receipt_phase`, and `reason` in `{invoke, invoker-raised, malformed-findings}`; sidecar identity `{run_id}-verify-all-step{step.id:02d}-attempt1` under `.plan-tool/parse-failures/<plan-slug>/`; validity from `findings_output_is_valid(stdout)`; retained bytes from `_invoker_stats(invoker).final_text or stdout`; receipt-write `OSError` warns and does not change `RunResult` / rollup verdicts.
- **`_run_logged_audit` dry-run rule** — `--dry-run` calls the body with `run_logger=None` and opens no JSONL (`plan_tool/cli/review_cmd.py:_run_logged_audit`), so no receipts are possible on dry-run even if prompts are rendered.
- **Closed table (no `empty` on this path)** — verify-all sweep reasons match step-scoped reconcile’s invoke / invoker-raised / malformed-findings set per the plan body; do not assert reconcile-plan-only reasons (`empty`, `parse`, lessons phases).

## Files (creates vs edits)

- **New files:** none

- **Existing files (edits only):**
  - `tests/cli/test_review_cmds.py` — extend the module docstring with a one-line pointer to the new class (mirror the `TestReconcilePlanCmdRunLogReceipts` note); reuse or thinly generalize the existing JSONL helpers in the reconcile-plan receipt block (`_reconcile_run_log_paths`, `_read_reconcile_cmd_events`, `_receipts`, `_assert_no_rejected_text_in_jsonl`, `_sidecar_files`, `_tuple_invoker`, `_two_call_invoker`); add a done-step plan fixture helper and `TestVerifyAllCmdRunLogReceipts` (name is illustrative — keep parity with the reconcile class naming style).

## Implementation

### What must be true when the step is done

- **Real CLI path** — tests call `main(registered_plan.argv(...))` with `--repo-root` / `--manifest` from `tests/cli/conftest.py:CliRepo.argv`. The shipped tests wrap `plan_tool.cli.review_cmd.run_all_done_steps` and `verify_plan` so each wrapper still calls the real orchestrator and only injects `invoker`. That wrap is required because `review_cmd` imported those functions at module load and their `invoker=shell_invoker` default is bound at definition; reassigning `plan_tool.launcher.shell_invoker` does not change the CLI calls. Post-run correction 2026-12-19: the earlier “do not patch those names / stub `shell_invoker` only” lines were false about this import-time binding; the code kept the real CLI bodies.
- **Invoker stub** — `_bind_launcher_invoker_stub(monkeypatch, invoker)` wraps the `review_cmd` names, matching `TestReconcilePlanCmdRunLogReceipts`. The wrappers must forward every other kwarg, including `run_logger` and `receipt_phase`.
- **Plan fixtures with done steps** — `registered_plan`’s default `1-demo` has only a pending step (see `TestReviewAllNoDoneSteps`). Add a helper that writes a second manifest entry (e.g. stem `2-sweep`) with one or more `status: done` steps and calls `write_manifest`. For `--mode check`, a minimal frontmatter-only plan is enough if `render_prompt` succeeds. For `--rollup` / `detail-reconcile`, mirror `tests/test_launcher.py:_DEEP_PLAN` / `_setup_deep_plan`: done step with `detail:` pointing at a minimal run-grade detail file on disk under `registered_plan.root`.
- **Log slug** — argv plan name (`args.name`) becomes the run log slug and sidecar `producer_slug`; use a fixed slug in argv (e.g. `sweep`) consistent with the fixture stem so assertions stay simple.

### Test class layout (mirror `TestReconcilePlanCmdRunLogReceipts`)

- **`_stub_verify_all_mode_cli`** — binds invoker stub, returns `main(argv)` for `verify-all <slug> --mode check` (or another non-mutating mode the fixture supports).
- **`_stub_verify_all_rollup_cli`** — same for `verify-all <slug> --rollup` (and optional `extra_argv` for `--deep`).
- **Read JSONL** — reuse `_read_reconcile_cmd_events(registered_plan.root, slug, latest=True)` or rename to a neutral `_read_slug_run_events` if the assert message still makes sense; filter with `_receipts(events)`.
- **Sentinel strings** — distinct markers per test (e.g. `SECRET-SWEEP`) for `_assert_no_rejected_text_in_jsonl(events, sentinel)`.

### Cases to cover (grouped by obligation)

**Closed reasons — `--mode` (`phase` `review_sweep`):**

- **Non-zero exit** — stub returns `(3, sentinel+\"\n\")` → one receipt, `reason` `invoke`, `phase` `review_sweep`, `attempt` 1, sidecar under `.plan-tool/parse-failures/<slug>/` with `verify-all-step` and `attempt1` in the identity (not `_run/<slug>/`), sentinel absent from JSONL.
- **Malformed exit 0** — stub returns `(0, \"no findings block\\n\")` → `malformed-findings`, same phase, sidecar body matches retained reply.
- **Invoker raised** — stub raises `RuntimeError(secret)` → one receipt with `invoker-raised`, `sidecar_disposition` `no-response`, no sidecar files, secret not in JSONL; expect `main` to exit non-zero (exception propagates through `_run_logged_audit` / `main`’s catch-all) while `finally` still closes the log — use `latest=True` when reading events.

**Same three reasons — `--rollup` (`phase` `verify_rollup`):**

- Repeat the trio with `verify-all <slug> --rollup` (and rollup fixture with detail file). Assert `phase` is `verify_rollup` and command in `run_start` is still canonical `verify-all` (not the `verify` argv alias alone).

**Silence (no receipt, no new sidecars):**

- **Usable findings** — `(0, "## Findings\\n\\n_(none)_\\n\")` and a severity-labelled bullet reply (reuse the shape of `tests/cli/test_review_cmds.py:_SEMANTIC_FINDING_STDOUT` or `tests/test_launcher.py:_USABLE_REPLY`) → `_receipts(events) == []`.
- **`--dry-run`** — `verify-all ... --mode check --dry-run` with a failing stub invoker → no `.plan-tool/runs` tree (extends `TestVerifyAllRunLog::test_dry_run_opens_no_run_log`), and no sidecars.

**Aliases (same receipt rules as `verify-all`):**

- At least one failing `--mode` case through `review-all`, one failing `--mode` case through `reconcile-all`, and one rollup case through `verify` with `--rollup`, showing receipts still emit with the same phase/reason rules. All four names (`verify-all`, `reconcile-all`, `review-all`, `verify`) dispatch to `cmd_verify_all` per `plan_tool/cli/review_cmd.py`.

**`--rollup --deep` boundary:**

- Use a deep fixture (done step + detail + acceptance bullets) and an invoker sequence iterator: first response usable reconcile findings, further responses non-zero or malformed (simulating bullet failures).
- **Must assert** receipt count equals failures on the **rollup** `run_all_done_steps` invocations only — e.g. reconcile succeeds → **zero** receipts even when every `_run_deep_for_step` bullet call fails; reconcile fails once → **one** `verify_rollup` receipt and bullet calls never add rows.
- One way: count invoker calls and assert `len(_receipts) ==` expected rollup failures, not total calls.

**Diagnostic write failure (receipt `OSError` only):**

- Mirror `TestReconcilePlanCmdRunLogReceipts::test_invoke_nonzero_semantic_review_emits_reconcile_plan_receipt_and_written_sidecar` — temporarily replace `RunLogWriter.model_failure_receipt` with a raise, run once for baseline `rc` and captured stdout/stderr; restore method; run again; assert `rc` matches, printed report body unchanged (use `capsys` and stable failing stub), and the successful run emits the receipt.

**Multi-step identity:**

- Plan with two done steps and stub that fails both → two receipts, distinct `sidecar_path` / identity suffixes `verify-all-step01` vs `verify-all-step02`.

**Optional strengtheners (only if cheap):**

- Sidecar-before-receipt ordering spy (pattern from `TestReconcilePlanCmdRunLogReceipts::test_sidecar_store_completes_before_model_failure_receipt_on_semantic_and_lessons_paths`).
- `final_text` vs `stdout` retention on one rollup case (pattern from `TestRunStepReconcileFailureReceipts`).

### Constraints and gotchas

- **Keep the real CLI orchestrators** — a wrap of `review_cmd.run_all_done_steps` / `verify_plan` is allowed only when it still calls those bodies and injects the stub invoker. Patching `launcher.shell_invoker` does not reach the CLI because those defaults are bound at definition.
- **Do not assert exit-code policy changes** — verify-all still exits 0 when the audit completes with failing steps unless `--fail-on-findings` is in play; receipt tests should use stubs that let the command finish for invoke/malformed, not conflate receipt presence with a new failure mode.
- **Invoker-raised aborts the sweep** — multi-step plan with raise on step 1 → at most one receipt; do not expect receipts for later steps.
- **`is_error` / quota** — out of scope; stubs use plain non-zero `exit_code` only.
- **Destructive ops** — tests may create sidecars under `.plan-tool/parse-failures/` and JSONL under `.plan-tool/runs/`; no extra deletes beyond what the production path already does.

### Rejected alternative

- **Only extending `tests/test_launcher.py`** — step 2 already owns launcher unit tests; without CLI tests, a regression that stops forwarding `run_logger` / `receipt_phase` stays green. Keep launcher tests for classification edge cases; this step owns `main()` wiring.

## Tests

### Tests for this step

New or extended cases live in `TestVerifyAllCmdRunLogReceipts` (or equivalent name). Each line is one test function target.

- `test_mode_invoke_nonzero_emits_review_sweep_receipt_and_plan_slug_sidecar` — `--mode check`, rc 3 → `invoke`, `phase` `review_sweep`, redacted JSONL, sidecar not under `_run/`.
- `test_mode_malformed_exit_zero_emits_malformed_findings_review_sweep` — exit 0, invalid findings → `malformed-findings`, `review_sweep`.
- `test_mode_invoker_raised_emits_invoker_raised_without_secret_in_jsonl` — raise → `invoker-raised`, `no-response`, non-zero `main` rc.
- `test_rollup_invoke_nonzero_emits_verify_rollup_receipt` — `--rollup`, rc 3 → `invoke`, `phase` `verify_rollup`.
- `test_rollup_malformed_exit_zero_emits_verify_rollup_malformed_findings` — rollup path, malformed → `verify_rollup` + `malformed-findings`.
- `test_rollup_invoker_raised_emits_verify_rollup_invoker_raised` — rollup path raise → one `verify_rollup` receipt.
- `test_usable_findings_emit_no_model_failure_receipt_mode_and_rollup` — none/severity findings on both paths → empty receipt list.
- `test_dry_run_emits_no_run_log_and_no_receipt` — `--dry-run` with failing stub → no runs dir / no receipts.
- `test_review_all_alias_mode_path_emits_review_sweep_receipt` — `review-all` argv, failure → receipt with `review_sweep`.
- `test_reconcile_all_alias_mode_path_emits_review_sweep_receipt` — `reconcile-all` argv, failure → receipt with `review_sweep`.
- `test_verify_alias_rollup_emits_verify_rollup_receipt` — `verify` + `--rollup`, failure → `verify_rollup`.
- `test_rollup_deep_bullet_failures_do_not_emit_receipts_when_reconcile_succeeds` — `--rollup --deep`, reconcile ok, bullets fail → zero receipts.
- `test_rollup_deep_failed_reconcile_emits_one_verify_rollup_receipt_only` — reconcile fails, bullets never reached or ignored for receipt count → exactly one receipt.
- `test_two_done_steps_mode_failure_produces_two_distinct_sidecar_identities` — two failing steps → two receipts, distinct `verify-all-stepNN` identities.
- `test_receipt_write_oserror_leaves_verify_all_exit_code_and_report_unchanged` — blocked `model_failure_receipt` → same rc and same stdout as baseline; warning on stderr; restored method writes receipt.

**Green-before-done gate:** `uv run pytest tests/cli/test_review_cmds.py::TestVerifyAllCmdRunLogReceipts -q` must pass after steps 1–2 are on the branch; run `tests/cli/test_review_cmds.py` regressions (`TestVerifyAllRunLog`, `TestReconcilePlanCmdRunLogReceipts`) with the same pytest invocation or full `tests/cli/test_review_cmds.py -q` before marking the step done.

## Acceptance criteria

- Every new test drives `main()` via `CliRepo.argv`. Any wrap of `plan_tool.cli.review_cmd.run_all_done_steps` or `verify_plan` still calls the real orchestrator and only injects the stub invoker.
- For each closed reason `invoke`, `invoker-raised`, and `malformed-findings`, there is at least one logged `--mode` case asserting `phase` `review_sweep` and at least one logged `--rollup` case asserting `phase` `verify_rollup`, with matching `reason` and `attempt` 1.
- Usable exit-0 findings, `--dry-run`, and successful audits produce zero `model_failure_receipt` events and no new sidecar files in those tests.
- At least one test each exercises `review-all`, `reconcile-all`, and `verify --rollup` aliases with receipt emission on a failing stub.
- A `--rollup --deep` test proves bullet-phase invoker failures add no receipts when reconcile output is usable, and a failed reconcile adds exactly one rollup receipt.
- Receipt-write `OSError` test proves equal exit code and equal primary stdout report versus a baseline run with receipt writing blocked.
- Every failure-path receipt test uses `_assert_no_rejected_text_in_jsonl` (or equivalent) with a unique sentinel present only in the stubbed model reply.
- `_bind_launcher_invoker_stub` injects the stub invoker and still calls the real `run_all_done_steps` / `verify_plan` bodies.

## References

- [BUG_BACKLOG.md — model failure receipt gap for verify-all](BUG_BACKLOG.md) — motivation the plan clears when the slice ships.
- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — redaction and receipt fields the JSONL assertions must respect.
- [`plan_tool/cli/review_cmd.py` — `_run_logged_audit`, `_cmd_review_all_body`, `_cmd_verify_body`, `cmd_verify_all`](plan_tool/cli/review_cmd.py) — logging, phases, and alias dispatch under test.
- [`plan_tool/launcher.py` — `run_all_done_steps`, `verify_plan`, `_run_deep_for_step`, `REASON_*`](plan_tool/launcher.py) — behavior step 2 implements; deep bullets explicitly out of receipt scope.
- [`tests/cli/test_review_cmds.py` — `TestReconcilePlanCmdRunLogReceipts`](tests/cli/test_review_cmds.py) — helper and assertion patterns to mirror.
- [`tests/test_launcher.py` — `_ALL_DONE_PLAN`, `_DEEP_PLAN`, `_setup_deep_plan`, `TestRunStepReconcileFailureReceipts`](tests/test_launcher.py) — fixture YAML and failure matrices step 2 pins at unit level.

## Applicable guardrails

- **Plan intent (receipt delivered, outcomes unchanged)** — tests must not require different verify-all stdout, rollup `[OK]/[WARN]/[FAIL]` lines, `--fail-on-findings` behavior, or exit codes when receipt writing succeeds; the OSError case only allows the existing stderr warning, not a new rc.
- **Scope guardrails (no raw text in JSONL)** — every receipt test must include a sentinel-in-reply / absent-from-JSONL check; do not assert on full reply content inside JSONL.
- **Out of scope (`_run_deep_for_step`)** — deep tests only bound receipt count on rollup sweeps; do not add criteria that bullet failures emit receipts.
- **Audit guardrails** — do not add tests that treat missing receipts on usable findings or dry-run as defects; do not require malformed exit-0 steps to change command exit code.

## Deferred

- Launcher-level receipt matrices in `tests/test_launcher.py` — owned by step 2; this step only samples enough to trust CLI wiring.
- Operator docs and backlog update — step 4 (`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, changelog).
- Receipts for `_run_deep_for_step`, `reconcile-plan --refresh`, and other producers listed in the plan’s out-of-scope section — separate efforts.
- Consolidating reconcile and verify-all JSONL helpers into a shared test module — nice-to-have; not required to ship this step.
