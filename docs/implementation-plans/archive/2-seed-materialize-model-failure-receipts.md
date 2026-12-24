> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Seed Materialize Model Failure Receipts
intent: Every `roadmap --materialize` and `--refresh-seeds` model call that rejects
  a reply leaves one redacted `model_failure_receipt` in that command's run log, backed
  by the shared sidecar owner. The command's result, refresh report, lifecycle outcomes
  and exit code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/seed-materialize-model-failure-receipts.md
steps:
- id: 1
  intent: Let `--materialize` and `--refresh-seeds` leave the same redacted failure
    receipt as other roadmap producers when a candidate reply is rejected.
  files:
  - plan_tool/roadmap.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/01-plan-tool-roadmap-py-materialize-plan.md
  status: done
  description: 'In `plan_tool/roadmap.py:_materialize_plan_seed`, after each existing
    `candidate_failed` on the invoke, parse, and gate-rejection paths (and only when
    `materialization_observer` is attached), call the unchanged `record_model_failure_receipt`
    with the observer''s run logger, roadmap `slug`, phase `seed-materialize:<plan-id>`,
    and the loop''s 1-based `seed_attempt`. Map reasons with the existing `FAILURE_INVOKE`,
    `FAILURE_PARSE`, and `FAILURE_GATES` constants and pass the raw `reply`; use default
    `retain_response=True` on gate rejections so lifted replies stay in a `written`
    sidecar because materialization emits no `gate_violations` event (do not copy
    fresh-stage `retain_response=False`). Keep ordering: classify failure, emit `candidate_failed`,
    write sidecar and receipt, then retry or return. Leave the pre-loop stack-citation
    exhaustion path, successful `atomic_write_text` draft/promoted writes, refresh
    reports, results, and exit codes unchanged. With no observer, still emit no sidecar
    and no receipt.'
- id: 2
  intent: Lock the seed-materialization receipt behavior and the no-change guarantee
    for command results and run-log redaction.
  files:
  - tests/test_roadmap.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Provides `record_model_failure_receipt` calls on the three rejection paths
      for the suite to observe.
  detail: docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/02-deterministic-receipt-coverage-tests.md
  status: done
  description: 'Add deterministic receipt coverage in `tests/test_roadmap.py` beside
    `TestFreshStageModelFailureReceipts` and the existing materialization observer
    helpers (no `@pytest.mark.integration`): recovered invoke (retained reply, redacted
    JSONL), empty invoke (`no-response`, no sidecar file), whitespace-only invoke
    (retained bytes), recovered parse (`written` sidecar), gate rejection (`gates`
    with `written` sidecar and still no `gate_violations` event), accepted first reply
    (no receipt), sidecar `OSError` via monkeypatched `model_response_sidecar.durable_write_bytes`
    (`write-failed`, retry and result unchanged), call with no observer (no receipt
    or sidecar), one exhausted-budget case that spends every `seed_attempt` without
    a successful write, and one `refresh_roadmap_seeds` case through the real `_materialize_seed_rows`
    path with a stub invoker proving the same receipt shape. Assert materialize outcomes,
    drafts, and refresh reports stay identical to today; keep `TestFreshStageModelFailureReceipts`
    green and unchanged.'
- id: 3
  intent: Show the public `--materialize` entry point actually records receipts, not
    only the orchestrator helpers tested in isolation.
  files:
  - tests/cli/test_roadmap_cmd.py
  complexity: low
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Receipt emission must exist before the CLI-driven JSONL assertion can pass.
  detail: docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/03-one-cli-wiring-test-tests-cli-test.md
  status: done
  description: Add one CLI wiring test in `tests/cli/test_roadmap_cmd.py` under `TestMaterializeMode`
    that drives `cmd_roadmap` for `--materialize` with a stub invoker on the real
    `materialize_and_diff_one_plan` / `_materialize_plan_seed` path (not a replaced
    no-op materialize), then reads the command's JSONL and asserts a `model_failure_receipt`
    for a recovered rejection with phase `seed-materialize:<plan-id>` and no rejected
    reply text in the log.
