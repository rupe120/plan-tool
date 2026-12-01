> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Model Failure Receipts Producers
intent: A rejected model response in `create`, `detail`, candidate proposal and candidate
  review leaves the same redacted `model_failure_receipt` that roadmap stages and
  `plan-tool run` already emit, backed by the one shared sidecar owner, so an operator
  reads one record shape for these four producers instead of a different raw-dump
  convention per command.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/model-failure-receipts-producers.md
steps:
- id: 1
  intent: Remove create's private raw-dump so one sidecar owner serves it and the
    receipt can be built on that owner's result.
  files:
  - plan_tool/create.py
  - tests/test_create.py
  complexity: medium
  change_type: refactor
  detail: docs/implementation-plans/plan-details/model-failure-receipts-producers/01-replace-create-py-private-dump-failed.md
  status: done
  description: Replace create.py's private _dump_failed_response with a call to store_model_response_sidecar,
    keeping producer_slug as the plan slug, using a create-owned receipt_identity
    made of phase, iteration, attempt and a microsecond UTC timestamp (the shape detail's
    identity uses), so a later failing run for the same slug never replaces the file
    an earlier receipt names, and keeping the existing parse_failure row and its fields
    unchanged. The three call sites (propose_steps, propose_references, and the helper
    near line 2030) take the written path and disposition from the sidecar result.
    A sidecar write failure stays diagnostic only and never changes the command's
    outcome. The old plain write is retired rather than wrapped; its timestamped name
    already kept runs apart, and the new identity keeps that property. tests/test_create.py::TestDumpFailedResponse
    is rewritten against the shared leaf, one test asserts the file name follows the
    shared <receipt_identity>.txt shape, and one asserts two failing runs for the
    same slug leave two files.
- id: 2
  intent: Retire the candidate helper's private raw-dump and capture vocabulary so
    candidate proposal and candidate review use the one shared sidecar contract.
  files:
  - plan_tool/roadmap_candidate_run.py
  - tests/test_roadmap_candidate_run.py
  - tests/test_roadmap_candidate_review.py
  complexity: medium
  change_type: refactor
  detail: docs/implementation-plans/plan-details/model-failure-receipts-producers/02-roadmap-candidate-run-py-replace-inline.md
  status: done
  description: In roadmap_candidate_run.py, replace the inline durable_write_bytes
    failure write in record_candidate_failure_diagnostics (near line 2142) with store_model_response_sidecar.
    That helper also serves candidate review, whose _finish_log calls it, so one change
    migrates both producers. The helper builds its receipt_identity from the logger
    run_id, the sanitized phase, the attempt and a digest prefix of the reply, as
    today's file name is built, so no two rejected replies, within one run or across
    runs, share a file. The response_capture values map onto the shared four-value
    vocabulary, taken from the sidecar result where one exists - stored becomes written,
    unavailable becomes write-failed - and the terminal row's not-applicable (no reply,
    so no sidecar call) becomes no-response. candidate_failure_diagnostic_extras defaults
    a present reply to write-failed until the write result is known, so the terminal
    row never reads written for a write that did not complete. The helper keeps its
    interrupt-safe best-effort behavior around the sidecar write and the parse_failure
    row, so an interrupt during the write still lets the caller record the real terminal
    outcome. This is the only place plan_tool/ reads or writes the private vocabulary.
    The other durable_write_bytes calls in this module (admission records) are not
    touched. Tests update the stored/unavailable assertions at the parse_failure rows
    (near lines 898, 967, 1003, 3087), pin that the sidecar lands under the shared
    leaf's path, assert two failures leave two files, including two rejected attempts
    inside one run, assert an interrupt during the write still records the terminal
    outcome, and add a candidate-review case through _finish_log showing the same
    sidecar and vocabulary.
