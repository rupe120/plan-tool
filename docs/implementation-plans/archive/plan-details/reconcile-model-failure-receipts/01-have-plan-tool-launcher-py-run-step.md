> **Auto-archived**: this plan was swept on 2026-12-03 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Record a failure receipt for the two reconcile modes in `run_step`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A failed, raising, or unusable-reply `detail-reconcile` or `run-reconcile` call with an attached run logger leaves one redacted `model_failure_receipt` and, when there is reply text, a sidecar holding it. `RunResult`, raised exceptions, plan state and `run`-mode behavior stay as they are. The change is in `plan_tool/launcher.py`, with tests in `tests/test_launcher.py`. The key design choice is a small reconcile-only wrapper around the unchanged `_record_step_failure_receipt`, which adds the run-identity skip and the `OSError` catch.

## Table of Contents

- [Why](#why) — what gets lost today
- [Input](#input) — the existing contracts this step relies on
- [Files (creates vs edits)](#files-creates-vs-edits) — what changes
- [Implementation](#implementation) — the three outcomes and the rules that must hold
- [Tests](#tests) — test cases and the green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — observable results
- [References](#references) — code and docs to read
- [Applicable guardrails](#applicable-guardrails) — plan limits that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

`plan_tool/launcher.py:run_step` records a receipt only when the mode is in `MUTATING_MODES`, which holds just `run`. When a reconcile call fails, the run log keeps the return code and byte counts but no reason, digest or reply. An operator cannot tell a non-zero exit from a raised invoker or an unusable reply, or read what the model said.

## Input

- **`plan_tool/model_response_sidecar.py:store_model_response_sidecar`** returns `no-response` for `raw_response=None` and `write-failed` (byte count and digest kept) when the write raises `OSError`. If the file is in place despite the error, it returns `written`.
- **`plan_tool/run_log.py:RunLogWriter.model_failure_receipt`** takes the sidecar result, raises `ValueError` on invalid arguments, and omits `sidecar_path` unless the file was written.
- **`plan_tool/launcher.py:_record_step_failure_receipt`** writes the sidecar and then the receipt, with `phase="claude_call"` and `attempt=1`. It turns an empty reply into `None` and returns early when the logger is missing or has no `repo_root`. It falls back to defaults for a missing `slug` or `run_id`, and it does not catch receipt-write errors.
- **`plan_tool/launcher.py:findings_output_is_valid`** is the only test of whether a reply is usable.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `plan_tool/launcher.py`
  - Add the two reason constants beside `REASON_INVOKE`, and update the comment above them, which says only `run` emits these reasons.
  - Add the reconcile-only wrapper next to `_record_step_failure_receipt`.
  - Add three calls in `run_step`.
- `tests/test_launcher.py`
  - Add a reconcile receipt test class beside `TestRunStepPostFlight`.
  - Add one `run`-mode pin test.

## Implementation

**Shape of the change.** No new store, field or abstraction is needed. One way:

- Name the two modes in one constant, for example `RECONCILE_RECEIPT_MODES = frozenset({"detail-reconcile", "run-reconcile"})`.
- Add a wrapper that does three things:
  - Returns early unless the mode is in that set.
  - Returns early if the logger's `slug` or `run_id` is `None`. The existing helper already handles a missing logger or `repo_root`.
  - Calls `_record_step_failure_receipt` inside `try/except OSError`, printing a `warning:` line to stderr.
- This leaves the shared helper untouched, so `run` cannot change. The sidecar store already handles its own write `OSError`, so the outer catch covers the receipt write.
- Rejected: widening the `mode in MUTATING_MODES` gates. That would change `run`'s error handling or mix reconcile rules into it.

**The three outcomes.**

| Reason | Where in `run_step` | Reply passed in |
| --- | --- | --- |
| `invoker-raised` | the existing `except Exception` branch around `invoker(prompt)`, after its `phase_end`, before the bare `raise` | `""`, which records `no-response` |
| `invoke` (existing `REASON_INVOKE`) | the `if exit_code != 0:` block, before its `return` | `_invoker_stats(invoker).final_text or stdout` |
| `malformed-findings` | the `if mode not in MUTATING_MODES:` block, just before its `return`, only when `findings_output_is_valid(stdout)` is false | `_invoker_stats(invoker).final_text or stdout` |

**Rules that must hold.**

- **Judge validity on `stdout`, not on `final_text`.** `stdout` is what `RunResult` carries and the save path parses. `final_text` only chooses which text the sidecar keeps, so the two can differ.
- **Keep the mode check on `malformed-findings`.** The non-mutating return also serves `check`, `security` and the other review modes.
- **Order:** pick the reason, write the sidecar, write the receipt, then return or re-raise. The existing helper already orders the two writes.
- **Re-raise the same exception object.** A bare `raise` after the wrapper call does this, and a receipt-write `OSError` must not replace it.
- **Catch only `OSError`.** The receipt builder's `ValueError`s are invariant failures and must propagate.
- **`BaseException`s such as `KeyboardInterrupt` record nothing**, because the branch is `except Exception`.
- **rc 127 and the synthesized `_IS_ERROR_RC` need no special case.** Both reach the non-zero block.
- **`dry_run` records nothing**, because no model call happens.
- **`run` stays as it is:** the `MUTATING_MODES` gate, every existing receipt call, and receipt-write errors propagating.
- **Nothing is destructive.** The sidecar store only creates uniquely named files.

## Tests

All tests go in `tests/test_launcher.py`, use stubbed invokers, and run once for each of `detail-reconcile` and `run-reconcile` unless noted. A real `RunLogWriter` with `read_run_events` is enough to record events, as the `run` receipt tests do. Each case that calls `run_step` with a logger also compares its `RunResult` with the same call made without one. The raised-invoker case compares the exception instead.

- `test_reconcile_nonzero_exit_records_invoke_with_reply_in_sidecar_not_jsonl` — one receipt with `claude_call` / attempt 1, correct byte count and digest, `written` sidecar under `.plan-tool/parse-failures/_run/<slug>/` holding the reply; the reply marker is not in the JSONL. Parametrize over rc 3, rc 127 and an `is_error` envelope.
- `test_reconcile_sidecar_keeps_final_text_over_verbose_stdout` — the sidecar holds `final_text` for both `invoke` and `malformed-findings`.
- `test_reconcile_raised_invoker_records_no_response_and_reraises_same_exception` — `invoker-raised`, `no-response`, no sidecar file, and the caught exception `is` the one raised.
- `test_reconcile_exit_zero_without_usable_findings_records_malformed_findings` — covers no heading and a bullet with no severity.
- `test_reconcile_validity_is_judged_on_returned_stdout_not_final_text` — a valid `stdout` with an invalid `final_text` records nothing; the reverse records `malformed-findings`.
- `test_reconcile_usable_findings_block_records_no_receipt` — a severity bullet and `_(none)_` each leave no receipt and no sidecar.
- `test_reconcile_empty_reply_is_no_response_without_sidecar_file` — rc non-zero with empty output, and rc 0 with empty output (`malformed-findings`); both record `no-response` and write no sidecar file.
- `test_reconcile_sidecar_write_error_records_write_failed_keeping_identity` — force `plan_tool.model_response_sidecar.durable_write_bytes` to raise `OSError`; byte count and digest stay, `sidecar_path` is absent.
- `test_reconcile_sidecar_is_on_disk_before_receipt_is_written` — a spy on `model_failure_receipt` sees the file already present with the reply.
- `test_reconcile_receipt_write_oserror_warns_and_keeps_real_result` — the same `RunResult` comes back and stderr has the warning. In the raised-invoker case, the original exception still reaches the caller.
- `test_reconcile_receipt_value_error_is_not_swallowed` — a `ValueError` from the receipt builder propagates.
- `test_reconcile_without_logger_or_run_identity_writes_nothing` — covers no logger, `slug=None` and `run_id=None`: no sidecar and no receipt. A small delegating stub logger is one way to hide an identity field.
- `test_non_reconcile_review_mode_records_no_receipt` — `check` with a non-zero exit, an unusable reply and a raised invoker records nothing. Not parametrized over the reconcile modes.
- `test_run_mode_exit_zero_without_findings_block_records_no_malformed_receipt` — a successful `run` step leaves no receipt. `run` only.

### Tests for this step

- The cases above are the full set this step adds.
- Removing any of the three emission calls must turn a test red. So must writing the receipt ahead of the sidecar.
- The existing `run` receipt tests stay unchanged.
- All new and existing tests must be green before the step is finished (`uv run pytest tests/ -q -n auto`).

## Acceptance criteria

- In each reconcile mode, a non-zero exit emits exactly one `invoke` receipt.
- A raised invoker emits exactly one `invoker-raised` receipt with `no-response`, and the caller receives the same exception.
- An exit-0 reply that fails `findings_output_is_valid(stdout)` emits exactly one `malformed-findings` receipt.
- A usable findings block emits no receipt.
- `sidecar_path` appears only when the disposition is `written`, and no reply text appears in the JSONL.
- `RunResult` is the same with and without a logger, including when the sidecar or receipt write raises `OSError`.
- A missing logger, `repo_root`, `slug` or `run_id` produces no sidecar and no receipt in reconcile modes.
- `check` and other non-reconcile review modes emit nothing.
- `MUTATING_MODES` is still `frozenset({"run"})`, the existing `run` receipt tests pass unchanged, and an exit-0 `run` call never records `malformed-findings`.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — field and disposition contract.
- `plan_tool/launcher.py` — `run_step`, `_record_step_failure_receipt`, `findings_output_is_valid`.
- `plan_tool/review.py:check_plan_audit` (`_record_rejection`) — precedent for the run-identity skip and the `OSError`-only catch.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — sidecar outcomes.

## Applicable guardrails

- **The plan's "## Scope guardrails", log redaction:** the new calls pass only a reason token and the sidecar-derived identity to the run log. The stderr warning is not a run-log field.
- **The plan's "## Scope guardrails", unchanged outcomes:** this step only adds diagnostics. It must not touch any verdict, return value or exit code.
- **The plan's "## Scope guardrails", `run` behavior:** no edit to `run`'s receipt path.
- **The plan's "## Scope guardrails", no new contract surface:** the two new reason strings are producer-owned. Add no field, disposition, namespace or shared vocabulary.
- **The plan's "## Audit guardrails":** use the existing findings predicate as it is, and add no gate keyed on a receipt.
- **The plan's "## Out of scope":** add emission only inside `run_step` for the two reconcile modes.

## Deferred

- End-to-end CLI cases for both reconcile directions — step 2.
- `DATA_CONTRACT.md`, operator docs, `BUG_BACKLOG.md` and the changelog fragment — step 3.
- The model calls and producers listed in the plan's "## Out of scope" — later slices.
