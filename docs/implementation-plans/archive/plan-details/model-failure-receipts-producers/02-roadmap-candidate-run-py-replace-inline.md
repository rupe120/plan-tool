> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Move the candidate failure receipt onto the shared sidecar owner

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`record_candidate_failure_diagnostics` in `plan_tool/roadmap_candidate_run.py` stops writing the rejected reply itself. It calls `plan_tool/model_response_sidecar.py:store_model_response_sidecar` instead, and the `response_capture` values move onto the shared four-value vocabulary (`written`, `no-response`, `not-retained`, `write-failed`). `plan_tool/roadmap_candidate_review.py:_finish_log` already calls this helper, so one change migrates candidate proposal and candidate review. The helper keeps its interrupt-safe, best-effort behavior around both the sidecar write and the `parse_failure` row. Tests in `tests/test_roadmap_candidate_run.py` and `tests/test_roadmap_candidate_review.py` move to the new values and pin the path, the two-files case and the interrupt case.

## Table of Contents

- [Summary](#summary) — outcome, files and key decision
- [Table of Contents](#table-of-contents) — this list
- [Why](#why) — what the private write and vocabulary cost today
- [Input](#input) — the sidecar contract this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — the three files touched
- [Implementation](#implementation) — requirements, approach and gotchas
- [Tests](#tests) — changed and new cases
- [Acceptance criteria](#acceptance-criteria) — checkable end state
- [References](#references) — contract and sibling producers to follow
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

The candidate helper builds its own file name, calls `durable_write_bytes` directly, and emits `stored` / `unavailable` / `not-applicable` in `response_capture`. The shared owner and the other producers use `written`, `write-failed`, `no-response` and `not-retained`. A later step in this plan builds the `model_failure_receipt` on the sidecar result (`outcome`, `digest`, `response_bytes`), which the candidate path cannot supply while it holds a private write. Moving it first leaves the candidate path with one vocabulary and one on-disk shape (`.plan-tool/parse-failures/<slug>/<receipt_identity>.txt`).

## Input

- **Sidecar contract:** `store_model_response_sidecar(*, repo_root, producer_slug, receipt_identity, raw_response, retain_response=True)` returns a `ModelResponseSidecarResult` with `outcome`, `path`, `digest` and `response_bytes`. `path` is set only for `WRITTEN`.
- **Failure handling in the leaf:** it catches `OSError` only and returns `WRITE_FAILED`. A `KeyboardInterrupt` raised during the write propagates, so the helper must still guard the call itself.
- **File name:** the leaf writes `<receipt_identity>.txt` with no suffix or timestamp, and requires the producer to make the identity unique per retained reply.
- **Callers:** `record_candidate_failure_diagnostics` is called from `plan_tool/roadmap_candidate_run.py` (two sites, near the proposal failure paths) and `plan_tool/roadmap_candidate_review.py:_finish_log`. `candidate_failure_diagnostic_extras` is also called directly in `_finish_log` as a first, interrupt-guarded default.
- **Verifying it:** read `plan_tool/model_response_sidecar.py` at HEAD; if it disagrees with this list, HEAD wins.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/roadmap_candidate_run.py`:
    - in `record_candidate_failure_diagnostics`, replace the `durable_write_bytes` block and the `stored`/`unavailable` strings with a `store_model_response_sidecar` call and the shared vocabulary
    - in `candidate_failure_diagnostic_extras`, change the defaults to `no-response` (no reply) and `write-failed` (reply present)
    - import `store_model_response_sidecar` and `ModelResponseSidecarOutcome`
    - leave the `durable_write_bytes` import and the two admission-record calls alone
  - `tests/test_roadmap_candidate_run.py`: update the `response_capture` assertions and the two tests that monkeypatch `roadmap_candidate_run.durable_write_bytes`, and add the new cases.
  - `tests/test_roadmap_candidate_review.py`: update the `response_capture` assertions and add the `_finish_log` case.

## Implementation

**Hard requirements**

- **Producer slug is `logger.slug`.** The directory stays `.plan-tool/parse-failures/<slug>/`, so the receipts remain where the existing ones are.
- **Identity includes the logger `run_id`.** Build it from `run_id`, the sanitized phase, the attempt (`attempt or 1`) and a digest prefix, as the current file name does. A later failure, even in the same run with the same phase and attempt, must not replace a file an earlier receipt names. Reuse the module's existing `_digest` for the prefix; the identity is needed before the call.
- **Value mapping.** Take the capture value from the sidecar result: `WRITTEN` gives `written`, `WRITE_FAILED` gives `write-failed`, and a missing reply (no sidecar call) gives `no-response`. Use `ModelResponseSidecarOutcome(...).value` rather than new string literals. The helper never passes `retain_response=False`, so `not-retained` does not occur here.
- **Defaults never overstate.** `candidate_failure_diagnostic_extras` returns `write-failed` for a present reply until a write result is known, so a terminal row can never read `written` for a write that did not complete. It returns `no-response` when there is no reply.
- **`failure_path` stays repo-relative.** Derive it from the result path (`path.relative_to(logger.repo_root).as_posix()`), or `""` on a failed write in the `parse_failure` row and `None` in the terminal extras, as now.
- **Interrupt safety is unchanged.** Wrap the sidecar call in `except BaseException` and fall back to `write-failed` with no path; keep `contextlib.suppress(KeyboardInterrupt)` around `logger.parse_failure`. A second interrupt must still let the caller record its real terminal outcome. When the interrupt hit the call, the digest and byte count come from local values (`raw`, `_digest`), not from a result.
- **Private vocabulary leaves `plan_tool/`.** After this step no string `stored`, `unavailable` or `not-applicable` is used as a `response_capture` value anywhere in `plan_tool/`. Confirm with `rg "response_capture" plan_tool/`.
- **Row fields do not change.** The `parse_failure` row keeps `raw_bytes`, `response_digest` and `response_capture`; only the capture values change.

**Suggested approach**

- One way: compute `raw`, `digest` and the identity first, call the leaf inside a `try/except BaseException`, then build `failure_path` and `response_capture` from the result in one place. Feed the same values to the row and to `extras.update(...)`.
- Rejected alternative: keeping `durable_write_bytes` and only renaming strings. That leaves a private on-disk shape and no `ModelResponseSidecarResult` for the later receipt step.
- Smallest proof: no new module, helper or persisted record. `_finish_log` needs no edit because it only calls the two functions above.

## Tests

### Tests for this step

Every test below must be green before the step is finished. The first group changes existing assertions, the second adds coverage.

**Changed (`tests/test_roadmap_candidate_run.py`)**

- the receipt-written test (`failure["response_capture"] == "stored"`) — now asserts `written`
- `test_candidate_rejection_marks_a_missing_response_receipt_without_masking_the_result` — patch `roadmap_candidate_run.store_model_response_sidecar` (or make the leaf's write raise `OSError`) instead of `durable_write_bytes`; asserts `write-failed` on the `parse_failure` row and the terminal row, `failure_path == ""`, and the digest still present
- `test_a_second_interrupt_during_receipt_capture_does_not_swallow_the_terminal_record` — make the sidecar write raise `KeyboardInterrupt`; asserts the `parse_failure` and terminal rows read `write-failed` and `run_end` still records `response-rejected`
- the case with `terminal["response_capture"] == "unavailable"` and no `parse_failure` row (an interrupt before the helper runs) — now asserts `write-failed`
- the multi-failure assertion (`all(... == "stored" ...)`) — now `written`
- the three `not-applicable` assertions — now `no-response`

**Changed (`tests/test_roadmap_candidate_review.py`)**

- the `stored` assertion on the review `parse_failure` row — now `written`
- the `unavailable` terminal assertion with no `parse_failure` row — now `write-failed`
- the two `not-applicable` terminal assertions — now `no-response`

**Added**

- `test_candidate_failure_sidecar_lands_under_the_shared_leaf_path` (run file) — the file sits at `.plan-tool/parse-failures/<slug>/<run_id>-…txt`, holds the exact reply bytes, and `failure_path` equals its repo-relative path
- `test_two_candidate_failures_leave_two_sidecar_files` (run file) — two failing runs for one slug leave two distinct files, and two rejected attempts inside one run (attempt 1 and attempt 2, same phase) leave two distinct files; the earlier receipt's `failure_path` still names its own, unchanged file (`run_id` separates runs; the attempt and digest prefix separate rejections within a run)
- `test_interrupt_during_sidecar_write_still_records_the_terminal_outcome` (run file) — asserts the helper's interrupt guard end to end, not only the vocabulary
- `test_candidate_extras_default_never_claims_written_before_the_write_result` (run file) — calls `candidate_failure_diagnostic_extras` directly: present reply gives `write-failed`, no reply gives `no-response`
- `test_candidate_review_finish_log_uses_the_shared_sidecar_and_vocabulary` (review file) — drives a rejected review reply through `_finish_log` and asserts the same sidecar path shape and `written` on both rows
- Test names state the invariant, as above, so a later audit can tell the deliberate `write-failed` default from a bug.

## Acceptance criteria

- A rejected candidate reply is stored at `.plan-tool/parse-failures/<slug>/<run_id>-<phase>-attempt<N>-<digest16>.txt` through `store_model_response_sidecar`.
- `response_capture` is one of `written`, `no-response`, `write-failed` on the `parse_failure` row and the terminal `phase_end` row.
- `rg "durable_write_bytes" plan_tool/roadmap_candidate_run.py` matches only the admission-record writes and the import.
- `rg '"stored"|"unavailable"|"not-applicable"' plan_tool/roadmap_candidate_run.py` returns no `response_capture` use.
- Two failures for one slug leave two files; neither replaces the other.
- An interrupt during the sidecar write leaves `run_end` recording the real outcome, and the command's return code does not change.
- The JSONL rows carry no response text, and no `parse_failure` field is added or removed.
- The tests above pass: `uv run pytest tests/test_roadmap_candidate_run.py tests/test_roadmap_candidate_review.py -q`.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the shipped receipt and disposition contract.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owner this step calls.
- `plan_tool/roadmap.py:record_model_failure_receipt` — the migrated producer to follow for result-to-capture mapping.
- `plan_tool/roadmap_candidate_review.py:_finish_log` — the second caller of the migrated helper.

## Applicable guardrails

- **The plan's "## Scope guardrails", raw text out of the run log:** the sidecar file holds the reply; the JSONL rows still carry only digest, size and path.
- **The plan's "## Scope guardrails", `parse_failure` fields:** the one permitted change is the candidate `response_capture` values; no other field or producer changes.
- **The plan's "## Scope guardrails", no outcome change:** a failed or interrupted sidecar write never changes the command's result, exit code or retry behavior.
- **The plan's "## Scope guardrails", no new vocabulary:** the step uses the existing four sidecar outcomes and adds no reason value or fifth disposition.
- **The plan's "## Out of scope":** no reader, retention cleanup or new store for the sidecars.

## Deferred

- Emitting `model_failure_receipt` rows from the candidate paths — later steps in this plan build on the sidecar result this step makes available.
- Admission-record writes in `plan_tool/roadmap_candidate_run.py` (`durable_write_bytes`) — a separate concern; this step leaves them unchanged.
- Sidecar reader, cleanup and retention — the plan's "## Out of scope".
