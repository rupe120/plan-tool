> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Emit the model failure receipt from the candidate failure helper

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`record_candidate_failure_diagnostics` in `plan_tool/roadmap_candidate_run.py` emits one redacted `model_failure_receipt` for each rejected reply it handles. It builds the receipt from the same sidecar result that already feeds the `parse_failure` row, in the same branch, before the caller retries or returns. Its three callers all pick this up through the one emission: the two candidate proposal paths (per-attempt and terminal) and `plan_tool/roadmap_candidate_review.py:_finish_log` (question and replacement phases). The emission sits inside the helper's existing interrupt-safe best-effort guard, so a failed or interrupted receipt write never blocks the terminal record. The key decision is no new capture and no new helper: one `run_log` call beside the existing `parse_failure` call.

## Table of Contents

- [Summary](#summary) — outcome, files and key decision
- [Table of Contents](#table-of-contents) — this list
- [Why](#why) — what is missing today
- [Input](#input) — what step 2 hands this step
- [Files (creates vs edits)](#files-creates-vs-edits) — the three files touched
- [Implementation](#implementation) — requirements, approach and gotchas
- [Tests](#tests) — cases and the green gate
- [Acceptance criteria](#acceptance-criteria) — checkable end state
- [References](#references) — contract and sibling producers
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

Roadmap stages (`plan_tool/roadmap.py:record_model_failure_receipt`) and `plan-tool run` already leave a receipt with the byte count, SHA-256 digest and sidecar disposition. Candidate proposal and review leave only a `parse_failure` row, and only when a reply exists. A rejected attempt 1 that attempt 2 recovers leaves a `parse_failure` row but no receipt, so an operator reading the run log sees a different record shape here than for the other producers. After step 2 the helper holds the sidecar result (`outcome`, `digest`, `response_bytes`), so the receipt is a small addition.

## Input

- **Step 2 output:** `record_candidate_failure_diagnostics` calls `plan_tool/model_response_sidecar.py:store_model_response_sidecar` and keeps the `ModelResponseSidecarResult`. It uses the shared four-value `response_capture` vocabulary (`written`, `no-response`, `not-retained`, `write-failed`). Read the landed helper at HEAD for local names and the `receipt_identity` it builds; HEAD wins over this file. At the time of writing, the repo still shows the older inline `durable_write_bytes` form, because step 2 has not landed.
- **Receipt method:** `plan_tool/run_log.py:RunLogWriter.model_failure_receipt(*, phase, attempt, reason, response_bytes, response_sha256, sidecar_result)`. It raises `ValueError` when bytes exist without a valid digest, or when a written path is outside `repo_root`.
- **Helper parameters:** `logger`, `phase`, `attempt`, `outcome`, `call_count`, `failure_detail`, `response_text`. Its return value is the `extras` dict for `phase_end`.
- **Callers:** two sites in `plan_tool/roadmap_candidate_run.py` (the per-attempt call after a rejected delta or refused materialization, where attempt 2 returns `response-rejected`; and the terminal call, guarded by `terminal_response_recorded` so one reply is not recorded twice) and `plan_tool/roadmap_candidate_review.py:_finish_log` (terminal non-stored outcome only).
- **Limit:** nothing here checks the quality of a reason or a response.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/roadmap_candidate_run.py`: in `record_candidate_failure_diagnostics`, emit the receipt from the sidecar result, inside the existing guard.
  - `tests/test_roadmap_candidate_run.py`: add the proposal cases and the shared agreement and interrupt cases below.
  - `tests/test_roadmap_candidate_review.py`: add the question-phase and replacement-phase cases below.
- `plan_tool/roadmap_candidate_review.py` is not edited. `_finish_log` already calls the helper, so it picks up the emission unchanged.

## Implementation

**Hard requirements**

- **Same branch, same result.** Emit the receipt in the branch where a reply exists, from the sidecar result already in hand. Do not write a second sidecar file and do not recompute the digest. One way: call `logger.model_failure_receipt(...)` right after the sidecar call and before the `parse_failure` call.
- **Order.** The receipt is written before the caller retries or returns, so it is a synchronous call inside the helper, not a deferred one.
- **Guard.** The receipt call must sit inside the helper's interrupt-safe best-effort guard (the same `contextlib.suppress(KeyboardInterrupt)` pattern the `parse_failure` call uses, plus a broad `Exception` guard so a `ValueError` from the receipt builder cannot escape). A failed or interrupted receipt write must not stop the `parse_failure` row, the returned `extras`, or the caller's `phase_end` and `run_end`. Keep the receipt and the `parse_failure` call in separate guards, so a failure in one does not skip the other.
- **Redacted fields only.** Pass the digest and byte count from the sidecar result. Pass no response text and no `failure_detail` into the receipt. `failure_detail` is validation prose, and the JSONL must not carry it.
- **A write that raises is `write-failed`.** The helper computes the reply's digest and byte count before the write. If the write raises anything, `KeyboardInterrupt` included, the receipt is still emitted with disposition `write-failed` from that digest and byte count, under the same guard, so it agrees with the `parse_failure` row (`response_capture` `write-failed`, empty `failure_path`).
- **`phase` is the raw argument.** Pass the helper's `phase` argument to the receipt unchanged, the same value the `parse_failure` row carries. The sanitized phase used in step 2's `receipt_identity` appears only in the file name.
- **`reason` is a closed literal, not prose.** Use the helper's `outcome` argument (`response-rejected`, `failed`, `interrupted`) as the receipt `reason`. Do not add a reason value to a shared vocabulary.
- **`attempt`.** Use `attempt or 1`, the same value the `parse_failure` row carries, so the two records agree.
- **Agreement with `parse_failure`.** The receipt's `sidecar_disposition` must equal the row's `response_capture`, and the receipt's `sidecar_path` must equal the row's `failure_path` (empty string on the row maps to `None` on the receipt). This includes the write-failed case: receipt `write-failed`, row `failure_path` empty.
- **No reply, no emission.** When `response_text is None` the helper returns early, as today. It emits neither a receipt nor a `parse_failure` row, and the terminal row's `response_capture` reads `no-response`. Do not move the receipt above that early return.
- **No change to outcomes, exit codes or retries.** A sidecar failure, a receipt failure or an interrupt never replaces the candidate's real result.

**Coverage of the callers (nothing to wire)**

- **Proposal:** the helper is called after every rejected attempt, so a rejected attempt 1 that attempt 2 recovers still leaves one receipt. Attempt 2 rejected leaves a second receipt, and the terminal call must not add a third (the `terminal_response_recorded` flag already prevents a repeat `parse_failure` row, so it prevents a repeat receipt too).
- **Review:** `_finish_log` reaches the helper only on a terminal non-stored outcome, because no review phase retries after a rejection. A terminal rejection therefore leaves exactly one receipt, from the last rejected reply, in either phase (question or replacement). `response_accepted=True` passes `response_text=None`, so it emits nothing.

**Rejected alternative:** a shared receipt helper used by create, detail and candidate. It would pull unrelated modules into this step's set of files. Each producer calls `run_log` directly, as the sibling steps do.

## Tests

### Tests for this step

All of these must be green before the step is finished. They cover only behavior this step changes. Use the existing recording or real `RunLogWriter` fixtures in these files and read events with `read_run_events`.

`tests/test_roadmap_candidate_run.py`:

- `test_proposal_rejected_attempt_one_recovered_by_attempt_two_still_leaves_one_receipt` — attempt 1 rejected, attempt 2 stored: exactly one receipt (attempt 1), with the stored outcome unchanged.
- `test_proposal_two_rejected_attempts_leave_one_receipt_each_and_terminal_adds_none` — attempts 1 and 2 both rejected: two receipts (attempts 1 and 2), not three, and the result is `response-rejected`.
- `test_candidate_receipt_has_disposition_and_digest_but_no_response_text_in_jsonl` — receipt carries `sidecar_disposition`, `response_bytes` and `response_sha256`; the raw reply and the `failure_detail` text appear nowhere in the run-log JSONL.
- `test_candidate_receipt_agrees_with_parse_failure_row` — receipt `sidecar_disposition` equals row `response_capture`, and receipt `sidecar_path` equals row `failure_path`, for a written sidecar.
- `test_candidate_receipt_write_failed_matches_row_with_empty_failure_path` — sidecar write fails: receipt `write-failed` and row `response_capture` `write-failed` with `failure_path` empty; the digest is still present.
- `test_sidecar_failure_does_not_change_the_candidate_outcome` — a failing sidecar write leaves the proposal result the same as the success case.
- `test_interrupt_during_sidecar_write_still_records_terminal_outcome` — `KeyboardInterrupt` raised in the write: `phase_end` and `run_end` are still recorded, and the receipt and the `parse_failure` row both read `write-failed` with the same digest and byte count.
- `test_interrupt_during_receipt_emission_still_records_parse_failure_and_terminal_outcome` — `KeyboardInterrupt` raised by `model_failure_receipt` (patch it, using the file's `_raise_interrupt_for_run_log_events` helper where it fits): the `parse_failure` row and terminal rows are still written.
- `test_candidate_failure_with_no_reply_emits_no_receipt_and_no_parse_failure_row` — `response_text=None`: neither event appears, and the terminal row's `response_capture` is `no-response`. This pins the early return, so moving the receipt above it turns the test red.

`tests/test_roadmap_candidate_review.py`:

- `test_receipt_agrees_with_the_parse_failure_row_on_phase_attempt_and_response_identity_and_carries_no_failure_detail` — for a proposal rejection the receipt's `phase`, `attempt`, byte count and digest equal the row's, and the receipt row contains no `failure_detail` text.
- `test_review_question_terminal_rejection_leaves_exactly_one_receipt_from_last_reply` — a terminal question-phase rejection leaves one receipt whose digest matches the last rejected reply.
- `test_review_replacement_terminal_rejection_leaves_exactly_one_receipt_from_last_reply` — the same for the replacement phase.
- `test_review_receipt_agrees_with_parse_failure_row_including_write_failed` — agreement check for both a written and a write-failed sidecar.
- `test_review_receipt_has_no_response_text_in_jsonl` — the JSONL has no reply text and no failure prose.
- `test_review_sidecar_failure_and_interrupt_keep_the_terminal_outcome` — a sidecar failure or an interrupt during the write or the emission leaves the result and the `phase_end`/`run_end` rows intact.
- `test_review_with_no_reply_emits_neither_receipt_nor_parse_failure_row` — no reply: neither event, `response_capture` reads `no-response`.

**Mutation check (do this before finishing):** move the receipt call above the early return, and drop the receipt guard; the no-reply and interrupt cases must each go red.

## Acceptance criteria

- A rejected candidate proposal attempt with a reply leaves exactly one `model_failure_receipt` per rejected attempt, including an attempt 1 that attempt 2 recovers.
- A terminal candidate review rejection leaves exactly one receipt in each of the question and replacement phases, taken from the last rejected reply.
- Each receipt's `sidecar_disposition` equals the matching `parse_failure` row's `response_capture`, and its `sidecar_path` equals the row's `failure_path`; a write failure gives `write-failed` and an empty row `failure_path`.
- The run-log JSONL contains no reply text and no `failure_detail` text.
- A candidate failure with no reply emits no receipt and no `parse_failure` row, and the terminal row's `response_capture` is `no-response`.
- A failed sidecar write, a failing receipt, or a `KeyboardInterrupt` in either leaves the command's outcome and its `phase_end`/`run_end` rows unchanged.
- `rg "model_failure_receipt" plan_tool/roadmap_candidate_review.py` returns nothing (review is served by the helper alone).
- The new tests in `tests/test_roadmap_candidate_run.py` and `tests/test_roadmap_candidate_review.py` pass, and the `parse_failure` fields are unchanged apart from step 2's `response_capture` values.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the receipt and disposition contract.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owners this step calls.
- `plan_tool/roadmap.py:record_model_failure_receipt` — the producer to follow for argument shape (digest and bytes from the sidecar result).
- Step 2's detail file (`docs/implementation-plans/plan-details/model-failure-receipts-producers/02-roadmap-candidate-run-py-replace-inline.md`) — the sidecar migration this step builds on.

## Applicable guardrails

- **The plan's "Scope guardrails", no raw text in the run log:** the receipt gets digest, byte count and disposition only. This step must not pass `response_text` or `failure_detail` into it.
- **The plan's "Scope guardrails", `parse_failure` unchanged:** this step adds no field to the `parse_failure` row and does not rename it. Step 2 owns the `response_capture` values.
- **The plan's "Scope guardrails", no outcome change:** a failed or skipped sidecar or receipt write must never replace the candidate's real result, exit code or retry behavior.
- **The plan's "Scope guardrails", no new reason vocabulary or disposition:** the receipt `reason` reuses the existing `outcome` string.
- **The plan's "Out of scope":** no reader command, store or cleanup; no other model-backed command is touched.

## Deferred

- Receipts for other roadmap-candidate failures that have no reply (for example transport failure) — no response identity exists, and the plan names only rejected replies; the helper's early return stays.
- A shared receipt helper across create, detail and candidate — separate shared work; each producer calls `run_log` directly.
- Operator-facing docs (`DATA_CONTRACT.md`, `RUNBOOK.md`, `docs/OPERATIONS.md`) and the `BUG_BACKLOG.md` update — owned by the plan's documentation step.