- id: 3
  intent: Give create's rejected responses the same receipt roadmap stages and run
    already emit.
  files:
  - plan_tool/create.py
  - tests/test_create.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: create's dump now runs through the shared leaf and yields the sidecar result
      the receipt needs.
  detail: docs/implementation-plans/plan-details/model-failure-receipts-producers/03-emit-model-failure-receipt-wherever.md
  status: done
  description: 'Emit model_failure_receipt wherever create already captures a rejected
    reply, which is three sites: the terminal propose_steps failure, the discarded
    soft-rejection repair in _note_discarded_repair, and propose_references'' repaired
    response. A first-attempt rejection that the repair recovers leaves no dump or
    parse_failure row today and stays uncaptured: this plan adds no new capture. The
    receipt is emitted after the sidecar write and before the return, only when a
    run logger is set and a repo root and slug exist; its disposition is the shared
    leaf''s result (written, or write-failed when the write fails). The existing parse_failure
    row is unchanged: create emits it only when the file was written. propose_references
    emits only where a run_logger already exists (BACKLOG #332 stays separate). No
    raw text goes into the JSONL, no fifth disposition is added, and the reason string
    stays create-owned. Each producer calls run_logger.model_failure_receipt directly.
    No shared helper is extracted, because roadmap.record_model_failure_receipt lives
    in roadmap.py and importing it into create would add a heavy edge; the consolidation
    is not part of this plan. Tests cover: one receipt per captured rejection at each
    of the three sites with the right disposition (written, write-failed), the JSONL
    holding no response text, a write failure leaving the outcome unchanged, a recovered
    first-attempt rejection still emitting nothing, no receipt when the repo root
    or slug is absent, and a mutation that drops the receipt turning a test red.'
- id: 4
  intent: Give detail's rejected responses a receipt that carries response identity
    and capture disposition.
  files:
  - plan_tool/detail.py
  - tests/test_detail.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/model-failure-receipts-producers/04-emit-model-failure-receipt-detail-py.md
  status: done
  description: Emit model_failure_receipt in detail.py's parse-retry loop (near line
    2910). _log_parse_failure keeps its sidecar result private today and returns only
    the written path, so it is changed to return the ModelResponseSidecarResult, and
    the retry loop derives the parse_failure row's failure_path from that result and
    builds the receipt from it. The row is emitted whenever a run logger is set, with
    an empty failure_path when the write fails, exactly as today. The sidecar file
    name and the parse_failure row's fields (including raw_bytes) stay unchanged,
    so the documented cat .plan-tool/parse-failures/<slug>/... examples remain valid.
    Tests in tests/test_detail.py cover one receipt per rejected parse, the disposition
    mapping (written, write-failed), no response text in the JSONL, an unchanged outcome
    on sidecar failure, and a retry that later succeeds still leaving its receipt.
- id: 5
  intent: Give candidate proposal and candidate review the same receipt as the other
    producers.
  files:
  - plan_tool/roadmap_candidate_run.py
  - tests/test_roadmap_candidate_run.py
  - tests/test_roadmap_candidate_review.py
  complexity: low
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: The sidecar result and the written/write-failed vocabulary now come from the
      shared leaf, in the one helper both candidate producers call.
  detail: docs/implementation-plans/plan-details/model-failure-receipts-producers/05-emit-model-failure-receipt-inside.md
  status: done
  description: Emit model_failure_receipt inside record_candidate_failure_diagnostics
    in roadmap_candidate_run.py, from the same sidecar result that feeds parse_failure,
    in the same branch and before the caller retries or returns. Its callers are the
    two candidate proposal terminal paths and roadmap_candidate_review._finish_log,
    so this one emission serves proposal and review, in the question and replacement
    phases alike. The receipt's reason is the helper's outcome argument, a closed
    producer-owned token, never failure_detail (free-form validation prose); its phase
    is the raw phase argument, the same value the parse_failure row carries, while
    the sanitized phase appears only in the file name. The emission keeps the helper's
    interrupt-safe best-effort guard, so a failed or interrupted receipt write never
    prevents the terminal outcome from being recorded. Candidate proposal calls the
    helper after every rejected attempt, so a rejected attempt 1 that attempt 2 recovers
    still leaves its receipt; candidate review reaches the helper only through _finish_log
    on a terminal non-stored outcome, because no review phase retries after a rejection.
    The helper emits the parse_failure row whenever a reply exists, with an empty
    failure_path and response_capture write-failed when the write fails. Tests cover,
    for proposal, one receipt per rejected attempt including a recovered attempt 1,
    and for each review phase, a terminal rejection leaving exactly one receipt from
    the last rejected reply; and for both, the disposition, no response text in the
    JSONL, an unchanged outcome on sidecar failure, an interrupt during the write
    or emission still recording the terminal outcome, and an agreement check between
    the receipt and the parse_failure row on phase, attempt and response identity,
    including the write-failed case (receipt write-failed, row failure_path empty),
    and a check that no failure_detail text appears in the receipt row. A candidate
    failure with no reply keeps today's behavior and emits neither a receipt nor a
    parse_failure row (the helper returns early); a test pins that and the terminal
    row's response_capture reading no-response.
