> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Deterministic coverage for completeness drift auto-reconcile receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds tests only: no production edits and no changes to `plan_tool/launcher.py`. After step 1 forwards the iterate `run_logger` into drift auto-reconcile, these tests prove logged `completeness-audit --iterate` drift `detail-reconcile` failures emit the same redacted `model_failure_receipt` contract `tests/test_launcher.py::TestRunStepReconcileFailureReceipts` already pins at the producer. Coverage splits three ways on purpose — a **full `run_step` stub** in `tests/test_cli.py` for logger wiring, a **hermetic helper** case in `tests/test_auto_reconcile.py` for `run_logger` forwarding, and **`@pytest.mark.integration`** cases in `tests/cli/test_completeness_cmd.py` that drive real `main([...])` with real `run_step` and a stub invoker via `tests/cli/test_review_cmds.py:_bind_run_step_invoker_stub`. The integration class mirrors `TestReconcilePlanRefreshCmdRunLogReceipts` for `phase` `claude_call`, sidecars under `.plan-tool/parse-failures/_run/<slug>/`, negative paths, and baseline-matched drift halt behavior when receipt I/O is blocked.

## Table of Contents

- [Summary](#summary) — outcome, files, and the three-harness split
- [Input](#input) — what step 1 must land before receipt tests pass
- [Why](#why) — gap today and what “done” means
- [Files (creates vs edits)](#files-creates-vs-edits) — touched test paths only
- [Implementation](#implementation) — harness tiers, fixtures, and constraints
- [Tests](#tests) — roster and green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — code and sibling detail anchors
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly not this step

## Input

- **Step 1 outcome** — `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop` passes `run_logger=run_logger` into both `_run_auto_reconcile_on_drift(...)` calls (pre-apply drift branch after `_emit_drift_halt_warning` with `phase="before"`; post-apply branch after post-apply drift detection). Integration receipt cases in this step assume that wiring is present; without it, JSONL stays receipt-free even when the invoker stub fails.
- **Producer contract (unchanged)** — `plan_tool/launcher.py:run_step` and `_record_reconcile_failure_receipt` for `mode="detail-reconcile"` with a complete `run_logger`; field shapes and reason vocabulary match `tests/test_launcher.py::TestRunStepReconcileFailureReceipts` (parametrized over `detail-reconcile` / `run-reconcile`). This step does not re-prove that class.
- **Iterate logger gate** — `plan_tool/cli/completeness_cmd.py:cmd_completeness` opens `RunLogWriter.start(..., command="completeness")` when the iterate budget is enabled and `args._suppress_run_log` is false, then passes `run_logger=_iter_run_logger` into `_run_iterate_convergence_loop`. Nested tails set `_suppress_run_log` via `plan_tool/cli/authoring.py:_run_completeness_tail`.
- **Auto-reconcile seam** — `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` already accepts `run_logger` and passes it to `run_step(..., mode="detail-reconcile", run_logger=run_logger)`. Empty buckets spend no Claude and emit no receipts.

## Why

`TestCmdCompletenessConceptWiring.test_auto_reconcile_on_drift_runs_reconcile_per_affected_step` proves drift auto-reconcile calls `run_step` with `mode="detail-reconcile"` and the right `step_id`, but its full `run_step` stub cannot observe `model_failure_receipt` rows or sidecars. `tests/test_auto_reconcile.py` exercises `run_auto_reconcile_on_drift` in isolation but does not assert `run_logger` forwarding. `tests/cli/test_completeness_cmd.py` already has conceptual-audit receipt integration (`TestConceptualAuditFailureReceipts`) and nested-tail run-log suppression cases; it does not cover drift-owned `detail-reconcile` receipts. Without an end-to-end completeness iterate path through real `run_step`, step 1’s logger threading could ship with no regression that receipts reach the slug JSONL.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `tests/test_cli.py` — extend `TestCmdCompletenessConceptWiring.test_auto_reconcile_on_drift_runs_reconcile_per_affected_step`: record `kwargs.get("run_logger")` in the existing full `fake_run_step` stub; assert it is not `None` when logged `--iterate` opens a run log (same argv shape as today: `--iterate`, `--yes`, `--max-iterations`, no `_suppress_run_log`).
  - `tests/test_auto_reconcile.py` — one hermetic case on `run_auto_reconcile_on_drift` (use existing `_stub_run_loop` / launcher monkeypatch): with a supplied fake logger, assert `run_step` receives that object; with `run_logger` omitted, assert `run_step` receives `None`.
  - `tests/cli/test_completeness_cmd.py` — new `@pytest.mark.integration` class (suggested name `TestCompletenessDriftAutoReconcileRunLogReceipts`) plus small module-local helpers for drift iterate fixtures, JSONL/sidecar reads, and argv assembly; import `_bind_run_step_invoker_stub` and reuse tuple-invoker patterns from `tests/cli/test_review_cmds.py` rather than stubbing all of `run_step`.

## Implementation

**Scope:** tests only. Do not edit `plan_tool/launcher.py`, `tests/test_launcher.py`, or production modules except imports invoked by tests.

**Foundational property under test:** logged standalone `completeness-audit --iterate` drift `detail-reconcile` closed rejections (`invoke`, `invoker-raised`, `malformed-findings`) produce exactly one step-scoped `model_failure_receipt` with `phase` `claude_call` and a written sidecar under `.plan-tool/parse-failures/_run/<run-log-slug>/` when disposition is `written`, while command halt text and exit codes stay as they are today.

### Three harness tiers (do not collapse)

| Tier | File | `run_step` | What it proves |
| --- | --- | --- | --- |
| Wiring | `tests/test_cli.py` | **Full stub** (existing test) | Iterate command passes a non-`None` `run_logger` into auto-reconcile’s `run_step` call when a run log is open. |
| Seam | `tests/test_auto_reconcile.py` | Stub via `_stub_run_loop` | `run_auto_reconcile_on_drift` forwards `run_logger=` to `run_step` and defaults to `None`. |
| Integration | `tests/cli/test_completeness_cmd.py` | **Real** + `_bind_run_step_invoker_stub` | Receipt fields, sidecars, redaction, negative paths, OSError baselines, ordering — same producer path as refresh receipts. |

Using the full `run_step` stub for integration cases would greenwash the step: receipts are emitted inside real `run_step`, not the stub.

**Rejected alternative:** duplicate all of `TestReconcilePlanRefreshCmdRunLogReceipts` into `test_cli.py` with a monolithic `run_step` stub — wrong layer; completeness iterate has its own drift fixture and exit-code story (`rc == 2` drift halt vs refresh `rc == 0`).

### Recommended integration fixture shape

One way to trigger drift with auto-reconcile enabled (mirror `TestCmdCompletenessConceptWiring`):

- Minimal plan under a throwaway repo (`tmp_path` or `registered_plan` from `tests/cli/conftest.py:CliRepo`) with one step owning a watched code file (e.g. `foo.py`).
- Stub `plan_tool.review.shell_review_invoker` to empty conceptual output so stderr stays stable.
- Inject one deterministic finding and stub `apply_finding` to mutate the watched file’s **content** (content-hash drift, not mtime-only).
- Drive `main([...])` with `completeness-audit`, `--iterate`, `--yes`, `--audit-passes 1` (or similar cap), and flags that keep the run log open (no `_suppress_run_log`).
- Bind the invoker with `_bind_run_step_invoker_stub(monkeypatch, invoker)` so only the backend reply is faked.

**Pre-apply vs post-apply:** cover at least one branch explicitly. Pre-apply matches the existing concept-wiring test (drift before apply snapshot). Post-apply needs a fixture where drift is detected on the per-finding or post-walk path (see drift suites in `tests/test_cli.py` around per-finding post-apply patterns); one integration case is enough if a second would duplicate setup cost.

### JSONL and sidecar helpers

Follow `tests/cli/test_review_cmds.py` patterns:

- Resolve logs under `<repo>/.plan-tool/runs/<slug>/*.jsonl`; read events with `plan_tool.run_log.read_run_events`.
- Filter receipts with `event == "model_failure_receipt"`.
- Assert sidecars with `_sidecar_files`-style `rglob` under `.plan-tool/parse-failures/`.
- Redaction: `_assert_no_rejected_text_in_jsonl(events, sentinel)` — unique sentinel string in the stub reply, never in serialized JSONL.
- Sidecar path prefix for step-scoped reconcile: `.plan-tool/parse-failures/_run/<slug>/` (slug from `RunLogWriter.start`, typically plan slug from `plan_tool/detail.py:_plan_slug`).

Assert `run_start` carries `command` `completeness` on at least one happy-path case.

### Closed rejection matrix (integration)

For each row, expect **exactly one** receipt in the completeness run log for that drift reconcile attempt:

| Case | Invoker shape | Receipt `reason` | Drift halt `rc` | Notes |
| --- | --- | --- | --- | --- |
| `invoke` | non-zero exit, non-empty reply | `invoke` | `2` | `sidecar_disposition` `written` when sidecar succeeds. |
| `malformed-findings` | exit `0`, reply without usable findings block (e.g. `tests/cli/test_review_cmds.py:_MALFORMED_RECONCILE_REPLY`) | `malformed-findings` | `2` | Still exit-0 from `run_step`; iterate halts on drift. |
| `invoker-raised` | invoker raises `RuntimeError` | `invoker-raised` | **not** completing normal drift halt | Receipt first; exception propagates (`run_step` re-raises after `_record_reconcile_failure_receipt`). Assert `rc != 2` and receipt fields; do not require the usual “Lesson 13” drift-halt stderr completion. |

Mirror field assertions from `TestReconcilePlanRefreshCmdRunLogReceipts` (`phase`, `response_bytes`, `response_sha256`, sidecar bytes) where disposition is `written`.

### Negative / no-receipt paths (integration)

Each must produce **zero** `model_failure_receipt` rows (and no new sidecars when applicable):

- Usable findings reply (e.g. `_USABLE_FINDINGS_STDOUT` from `test_review_cmds.py`).
- `--no-auto-reconcile-on-drift` (invoker must not run; optional `must_not_run` invoker).
- `--allow-drift` with the same drift setup — per-finding drift checks skipped; no `detail-reconcile` spend.
- Empty auto-reconcile bucket — drift paths that do not map to any step (`file_to_step` miss / unmapped only); invoker must not run.
- Nested tail — `args._suppress_run_log = True` (pattern in existing `test_nested_tail_reraises_keyboard_interrupt`); no JSONL under `.plan-tool/runs/`.
- Missing or incomplete logger — `_bind_run_step_invoker_stub(..., logger_wrapper=lambda w: _IdentityOverrideLogger(w, "run_id"))` from `test_review_cmds.py`; compare stderr/`rc` to a baseline with a complete logger where the plan requires unchanged operator-visible behavior.

### OSError baselines (`invoke` and `malformed-findings` only)

When receipt or sidecar write is blocked, printed drift halt and exit code must match a run where logging succeeds:

- **Receipt blocked:** monkeypatch `RunLogWriter.model_failure_receipt` to raise `OSError`, capture `baseline_rc` and stderr with the real method restored, then repeat with block — assert `rc` and drift-relevant stderr match baseline (refresh precedent: `test_refresh_receipt_oserror_leaves_exit_code_unchanged`).
- **Sidecar blocked:** monkeypatch `plan_tool.model_response_sidecar.durable_write_bytes` to raise `OSError` (precedent: `test_sidecar_write_failed_emits_write_failed_without_changing_saved_review` in `test_review_cmds.py`); same baseline comparison for `rc == 2` and halt messaging.

Failed I/O must not change the command’s real drift-halt result.

### Sidecar-before-receipt ordering

At least one case monkeypatches `RunLogWriter.model_failure_receipt` with a spy that records on-disk sidecar text **before** delegating to the real method (mirror `test_refresh_sidecar_store_completes_before_model_failure_receipt` / launcher `test_reconcile_sidecar_is_on_disk_before_receipt_is_written`).

### `tests/test_cli.py` extension (minimal)

In `fake_run_step`, append `"run_logger": kwargs.get("run_logger")` to `run_step_calls[0]`. After `main(...)`, assert `run_step_calls[0]["run_logger"] is not None`. Do not assert receipt JSONL here — that stays in `test_completeness_cmd.py`.

### `tests/test_auto_reconcile.py` extension (minimal)

Capture `run_logger` from the stubbed `run_step` kwargs in two calls: one with `run_logger=fake`, one with default omitted. Assert identity / `None` respectively. No `main()`, no filesystem JSONL.

### Keep green

All existing drift auto-reconcile behavior tests (including `test_no_auto_reconcile_on_drift_flag_suppresses_reconcile` and `TestAutoReconcileStyleOutput`) must stay green unchanged except for any new assertions in the one extended wiring test.

## Tests

Green-before-done: every new or changed test listed below must pass before the step is done, plus the existing suites touched by edits (`tests/test_cli.py` integration class, `tests/test_auto_reconcile.py`, `tests/cli/test_completeness_cmd.py` integration class).

### Tests for this step

**`tests/test_cli.py`**

- `test_auto_reconcile_on_drift_runs_reconcile_per_affected_step` (extended) — logged iterate drift auto-reconcile passes non-`None` `run_logger` into stubbed `run_step` alongside existing `mode` / `step_id` assertions.

**`tests/test_auto_reconcile.py`**

- `test_run_logger_forwarded_to_run_step_when_supplied_and_none_when_omitted` — `run_auto_reconcile_on_drift` passes supplied logger through to stubbed `run_step` and `None` when keyword omitted.

**`tests/cli/test_completeness_cmd.py`** (`TestCompletenessDriftAutoReconcileRunLogReceipts` or equivalent)

- `test_iterate_drift_invoke_nonzero_emits_one_claude_call_receipt_with_written_sidecar` — `main` + real `run_step`, invoker stub; `phase` `claude_call`, `reason` `invoke`, sidecar under `_run/<slug>/`, sentinel absent from JSONL, `rc == 2`.
- `test_iterate_drift_malformed_findings_exit_zero_emits_malformed_receipt` — exit-0 unusable reply; one receipt; drift halt `rc == 2`.
- `test_iterate_drift_invoker_raised_emits_receipt_then_fails_command_not_drift_halt` — receipt `invoker-raised`, `no-response`, no secret in JSONL; command fails without normal drift-halt completion (`rc != 2`).
- `test_iterate_drift_usable_findings_emit_no_receipt` — usable or empty findings block; zero receipts.
- `test_no_auto_reconcile_on_drift_emits_no_receipt` — flag suppresses reconcile; invoker must not run.
- `test_allow_drift_emits_no_receipt` — drift allowed; no `detail-reconcile` receipt.
- `test_empty_auto_reconcile_bucket_emits_no_receipt` — unmapped drift only; invoker must not run.
- `test_nested_tail_suppress_run_log_emits_no_receipt` — `_suppress_run_log`; no runs JSONL.
- `test_incomplete_run_logger_emits_no_sidecar_nor_receipt` — `_IdentityOverrideLogger` via `logger_wrapper`; matches baseline stderr/rc where required.
- `test_iterate_drift_receipt_oserror_leaves_drift_halt_exit_and_stderr_unchanged` — parametrized or paired for `invoke` / `malformed-findings`; blocked receipt vs baseline `rc == 2` and halt text.
- `test_iterate_drift_sidecar_oserror_leaves_drift_halt_exit_and_stderr_unchanged` — blocked `durable_write_bytes`; same baseline rule for `invoke` / `malformed-findings`.
- `test_iterate_drift_sidecar_on_disk_before_model_failure_receipt` — ordering spy on `model_failure_receipt`.
- `test_iterate_drift_pre_apply_branch_emits_receipt` — pre-apply drift path (default fixture).
- `test_iterate_drift_post_apply_branch_emits_receipt` — post-apply drift path where practical.

Exact test names may differ; behaviors must match.

## Acceptance criteria

- `tests/test_cli.py::TestCmdCompletenessConceptWiring.test_auto_reconcile_on_drift_runs_reconcile_per_affected_step` asserts stubbed `run_step` received non-`None` `run_logger` on logged `--iterate` drift auto-reconcile.
- `tests/test_auto_reconcile.py` contains a hermetic case proving `run_auto_reconcile_on_drift` forwards `run_logger` to `run_step` and passes `None` when omitted.
- `tests/cli/test_completeness_cmd.py` integration cases drive `main([... completeness-audit ... --iterate ...])` with drift, auto-reconcile enabled, `_bind_run_step_invoker_stub`, and **real** `run_step` (not a full `run_step` replacement).
- Each closed rejection (`invoke`, `invoker-raised`, `malformed-findings`) integration case asserts exactly one `model_failure_receipt` with `phase` `claude_call` and, when disposition is `written`, a sidecar under `.plan-tool/parse-failures/_run/<slug>/`.
- Negative paths listed in Implementation emit zero receipts; rejected reply text never appears in JSONL (sentinel grep).
- For `invoke` and `malformed-findings`, when receipt or sidecar write raises `OSError`, `rc` and drift-halt stderr match a baseline run without the block (`rc == 2`).
- `invoker-raised` integration case asserts receipt fields and command failure that is not the normal drift-halt exit `2`.
- At least one sidecar-before-receipt ordering assertion and at least one pre-apply and one post-apply drift branch case exist where practical.
- `plan_tool/launcher.py` is unchanged; `tests/test_launcher.py::TestRunStepReconcileFailureReceipts` is unchanged.
- Existing drift auto-reconcile behavior tests remain green.

## References

- [Completeness Audit Drift Model Failure Receipts plan — step 2 and guardrails](docs/implementation-plans/2-completeness-audit-drift-model-failure-receipts.md) — scope, out-of-scope producers, exit-code fences.
- [Step 1 detail — thread iterate run_logger](docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/01-pass-iterate-loop-existing-run-logger.md) — production wiring this step assumes.
- [`tests/test_launcher.py` — `TestRunStepReconcileFailureReceipts`](tests/test_launcher.py) — producer receipt contract to mirror, not duplicate.
- [`tests/cli/test_review_cmds.py` — `_bind_run_step_invoker_stub`, `TestReconcilePlanRefreshCmdRunLogReceipts`](tests/cli/test_review_cmds.py) — invoker binding and `detail-reconcile` CLI receipt precedent.
- [`plan_tool/auto_reconcile.py` — `run_auto_reconcile_on_drift`](plan_tool/auto_reconcile.py) — `run_logger` keyword and `detail-reconcile` mode.
- [`plan_tool/cli/completeness_cmd.py` — `cmd_completeness`](plan_tool/cli/completeness_cmd.py) — iterate run log open/suppress rules.
- [`DATA_CONTRACT.md`](DATA_CONTRACT.md) — step-scoped receipt and sidecar vocabulary (read for field names; do not change docs in this step unless a later plan step owns it).

## Applicable guardrails

- **Plan intent / step intent** — tests prove receipts on logged standalone `completeness-audit --iterate` drift `detail-reconcile` only; do not add producer tests for out-of-scope paths named in the plan’s “Out of scope” section.
- **Scope guardrails** — no raw reply or prompt text in JSONL assertions beyond sentinel absence checks; do not change halt text, saved findings, drift-halt exit `2` for `invoke`/`malformed-findings`, or treat unusable exit-0 replies as command failure; no second run log; no edits to receipt schema or `launcher.py`.
- **Audit guardrails** — tests document delivery only; no new gates on receipt presence; negative paths listed in the plan are explicit non-bugs.

## Deferred

- Production wiring in `plan_tool/cli/completeness_phases.py` — owned by step 1, not this step.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, changelog — later plan steps.
- Other receipt producers (walk follow-on reconcile, `apply_finding`, non-iterate completeness, conceptual `plan_audit` receipts) — plan out of scope.
- Extracting shared JSONL helpers from `tests/cli/test_review_cmds.py` into a common test module — optional cleanup; not required for this step’s acceptance criteria.
