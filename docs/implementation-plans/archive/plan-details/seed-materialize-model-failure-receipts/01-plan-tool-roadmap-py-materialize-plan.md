> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Emit model failure receipts in seed materialization

<!-- plan-tool:detail-format-version: 1 -->

## Summary

When `_materialize_plan_seed` rejects a model reply on the invoke, parse, or gate path and a `_MaterializationObserver` is attached, the run log gains the same redacted `model_failure_receipt` (plus sidecar when retained) that fresh roadmap stages already emit. The change is confined to `plan_tool/roadmap.py`, reuses `record_model_failure_receipt` with no signature or helper edits, and keeps command results, drafts, refresh reports, and exit codes unchanged. Gate rejections use the default `retain_response=True` so lifted replies stay on disk, unlike fresh-stage gates that pair `gate_violations` with `not-retained` sidecars. Test assertions for receipts land in plan step 2; this step only wires the production path.

## Table of Contents

- [Summary](#summary) — What ships and what stays the same.
- [Why](#why) — The observability gap this closes.
- [Input](#input) — Contracts and symbols this step reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Required behavior and a workable approach.
- [Tests](#tests) — Verification owned here vs step 2.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Docs and in-repo precedents.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this edit.
- [Deferred](#deferred) — Follow-on work explicitly not in this step.

## Why

`roadmap --materialize` and `--refresh-seeds` open a run log, attach `_MaterializationObserver`, and already record `claude_call_start`, `claude_call_end`, and `attempt_failed` when a candidate fails. They do not call `record_model_failure_receipt`, so a rejected reply leaves no redacted byte identity in JSONL and no durable sidecar under `.plan-tool/parse-failures/_roadmap/<slug>/`. Fresh-stage authoring in the same module records receipts for the same three failure kinds (`FAILURE_INVOKE`, `FAILURE_PARSE`, `FAILURE_GATES`). This step closes that gap for seed materialization only, matching the shared receipt contract in `DATA_CONTRACT.md` without changing how failures surface to operators in CLI results or refresh reports.

## Input

- **`record_model_failure_receipt`** (`plan_tool/roadmap.py`) — Takes `run_logger`, `slug`, `phase`, 1-based `attempt`, `reason`, raw `reply`, and optional `retain_response` (default `True`). Writes via `store_model_response_sidecar` then `RunLogWriter.model_failure_receipt`. No-op when `run_logger` is `None`.
- **`_MaterializationObserver`** — Constructed in `_materialize_seed_rows` with `phase=f"seed-materialize:{row.id}"` and the command's `RunLogWriter`. Holds `_run_logger` and `_phase` (module-private; readable from `_materialize_plan_seed` in the same file). Does not expose receipt emission today; `candidate_failed` only emits safe `attempt_failed` fields (no reply text).
- **Loop variable `seed_attempt`** — 1-based counter in `_materialize_plan_seed`'s `for seed_attempt in range(1, max_attempts + 1)`; must match `attempt` on receipts and on `begin_seed_attempt` / `candidate_failed`.
- **Raw `reply`** — Still in scope at all three failure sites after `invoker(prompt)`; pass it unchanged into `record_model_failure_receipt` (empty vs whitespace invoke behavior follows the helper, as in `TestFreshStageModelFailureReceipts`).
- **Pre-loop stack citation exhaustion** — Returns `SEED_MATERIALIZE_OUTCOME_EXHAUSTED` with `failure_kind=FAILURE_GATES` before any model call; plan audit treats a missing receipt there as out of scope.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `plan_tool/roadmap.py` — In `_materialize_plan_seed`, after each existing `materialization_observer.candidate_failed(...)` on the invoke, parse, and gate-rejection branches, call `record_model_failure_receipt` when the observer is present. No changes to `materialize_plan_seed`, `_materialize_seed_rows`, `_MaterializationObserver`, `record_model_failure_receipt`, or success / exhaustion return shapes.

## Implementation

### Outcome when done

- **Three receipt sites only** — Inside the retry loop, after classification and `candidate_failed`, invoke failures, unliftable parse failures, and `validate_draft_seed_content` gate failures each optionally emit one receipt before `continue` or falling through to the post-loop exhausted return.
- **Observer gate** — Receipt and sidecar run only when `materialization_observer is not None`, in the same blocks that already call `candidate_failed`. Direct `materialize_plan_seed` calls without an observer stay identical: no sidecar, no receipt.
- **No new surfaces** — Do not add fields to `_MaterializationObserver`, new reason strings, or `gate_violations` on the materialization path.

### Recommended approach

- **Mirror `_run_stage` ordering, not fresh-stage gate retention** — In `_run_stage`, the pattern is classify failure → safe run-log note (`_note_stage_attempt_failure` / `gate_violations` where applicable) → `record_model_failure_receipt` → retry. Here: classify → `candidate_failed` → `record_model_failure_receipt` → retry. One way to wire each site immediately after the existing `candidate_failed` call:

  - `run_logger`: `materialization_observer._run_logger`
  - `slug`: the `_materialize_plan_seed` `slug` argument
  - `phase`: `materialization_observer._phase` (must stay `seed-materialize:<plan-id>`)
  - `attempt`: `seed_attempt`
  - `reason`: `failure_kind` already set to `FAILURE_INVOKE`, `FAILURE_PARSE`, or `FAILURE_GATES`
  - `reply`: the loop's raw `reply` string from `invoker`

- **Gate path retention** — Do not pass `retain_response=False`. Fresh-stage gate failures use that only because `run_logger.gate_violations` carries violation text; materialization emits no `gate_violations` event, so default retention keeps the lifted reply in a `written` sidecar for later inspection.

- **Rejected: fold receipt into `candidate_failed`** — That method is intentionally limited to redacted attempt facts; sidecar I/O and receipt emission stay at the orchestrator, same as `_run_stage` keeping `_note_stage_attempt_failure` separate from `record_model_failure_receipt`.

### Hard requirements (not optional)

- **Ordering** — Classify failure → emit `candidate_failed` → `record_model_failure_receipt` (sidecar + receipt inside the helper) → `continue` or return exhausted. Do not record a receipt before `candidate_failed`.
- **Unchanged paths** — Pre-loop `stack_violations` early return; successful `atomic_write_text` draft/promoted writes and seed-state update; final `RoadmapSeedMaterializeResult` for applied and exhausted; `_refresh_roadmap_seeds` / CLI handlers (zero diff outside `_materialize_plan_seed`).
- **Run-log redaction** — Do not put raw reply, prompt, exceptions, violation text, or `failure_detail` into JSONL beyond what `record_model_failure_receipt` already emits.
- **Best-effort durability** — Sidecar `OSError` becomes `write-failed` on the receipt; that must not change `RoadmapSeedMaterializeResult`, refresh diffs, or exit codes (same stance as fresh-stage receipt tests).
- **No run log without observer** — Do not open a `RunLogWriter` inside `_materialize_plan_seed` when the caller omitted `materialization_observer`.

### Caller set (zero-diff outside this function)

- `_materialize_seed_rows` already builds `_MaterializationObserver` and passes it through `materialize_and_diff_one_plan` → `_materialize_plan_seed`.
- `plan_tool/cli/roadmap_cmd.py:_cmd_roadmap_materialize_owned` and refresh paths use `_materialize_seed_rows`; no CLI edits in this step.
- `record_model_failure_receipt` and `store_model_response_sidecar` stay shared owners; do not duplicate sidecar logic locally.

## Tests

Step 2 owns receipt assertions in `tests/test_roadmap.py` and `tests/cli/test_roadmap_cmd.py`. This step must not redden the existing materialization suite.

### Tests for this step

- **Regression (existing)** — `tests/test_roadmap.py::TestMaterializePlanSeed` and materialization observer helpers remain green unchanged.
- **Regression (sibling producer)** — `tests/test_roadmap.py::TestFreshStageModelFailureReceipts` stays green and untouched.

**Green-before-done gate for step 1:** `uv run pytest tests/test_roadmap.py::TestMaterializePlanSeed tests/test_roadmap.py::TestFreshStageModelFailureReceipts -q` passes. Receipt-specific cases listed in plan step 2 are not required to land in this step.

## Acceptance criteria

- `rg 'record_model_failure_receipt' plan_tool/roadmap.py` shows new call sites only inside `_materialize_plan_seed` (in addition to existing stage/bounded producers), at least three calls on the invoke, parse, and gate rejection branches.
- Each new call passes `reason` as `FAILURE_INVOKE`, `FAILURE_PARSE`, or `FAILURE_GATES` respectively, `attempt=seed_attempt`, `phase` consistent with `seed-materialize:{plan_id}`, and `slug` equal to the materialize roadmap slug.
- No new call passes `retain_response=False` from `_materialize_plan_seed`.
- With `materialization_observer=None`, behavior of `_materialize_plan_seed` (outcomes, drafts, retry counts) matches pre-change characterization tests; no `model_failure_receipt` events are introduced in tests that omit an observer.
- Pre-loop stack-citation exhaustion still returns without invoking `record_model_failure_receipt`.
- `record_model_failure_receipt`'s function body is byte-identical aside from any unrelated concurrent edits elsewhere in the file (this step must not modify the helper).
- Step 1 pytest gate above passes.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt` and seed-action run-log contract](DATA_CONTRACT.md) — Receipt fields, disposition vocabulary, redaction rules.
- [docs/OPERATIONS.md — seed-action / producer list](docs/OPERATIONS.md) — Where operators look for which commands emit receipts (documentation updates are step 4).
- [BUG_BACKLOG.md — terminal failure receipt gap](BUG_BACKLOG.md) — Source backlog entry this plan closes when fully shipped.
- `plan_tool/roadmap.py` — `_materialize_plan_seed`, `_MaterializationObserver`, `record_model_failure_receipt`, `_run_stage`, `FAILURE_INVOKE` / `FAILURE_PARSE` / `FAILURE_GATES`.
- `tests/test_roadmap.py::TestFreshStageModelFailureReceipts` — Invoke empty/whitespace, parse, gate, and sidecar failure patterns to mirror in step 2.
- `docs/implementation-plans/archive/2-roadmap-model-failure-receipts.md` — Fresh-stage `retain_response=False` + `gate_violations`; explicitly not copied here.

## Applicable guardrails

- **Plan intent** — Receipt is observability only; materialize/refresh results, lifecycle outcomes, and exit codes must stay as they are today.
- **Scope guardrails** — No raw model text in JSONL; no schema, store, or shared reason vocabulary changes; no receipts from producers the plan lists as out of scope.
- **Audit guardrails** — Missing receipts on stack-citation preflight, raised invokers, or other producers are not gaps for this step; no gate or exit-code behavior keyed on receipt presence.
- **Out of scope** — Docs, CLI-only tests, `gate_violations` for materialization, changing fresh-stage gate retention, and opening a run log on observer-less calls.

## Deferred

- Plan step 2 — Full receipt test matrix in `tests/test_roadmap.py` beside `TestFreshStageModelFailureReceipts` and materialization observer helpers.
- Plan step 3 — One `TestMaterializeMode` CLI JSONL test in `tests/cli/test_roadmap_cmd.py`.
- Plan step 4 — `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`, `changelog.d/` producer paragraphs.
- Consolidating `candidate_failed` + receipt into one observer method — rejected to keep sidecar ownership in the orchestrator; reconcile/BACKLOG if ever desired repo-wide.
- `gate_violations` on seed materialization — not required; violation messages already feed retries via `corrections` without a run-log event.
- Other backlog producers (annotate, reconcile, completeness paths) — separate efforts per plan out-of-scope list.