- id: 4
  intent: Make the new producer discoverable in the same places as earlier receipt
    slices and record that this backlog slice shipped.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/seed-materialize-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: Docs must describe the behavior that actually shipped.
    2: Backlog closure assumes the receipt tests pass.
  detail: docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/04-document-seed-materialization-producer.md
  status: done
  description: 'Document the seed-materialization producer in `DATA_CONTRACT.md` (the
    `ModelFailureReceipt` section and the roadmap seed-action redaction passage: phase
    `seed-materialize:<plan-id>`, reasons `invoke`/`parse`/`gates`, 1-based `seed_attempt`,
    sidecar under `.plan-tool/parse-failures/_roadmap/<roadmap-slug>/`, gate replies
    retained, receipt only when a run logger is attached), `docs/OPERATIONS.md` (extend
    the `model_failure_receipt` producer list and the seed-action passage to match),
    and `RUNBOOK.md` (how to read receipts and sidecars for materialize/refresh).
    Add `changelog.d/seed-materialize-model-failure-receipts.md`. Update `BUG_BACKLOG.md`
    entry "Model-backed commands do not share one complete terminal failure receipt":
    dated shipped-slice line for seed materialization; narrow `Files`, `Symptom`,
    and `Remaining slices` to annotate, the open reconcile calls, and uncovered completeness
    paths; update the `Route` readiness sentence so it no longer counts seed materialization
    among remaining producers; leave `Remaining follow-ups`, `Not this effort`, `Approach`,
    and `Seed` intact.'
---
# Seed Materialize Model Failure Receipts

## Overview

Seed materialization owns its reply in `roadmap.py:_materialize_plan_seed` (`roadmap.py:3605`). The retry loop spends at most `MAX_STAGE_ATTEMPTS` (`roadmap.py:223`, value 3) candidate attempts. A non-zero exit or a reply whose `strip()` is empty is `FAILURE_INVOKE` (`roadmap.py:3700`). A reply `_lift_artifact_text` cannot lift is `FAILURE_PARSE` (`roadmap.py:3720`). A lifted candidate that `validate_draft_seed_content` rejects is `FAILURE_GATES` (`roadmap.py:3748`). Each of those three paths records `attempt_failed` through `_MaterializationObserver.candidate_failed` when an observer is attached, then retries. Exhaustion returns `SEED_MATERIALIZE_OUTCOME_EXHAUSTED` with the last failure kind.

`roadmap --materialize` (`cli/roadmap_cmd.py:_cmd_roadmap_materialize_owned`) and `--refresh-seeds` (`roadmap.py:_refresh_roadmap_seeds`) both open a run logger and call `_materialize_seed_rows` (`roadmap.py:4006`). That helper starts one `seed-materialize:<plan-id>` phase per row and attaches `_MaterializationObserver`, which already writes `claude_call_start`, `claude_call_end` and `attempt_failed`. `_materialize_plan_seed` receives the observer and does not call `record_model_failure_receipt` (`roadmap.py:1562`). Fresh and bounded stage authoring already emit that receipt for the same three failure kinds.

A stack-section citation failure before the retry loop (`roadmap.py:3668`) spends no model call and emits no receipt. A direct `materialize_plan_seed` call with no observer has no run logger.

Today the run log keeps the failure kind, return code, violation count and whether a reply was present. It does not keep a reason-bearing receipt, a response digest, or a sidecar disposition. The refresh report keeps violation messages and a reply head for invoke and parse exhaustion; it is not a substitute for the shared receipt.

## Problem statement

An operator whose seed row recovers or exhausts cannot tell from the run log which rejected reply produced the failure, or open that reply when one was retained. Roadmap stages, `create`, `detail`, candidate runs, `completeness-audit --iterate` and step-scoped reconcile already answer both questions with the shared receipt.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason set. A failed diagnostic write never changes the command's real outcome. Run-log JSONL never holds raw reply text. Sidecar disposition is always explicit, from the closed four-value contract. A failed call with no output is `no-response` and writes no sidecar. Whitespace is a real rejected response. The receipt is delivered, not verified.

