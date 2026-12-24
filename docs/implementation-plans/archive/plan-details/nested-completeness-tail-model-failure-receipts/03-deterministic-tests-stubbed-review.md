> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Deterministic nested-tail plan_audit receipt tests

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds hermetic tests that prove nested completeness tails write `plan_audit` `model_failure_receipt` rows to the parent command’s run log when the model reply is bad, without opening a second completeness log or changing audit outcomes. Work lives in `tests/cli/test_completeness_cmd.py` (unit cases beside `TestSampleConceptualAudit`, integration cases for `cmd_completeness` / `main`, and a rewrite of `test_nested_tail_suppress_run_log_emits_no_receipt`) and `tests/cli/test_authoring_cmds.py` (parent `detail`, `split`, and `merge` paths). Stub `plan_tool/review.py:shell_review_invoker` (and related seams) so no live backend runs. Steps 1 and 2 must be landed first; this step does not edit production modules.

## Table of Contents

- [Summary](#summary) — Outcome and file split.
- [Why](#why) — Gap at HEAD and why tests come after wiring.
- [Input](#input) — Contracts from steps 1–2 and existing test helpers.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Test design, helpers, and constraints.
- [Tests](#tests) — Roster and green gate.
- [Acceptance criteria](#acceptance-criteria) — Checkable behaviors.
- [References](#references) — Plan pointers and code anchors.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Out of scope follow-ups.

## Why

After steps 1–2, nested tails forward the parent `RunLogWriter` into audit-only sampling and the iterate loop, and `check_plan_audit` already emits receipts when it gets a logger with `slug` and `run_id`. Nothing in the suite today asserts that default `detail` (audit-only tail, no `--iterate`) leaves those receipts on the parent `detail` JSONL instead of a standalone `completeness` log. `test_nested_tail_suppress_run_log_emits_no_receipt` still pins the old silent nested iterate drift path and must flip to a wiring regression guard. Without these tests, the nested-tail receipt slice can regress with a green suite.

## Input

- **Step 1** — `plan_tool/cli/authoring.py:cmd_detail`, `cmd_split`, and `cmd_merge` set `args._parent_run_logger` on the open `RunLogWriter`; `plan_tool/cli/authoring.py:_run_completeness_tail` copies args with `vars(args)` and sets `_suppress_run_log = True`; `plan_tool/cli/completeness_cmd.py:cmd_completeness` passes `_iter_run_logger` when set, otherwise the borrowed logger, as `run_logger=` to `finalize_completeness_run` and `completeness_phases._run_iterate_convergence_loop`, and never assigns the borrowed logger to `_iter_run_logger`. Nested `KeyboardInterrupt` re-raises when `_iter_run_logger` is `None` (`test_nested_tail_reraises_keyboard_interrupt` in `tests/cli/test_completeness_cmd.py`).
- **Step 2** — `plan_tool/cli/completeness_phases.py:_sample_conceptual_audit` accepts optional keyword-only `run_logger` and forwards it to `plan_tool/review.py:audit_plan_until_stable`; `finalize_completeness_run` passes its `run_logger` into that sampler call on the audit-only branch (`outcome.audit_recs is None`, not stop-honored).
- **Receipt producer (unchanged)** — `plan_tool/review.py:check_plan_audit` writes `RunLogWriter.model_failure_receipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` on missing headings, invoke failure, and similar; receipt shape and sidecar layout are pinned in `tests/test_review.py` (`TestCheckPlanAudit` — `phase` `plan_audit`, `reason` `missing-headings`, paths under `.plan-tool/parse-failures/<slug>/`).
- **Standalone iterate baseline** — `tests/cli/test_completeness_cmd.py:TestConceptualAuditFailureReceipts` proves standalone `completeness-audit --iterate` receipts do not change exit code or saved report; keep that class green.
- **Shared CLI test helpers** — `tests/cli/test_review_cmds.py` exports `_receipts`, `_sidecar_files`, `_assert_no_rejected_text_in_jsonl`, `_reconcile_run_log_paths`, `_IdentityOverrideLogger`, `_tuple_invoker`; drift iterate helpers in `tests/cli/test_completeness_cmd.py` include `_read_completeness_iterate_events` (completeness-owned logs only — do not use for parent-command assertions).
- **Authoring seam** — `tests/cli/test_authoring_cmds.py:_use_real_detail_with_fake_body` runs real `cmd_detail` with a stubbed detail body; `authoring.generate_detail` remains the module-global patch target per repo convention.

## Files (creates vs edits)

- **New files:** none.

- **Existing files (edits only):**
  - `tests/cli/test_completeness_cmd.py` — Extend `TestSampleConceptualAudit` with a `run_logger` forwarding case; add an integration class for nested-tail `plan_audit` receipts (default audit-only `detail` via `main`, `cmd_completeness` wiring regressions, conforming reply, sidecar `OSError`, incomplete borrowed logger, `--no-completeness` negative control); rewrite `TestCompletenessDriftAutoReconcileRunLogReceipts.test_nested_tail_suppress_run_log_emits_no_receipt` into a positive wiring guard (rename recommended — see Implementation); keep `TestConceptualAuditFailureReceipts` and `test_nested_tail_reraises_keyboard_interrupt` green.
  - `tests/cli/test_authoring_cmds.py` — Integration cases for parent `detail` (default audit-only tail), `split`, and `merge` (nested iterate default) that assert receipts land on the parent command JSONL, plus `--no-completeness` and parent `run_end` shape where the plan requires them on the authoring path.

## Implementation

### Hard requirements

- **Tests only** — Do not edit `plan_tool/` production modules in this step; failures here drive fixes in steps 1–2 if still open.
- **No live model** — Patch `plan_tool.review.shell_review_invoker` (and, for `main()` paths, follow `TestConceptualAuditFailureReceipts` / `tests/cli/test_review_cmds.py:_bind_shell_review_invoker_stub` patterns so body-local imports in `completeness_phases` see the stub). Never use `@pytest.mark.allow_real_claude`.
- **Judge the parent log** — For nested tails, read events from the JSONL whose `run_start.command` is `detail`, `split`, or `merge`, under `.plan-tool/runs/<plan-slug>/` via `_detail_plan_slug` / manifest slug `demo` in fixtures. Assert **no** `run_start` with `command` `completeness` for the nested audit-only `detail` case (no second log).
- **Exactly one `run_end` on the parent log** — After a successful parent command that ran the tail, the parent JSONL must contain a single `run_end`, written in the parent handler’s `finally` (`cmd_detail` / `cmd_split` / `cmd_merge`), not from nested `cmd_completeness` on the borrowed logger.
- **Receipt content** — For a headingless `plan_audit` reply, assert `phase == "plan_audit"`, `reason == "missing-headings"`, redacted fields (no raw reply text in JSONL — reuse `_assert_no_rejected_text_in_jsonl`), `sidecar_disposition == "written"`, and a sidecar under `.plan-tool/parse-failures/<plan-slug>/` with bytes matching the stub stdout. Mirror field checks from `tests/test_review.py:TestCheckPlanAudit` without re-testing the full review module.
- **Outcomes unchanged** — Receipt tests must not assert different completeness exit codes, saved report bodies, or stderr finding text versus a run where receipt I/O is no-op’d (same pattern as `TestConceptualAuditFailureReceipts.test_iterate_rejection_receipts_do_not_change_exit_code_or_saved_report`).
- **Mark integration** — Any case that calls `plan_tool/cli/app.py:main` or drives the full `cmd_detail` / `cmd_split` / `cmd_merge` handler with a real nested `cmd_completeness` must use `@pytest.mark.integration` per `TESTING.md`.

### Recommended approach

**1. Local helper for parent-command run logs**

Add a small reader beside existing completeness helpers in `tests/cli/test_completeness_cmd.py` (one way: `_read_parent_command_events(repo_root, slug, *, command="detail")`) that:

- Lists `.plan-tool/runs/<slug>/*.jsonl` (reuse `_reconcile_run_log_paths`).
- Selects the log whose first `run_start` matches the expected parent `command`.
- Fails if zero or more than one JSONL exists for that nested scenario when only the parent should have logged.

Use `_receipts()` from `test_review_cmds` on those events.

**2. Unit case on `_sample_conceptual_audit` (no `main`)**

In `TestSampleConceptualAudit`, add a case that monkeypatches `plan_tool.review.audit_plan_until_stable` to capture kwargs, passes a simple fake `run_logger` (object with `slug` / `run_id`), and asserts `run_logger` appears in the captured kwargs. This fails at HEAD before step 2 and guards the sampler hop independently of authoring.

**3. Default `detail`, audit-only tail (primary integration case)**

In `tests/cli/test_completeness_cmd.py`:

- Prepare a plan fixture (`registered_plan` or `tmp_repo` with manifest) with at least one step and run-grade detail coverage sufficient for the conceptual audit path (reuse `_prepare_clean_demo_plan` / `_CLEAN_STEPS` patterns from neighboring tests).
- Stub `authoring.generate_detail` to return successfully without calling the backend (or use `_use_real_detail_with_fake_body` from `test_authoring_cmds` when exercising `main`).
- Stub invoker to return `(0, <headingless reply>)` — same shape as `TestCheckPlanAudit._HEADINGLESS` in `tests/test_review.py` (import or duplicate a one-line sentinel constant; do not import private review helpers unless already public).
- Call `main(repo.argv("detail", "demo", "--step", "1", "--force"))` (adjust argv to match existing authoring tests that reach the completeness tail with default `iterate=False`).
- Assert: parent `detail` JSONL has ≥1 `model_failure_receipt` with `phase` `plan_audit`; sidecar exists under `.plan-tool/parse-failures/demo/` (or slug from fixture); no completeness `run_start`; exactly one `run_end` on the parent log.

**4. Rewrite `test_nested_tail_suppress_run_log_emits_no_receipt`**

The old test expected no JSONL and no receipt for nested iterate drift with only `_suppress_run_log`. Replace it with a **wiring regression** focused on audit-only nested tails (not drift reconcile):

- Drive `cmd_completeness` with `_suppress_run_log=True`, `_parent_run_logger` set to a real `RunLogWriter.start(...)` (or a recording fake), `iterate=False`, and stubbed conceptual audit via invoker / `audit_plan_until_stable` returning headingless output.
- **Assert receipts appear** on that parent logger’s JSONL.
- Add explicit regressions (separate parametrized cases or subtests in the same function):
  - Clear `args._parent_run_logger` → no receipt on any log (test fails once step 1 is correct if the positive case expects a receipt).
  - Monkeypatch `_sample_conceptual_audit` wrapper or inspect via `audit_plan_until_stable` stub that `run_logger=None` when the orchestrator had a borrowed logger → no receipt (fails if step 2 drops forwarding).

Rename to something like `test_nested_audit_only_tail_requires_parent_logger_and_sampler_run_logger` so the name matches the inverted contract.

**5. Conforming nested reply**

Stub invoker with a valid two-section plan audit response (same prose shape as `TestCheckPlanAudit._TWO_SECTION` in `tests/test_review.py`). Assert `_receipts(events) == []` and no new sidecar files (or no `plan_audit` receipt events).

**6. Split and merge on parent log**

In `tests/cli/test_authoring_cmds.py`, add `@pytest.mark.integration` cases parameterized over `split` and `merge` (reuse `structural_command` / existing split-merge fixtures). These commands default `--iterate` on, so the nested tail runs the iterate loop; stub `shell_review_invoker` for headingless `plan_audit` output and stub structural authoring so the command reaches `_run_completeness_tail` without live backends. Assert `plan_audit` receipts on the parent `split` / `merge` JSONL, still no separate completeness log file for that run.

**7. `--no-completeness`**

`main(..., "--no-completeness")` on `detail` (and one authoring case if split/merge expose the flag) must not create `plan_audit` receipts or parse-failure sidecars from the tail (tail not invoked — mirror `test_detail_no_completeness_omits_run_because_no_audit_ran` spirit).

**8. Sidecar `OSError`**

Monkeypatch `plan_tool.model_response_sidecar` durable write (same approach as `TestCheckPlanAudit` / `test_iterate_drift_sidecar_oserror_leaves_drift_halt_exit_and_stderr_unchanged`) to raise `OSError` on the nested parent-log path. Assert receipt `sidecar_disposition == "write-failed"`, parent command exit code matches baseline without the patch, and stderr still contains the best-effort warning line for blocked receipt I/O where the standalone tests already expect it.

**9. Borrowed logger missing `slug` or `run_id`**

Wrap the stashed parent logger with `_IdentityOverrideLogger(writer, "slug")` and separately `"run_id"`. Assert no `plan_audit` receipt and no sidecar (`check_plan_audit` guard — mirror `test_incomplete_run_logger_emits_no_sidecar_nor_receipt` on the drift path).

**10. `KeyboardInterrupt`**

Do not weaken `TestCompletenessIterateInterruptRunEnd.test_nested_tail_reraises_keyboard_interrupt`. Optionally add an audit-only nested case that stubs `_sample_conceptual_audit` or invoker to raise `KeyboardInterrupt` and expects re-raise with no completeness `run_end` (same contract as iterate nested suppress).

### Gotchas

- **`shell_review_invoker` binding** — `completeness_phases._sample_conceptual_audit` imports `shell_review_invoker` inside the function; patch `plan_tool.review.shell_review_invoker`, not only the completeness module.
- **Committed audit reports** — Cases that run real completeness reporting write under `plan-details/<slug>/reports/`; use disposable repo fixtures (`tmp_repo`, `registered_plan`) and avoid polluting the workspace plan’s convergence history (see project lesson on completeness persistence).
- **Drift iterate receipt class** — `TestCompletenessDriftAutoReconcileRunLogReceipts` remains about **completeness-owned** logs. The nested parent-log drift case below lives in the new nested-tail class and asserts the parent `split` or `merge` JSONL.

## Tests

Green-before-done: full `uv run pytest tests/cli/test_completeness_cmd.py tests/cli/test_authoring_cmds.py -q` (or the narrowed classes below during development) with no live backend.

### Tests for this step

**`tests/cli/test_completeness_cmd.py` — unit (no `@pytest.mark.integration`)**

- `test_sample_conceptual_audit_forwards_run_logger_to_audit_plan_until_stable` — Captured `audit_plan_until_stable` kwargs include the passed `run_logger`.
- `test_sample_conceptual_audit_run_logger_none_by_default` — Optional guard that default calls do not invent a logger (documents optional parameter default).

**`tests/cli/test_completeness_cmd.py` — integration**

- `test_nested_detail_audit_only_emits_plan_audit_receipt_on_parent_log` — `main` + default `detail`, headingless stub, parent `detail` JSONL receipt + sidecar, no completeness log, one `run_end`.
- `test_nested_audit_only_tail_requires_parent_logger_and_sampler_run_logger` — Rewritten successor to `test_nested_tail_suppress_run_log_emits_no_receipt`; positive receipt with full wiring; regressions when `_parent_run_logger` cleared or sampler does not forward `run_logger`.
- `test_nested_tail_conforming_plan_audit_emits_no_receipt` — Valid two-section reply → no `model_failure_receipt`.
- `test_nested_detail_no_completeness_emits_no_plan_audit_receipt` — `--no-completeness` → no tail, no receipt/sidecar.
- `test_nested_tail_plan_audit_sidecar_oserror_leaves_parent_rc_unchanged` — `write-failed` disposition; exit code matches baseline.
- `test_nested_tail_borrowed_logger_missing_slug_emits_no_plan_audit_receipt` — `_IdentityOverrideLogger(..., "slug")`.
- `test_nested_tail_borrowed_logger_missing_run_id_emits_no_plan_audit_receipt` — `_IdentityOverrideLogger(..., "run_id")`.
- `test_nested_detail_tail_emits_no_purity_scan_rows` — Default nested `detail` parent JSONL contains no `purity_scan` events.
- `test_nested_split_iterate_tail_emits_drift_receipt_on_parent_log` — Nested `split` iterate tail whose auto-reconcile reply is unusable records a drift `detail-reconcile` receipt on the parent `split` JSONL.

**`tests/cli/test_authoring_cmds.py` — integration**

- `test_nested_split_iterate_tail_emits_plan_audit_receipt_on_parent_log` — Parent `split` JSONL only.
- `test_nested_merge_iterate_tail_emits_plan_audit_receipt_on_parent_log` — Parent `merge` JSONL only.
- `test_nested_detail_tail_single_run_end_after_completeness_tail` — If not fully covered in completeness module tests, assert parent `run_end` count on real `cmd_detail` path.

**Regression (must stay green, no semantic change)**

- `TestConceptualAuditFailureReceipts::test_iterate_rejection_receipts_do_not_change_exit_code_or_saved_report`
- `TestCompletenessIterateInterruptRunEnd::test_nested_tail_reraises_keyboard_interrupt`

## Acceptance criteria

- `uv run pytest tests/cli/test_completeness_cmd.py::TestSampleConceptualAudit -q` passes including the new `run_logger` forwarding case.
- `uv run pytest tests/cli/test_completeness_cmd.py -q -m integration` passes for the new nested-tail receipt class and the rewritten wiring test.
- `uv run pytest tests/cli/test_authoring_cmds.py -q -m integration` passes for new split/merge parent-log cases.
- Default nested `detail` with headingless stubbed `plan_audit` produces at least one `model_failure_receipt` with `phase` `plan_audit` on the parent `detail` JSONL, a file under `.plan-tool/parse-failures/<plan-slug>/`, and no `run_start` with `command` `completeness` for that invocation.
- Parent command JSONL for that run contains exactly one `run_end` event.
- Conforming stubbed `plan_audit` reply produces zero `model_failure_receipt` rows on the parent log.
- `split` and `merge` nested tails with headingless stub record `plan_audit` receipts on the parent command JSONL, not on a completeness-owned log.
- `--no-completeness` produces no `plan_audit` receipt and no new parse-failure sidecar from the tail.
- Blocked sidecar write yields `sidecar_disposition` `write-failed` and leaves the parent command exit code equal to the non-blocked baseline for the same stub input.
- Borrowed parent logger with `slug` or `run_id` forced to `None` emits no `plan_audit` receipt and no sidecar.
- Default nested `detail` parent JSONL contains no `purity_scan` events.
- Nested `split` iterate auto-reconcile with an unusable reply records a drift receipt on the parent `split` JSONL.
- Removing `_parent_run_logger` or sampler `run_logger` forwarding causes the rewritten wiring test (or its regression subcases) to fail on an implementation missing steps 1–2.
- `TestConceptualAuditFailureReceipts` standalone `--iterate` test remains green unchanged in intent.

## References

- [Nested Completeness Tail Model Failure Receipts plan](docs/implementation-plans/2-nested-completeness-tail-model-failure-receipts.md) — Step 3 description and architecture placement.
- [Step 1 detail — parent run logger](docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/01-before-tail-cmd-detail-cmd-split-cmd.md) — `_parent_run_logger`, `_suppress_run_log`, `run_end` ownership.
- [Step 2 detail — sampler `run_logger`](docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/02-optional-run-logger-parameter-sample.md) — `_sample_conceptual_audit` forwarding contract.
- [`DATA_CONTRACT.md` — `ModelFailureReceipt`](DATA_CONTRACT.md) — Field meanings for `model_failure_receipt` events.
- [`TESTING.md`](TESTING.md) — When to use `@pytest.mark.integration` and invoker neutralization.
- [`tests/test_review.py` — `TestCheckPlanAudit`](tests/test_review.py) — Canonical `plan_audit` receipt and sidecar assertions to mirror at CLI level.
- [`tests/cli/test_review_cmds.py`](tests/cli/test_review_cmds.py) — `_receipts`, `_sidecar_files`, `_IdentityOverrideLogger`, drift iterate CLI patterns.

## Applicable guardrails

- **Plan intent** — Tests may only assert that nested-tail `plan_audit` failures are visible on the parent log; they must not require changes to findings, reports, coverage verdicts, or exit codes beyond what existing receipt tests already allow.
- **Scope guardrails** — Tests must not assert raw model text in JSONL; must not expect a completeness command log for nested audit-only `detail`; must not expect receipts for `--no-completeness`, dry-run, or paths with no logger identity.
- **Audit guardrails** — Do not add gates or exit-code checks keyed on receipt presence; deliver tests that read receipts only as diagnostic evidence.
- **Out of scope** — No tests here for standalone non-`--iterate` completeness logs, purity receipts, or `apply_finding` receipts; no production edits.

## Deferred

- Production wiring in `plan_tool/cli/authoring.py` and `plan_tool/cli/completeness_cmd.py` — owned by step 1; step 3 assumes it.
- `run_logger` on `_sample_conceptual_audit` — owned by step 2; unit test fails until landed.
- Operator doc and backlog updates — step 4 (`DATA_CONTRACT.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`).
- Duplicating full `check_plan_audit` matrix in CLI tests — `tests/test_review.py` remains the owner; CLI tests keep a thin mirror for the nested-tail wiring path only.
