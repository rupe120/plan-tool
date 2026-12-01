> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Emit a model_failure_receipt in detail's parse-retry loop

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/detail.py` emits one redacted `model_failure_receipt` for every rejected detail response, right beside the existing `parse_failure` row. `_log_parse_failure` returns the `ModelResponseSidecarResult` it already holds instead of only a path. The retry loop in `_author_step_detail` derives `failure_path` from that result and builds the receipt from the same result. The sidecar file name, the `parse_failure` row and its fields (including `raw_bytes`) do not change, so the documented `cat .plan-tool/parse-failures/<slug>/...` examples stay valid. The key decision is to reuse the one sidecar result for both rows, so the receipt adds no second write or digest.

## Table of Contents

- [Summary](#summary) — outcome, files and key decision
- [Table of Contents](#table-of-contents) — this list
- [Why](#why) — what is missing today
- [Input](#input) — the contracts this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — the two files touched
- [Implementation](#implementation) — requirements, approach and gotchas
- [Tests](#tests) — cases and the green gate
- [Acceptance criteria](#acceptance-criteria) — checkable end state
- [References](#references) — contract and sibling producers
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

`_log_parse_failure` already writes the rejected reply through `plan_tool/model_response_sidecar.py:store_model_response_sidecar`, but it throws the result away and returns only a `Path` (or `None`). A failed write therefore leaves a `parse_failure` row with an empty `failure_path` and no record of the response's SHA-256 digest or why it was not kept. Roadmap stages (`plan_tool/roadmap.py`) and `plan-tool run` (`plan_tool/launcher.py:_record_step_failure_receipt`) already emit the receipt, so detail is the odd one out. The sidecar result already carries the digest, byte count and disposition, so the receipt is a small addition.

## Input

- **Sidecar result:** `ModelResponseSidecarResult` has `outcome`, `path`, `digest` and `response_bytes`. `path` is set only for `WRITTEN`. `digest` and `response_bytes` are set whenever a reply exists, even when the write fails.
- **Receipt method:** `plan_tool/run_log.py:RunLogWriter.model_failure_receipt(*, phase, attempt, reason, response_bytes, response_sha256, sidecar_result)`. It raises `ValueError` if bytes exist without a valid digest, or if a written path is outside `repo_root`.
- **Reason spelling:** roadmap uses `FAILURE_PARSE = "parse"` in `plan_tool/roadmap.py`. Use the literal `"parse"` here so the two producers agree. Do not import `roadmap.py` for it, and do not add a shared reason vocabulary.
- **Existing tests:** `tests/test_detail.py::TestGenerateDetailRunLogParseFailure` pins the `parse_failure` row. One case there patches `_log_parse_failure` to return `None`. Read it at HEAD before editing.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/detail.py`:
    - `_log_parse_failure`: return the `ModelResponseSidecarResult`; update its docstring.
    - The parse-retry loop in `_author_step_detail` (the block after the rejected response, before the retry notice): derive `failure_path` from the result, then emit the receipt.
    - The retry notice that prints `logged to {log_path}`: take its path from the result.
  - `tests/test_detail.py`: update the one test that patches `_log_parse_failure`, and add the receipt cases below.

## Implementation

**Hard requirements**

- **Return the result, not a path.** `_log_parse_failure` returns the `ModelResponseSidecarResult` unchanged. The sidecar file name (`<NN>-attempt<K>-<ts>.txt` under `.plan-tool/parse-failures/<plan_slug>/`) and the call arguments stay as they are.
- **Derive `failure_path` from the result.** Use the result's `path` only when `outcome` is `WRITTEN`; otherwise use an empty string. Keep the current repo-relative, posix-separator conversion. A non-written outcome gives `""`, exactly as `None` did.
- **`parse_failure` row is unchanged.** Same fields, same `raw_bytes=len(raw.encode("utf-8"))`, emitted whenever `run_logger` is set, including when the write failed.
- **One receipt per rejected parse.** Call `run_logger.model_failure_receipt` once per rejection, with `phase=phase_name`, the loop's `attempt`, reason `"parse"`, and `response_bytes`, `response_sha256` and `sidecar_result` taken from the result. Emit it only when `run_logger` is set.
- **A rejection a later retry recovers still leaves its receipt.** Emit inside the rejection branch, before the retry decision, never after the loop ends.
- **Outcome is unchanged on any sidecar or receipt problem.** A `WRITE_FAILED` result must not change the retry, the return value or the exit code. Do not wrap the receipt call in a broad `except`; the result is already well-formed, so the method's `ValueError` guards should not fire.
- **No response text in the JSONL.** The receipt carries bytes, digest, disposition and a repo-relative path only.