- **Reuse the roadmap receipt helper unchanged.** Emission calls `roadmap.py:record_model_failure_receipt`, which already writes the sidecar through `model_response_sidecar.store_model_response_sidecar` and then `RunLogWriter.model_failure_receipt`. Sidecar directory stays `_roadmap/<roadmap-slug>`. Receipt identity stays `{run_id}-{phase}-attempt{attempt}`. Phase is the existing `seed-materialize:<plan-id>`. Attempt is the existing 1-based `seed_attempt`. No new helper, field, disposition, namespace or shared reason vocabulary.
- **Captured outcomes.** The set is closed and uses the materializer's existing failure kinds as `reason`.

  | `reason` | When | Response handed to the helper |
  | --- | --- | --- |
  | `invoke` | non-zero exit, or a reply whose `strip()` is empty | the reply as returned |
  | `parse` | exit 0, non-empty after strip, and `_lift_artifact_text` returns `None` | the reply as returned |
  | `gates` | a lifted candidate that `validate_draft_seed_content` rejects | the reply as returned, retained |

  An accepted candidate emits no receipt. A recovered attempt still emits its receipt before the later accepted write. Invoke and parse retain the reply, matching fresh-stage authoring. Gate rejection retains the reply because this producer emits no `gate_violations` event; `_MaterializationObserver.candidate_failed` records `violation_count` only, and the refresh report is outside the run-log contract. Fresh-stage gates stay `not-retained` because they already emit `gate_violations`. An empty reply records `no-response`. A whitespace-only reply is `invoke` and is retained.
- **Emit only where a run logger is attached.** `--materialize` and `--refresh-seeds` attach one. A `materialize_plan_seed` call with no observer writes neither a sidecar nor a receipt.
- **Ordering and best-effort.** The materializer classifies the rejection, emits `candidate_failed`, writes the sidecar, emits the receipt, and only then retries or returns. That matches `_run_stage`, which notes `attempt_failed` before `record_model_failure_receipt`. A sidecar `OSError` becomes `write-failed`. Receipt emission reuses `record_model_failure_receipt` unchanged, including that helper's current run-log write behavior. Neither a sidecar failure nor a receipt write changes `RoadmapSeedMaterializeResult`, the refresh report, lifecycle outcomes or the exit code.
- **JSONL stays redacted.** The seed-action log still holds no reply, reply head, validation prose or `failure_detail`. The sidecar is the local evidence path when the disposition is `written`.

## Scope guardrails

- Do not put raw reply, prompt, exception, validation or `failure_detail` text in the run-log JSONL.
- Do not change any materialize or refresh result, draft write, seed-state write, refresh report, lifecycle outcome or exit code. A failed sidecar write never replaces the command's real result.
- Do not change fresh-stage, bounded-feedback or local-revision receipts.
- Do not add a store, namespace, sidecar disposition, shared reason vocabulary or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add `gate_violations` or retain-policy changes for stage gates.

## Audit guardrails

- Judge only seed materialization replies owned by `_materialize_plan_seed` on the `--materialize` and `--refresh-seeds` paths. A missing receipt at any producer named in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt. The receipt is delivered, not verified.
- Do not ask for an assessment of a reply's quality beyond the existing invoke, parse and `validate_draft_seed_content` predicates.
- Do not treat the pre-loop stack-citation refusal as a missing receipt.

## Expected placement