- id: 6
  intent: Make the operator docs and the source backlog entry match what now ships.
  files:
  - DATA_CONTRACT.md
  - RUNBOOK.md
  - docs/OPERATIONS.md
  - BUG_BACKLOG.md
  - BACKLOG.md
  creates:
  - changelog.d/model-failure-receipts-remaining-producers.md
  complexity: low
  change_type: non-code
  depends_on:
  - 3
  - 4
  - 5
  depends_on_notes:
    3: create's receipt and file names are final.
    4: detail's receipt is final.
    5: the candidate helper's receipt and vocabulary, shared by proposal and review,
      are final.
  detail: docs/implementation-plans/plan-details/model-failure-receipts-producers/06-update-operator-facing-docs-records.md
  status: done
  description: 'Update the operator-facing docs and records: DATA_CONTRACT.md § ModelFailureReceipt
    lists the four producers; RUNBOOK.md and docs/OPERATIONS.md describe the new create
    and candidate-run sidecar file names and the receipt alongside the unchanged parse_failure
    pointer; BUG_BACKLOG.md''s ''Model-backed commands do not share one complete terminal
    failure receipt'' entry is narrowed to the producers still not migrated, and BACKLOG.md
    #332 is cross-referenced and left in place. Add a changelog.d fragment for the
    user-visible change. The step does not add a reader command, retention policy,
    or a reason vocabulary. Checks: cited symbols and paths resolve (rg), no past-tense
    rationale is left in present tense, and the entry names only unmigrated producers
    (seed materialization, annotate, reconcile, completeness).'
---
# Model Failure Receipts Producers

## Overview

`ModelFailureReceipt` (`plan_tool/run_log.py`) and `store_model_response_sidecar`
(`plan_tool/model_response_sidecar.py`) are the shared contract. Today only
`plan_tool/roadmap.py` (stage authoring, bounded stage feedback, local feedback
revision) and `plan_tool/launcher.py:_record_step_failure_receipt` emit the
receipt. The four producers named in the Outcome each keep their own diagnostic
evidence instead.

| Producer | What it keeps today |
| --- | --- |
| `create.py` | `_dump_failed_response` writes `.plan-tool/parse-failures/<slug>/<phase>-iter<N>-<ts>.txt` with its own plain write, then logs a `parse_failure` row (phases `propose_steps` and `propose_references`). |
| `detail.py` | `_log_parse_failure` already writes through the shared sidecar leaf, then logs a `parse_failure` row with `raw_bytes`; no receipt, no digest. |
| `roadmap_candidate_run.py` | Writes its own file inline with `durable_write_bytes`, and logs a `parse_failure` row carrying its own `response_capture` values `stored` and `unavailable`. |
| `roadmap_candidate_review.py` | Makes two model calls (question and replacement phases); its terminal `_finish_log` calls the candidate run's `record_candidate_failure_diagnostics`, so it shares that helper's sidecar write and `parse_failure` row, and emits no receipt. |

## Problem statement

Four producers keep raw-reply evidence in three implementations: `create`'s plain
dump, the candidate helper that candidate proposal and candidate review share, and
`detail`'s write through the shared leaf. None emits a receipt. An operator diagnosing
a failed `create` or candidate run cannot rely on the response identity (byte count,
digest) or on whether the raw reply was captured, and the same failure class carries
a different vocabulary per command.

## Architecture

Decisions a later reader must not re-litigate:

- **No new storage.** Every migrated producer writes through
  `store_model_response_sidecar`. `create`'s plain dump and the candidate run's
  inline write are replaced by it, not wrapped. The shared leaf keeps its
  `.plan-tool/parse-failures/<producer_slug>/<receipt_identity>.txt` shape; each
  producer owns its `receipt_identity` and keeps today's `producer_slug` (the plan
  slug), so no new namespace is introduced.
- **The receipt is additive.** `parse_failure` is the operator-facing pointer that
  `RUNBOOK.md` and `docs/OPERATIONS.md` document and `plan-tool runs show` renders
  (`plan_tool/cli/runs.py` lists its `failure_path`). Each migrated producer keeps
  emitting it with the same name and fields it has today, and also emits
  `model_failure_receipt`. Nothing is renamed or removed.
