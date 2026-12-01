---
format_version: 1
title: Model Failure Receipts Producers
intent: A rejected model response in `create`, `detail`, candidate proposal and candidate
  review leaves the same redacted `model_failure_receipt` that roadmap stages and
  `plan-tool run` already emit, backed by the one shared sidecar owner, so an operator
  reads one record shape for these four producers instead of a different raw-dump
  convention per command.
status: planning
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
  status: current
  description: Replace create.py's private _dump_failed_response with a call to store_model_response_sidecar,
    keeping producer_slug as the plan slug, using a create-owned receipt_identity
    (phase, iteration, attempt), and keeping the existing parse_failure row and its
    fields unchanged. The three call sites (propose_steps, propose_references, and
    the helper near line 2030) take the written path and disposition from the sidecar
    result. A sidecar write failure stays diagnostic only and never changes the command's
    outcome. The old plain write, which clobbered and overwrote files, is retired
    rather than wrapped. tests/test_create.py::TestDumpFailedResponse is rewritten
    against the shared leaf, and one test asserts the file name now follows the shared
    <receipt_identity>.txt shape.
- id: 2
  intent: Retire the candidate run's private raw-dump and capture vocabulary so it
    uses the one shared sidecar contract.
  files:
  - plan_tool/roadmap_candidate_run.py
  - tests/test_roadmap_candidate_run.py
  complexity: medium
  change_type: refactor
  description: In roadmap_candidate_run.py, replace the inline durable_write_bytes
    failure write (near line 2142) with store_model_response_sidecar, using a candidate-run-owned
    receipt_identity. The parse_failure row's response_capture reports written instead
    of stored and write-failed instead of unavailable, taken from the sidecar result.
    This is the only place plan_tool/ reads or writes that private vocabulary. The
    terminal row also carries response_capture (not-applicable / unavailable) and
    is checked in detail so the two rows do not disagree. The other durable_write_bytes
    calls in this module (admission records) are not touched; they are not raw-response
    dumps. tests/test_roadmap_candidate_run.py assertions on stored/unavailable at
    the parse_failure rows are updated (lines near 898, 967, 1003, 3087), and a case
    pins that the sidecar file lands under the shared leaf's path.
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
  description: 'Emit model_failure_receipt from create''s rejected-response paths
    (propose_steps and propose_references) after the sidecar write and before the
    retry or return, built from the same sidecar result as the parse_failure row.
    propose_references emits only where a run_logger already exists (BACKLOG #332
    stays separate). No raw text goes into the JSONL, no fifth disposition is added,
    and the reason string stays create-owned. Each producer calls run_logger.model_failure_receipt
    directly. No shared helper is extracted, because roadmap.record_model_failure_receipt
    lives in roadmap.py and importing it into create would add a heavy edge; the consolidation
    is not part of this plan. Tests cover: one receipt per rejection with the right
    disposition (written / write-failed / no-response), the JSONL holding no response
    text, a write failure leaving the outcome unchanged, a rejected-then-accepted
    retry still leaving its receipt, and a mutation that drops the receipt turning
    a test red.'
- id: 4
  intent: Give detail's rejected responses a receipt that carries response identity
    and capture disposition.
  files:
  - plan_tool/detail.py
  - tests/test_detail.py
  complexity: low
  change_type: feature
  description: Emit model_failure_receipt in detail.py's parse-retry loop (near line
    2910), reusing the sidecar result _log_parse_failure already obtains from store_model_response_sidecar.
    The parse_failure row, raw_bytes field and the sidecar file name stay unchanged,
    so the documented cat .plan-tool/parse-failures/<slug>/... examples remain valid.
    Tests in tests/test_detail.py cover one receipt per rejected parse, the disposition
    mapping, no response text in the JSONL, an unchanged outcome on sidecar failure,
    and a retry that later succeeds still leaving its receipt.
