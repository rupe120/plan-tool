> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Deterministic receipt coverage for seed materialization

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Add a unit-only test class in `tests/test_roadmap.py` that pins seed-materialization `model_failure_receipt` behavior after step 1 wires emission in `_materialize_plan_seed`. Place it immediately after `TestFreshStageModelFailureReceipts`, reuse `_materialization_observer`, `_materialize`, and `_prepare_seed_materialization`, and leave that fresh-stage class untouched. Cover the same failure shapes as the stage suite (recovered invoke/parse, empty and whitespace invoke, gate rejection with retention, clean success, sidecar write failure, observer-less calls), one full-budget exhaustion path that spends every `seed_attempt` without a successful write, plus one `refresh_roadmap_seeds` path that exercises the real `_materialize_seed_rows` loop with a stub invoker. Every case must keep today's materialize outcomes, draft bytes, and refresh results while asserting redacted receipts and disposition rules from `DATA_CONTRACT.md`.

## Table of Contents

- [Summary](#summary) — What lands in the test file and what stays frozen.
- [Why](#why) — Why tests belong here and not in step 1.
- [Input](#input) — Contracts and fixtures step 1 produces that these tests assume.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Class placement, shared helpers, and case matrix.
- [Tests](#tests) — Named cases and the green gate.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Docs and in-repo precedents.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Work intentionally left to other steps.

## Why

Step 1 adds production receipt emission on the seed-materialize path only; without a focused suite, regressions in redaction, disposition, or the observer gate would stay invisible while existing `TestMaterializePlanSeed` cases still pass on outcomes alone. Fresh-stage receipts are already characterized in `TestFreshStageModelFailureReceipts`; materialization deliberately differs on gate retention (default `retain_response`, no `gate_violations` event). This step locks that contract beside the materialization observer helpers so CLI and docs steps can cite stable test names.

## Input

- **Step 1 outcome** — `_materialize_plan_seed` in `plan_tool/roadmap.py` calls `record_model_failure_receipt` after each `materialization_observer.candidate_failed(...)` on invoke, parse, and gate branches when an observer is present, using `materialization_observer._run_logger`, `slug`, `materialization_observer._phase`, `seed_attempt`, `failure_kind`, and the raw `reply`. Gate branches do not pass `retain_response=False`.
- **`record_model_failure_receipt`** — Shared helper; empty vs whitespace invoke behavior and sidecar layout under `.plan-tool/parse-failures/_roadmap/<slug>/` per `DATA_CONTRACT.md` (`ModelFailureReceipt`).
- **Existing test seams** — `_Env`, `_StubInvoker`, `_prepare_seed_materialization`, `_materialize`, `_materialization_observer`, `_seed_text`, `_stacked`, `_written_draft`, `read_run_events`, imports of `FAILURE_INVOKE` / `FAILURE_PARSE` / `FAILURE_GATES`, and `model_response_sidecar` (already imported at the top of `tests/test_roadmap.py`).
- **Refresh entry** — `refresh_roadmap_seeds` opens a run log and drives `_materialize_seed_rows`, which constructs `_MaterializationObserver` per row with `phase=f"seed-materialize:{row.id}"` and passes it through `materialize_and_diff_one_plan`.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `tests/test_roadmap.py` — Add `TestMaterializeModelFailureReceipts` (and optionally one small receipt-list helper next to `_materialization_observer`). Do not modify `TestFreshStageModelFailureReceipts` or production modules.

## Implementation

### Placement and shape

- **Class** — `TestMaterializeModelFailureReceipts` sits directly under `TestFreshStageModelFailureReceipts`, before the `# Inputs and seams` section. No `@pytest.mark.integration` on the class or its methods.
- **Receipt accessor** — Mirror the fresh-stage pattern: a static `_receipts(events_or_writer)` that filters `event["event"] == "model_failure_receipt"`, reading from `read_run_events(writer.log_path)` when a `RunLogWriter` is used, or from `env.run_log_events()` after `refresh_roadmap_seeds`.
- **Observer wiring** — For direct materialize cases: `_prepare_seed_materialization(env)`, then `writer, observer = _materialization_observer(env)`, then `_materialize(env, invoker, materialization_observer=observer, max_attempts=...)`. Finish with `writer.run_end(...)` if other observer tests in `TestMaterializePlanSeed` do so for the same helper; match whatever keeps `read_run_events` complete without fighting lifecycle tests.

### Case matrix (required behaviors)

Each row must assert **receipt shape** and **unchanged command behavior** (outcome enum, retry count, draft path and stacked bytes, or refresh outcome/changes/failures/report).

| Case | Invoker / setup | Receipt expectations | Behavior must match today |
| --- | --- | --- | --- |
| Recovered invoke | `_StubInvoker((7, rejected), _seed_text())`, `max_attempts=2` | One receipt: `reason=FAILURE_INVOKE`, `attempt=1`, `sidecar_disposition="written"`, byte count and SHA-256 of `rejected`; raw text absent from receipt JSON and full log JSON; `attempt_failed` appears before `model_failure_receipt` for that same `(phase, attempt)` | Same as `test_materialize_ambiguous_preamble_fence_retries` / success path: `SEED_MATERIALIZE_OUTCOME_APPLIED`, draft `== _stacked(env, _seed_text())` |
| Empty invoke | `_StubInvoker("", _seed_text())`, recover on attempt 2 | `no-response`; `response_bytes` and `response_sha256` null; no sidecar file under parse-failures for this attempt | `SEED_MATERIALIZE_OUTCOME_APPLIED` |
| Whitespace-only invoke | `_StubInvoker(" \n\t ", _seed_text())`, recover | `written` with non-zero bytes and digest of exact whitespace string | `SEED_MATERIALIZE_OUTCOME_APPLIED` |
| Recovered parse | `_StubInvoker("not a seed", _seed_text(marker=...))`, `max_attempts=2` | `reason=FAILURE_PARSE`, `written` sidecar | Align with `test_materialization_observer_does_not_change_result_or_retry_behavior`: applied outcome, two calls, correction text in second prompt |
| Gate rejection (recovered) | Invalid draft then good seed (e.g. `test_materialize_retries_when_a_guardrail_heading_is_missing` invoker pattern) | `reason=FAILURE_GATES`, `sidecar_disposition="written"` (not `not-retained`); **no** `gate_violations` events in the log | Same applied outcome and draft as that existing retry test |
| Accepted first reply | `_StubInvoker(_seed_text())`, observer attached | `_receipts` empty | `SEED_MATERIALIZE_OUTCOME_APPLIED`; same draft assertions as `test_materialize_writes_draft_and_sidecar_entry_together_on_success` |
| Sidecar `OSError` | `monkeypatch.setattr(model_response_sidecar, "durable_write_bytes", ...)` raising `OSError`, then recover (parse or invoke failure first) | First receipt `sidecar_disposition="write-failed"`; identity fields still populated when reply had bytes | Outcome and draft unchanged vs an unpatched recover case; mirrors `TestFreshStageModelFailureReceipts::test_fresh_sidecar_write_failure_does_not_block_a_recovered_retry` |
| No observer | `_materialize(env, invoker)` without `materialization_observer` | No `model_failure_receipt` events; no new files under `.plan-tool/parse-failures/_roadmap/<SLUG>/` from receipt writes | Same `RoadmapSeedMaterializeResult` as observer-less tests already in `TestMaterializePlanSeed` |
| Exhausted budget | `_StubInvoker` that rejects every attempt, `max_attempts=3` (or the helper default), observer attached | One receipt per spent `seed_attempt` (attempts 1–3), each with the matching reason and disposition; redaction holds | `SEED_MATERIALIZE_OUTCOME_EXHAUSTED` with the last failure kind; no draft write |
| Refresh via `_materialize_seed_rows` | `_prepare_seed_materialization(env, plans=_plans_artifact_text(plans=(_PLAN_ORDER,)))` so only one row runs; `refresh_roadmap_seeds(..., invoker=_StubInvoker(bad, good), max_stage_attempts=2)` — **do not** monkeypatch `materialize_and_diff_one_plan` | At least one receipt on `phase=f"seed-materialize:{_PLAN_ORDER.id}"` with the same shape as the direct `_materialize` parse-or-invoke recover case; redaction holds on `env.run_log_events()` | `SEED_REFRESH_OUTCOME_APPLIED`, changes/failures/report_path consistent with existing single-plan refresh success cases in `TestRefreshRoadmapSeeds` |

### Design choices

- **Reuse characterization outcomes** — Prefer pairing each receipt test with an existing `TestMaterializePlanSeed` or `TestRefreshRoadmapSeeds` assertion (outcome, `invoker.calls`, draft equality) instead of inventing new expected artifacts. Receipt tests add log/sidecar checks only.
- **Rejected: extend `TestMaterializePlanSeed` in place** — That class is already large; a dedicated receipt class keeps the matrix discoverable next to `TestFreshStageModelFailureReceipts` without touching frozen fresh-stage tests.
- **Rejected: CLI integration for this step** — `tests/cli/test_roadmap_cmd.py` belongs to plan step 3; stay unit-only here.

### Hard requirements

- **`TestFreshStageModelFailureReceipts` is read-only** — No edits to that class; step 2 failure before merge if git diff touches it.
- **No production edits** — Receipt emission is step 1; this step only fails if step 1 is missing when tests run.
- **Redaction** — Assert sensitive reply strings do not appear in `json.dumps(receipt)` or full log JSON where the fresh-stage tests already do.
- **Gate materialization contract** — Assert absence of `gate_violations` on the materialize/refresh path when asserting gate receipts; do not expect `not-retained` for seed gate failures.

## Tests

Green-before-done: all new methods in `TestMaterializeModelFailureReceipts` pass together with unchanged `TestFreshStageModelFailureReceipts` and the existing `TestMaterializePlanSeed` / observer tests (no regressions).

Suggested command:

`uv run pytest tests/test_roadmap.py::TestMaterializeModelFailureReceipts tests/test_roadmap.py::TestFreshStageModelFailureReceipts tests/test_roadmap.py::TestMaterializePlanSeed -q`

### Tests for this step

- `test_recovered_invoke_failure_emits_redacted_receipt_before_successful_materialize` — Invoke failure then good seed; receipt invoke + written sidecar; redaction; `attempt_failed` precedes `model_failure_receipt` for that `(phase, attempt)`; applied outcome and stacked draft unchanged.
- `test_recovered_empty_invoke_failure_records_no_response_without_sidecar` — Empty first reply; `no-response`; null identity fields; recovers to applied.
- `test_recovered_whitespace_invoke_failure_retains_byte_identity` — Whitespace-only first reply; written sidecar with correct bytes/digest.
- `test_recovered_parse_failure_emits_written_receipt_before_successful_materialize` — Unliftable then valid seed; `FAILURE_PARSE` + `written`; two attempts; applied draft matches stacked good seed.
- `test_gate_rejection_emits_retained_receipt_without_gate_violations_event` — Gate failure then fix; `FAILURE_GATES` + `written`; log has no `gate_violations`; same applied behavior as existing guardrail-retry test.
- `test_successful_first_attempt_emits_no_model_failure_receipt` — Observer present, one-shot good seed; receipt list empty.
- `test_sidecar_write_failure_records_write_failed_without_changing_materialize_result` — Patched `durable_write_bytes`; first receipt `write-failed`; still applied after retry.
- `test_materialize_without_observer_emits_no_receipt_or_sidecar` — No observer kwarg; no receipts; no `_roadmap` sidecar files; result matches prior observer-less behavior.
- `test_exhausted_budget_emits_one_receipt_per_spent_seed_attempt` — Observer attached; every attempt rejected; three receipts for attempts 1–3; exhausted outcome unchanged; no draft write.
- `test_refresh_seeds_emits_same_receipt_shape_through_materialize_seed_rows` — Real `refresh_roadmap_seeds` with stub invoker and single-plan accepted artifact; receipt on seed-materialize phase; refresh outcome and change list unchanged from today.

## Acceptance criteria

- `TestMaterializeModelFailureReceipts` exists in `tests/test_roadmap.py` immediately after `TestFreshStageModelFailureReceipts` with at least the ten cases above (names may vary if intent is preserved in the test title/assertions).
- `git diff tests/test_roadmap.py` does not modify `TestFreshStageModelFailureReceipts`.
- No new or moved tests in this class carry `@pytest.mark.integration`.
- With step 1 landed, the pytest command in **Tests** exits 0.
- Gate receipt cases fail if `sidecar_disposition == "not-retained"` or if any `gate_violations` event appears for materialization/refresh under test.
- The recovered-invoke case fails if `model_failure_receipt` appears before `attempt_failed` for the same `(phase, attempt)`.
- Observer-less materialize cases leave no files under `.plan-tool/parse-failures/_roadmap/<slug>/` attributable to receipt writes.
- Refresh case calls `refresh_roadmap_seeds` without replacing `materialize_and_diff_one_plan` or `_materialize_seed_rows` via monkeypatch.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt` and seed-action run-log contract](DATA_CONTRACT.md) — Receipt fields, four dispositions, redaction and empty-vs-whitespace rules.
- [docs/OPERATIONS.md — seed-action / producer list](docs/OPERATIONS.md) — Which commands attach observers and run logs (context for refresh vs direct API).
- `plan_tool/roadmap.py` — `_materialize_plan_seed`, `_materialize_seed_rows`, `_MaterializationObserver`, `record_model_failure_receipt`, `refresh_roadmap_seeds`, `materialize_plan_seed`.
- `tests/test_roadmap.py` — `TestFreshStageModelFailureReceipts`, `_materialization_observer`, `TestMaterializePlanSeed`, `TestRefreshRoadmapSeeds`.
- `docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/01-plan-tool-roadmap-py-materialize-plan.md` — Step 1 emission contract this suite assumes.
- `tests/test_launcher.py` — `durable_write_bytes` monkeypatch precedent for `write-failed` receipts.

## Applicable guardrails

- **Plan intent** — Tests document observability only; they must not require changes to materialize/refresh results, drafts, reports, lifecycle outcomes, or exit codes.
- **Scope guardrails** — Assert no raw reply/prompt/violation text in JSONL beyond what the shared receipt helper already allows; do not add new receipt fields or reason strings in tests.
- **Audit guardrails** — Do not assert receipts for stack-citation preflight, raised invokers, or producers the plan lists as out of scope; do not add gates keyed on receipt presence.
- **Out of scope** — No edits to `tests/cli/test_roadmap_cmd.py`, docs, or fresh-stage/bounded-feedback receipt suites in this step.

## Deferred

- Plan step 3 — CLI JSONL receipt test in `tests/cli/test_roadmap_cmd.py`.
- Plan step 4 — Documentation and changelog updates for the new producer.
- Duplicating every `TestFreshStageModelFailureReceipts` case for materialization (e.g. authored-review rows, source-admission) — not emitted by `_materialize_plan_seed`.
- Consolidating fresh and materialize receipt helpers into a shared module — optional hygiene; not required for this slice.