- **The reason stays producer-owned.** The receipt's `reason` is an open string; this
  effort adds no shared reason vocabulary.
- **The sidecar vocabulary is the existing closed four-value contract.**
  `written`, `no-response`, `not-retained` and `write-failed` keep their definitions,
  precedence and consumers from `DATA_CONTRACT.md` § `ModelFailureReceipt`; this
  effort adds no value. The candidate run's `response_capture` maps onto it:
  `stored` becomes `written` and `unavailable` becomes `write-failed`, from the
  sidecar result; the terminal row's `not-applicable` (no reply, so no sidecar call)
  becomes `no-response`, and a present reply defaults to `write-failed` until the write
  result is known. A candidate failure with no reply emits no receipt and no
  `parse_failure` row, as today. In `plan_tool/` only
  `roadmap_candidate_run.py` reads or writes that field, so the mapping retires the
  private vocabulary without a compatibility shim.
- **One identity per failure.** Each producer's `receipt_identity` includes a
  component unique to the failure: a microsecond timestamp for `create` and `detail`,
  and for the candidate helper the run id together with the phase, attempt and a digest
  prefix of the reply, since a run id alone is not unique when one run rejects several
  replies. A later failure for the same slug therefore never replaces the file an
  earlier receipt names; the shared leaf overwrites a file with the same identity.
- **Candidate proposal and candidate review share one helper.**
  `record_candidate_failure_diagnostics` is called by both, so migrating it migrates
  both. It keeps its interrupt-safe best-effort guard around the sidecar write and the
  receipt emission: a failed or interrupted capture never prevents the real terminal
  outcome from being recorded.
- **A receipt covers a rejected reply that is captured today.** `create` captures
  three: the terminal `propose_steps` failure, the discarded soft-rejection repair, and
  `propose_references`' repaired response; a first-attempt rejection that the repair
  recovers is not captured and stays that way. `detail` logs every rejected parse,
  including one a retry later recovers. Candidate proposal calls the candidate helper
  after every rejected attempt, so a recovered attempt 1 is captured; candidate review
  reaches the helper only on a terminal rejection, because no review phase retries
  after one. No producer gains a new capture point.
- **Emission order.** A producer classifies the failure, attempts the sidecar write,
  then emits `parse_failure` (where it does today: `create` only when the file was
  written; `detail` and the candidate helper whenever a reply exists, with an empty
  `failure_path` when the write fails) and the receipt (whenever a run logger is set and a sidecar result exists; `create`
  also needs a repo root and slug, because it builds its identity from them) before it
  retries or returns. `create`'s `propose_references` path emits only where a run logger
  already exists; installing one is #332. A sidecar write failure is diagnostic only and never changes the
  command's real outcome. In the candidate helper a write that raises anything, an
  interrupt included, counts as `write-failed`: the receipt is still emitted from the
  reply's digest and byte count, computed before the write, under the helper's
  best-effort guard, so it agrees with the `parse_failure` row.
- **Order of work.** First move `create`'s dump and the candidate run's inline write
  onto the shared leaf, since both change a path or a vocabulary; then emit the
  receipt from the three emission points (`create`, `detail`, the candidate helper),
  one at a time, so each lands with its own tests.

## Scope guardrails

- Do not put raw response text, prompt text, validation prose, provider
  transcripts, or tool-input summaries in the run-log JSONL.
- Do not remove or rename the `parse_failure` event or change its fields for any
  producer other than the candidate run's `response_capture` values named above.
- Do not add a store, namespace, reader command or cleanup for raw responses.
- Do not change any command's outcome, exit code or retry behavior; a failed or
  skipped sidecar write never replaces the command's real result.
- Do not add a reason value to a shared vocabulary or a fifth sidecar disposition.

## Audit guardrails

- Judge only the four named producers; a missing receipt in seed materialization,
  annotate, reconcile or any other model-backed command is out of scope, not a gap.
- Do not demand a shared reason vocabulary, a sidecar reader, retention cleanup, or a
  gate or exit-code change keyed on a receipt.
- Do not require the checks to judge the quality of a failure reason or of a raw
  response; the receipt is delivered, not verified.

## Expected placement

