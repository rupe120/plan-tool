> **Auto-archived**: this plan was swept on 2026-12-02 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Emit a redacted receipt for each rejected conceptual-audit reply

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Under `completeness-audit --iterate`, every failed or rejected conceptual-audit call leaves one `model_failure_receipt` in the run log, and keeps the rejected reply in a sidecar file when there is one. `plan_tool/review.py:check_plan_audit` owns the reply, so it emits the receipt; `audit_plan_until_stable` hands it the run logger and the pass number. The key design choice is the `attempt` encoding, `2 * (pass_number - 1) + reply`, which names both the pass and the reply even when no sidecar was written. Findings, pass outcomes, coverage counts, the saved report and the exit code stay the same. Tests go in `tests/test_review.py` and `tests/cli/test_completeness_cmd.py`.

## Table of Contents

- [Why](#why) — what an operator cannot see today
- [Input](#input) — the existing contracts this step calls
- [Files (creates vs edits)](#files-creates-vs-edits) — the three files edited
- [Implementation](#implementation) — captured cases, encoding, ordering and failure handling
- [Tests](#tests) — unit cases and one end-to-end case
- [Acceptance criteria](#acceptance-criteria) — checks a reviewer can run
- [References](#references) — in-repo contracts and patterns
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — related work this step leaves alone

## Why

`check_plan_audit` drops a failed or rejected reply. The operator sees a free-text stderr line and a `failed_or_malformed` or `terminal_plan_quota` outcome, but no reason token, byte count, digest or copy of the reply. A raised invoker, a non-zero exit, a quota stop and a missing heading are hard to tell apart afterwards. `create`, `detail` and other producers already record this with the shared receipt.

## Input

- **`model_response_sidecar.store_model_response_sidecar`** takes `repo_root`, `producer_slug`, `receipt_identity` and `raw_response`.
  - `raw_response=None` gives `no-response` and writes nothing.
  - An empty string is written as a zero-byte file.
  - It turns a write `OSError` into `write-failed` and keeps the digest and byte count.
- **`plan_tool/run_log.py:RunLogWriter.model_failure_receipt`** takes `phase`, `attempt`, `reason`, `response_bytes`, `response_sha256` and `sidecar_result`. It can raise `OSError` from the log append and `ValueError` from its invariant checks.
- **`plan_tool/review.py:_plan_audit_invocation_parts`** returns `(exit_code, stdout, failure_kind)`. `failure_kind` is `None` for plain tuple invokers.
- **`audit_plan_until_stable`** already has `run_logger` and the 1-based `passes` counter. It logs `claude_call_start` with `phase="plan_audit"` and `attempt=passes`, and binds the shell sink with the same labels. A resumed sampler restores `passes` from its checkpoint, so numbering continues.
- **`RunLogWriter.slug` and `run_id`** exist on the writer. `cli/completeness_cmd.py` opens it with `_plan_slug(path)` only for `--iterate` without `_suppress_run_log`.
- **`.plan-tool/parse-failures/`** is already in `plan_tool/cli/commit_footprint.py`'s ignored runtime-state patterns.

## Files (creates vs edits)

- **New files:** none. Sidecar files appear at runtime only.
- **Existing files (edits only):**
  - `plan_tool/review.py` — add two keyword arguments to `check_plan_audit`, emit at its rejection points, pass the arguments from `audit_plan_until_stable`, and import `store_model_response_sidecar`.
  - `tests/test_review.py` — add receipt cases.
  - `tests/cli/test_completeness_cmd.py` — add one integration case.

## Implementation

**Signature and wiring**

- Add keyword-only `run_logger=None` and `pass_number: Optional[int] = None` to `check_plan_audit`.
- Pass `run_logger=run_logger` and `pass_number=passes` at the one call in `audit_plan_until_stable`. No CLI file changes.
- Do nothing when `run_logger` is `None`: no sidecar and no receipt.
- Treat a missing `pass_number` as 1. Only direct callers can omit it.
- Read `run_logger.slug`, `run_id` and `repo_root`-related state only on a rejection. Existing logger fakes with conforming replies lack some of these and must keep passing.

**Captured cases (closed set)**

| `reason` | Where in `check_plan_audit` | `raw_response` |
| --- | --- | --- |
| `invoker-raised` | the `except Exception` branch | `None` |
| `plan-quota` | `exit_code != 0` and `failure_kind is ClaudeFailureKind.PLAN_QUOTA` | `stdout or None` |
| `invoke` | any other `exit_code != 0`, including 127 | `stdout or None` |
| `missing-headings` | exit 0 and `missing` is non-empty, on either reply | `stdout`, even when empty |

- A conforming reply emits nothing.
- **Use `stdout or None` only for non-zero exits.** A failed call with no output must not leave an empty file. An empty exit-0 reply is a real zero-byte reply and is kept.
- The `missing-headings` check must run before the `attempt == 2` break, so both replies are captured. A first rejected reply keeps its receipt when the re-prompt recovers.

**Attempt and identity**

- `reply` is the existing loop variable in `for attempt in (1, 2)`.
- **Receipt `attempt` = `2 * (pass_number - 1) + reply`.** Pass 1 gives 1 and 2; pass 2 gives 3 and 4.
- The pass is `(attempt + 1) // 2`, which equals the `attempt` on that pass's `claude_call_*` rows. An odd value is the first reply and an even value is the re-prompted one.
- Rejected: `attempt = pass_number`. Two replies in one pass could then be told apart only by `sidecar_path`, which is missing on `write-failed`.
- `receipt_identity`: one way is `plan-audit-{run_logger.run_id}-pass{pass_number}-reply{reply}`. It must be unique per reply across runs. The `plan-audit-` prefix keeps it apart from `detail` files in the same slug directory.
- `producer_slug=run_logger.slug`, and `phase="plan_audit"`.

**Calls and ordering**

- Call `store_model_response_sidecar`, then `run_logger.model_failure_receipt`, following `plan_tool/create.py:_note_discarded_repair`. Pass `sidecar.response_bytes`, `sidecar.digest` and the result itself.
- The order must be: classify, write the sidecar, emit the receipt, then re-prompt or return.
- Four cases share this sequence. One way: a local closure beside `_log_skip` and `_record_sample`. Do not add a module-level or shared function.
- Do not import `roadmap.record_model_failure_receipt`; it would add a `review` → `roadmap` import.

**Failure handling**

- Wrap the receipt call in `except OSError` only, and warn with `tool(..., stream=out, level="warning")`. The warning in `audit_plan_until_stable`'s `audit_pass_end` block is the model; its `except Exception` is not.
- Let the builder's `ValueError` propagate, as `DATA_CONTRACT.md` § `ModelFailureReceipt` states.
- A sidecar write failure needs no handling here; the sidecar owner reports `write-failed`.
- Leave `recs`, `_AuditSampleEvidence`, the re-prompt count, the existing stderr skip lines and the sampler checkpoint discard unchanged. The warning above is the only new output, and only on a failed log write.
- This step deletes and overwrites nothing.

**Smallest proof**

The change is two keyword arguments and a direct call to two existing owners. It needs no new field, store, reason type or CLI change.

## Tests

### Tests for this step

All cases must be green before the step is finished. Unit cases go in a new class in `tests/test_review.py` (for example `TestPlanAuditFailureReceipts`), reusing `TestCheckPlanAudit._write_plan`. Use a stubbed invoker and a real `RunLogWriter` under `tmp_path`, or a recording fake where a case needs to observe or fail the call.

- `test_both_headingless_replies_each_leave_a_written_receipt` — two `missing-headings` receipts with `attempt` 1 and 2, correct byte counts and digests, `written` sidecars holding each reply, and no reply text in the JSONL.
- `test_empty_exit_zero_reply_is_retained_as_zero_bytes` — reason `missing-headings`, `response_bytes == 0`, disposition `written`.
- `test_raised_invoker_receipt_has_no_response_and_no_exception_text` — `invoker-raised`/`no-response`, and the exception message is absent from the JSONL.
- `test_nonzero_exit_with_output_is_reason_invoke` — `invoke`, and the sidecar holds the output.
- `test_quota_classified_exit_is_reason_plan_quota` — a `_PlanAuditInvocation` carrying `PLAN_QUOTA` gives `plan-quota`.
- `test_empty_failed_exit_writes_no_sidecar_file` — exit 127 with empty output gives `invoke`/`no-response`, and no file exists under `parse-failures/`.
- `test_recovered_pass_keeps_its_one_rejection_receipt` — a rejected then conforming reply gives exactly one receipt.
- `test_conforming_reply_emits_no_receipt_or_sidecar` — nothing is written.
- `test_receipt_attempt_encodes_pass_and_reply` — through `audit_plan_until_stable` with two passes, `attempt` values are 1–4, and `(attempt + 1) // 2` matches the `claude_call_start` attempts.
- `test_first_and_reprompt_receipts_stay_distinct_when_sidecar_write_fails` — with `model_response_sidecar.durable_write_bytes` raising, two `write-failed` receipts keep bytes and digest and differ in `attempt`.
- `test_receipt_is_emitted_after_sidecar_and_before_reprompt` — inside the fake's `model_failure_receipt`, the sidecar file already holds the reply and the invoker has been called only once for the first receipt.
- `test_receipt_oserror_warns_and_leaves_audit_result_unchanged` — same `recs` and sample outcome, plus a warning on the log stream.
- `test_receipt_invariant_valueerror_is_not_swallowed` — a fake raising `ValueError` propagates.
- `test_no_run_logger_writes_neither_sidecar_nor_receipt` — a rejected reply leaves no `.plan-tool` output.
- `test_logger_does_not_change_recs_samples_coverage_or_call_count` — compare a run with and without the logger, including `budget_report` counts and number of invoker calls. Give each run its own `tmp_path` so no checkpoint carries over.

One integration case goes in `tests/cli/test_completeness_cmd.py`, in a class marked `@pytest.mark.integration`:

- `test_iterate_rejection_receipts_do_not_change_exit_code_or_saved_report`
  - Drive `main([... "completeness-audit", "demo", "--iterate", "--yes", "--audit-passes", "1"])`.
  - Stub `plan_tool.review.shell_review_invoker` with a headingless reply. Do not stub `audit_plan_until_stable`. Stub any other model seam the autouse real-backend guard reports.
  - Assert the JSONL under `.plan-tool/runs/demo/` has two receipts.
  - Compare with a second fresh repo where `RunLogWriter.model_failure_receipt` is patched to do nothing: same exit code, and same saved recommendations and coverage fields, ignoring timestamps and paths.

Removing the emission must turn the receipt cases red. Moving it ahead of the sidecar write must turn the ordering case red.

## Acceptance criteria

- Each captured rejection with a run logger emits exactly one receipt with `phase == "plan_audit"` and the reason from the table.
- `attempt` equals `2 * (pass_number - 1) + reply`.
- `sidecar_path` appears only when the disposition is `written`, and sits under `.plan-tool/parse-failures/<plan-slug>/`.
- A failed call with empty output records `no-response` and creates no file.
- No reply, prompt or exception text appears in the run-log JSONL.
- A sidecar `OSError` or receipt `OSError` leaves findings, pass outcomes, coverage counts, saved report and exit code unchanged.
- Without a run logger, nothing is written.
- `plan_tool/review.py` imports nothing from `plan_tool.roadmap` for this change.
- `uv run pytest tests/ -q -n auto` passes, including `tests/test_duplication.py`.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — receipt fields, dispositions and the `ValueError` rule.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the sidecar contract.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` — the event builder.
- `plan_tool/create.py:_note_discarded_repair` — the direct-call pattern.
- `plan_tool/review.py:check_plan_audit` and `audit_plan_until_stable` — the producer and its caller.
- `docs/implementation-plans/archive/2-model-failure-receipts-producers.md` — settled decisions from the previous slice.

## Applicable guardrails

- **The plan's "## Scope guardrails", JSONL content:** pass only a reason token and the response identity to the receipt. The `invoker-raised` branch holds an exception, which stays out of the log.
- **The plan's "## Scope guardrails", audit behavior:** the new code only observes. It adds no branch that alters a return value, counter or re-prompt.
- **The plan's "## Scope guardrails", shared contracts:** call the two existing owners as they are; do not edit `model_response_sidecar.py` or `run_log.py`.
- **The plan's "## Scope guardrails", other emitters:** edit only the conceptual-audit path in `review.py`.
- **The plan's "## Audit guardrails":** nothing reads the receipt to gate, report a finding or set an exit code.
- **The plan's "## Out of scope":** open no run log on paths that lack one.
- **The plan's "## Expected placement":** emission and tests stay in the files listed above.

## Deferred

- Producer documentation, the backlog update and the changelog fragment — step 2 owns them, including recording the `attempt` encoding.
- Receipts for the non-`--iterate` audit and nested detail/split tails — no run log exists on those paths.
- Receipts for the purity scan and `apply_finding` — separate producer slices.
- Seed materialization, annotate and reconcile producers — each is its own later plan.
- A shared sidecar-then-receipt helper across producers — a cross-module refactor outside this step.
