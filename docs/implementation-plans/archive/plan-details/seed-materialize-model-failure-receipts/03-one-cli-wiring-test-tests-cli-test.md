> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — CLI wiring test for materialize `model_failure_receipt`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Add one integration-style case under `TestMaterializeMode` in `tests/cli/test_roadmap_cmd.py` that calls `cmd_roadmap` with `--materialize`, forwards a stub `invoker`, and leaves `plan_tool.roadmap.materialize_and_diff_one_plan` and `_materialize_plan_seed` on the real code path. The test reads the command-owned JSONL under `.plan-tool/runs/my-roadmap/` via the class’s existing `_lifecycle_events` helper and asserts a single redacted `model_failure_receipt` for a recovered first-attempt rejection at phase `seed-materialize:plan-a`, with no raw rejected reply text anywhere in the serialized log. Step 1 must land receipt emission in `_materialize_plan_seed` first; this step only closes the public CLI seam that step 2’s orchestrator-focused suite does not cover.

## Table of Contents

- [Summary](#summary) — What the test proves and what it does not change.
- [Why](#why) — Gap between stubbed materialize CLI tests and unit receipt coverage.
- [Input](#input) — Upstream behavior and fixtures this test assumes.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Shape of the test and constraints.
- [Tests](#tests) — Named case and green gate.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Contracts and precedents.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this edit.
- [Deferred](#deferred) — Work intentionally left out.

## Why

`TestMaterializeMode` today proves dispatch, lifecycle JSONL, and kwarg forwarding by replacing `plan_tool.roadmap.materialize_and_diff_one_plan` with a local fake almost everywhere. That pattern cannot show that `_cmd_roadmap_materialize_owned` → `_materialize_seed_rows` → `materialize_and_diff_one_plan` → `_materialize_plan_seed` actually emits `model_failure_receipt` on the run log the CLI opens. Step 2 pins the same receipt contract on the orchestrator helpers in `tests/test_roadmap.py`; without one CLI case, a regression could break only the wired path while isolated tests stay green. The module header already treats a small set of real-orchestrator exceptions as deliberate; this test is another exception with the same rationale as `TestFirstRunOverTheRealOrchestrator`.

## Input

- **Step 1 outcome** — `_materialize_plan_seed` in `plan_tool/roadmap.py` calls `record_model_failure_receipt` after each `materialization_observer.candidate_failed(...)` on invoke, parse, and gate branches when an observer is present, using `materialization_observer._phase` (for example `seed-materialize:plan-a`), 1-based `seed_attempt`, `failure_kind`, and the raw `reply`. Until step 1 ships, the new test is expected to fail on missing receipts.
- **Step 2 outcome (advisory)** — `TestMaterializeModelFailureReceipts` in `tests/test_roadmap.py` (when present) documents invoke/parse/gate shapes at the orchestrator layer; this step does not duplicate that matrix.
- **`cmd_roadmap` invoker seam** — `plan_tool/cli/roadmap_cmd.py:cmd_roadmap` accepts optional `invoker=` and `_cmd_roadmap_materialize_owned` passes it into `_materialize_seed_rows` only when supplied (`extra = {"invoker": invoker} if invoker is not None`).
- **`TestMaterializeMode` helpers** — `_lifecycle_events`, `_assert_snapshot_removed`, `_write_apply_fixtures`, `_classifications`, `_draft_seed_text`, `MODULE` / `ROADMAP_MODULE`, and `_init_receipt_worktree` (git boundary for repo-relative sidecar paths and `spawn_cwd_from_repo_root` on `materialize_and_diff_one_plan`).
- **`ModelFailureReceipt` fields** — `DATA_CONTRACT.md` (`event`, `phase`, `attempt`, `reason`, redacted byte identity, `sidecar_disposition`; no raw response text in JSONL).

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `tests/cli/test_roadmap_cmd.py` — Add one test method on `TestMaterializeMode`, optionally a small receipt-filter helper next to `_lifecycle_events`, and a short note in the module’s “deliberate exceptions” paragraph that this case is the eleventh (count-only; no behavior change elsewhere).

## Implementation

### What the test must prove

- **Entry point** — `cmd_roadmap(_ns(tmp_path, materialize="plan-a", from_existing=None), invoker=...)` returns `0` after a recovered materialization (first model attempt rejected, second succeeds).
- **Real materialize path** — Do **not** `monkeypatch` `plan_tool.roadmap.materialize_and_diff_one_plan`, `_materialize_plan_seed`, or `_materialize_seed_rows`. Patching those would be the same class of no-op stub the step rules out.
- **Receipt in command JSONL** — After the call, `_lifecycle_events(tmp_path)` must include exactly one `model_failure_receipt` for the failed attempt, with `phase == "seed-materialize:plan-a"` (plan id from `_write_apply_fixtures` / `_materialize_artifact`), `attempt == 1`, and `reason` matching the invoke path (for example `FAILURE_INVOKE` from `plan_tool.roadmap`, already imported in this test module).
- **Redaction** — Choose a distinctive rejected reply string (for example a unique marker substring). Assert that marker is **not** a substring of `json.dumps(events)` for the full lifecycle list, matching the pattern in `TestFreshStageModelFailureReceipts.test_recovered_fresh_invoke_failure_emits_a_redacted_receipt_before_the_successful_write` in `tests/test_roadmap.py`.
- **Unchanged command semantics** — Do not assert on refresh report prose beyond what existing materialize tests already require; stubbing `plan_tool.cli.roadmap_cmd.write_seed_refresh_report` to a no-op is fine when siblings do the same, as long as materialization and logging stay real.

### Recommended fixture and stub shape

- **Git + on-disk roadmap** — Call `_init_receipt_worktree(tmp_path)` then `_write_apply_fixtures(tmp_path)` so `load_accepted_roadmap_artifacts` inside `_materialize_plan_seed` reads real accepted upstream artifacts and `plan_tool.roadmap.seed` template loading can run.
- **Narrow classification only** — Monkeypatch `plan_tool.cli.roadmap_cmd.classify_draft_seeds` (via `f"{MODULE}.classify_draft_seeds"`) to return `_classifications(**{"plan-a": "missing", "plan-b": "current"})` so only `plan-a` is materialized, while **`load_accepted_plans_artifact` stays live** on disk content from `_write_apply_fixtures`. Rejected alternative: stubbing `load_accepted_plans_artifact` while still calling real `_materialize_plan_seed` — that function reloads the accepted artifact stack from disk anyway, so artifact stubbing alone does not shorten setup and can drift from production reads.
- **Sequential invoker** — One way: a tiny callable class or closure that pops `(rc, reply)` pairs — first `(7, "<marker-bearing rejected text>")`, second `(0, "<conforming draft seed text>")`. Use the same conforming seed body shape as `_draft_seed_text` in this file (or the retargeted citation style `_cite_accepted` already uses in `_write_apply_fixtures`) so `validate_draft_seed_content` passes on the success attempt; `tests/test_roadmap.py:_seed_text` / `_stacked` are the reference if the second reply needs stack injection tweaks.
- **Guard other modes** — Keep the `run_roadmap` / `apply_roadmap_seeds` `boom` monkeypatches used in `test_materialize_runs_no_stages_or_apply` if you want parity with sibling cases; materialize mode must not dispatch them.

### Helper optionalities

- **`_receipts_from_events`** — A one-line filter on `_lifecycle_events` output keeps assertions readable and mirrors `TestFreshStageModelFailureReceipts._receipts`; not required if inlined.

### Hard requirements (not free to vary)

- **Phase string** — Must match `_materialize_seed_rows`’s `phase = f"seed-materialize:{row.id}"` for the materialized row, not a hand-rolled variant.
- **Log scope** — Assertions read the **command** run log (`_lifecycle_events`), not a separately opened logger or a direct `materialize_plan_seed` call without CLI lifecycle.
- **No raw reply in JSONL** — Full-event JSON scan, not only the receipt object, so leakage via `attempt_failed` or other events is caught.
- **Depends on step 1** — No local test-only receipt emission; the production path must record the event.

## Tests

### Tests for this step

- `test_materialize_recovered_invoke_emits_model_failure_receipt_in_command_jsonl` — Drives `cmd_roadmap` `--materialize` for one recoverable plan with a stub `invoker` on the real `materialize_and_diff_one_plan` / `_materialize_plan_seed` path; asserts exit `0`, one `model_failure_receipt` with `phase` `seed-materialize:plan-a` and invoke-class `reason` on attempt `1`, and absence of the rejected reply marker in `json.dumps` of all lifecycle events.

**Green-before-done gate:** `uv run pytest tests/cli/test_roadmap_cmd.py::TestMaterializeMode::test_materialize_recovered_invoke_emits_model_failure_receipt_in_command_jsonl -q` must pass after step 1 is on the branch; run `uv run pytest tests/cli/test_roadmap_cmd.py::TestMaterializeMode -q` before marking the step finished.

## Acceptance criteria

- `tests/cli/test_roadmap_cmd.py` contains exactly one new test method under `TestMaterializeMode` matching the name and behavior above.
- `rg 'materialize_and_diff_one_plan' tests/cli/test_roadmap_cmd.py` shows the new test does **not** assign a fake `materialize` function for that case (no `monkeypatch.setattr(..., materialize_and_diff_one_plan, ...)` in that test).
- The new test calls `cmd_roadmap(..., invoker=...)` with `materialize="plan-a"` (or equivalent `_ns` override) and reads `.plan-tool/runs/my-roadmap/*.jsonl` through `_lifecycle_events`.
- Parsed events include one `model_failure_receipt` with `phase` `seed-materialize:plan-a`, `attempt` `1`, and `reason` equal to `FAILURE_INVOKE` when the stub uses a non-zero exit / empty-usable reply on the first attempt.
- The chosen rejected reply marker does not appear in `json.dumps` of the full event list from `_lifecycle_events`.
- No production files under `plan_tool/` change in this step.
- `uv run pytest tests/cli/test_roadmap_cmd.py::TestMaterializeMode -q` exits 0.

## References

- `DATA_CONTRACT.md` — `ModelFailureReceipt` redaction and field rules for assertions on `model_failure_receipt` events.
- `plan_tool/cli/roadmap_cmd.py` — `_cmd_roadmap_materialize`, `_cmd_roadmap_materialize_owned`, and `_roadmap_command_lifecycle` run-log ownership for `--materialize`.
- `plan_tool/roadmap.py` — `_materialize_seed_rows`, `materialize_and_diff_one_plan`, `_materialize_plan_seed`, `_MaterializationObserver`, `record_model_failure_receipt`, `FAILURE_INVOKE`.
- `tests/test_roadmap.py` — `TestFreshStageModelFailureReceipts` (recovered invoke receipt + full-log redaction pattern); step 2’s `TestMaterializeModelFailureReceipts` when landed (orchestrator-level seed receipts).
- `docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/01-plan-tool-roadmap-py-materialize-plan.md` — step 1 production wiring this test depends on.

## Applicable guardrails

- **Plan intent (observability only)** — This step adds a test; it must not change materialize results, drafts, refresh reports, lifecycle outcomes, or exit codes beyond what a recovered success already returns today.
- **Step intent (public entry)** — Coverage stays on `cmd_roadmap` + `--materialize`; do not add a parallel `--refresh-seeds` CLI receipt test here.
- **Scope guardrails (no secrets in JSONL)** — The test’s redaction assertion encodes the plan rule that raw reply text must not appear in run-log JSONL.
- **Audit guardrails** — Do not add gates, exit-code policy, or receipt-required enforcement; only document receipt presence through pytest.
- **Out of scope** — No edits to `plan_tool/roadmap.py`, no docs/backlog steps, no completeness or annotate producers.

## Deferred

- `--refresh-seeds` CLI receipt wiring test — same plan family but a different command owner (`_cmd_roadmap_refresh_seeds`); keep one command per step unless the plan is widened.
- Duplicating step 2’s invoke/parse/gate/empty-whitespace matrix in `tests/cli/test_roadmap_cmd.py` — orchestrator suite owns exhaustive receipt shapes; this step stays one happy-path CLI seam.
- Refactoring other `TestMaterializeMode` cases to stop stubbing `materialize_and_diff_one_plan` — unrelated churn; only the new test uses the real path.