The receipt event and its builder stay in `plan_tool/run_log.py`; the sidecar write
stays in `plan_tool/model_response_sidecar.py`. Producers own their phases, reasons
and `receipt_identity` values in their own modules. Operator-facing documentation
updates land in `DATA_CONTRACT.md`, `RUNBOOK.md` and `docs/OPERATIONS.md`; the
backlog entry is updated in `BUG_BACKLOG.md`.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the shipped receipt and disposition contract.
- `plan_tool/run_log.py:ModelFailureReceipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owners.
- `plan_tool/roadmap.py:record_model_failure_receipt` and `plan_tool/launcher.py:_record_step_failure_receipt` — the two migrated producers to follow.
- `plan_tool/create.py:_dump_failed_response`, `plan_tool/detail.py:_log_parse_failure`, `plan_tool/roadmap_candidate_run.py:record_candidate_failure_diagnostics` (the inline `durable_write_bytes` failure path) and `plan_tool/roadmap_candidate_review.py:_finish_log`, which calls that helper — the four producers.
- `RUNBOOK.md` § on the `parse_failure` event and `docs/OPERATIONS.md` § run-log events — the operator-facing pointer this effort keeps.
- `docs/history/backlog-decisions.md` — the discarded #217 provenance.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Seed materialization (`roadmap.py:_materialize_plan_seed`), annotate, reconcile,
  completeness and every other model-backed command. Whether they keep reply
  evidence is not verified here; each is its own later slice.
- Installing the `create` run-log sink for developer-doc research (`BACKLOG.md`
  #332); migrating `propose_references` onto the receipt needs that sink's
  `run_logger` only where it already exists.
- Exception classification, CLI return-code policy, terminal status vocabulary,
  template-read normalization, and interrupt lifecycle behavior.
- Retention cleanup, a sidecar reader command, and any change to who can read
  `.plan-tool/parse-failures/`.
- The sidecar-directory collision between a registered plan and a producer slug
  (the MINOR entry "No fixed `producer_slug` prefix can structurally rule out a
  sidecar-directory collision with a `register`-adopted plan").
- A shared failure-reason vocabulary.

## Risks

- **A producer emits the receipt before the sidecar write completes**, so the receipt
  names a path that does not exist. Mitigation: the emission order above, with the
  sidecar result supplying the path and disposition.
- **`parse_failure` and the receipt disagree** about the same failure. Mitigation:
  both derive from the same sidecar result in the same branch, and each producer keeps
  its own row rule (`create` writes the row only for a written file, `detail` and the
  candidate helper always, with an empty path on failure) while the receipt carries
  `write-failed` whenever the write fails.
- **A sidecar file name change breaks an operator's saved command.** The documented
  `cat .plan-tool/parse-failures/<slug>/...` examples name the `detail` file shape,
  which this effort does not change; `create` and candidate-run names do change and
  their docs are updated with them.

## Testing

What proves the Outcome: for each of the four producers, a rejected response produces
exactly one receipt whose sidecar disposition matches what happened (`written` or
`write-failed`); the sidecar body holds the response and the JSONL
holds none of its text; two failures for the same slug leave two files; a write
failure or an interrupt during capture leaves the command's recorded outcome
unchanged; and a recovered attempt (rejected, then accepted on retry) still leaves
its receipt in `detail` and in candidate proposal; candidate review is checked at its
terminal rejections, since no review phase retries after a rejection. `create` is checked at the three
rejections it captures today, `propose_references` only where a run logger exists, and
a first-attempt rejection that `create`'s repair recovers still emits nothing. A
mutation that drops a producer's receipt, or writes through the old private helper,
must turn one of these red.

## Acceptance criteria

- A rejected reply that `create` captures today (the terminal `propose_steps` failure,
  the discarded soft-rejection repair, and `propose_references`), when a run logger,
  repo root and slug are present, every rejected parse `detail` logs, every rejected candidate proposal
  attempt, and every terminal candidate review rejection emits one
  `model_failure_receipt` with the sidecar disposition and, when written, the
  repository-relative path. A candidate failure with no reply emits none.
- A later failure for the same slug never replaces a file an earlier receipt names.
- No raw response text appears in the run-log JSONL for any of the four producers.
- `create` and the candidate run no longer carry a private raw-dump implementation.
- The `parse_failure` event is unchanged for `create` and `detail`, and for the
  candidate run except that it reports `written` or `write-failed`.
- `DATA_CONTRACT.md` lists the four producers; the source backlog entry names only
  the producers still not migrated.

## Deferred

- Seed materialization, annotate, reconcile and the other model-backed commands'
  reply evidence, once a check shows which of them lose it.
- A retention policy for `.plan-tool/parse-failures/`.