Emission lives in `plan_tool/roadmap.py` at `_materialize_plan_seed`, through the existing `record_model_failure_receipt`. The sidecar write stays in `plan_tool/model_response_sidecar.py` and the event in `plan_tool/run_log.py`. Tests go in `tests/test_roadmap.py` (`TestMaterializePlanSeed` and the materialization observer helpers) and `tests/cli/test_roadmap_cmd.py` (`TestMaterializeMode`). Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete terminal failure receipt (not promoted to Jira). The resulting plan updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt` and the seed-action run-log contract: the receipt, disposition and redaction rules.
- `docs/OPERATIONS.md` seed-action passage and `model_failure_receipt` producer list.
- `plan_tool/roadmap.py`: `_materialize_plan_seed`, `_materialize_seed_rows`, `_MaterializationObserver`, `record_model_failure_receipt`, `_run_stage` receipt emission, `FAILURE_INVOKE`, `FAILURE_PARSE`, `FAILURE_GATES`.
- `plan_tool/cli/roadmap_cmd.py:_cmd_roadmap_materialize_owned` and `plan_tool/roadmap.py:_refresh_roadmap_seeds`: the two command owners that already open the run logger.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar`: the shared sidecar owner.
- `tests/test_roadmap.py:TestFreshStageModelFailureReceipts`: the stage receipt pattern this slice follows, including empty and whitespace invoke replies.
- `docs/implementation-plans/plan-seeds/archive/reconcile-model-failure-receipts.replaced.md`: the previous slice's settled decisions.
- `docs/implementation-plans/archive/2-roadmap-model-failure-receipts.md`: the stage retain-on-gates rule this slice deliberately does not copy, because materialization emits no `gate_violations`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other remaining producers: annotate, the open reconcile calls listed on the source entry, and the uncovered completeness paths. Each is its own later plan.
- Adding `gate_violations` to seed materialization, or changing fresh-stage `not-retained` gate receipts.
- The pre-loop stack-citation refusal, which spends no model call.
- Catching a raised invoker. `_materialize_plan_seed` does not catch it today, and fresh-stage authoring does not emit `invoker-raised`.
- Opening a run log on a direct `materialize_plan_seed` call that has none.
- `--apply`, `--accept-seed` and `--view`.
- The entry's `Not this effort` list: exception classification, CLI return-code policy, terminal status vocabulary, template-read normalization and interrupt lifecycle behavior.
- BACKLOG #332, sidecar retention or cleanup, a sidecar reader, and documenting the earlier roadmap-stage receipt producers beyond the one new producer paragraph this slice adds.

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result exists can name a missing file. The ordering above guards this.
- **A gate reply is dropped.** Copying the stage `not-retained` rule would hide the rejected seed, because this producer has no `gate_violations` event. The retain decision above guards this.
- **JSONL starts holding replies.** The observer already strips reply-derived text. The receipt helper never writes reply text. A test that searches the JSONL for the rejected reply guards this.
- **A direct call without a logger starts writing files.** Emission stays behind an attached run logger.

## Testing

Deterministic tests with a stubbed invoker and no live model call, on a materialize path that has a run logger:

- A recovered invoke failure yields `invoke` with the correct byte count and digest and a `written` sidecar holding the reply; the JSONL holds no reply text, and `attempt_failed` appears before `model_failure_receipt` for that same `(phase, attempt)`.
- A recovered empty invoke failure yields `no-response` and no sidecar file.
- A recovered whitespace-only invoke failure retains the whitespace bytes.
- A recovered parse failure yields `parse` with a `written` sidecar.
- A recovered gate rejection yields `gates` with a `written` sidecar holding the reply, and still emits no `gate_violations` event.
- A full-budget exhaustion with an observer yields one receipt per spent `seed_attempt`, and the exhausted materialize or refresh outcome stays unchanged.
- An accepted first reply yields no receipt.
- A forced sidecar `OSError` yields `write-failed` with byte count and digest kept, and the retry still proceeds.
- No observer means no sidecar and no receipt.
- `--refresh-seeds` emits the same receipt for a rejected row.

In every case the materialize result, written draft, refresh report and command exit code match a run without receipts, and the existing fresh-stage receipt tests stay green unchanged. Dropping the emission, moving it ahead of `candidate_failed` or the sidecar write, or skipping the final exhausted attempt turns a test red.

Bare-plan audit retains this producer, its three reasons, the retain-on-gates decision and the logger fence, and defers fixture matrices to detail. The detail-grounded audit may require the named tests and the docs producer entries.

## Acceptance criteria

- Each captured rejection on `--materialize` and `--refresh-seeds` emits exactly one receipt with the reason from the table, and a `sidecar_path` only when the disposition is `written`.
- Gate rejections retain the reply. Invoke and parse retain a non-empty reply. An empty reply is `no-response`.
- Materialize result, draft write, refresh report, lifecycle outcome and exit code do not change, including when the sidecar write fails.
- The run-log JSONL holds no rejected reply text.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the seed-materialization producer with its phase, reasons, attempt and sidecar path; a `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds a dated shipped-slice line for seed materialization, narrows the `Files`, `Symptom` and `Remaining slices` lines to annotate, the open reconcile calls and the uncovered completeness paths, updates the `Route` readiness sentence so it no longer counts seed materialization among remaining producers, and keeps the `Remaining follow-ups`, `Not this effort`, `Approach` and `Seed` lines. It removes the entry only when nothing remains.

## Deferred

- Annotate, the open reconcile calls and the uncovered completeness paths, each its own later plan.
- Receipts for a direct `materialize_plan_seed` call, once that caller attaches a run logger.
