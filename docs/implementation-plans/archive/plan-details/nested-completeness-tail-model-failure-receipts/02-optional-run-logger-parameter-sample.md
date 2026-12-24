> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Thread run logger through audit-only conceptual sampling

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Default `detail` (and other nested tails without `--iterate`) run completeness in audit-only mode. That path calls `plan_tool/cli/completeness_phases.py:_sample_conceptual_audit`, which today invokes `plan_tool/review.py:audit_plan_until_stable` without a `run_logger`. The iterate loop in the same module already forwards `run_logger`; this step closes the audit-only gap. Add an optional keyword-only `run_logger` on `_sample_conceptual_audit`, pass it through to `audit_plan_until_stable`, and pass `finalize_completeness_run`'s existing `run_logger` argument into the sampler call in `plan_tool/cli/completeness_cmd.py`. Receipt emission stays in `check_plan_audit`; this step only attaches the logger. Step 1 must already forward the parent `RunLogWriter` into `finalize_completeness_run`; step 3 owns receipt-focused tests.

## Table of Contents

- [Summary](#summary) — Outcome and scope boundary.
- [Why](#why) — What is missing today and why step 2 exists.
- [Input](#input) — Logger carrier from step 1 and review-layer contract.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Parameter, forwarding, and invariants.
- [Tests](#tests) — What stays green here vs what step 3 proves.
- [Acceptance criteria](#acceptance-criteria) — Checkable behaviors.
- [References](#references) — Plan and code anchors.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Work this step does not do.

## Why

Nested default `detail` runs an audit-only completeness tail: no `--iterate`, so `cmd_completeness` does not open a completeness-owned `RunLogWriter`, but the parent `detail` log stays open across the tail. Conceptual auditing goes through `_sample_conceptual_audit` → `audit_plan_until_stable` → `check_plan_audit`. `check_plan_audit` already writes best-effort `model_failure_receipt` rows when it gets a logger with `slug` and `run_id`; the iterate branch in `_run_iterate_convergence_loop` already passes `run_logger` into `audit_plan_until_stable`. The audit-only branch drops the logger one hop earlier, so nested audit-only tails stay silent on plan_audit failures even after step 1 stashes the parent writer on `args._parent_run_logger` and passes it into `finalize_completeness_run`. This step forwards that same reference through the sampler only; it does not change review emission, reports, stdout, or exit codes.

## Input

- **Step 1 outcome** — `plan_tool/cli/authoring.py` sets `args._parent_run_logger` on the open parent `RunLogWriter`; `plan_tool/cli/completeness_cmd.py:cmd_completeness` passes `_iter_run_logger` when set, otherwise the borrowed logger, as `run_logger=` to `finalize_completeness_run` and `_run_iterate_convergence_loop`, and never assigns the borrowed logger to `_iter_run_logger`. If step 1 is not landed yet, this step’s code change is still valid, but end-to-end parent JSONL receipts wait on step 1 plus step 3 tests.
- **`finalize_completeness_run` `run_logger`** — Already a keyword parameter on `plan_tool/cli/completeness_cmd.py:finalize_completeness_run`; used today for the `purity_scan` call-end sink when `--purity` is on. Audit-only sampling must receive the same object the orchestrator already threads in.
- **`audit_plan_until_stable` / `check_plan_audit`** — `plan_tool/review.py:audit_plan_until_stable` accepts optional `run_logger` and forwards it into each `check_plan_audit` pass. Receipt and sidecar writes are best-effort inside `check_plan_audit` (`store_model_response_sidecar`, `run_logger.model_failure_receipt`); diagnostic failure must not change audit results. This step must not edit those paths.
- **When the sampler runs** — Inside `finalize_completeness_run`, `_sample_conceptual_audit` runs only in the branch where `outcome.audit_recs is None`, `reused_audit_recs is None`, and stop was not honored. Iterate runs reuse loop audit recs and must not call the sampler again.

## Files (creates vs edits)

- **New files:** none.

- **Existing files (edits only):**
  - `plan_tool/cli/completeness_phases.py` — Extend `_sample_conceptual_audit` with optional `run_logger=None` (keyword-only). In the existing `audit_plan_until_stable(...)` call inside that function, pass `run_logger=run_logger`. No change to `_run_iterate_convergence_loop` (it already forwards `run_logger` at its `audit_plan_until_stable` call site).
  - `plan_tool/cli/completeness_cmd.py` — In `finalize_completeness_run`, on the `_sample_conceptual_audit(...)` invocation in the audit-only branch, add `run_logger=run_logger` so the tail’s sampler sees the same writer `cmd_completeness` already passed into finalize.

## Implementation

**Foundational behavior:** audit-only conceptual sampling uses the same `run_logger` instance as the rest of the completeness tail, so `check_plan_audit` can emit `plan_audit` failure receipts on the parent command JSONL when step 1 supplied a complete writer.

**Behavior change**

- **Today:** `_sample_conceptual_audit` never passes `run_logger` to `audit_plan_until_stable`; audit-only nested tails cannot record plan_audit receipts on any log.
- **After:** When `finalize_completeness_run` receives a non-`None` `run_logger`, the audit-only sampler forwards it; when `run_logger` is `None`, behavior matches today (no receipt emission from this path).

**Recommended approach (smallest proof)**

- **Add one keyword-only parameter** on `_sample_conceptual_audit`: `run_logger=None`, placed with the other keyword-only options (after `resumed_from_checkpoint_out` or adjacent — match existing ordering in that signature).
- **Forward unchanged** into the body-local `audit_plan_until_stable` call — mirror the iterate loop’s `run_logger=run_logger` at `_run_iterate_convergence_loop`’s `audit_plan_until_stable` invocation; do not wrap, re-bind, or open a new `RunLogWriter`.
- **Single call-site update** in `finalize_completeness_run`: pass `run_logger=run_logger` into `_sample_conceptual_audit` only in the audit-fresh branch (the `else` under `outcome.audit_recs` / `reused_audit_recs` / stop handling).

**Rejected alternative:** Opening a completeness run log for audit-only standalone or nested paths. Out of scope — nested tails must reuse the parent writer; standalone non-`--iterate` completeness stays unlogged.

**Call sites and zero-diff**

- **Production callers of `_sample_conceptual_audit`:** only `finalize_completeness_run` in `plan_tool/cli/completeness_cmd.py`. Tests in `tests/cli/test_completeness_cmd.py::TestSampleConceptualAudit` call it directly without `run_logger`; default `None` keeps them byte-for-equivalent in behavior.
- **`cmd_completeness`:** No change required in step 2 if step 1 already passes borrowed `run_logger` into `finalize_completeness_run`. Do not assign the parent writer to `_iter_run_logger` (owned lifecycle and `KeyboardInterrupt` handling stay on completeness-opened logs only).
- **`_run_iterate_convergence_loop`:** Already passes `run_logger` into `audit_plan_until_stable`; leave unchanged — iterate nested tails were only missing the logger reference at the orchestrator (step 1), not at the loop.

**Hard requirements (not free to vary)**

- **Default `run_logger=None`** on `_sample_conceptual_audit` so standalone non-`--iterate` completeness and direct test calls stay unlogged.
- **No edits** to `plan_tool/review.py:check_plan_audit`, `store_model_response_sidecar`, or run-log event shapes — attach only.
- **No second run log** — do not call `RunLogWriter.start` in this step.
- **Audit outputs unchanged** — saved completeness reports, coverage fields, stderr findings text, and exit codes must not depend on receipt success or failure.
- **Body-local review import** in `_sample_conceptual_audit` stays as-is so `monkeypatch.setattr(plan_tool.review, "audit_plan_until_stable", ...)` in tests keeps working.

**Gotchas**

- **Sampler skipped after iterate** — When `outcome.audit_recs is not None`, finalize must not call `_sample_conceptual_audit`; forwarding `run_logger` there does not affect iterate runs (loop already audited once).
- **Incomplete logger identity** — `check_plan_audit` skips receipt emission when `slug` or `run_id` is missing on the logger; step 3 pins that. This step only forwards the object.
- **`require_audit_input_snapshot=True`** on the finalize call — early return in `_sample_conceptual_audit` when snapshot is missing must remain; do not pass `run_logger` into a code path that never calls the backend.

## Tests

Step 3 owns new receipt and nested-tail integration cases in `tests/cli/test_completeness_cmd.py` and `tests/cli/test_authoring_cmds.py`. This step’s declared `files:` list does not include tests; do not rewrite `test_nested_tail_suppress_run_log_emits_no_receipt` here.

### Tests for this step

**Green-before-done gate:** full suite (or at minimum `tests/cli/test_completeness_cmd.py::TestSampleConceptualAudit` plus `tests/cli/test_completeness_cmd.py` cases that call `finalize_completeness_run` with `outcome.audit_recs=[]` and reused audit `None` if any exist) must pass after the edit.

No new tests are required in step 2’s file list. Optional follow-up in step 3: extend `TestSampleConceptualAudit::test_invokes_domain_seam_once_no_real_call` to assert `calls[0]["run_logger"]` is the object passed into `_sample_conceptual_audit` when provided.

## Acceptance criteria

- `_sample_conceptual_audit` accepts `run_logger=None` as a keyword-only parameter without changing behavior when omitted.
- The `audit_plan_until_stable` call inside `_sample_conceptual_audit` passes `run_logger=` through to the review layer (same keyword name as `_run_iterate_convergence_loop` uses).
- `finalize_completeness_run` passes its `run_logger` argument into `_sample_conceptual_audit` on the audit-only fresh-sampling branch.
- With `run_logger=None`, audit-only completeness behavior matches HEAD: no new run-log events from the sampler path, and existing `TestSampleConceptualAudit` cases stay green.
- `plan_tool/cli/completeness_phases.py` and `plan_tool/cli/completeness_cmd.py` are the only production modules changed.
- `rg 'run_logger' plan_tool/cli/completeness_phases.py` shows `run_logger` on both `_sample_conceptual_audit`'s signature and its `audit_plan_until_stable` call; `rg '_sample_conceptual_audit' plan_tool/cli/completeness_cmd.py` shows `run_logger=` on that call.

## References

- [Nested Completeness Tail Model Failure Receipts plan — step 2 frontmatter](docs/implementation-plans/2-nested-completeness-tail-model-failure-receipts.md) — Step intent and audit-only vs iterate split.
- [Step 1 detail — parent run logger handoff](docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/01-before-tail-cmd-detail-cmd-split-cmd.md) — `_parent_run_logger`, `_iter_run_logger` ownership, and `finalize_completeness_run` `run_logger=` input.
- [`DATA_CONTRACT.md` — `ModelFailureReceipt`](DATA_CONTRACT.md) — Receipt lives on the run log; completeness plan_audit receipts today documented as iterate + logger (docs updated in step 4).
- [`plan_tool/cli/completeness_phases.py:_sample_conceptual_audit`](plan_tool/cli/completeness_phases.py) — Audit-only sampler; `audit_plan_until_stable` call site to extend.
- [`plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop`](plan_tool/cli/completeness_phases.py) — Reference forward of `run_logger` into `audit_plan_until_stable`.
- [`plan_tool/cli/completeness_cmd.py:finalize_completeness_run`](plan_tool/cli/completeness_cmd.py) — Orchestrator tail; audit-only `_sample_conceptual_audit` call site.
- [`plan_tool/review.py:audit_plan_until_stable`](plan_tool/review.py) — Accepts `run_logger` and drives multi-pass sampling.
- [`plan_tool/review.py:check_plan_audit`](plan_tool/review.py) — `model_failure_receipt` producer (unchanged in this step).

## Applicable guardrails

- **Plan step intent** — Only make default nested audit-only tails able to emit plan_audit receipts on the parent log by forwarding the logger; no new producers or receipt fields.
- **Plan scope guardrails** — Do not put raw model text in JSONL; do not change findings, reports, coverage, nested warning policy, or exit codes; do not open a second run log or a log for standalone non-`--iterate` completeness; do not add retries.
- **Plan audit guardrails** — Receipt is delivered, not verified by a new gate; missing receipts on standalone non-`--iterate`, purity scan, or `apply_finding` remain out of scope.
- **Plan expected placement** — Orchestration stays in `completeness_cmd` / `completeness_phases`; emission stays in `review.py`; tests and docs are later steps.

## Deferred

- Step 3 integration tests (parent JSONL receipts, sidecar paths, interrupt propagation, rewrite of `test_nested_tail_suppress_run_log_emits_no_receipt`) — step 3 `files:` own `tests/cli/test_completeness_cmd.py` and `tests/cli/test_authoring_cmds.py`.
- Step 1 `_parent_run_logger` wiring in `plan_tool/cli/authoring.py` and `cmd_completeness` borrowed-logger resolution — required for receipts to appear on parent `detail` logs but outside this step’s `files:` list; step 2 assumes it as input.
- Standalone `completeness-audit` without `--iterate` run log and receipts — plan out of scope.
- `DATA_CONTRACT.md`, `BUG_BACKLOG.md`, operator docs — step 4 non-code.
- Purity-scan and `apply_finding` receipts — separate follow-on work named in the plan seed.
