> **Replaced**: this file has been superseded by `docs/implementation-plans/2-model-failure-receipts-producers.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for the remaining producers

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the later producer migrations its "Later migration
slices" bullet names. The first slice (roadmap stages and `run`) has shipped. The
resulting plan updates that entry when this slice ships: it narrows the entry to
the producers still not migrated and removes it only when none remain. It also
reconciles `BACKLOG.md` #332 (the create-side `propose_references` run-log sink,
which stays its own entry) and the discarded #217 (`docs/history/backlog-decisions.md`)
instead of adding raw-response storage of its own.

## Outcome

A rejected model response in `create`, `detail`, candidate proposal and candidate
review leaves the same redacted `model_failure_receipt` that roadmap stages and
`plan-tool run` already emit, backed by the one shared sidecar owner, so an
operator reads one record shape for these four producers instead of a different
raw-dump convention per command.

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

## In scope

- The four producers' rejected-response paths: `create` (`propose_steps`,
  `propose_references`), `detail` (the parse-retry loop), candidate proposal, and
  candidate review (both phases).
- Replacing `create`'s `_dump_failed_response` and the candidate run's inline write
  with the shared sidecar leaf.
- For candidate review, the first raw-response retention it has, by the same shared
  leaf, for a reply-bearing rejection.
- Updating `DATA_CONTRACT.md` § `ModelFailureReceipt` to list these producers, the
  run-log docs that describe sidecar paths, and the source backlog entry.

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

## Allowed behavior changes

- Each migrated producer emits a `model_failure_receipt` row for a rejected response.
- `create`'s and the candidate run's sidecar files take the shared leaf's
  `<receipt_identity>.txt` naming under the same `.plan-tool/parse-failures/<slug>/`
  directory.
- The candidate run's `parse_failure` row reports `written` or `write-failed` where
  it reported `stored` or `unavailable`.
- Candidate review writes a sidecar for a reply-bearing rejection.

No other change to a command's outcome, exit code, retry count or output.

## Allowed reorganization

None beyond replacing the two private raw-dump helpers with calls to the shared leaf.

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

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the shipped receipt and disposition contract.
- `plan_tool/run_log.py:ModelFailureReceipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owners.
- `plan_tool/roadmap.py:record_model_failure_receipt` and `plan_tool/launcher.py:_record_step_failure_receipt` — the two migrated producers to follow.
- `plan_tool/create.py:_dump_failed_response`, `plan_tool/detail.py:_log_parse_failure`, `plan_tool/roadmap_candidate_run.py` (the inline `durable_write_bytes` failure path) and `plan_tool/roadmap_candidate_review.py` — the four producers.
- `RUNBOOK.md` § on the `parse_failure` event and `docs/OPERATIONS.md` § run-log events — the operator-facing pointer this effort keeps.
- `docs/history/backlog-decisions.md` — the discarded #217 provenance.