**Suggested approach**

- One way: assign the result to a local, compute `rel_failure_path` from it inside the existing `if run_logger is not None` block, emit `parse_failure` first (as today), then the receipt.
- The retry notice can build its `logged to` suffix from the same path value.

**Rejected alternatives**

- **A second sidecar write for the receipt:** it doubles the file and splits the digest from the path. The result already exists.
- **Moving the receipt into `_log_parse_failure`:** the helper has no `run_logger`, `phase` or `reason`, and adding them widens a helper that has a single caller.

**Shared locations checked**

- `plan_tool/detail.py` has one `_log_parse_failure` call site (the retry loop); no other caller needs the new return type. Re-run `grep -n "_log_parse_failure" plan_tool/` to confirm.
- Create, candidate run and candidate review have their own parse-failure sites; their receipts belong to the sibling steps of this plan, not here.

## Tests

All in `tests/test_detail.py`, extending `TestGenerateDetailRunLogParseFailure`.

- `test_each_rejected_parse_emits_exactly_one_receipt` — two garbage replies then a good one give two receipts, with attempts 1 and 2 and the loop's phase name.
- `test_receipt_disposition_written_carries_repo_relative_sidecar_path` — a written sidecar gives disposition `written`, a path that exists under `repo_root`, and the correct byte count and SHA-256.
- `test_receipt_disposition_write_failed_has_no_path_but_keeps_identity` — a failing sidecar write gives `write-failed`, no path, and the digest and byte count still set.
- `test_receipt_and_parse_failure_row_agree_on_the_sidecar` — the `parse_failure` row's `failure_path` equals the receipt's `sidecar_path` when written, and is `""` when the write failed.
- `test_receipt_jsonl_never_contains_response_text` — a sentinel reply never appears in the run log.
- `test_sidecar_failure_does_not_change_the_command_outcome` — with the write failing, the retry count and the returned result match the successful-write run.
- `test_retry_that_later_succeeds_still_leaves_its_receipt` — the first reply fails, the second succeeds, and the first reply's receipt is present.
- `test_parse_failure_row_fields_and_sidecar_file_name_are_unchanged` — pins `raw_bytes`, the file-name shape and the dump content, because the documented `cat` examples depend on them.
- Rewrite `test_parse_failure_event_path_empty_when_logging_failed` — patch `_log_parse_failure` to return a `WRITE_FAILED` result (not `None`) and assert the same empty `failure_path` and `raw_bytes`.

### Tests for this step

The cases above are the step's roster. All must be green before the step is finished. Verify the new ones by breaking the code they name (for example, drop the receipt call) and confirming they go red.

## Acceptance criteria

- Every rejected detail parse with a run logger produces one `model_failure_receipt`; with no run logger, none.
- Receipt disposition is `written` or `write-failed` according to the sidecar outcome, and carries the response's byte count and SHA-256 in both cases.
- The `parse_failure` row, the sidecar file name and the dump content are unchanged.
- A failed sidecar write changes neither the retry behavior nor the result.
- The run-log JSONL contains no response text.
- `_log_parse_failure` returns a `ModelResponseSidecarResult`, and `grep -n "_log_parse_failure" plan_tool/` shows no caller that still treats it as a path.
- `uv run pytest tests/test_detail.py -q` passes.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the receipt and disposition contract.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owners.
- `plan_tool/launcher.py:_record_step_failure_receipt` and `plan_tool/roadmap.py` (`FAILURE_PARSE`) — the migrated producers to follow.

## Applicable guardrails

- **Redaction:** the plan's "## Scope guardrails" bar on raw response text in the JSONL binds the receipt call; pass only the result's identity fields.
- **`parse_failure` stability:** the plan's "## Scope guardrails" bar on removing or renaming that event or changing its fields binds this step; only its `failure_path` source changes, not its value.
- **No outcome change:** the plan's "## Scope guardrails" bar on changing outcomes, exit codes or retry behavior binds the sidecar-failure path.
- **No new vocabulary:** the plan's "## Scope guardrails" bar on new reason values or sidecar dispositions means this step reuses the existing `"parse"` spelling.
- **Out of scope producers:** the plan's "## Out of scope" list keeps this step to detail's parse-retry loop.

## Deferred

- Receipts for create, candidate run and candidate review — sibling steps of this plan own them.
- Operator docs (`DATA_CONTRACT.md`, `RUNBOOK.md`, `docs/OPERATIONS.md`) and the `BUG_BACKLOG.md` update — the plan's expected placement assigns these to its docs step.
- A shared failure-reason vocabulary — the plan's "## Out of scope" excludes it.
- A changelog fragment, if the owner wants one for this change — raise it in the PR description.