- id: 5
  intent: Give candidate proposal the same receipt as the other producers.
  files:
  - plan_tool/roadmap_candidate_run.py
  - tests/test_roadmap_candidate_run.py
  complexity: low
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: The sidecar result and the written/write-failed vocabulary now come from the
      shared leaf.
  description: Emit model_failure_receipt from the candidate proposal's rejected-response
    path in roadmap_candidate_run.py, from the same sidecar result that now feeds
    parse_failure, in the same branch and before retry or return. Tests cover one
    receipt per rejection, the disposition, no response text in the JSONL, an unchanged
    outcome on sidecar failure, a recovered retry still leaving its receipt, and an
    agreement check between the receipt and the parse_failure row.
- id: 6
  intent: Give candidate review's rejected replies the first retained evidence and
    the shared receipt.
  files:
  - plan_tool/roadmap_candidate_review.py
  - tests/test_roadmap_candidate_review.py
  complexity: medium
  change_type: feature
  description: 'In roadmap_candidate_review.py, retain the raw reply through store_model_response_sidecar
    for a reply-bearing rejection in both the question and replacement phases (the
    first retention this producer has), and emit model_failure_receipt with a review-owned
    reason and receipt_identity, using the existing logger. A transport failure with
    no reply uses the no-response disposition. The result type (response-rejected
    / failed), detail strings, and retry behavior stay unchanged, and no parse_failure
    row is added because the seed does not ask for one. The structural-edit phase
    is not touched; it is not named in the seed. Tests in tests/test_roadmap_candidate_review.py
    cover both phases: receipt per rejection, sidecar body holds the reply while the
    JSONL holds none of it, write failure leaves the result unchanged, and a recovered
    retry leaves its receipt.'
- id: 7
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
  - 6
  depends_on_notes:
    3: create's receipt and file names are final.
    4: detail's receipt is final.
    5: candidate proposal's receipt and vocabulary are final.
    6: candidate review's retention and receipt are final.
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
| `roadmap_candidate_review.py` | Makes two model calls (question and replacement phases) and returns a `response-rejected` or `failed` result with a detail string; it emits no receipt, no `parse_failure` row and writes no sidecar. |

## Problem statement

Four producers, three raw-dump implementations, one shared owner that three of them
bypass. An operator diagnosing a failed `create` or candidate run cannot rely on the
response identity (byte count, digest) or on whether the raw reply was captured, and
the same failure class carries a different vocabulary per command. Candidate
review keeps no reply evidence at all.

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
  `stored` becomes `written` and `unavailable` becomes `write-failed`. In
  `plan_tool/` only `roadmap_candidate_run.py` reads or writes that field, so the
  mapping retires the private vocabulary without a compatibility shim.
- **Emission order.** A producer classifies the failure, attempts the sidecar write,
  then emits `parse_failure` (where it does today) and the receipt before it retries
  or returns. A sidecar write failure is diagnostic only and never changes the
  command's real outcome.
- **Order of work.** First move `create`'s dump and the candidate run's inline write
  onto the shared leaf, since both change a path or a vocabulary; then emit the
  receipt from each of the four producers, one producer at a time, so each lands
  with its own tests.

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
- `plan_tool/create.py:_dump_failed_response`, `plan_tool/detail.py:_log_parse_failure`, `plan_tool/roadmap_candidate_run.py` (the inline `durable_write_bytes` failure path) and `plan_tool/roadmap_candidate_review.py` — the four producers.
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
  both are written from the same sidecar result in the same branch.
- **A sidecar file name change breaks an operator's saved command.** The documented
  `cat .plan-tool/parse-failures/<slug>/...` examples name the `detail` file shape,
  which this effort does not change; `create` and candidate-run names do change and
  their docs are updated with them.

## Testing

What proves the Outcome: for each of the four producers, a rejected response produces
exactly one receipt whose sidecar disposition matches what happened (`written`,
`write-failed`, `no-response`); the sidecar body holds the response and the JSONL
holds none of its text; a write failure leaves the command's outcome unchanged; and a
recovered attempt (rejected, then accepted on retry) still leaves its receipt. A
mutation that drops a producer's receipt, or writes through the old private helper,
must turn one of these red.

## Acceptance criteria

- A rejected response in each of `create` (both phases), `detail`, candidate
  proposal and candidate review emits one `model_failure_receipt` with the sidecar
  disposition and, when written, the repository-relative path.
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
