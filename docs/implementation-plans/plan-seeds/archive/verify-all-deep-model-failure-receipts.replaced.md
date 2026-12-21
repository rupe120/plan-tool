> **Replaced**: this file has been superseded by `docs/implementation-plans/2-verify-all-deep-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for verify-all `--deep` bullet calls

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the next remaining open-reconcile slice, the
per-bullet calls of `verify-all --rollup --deep`
(`launcher._run_deep_for_step`). Not promoted to Jira. The resulting plan
updates that entry when this slice ships.

## Outcome

Every logged `plan-tool verify-all --rollup --deep` acceptance-bullet call
that fails, raises, or returns a reply with no parseable `## Verdict`
token leaves one redacted `model_failure_receipt` in that command's run
log, backed by the shared sidecar owner. The same holds for the
`reconcile-all` / `review-all` / `verify` aliases when they run the
rollup worker with `--deep`. The command's rollup verdicts, bullet
results, `--fail-on-findings` gate and exit code stay exactly as they
are today.

## Overview

`verify-all --rollup` already opens a run log and receipts rejected
`run_all_done_steps` calls (`plan_tool/launcher.py:run_all_done_steps`,
`_record_verify_all_failure_receipt`). `--deep` then calls
`plan_tool/launcher.py:_run_deep_for_step` from `verify_plan` once per
done step whose rollup call exited 0. That function invokes the model
once per acceptance bullet. A non-zero exit records `UNKNOWN` and
continues. An exit-0 reply with no parseable `PASS` / `FAIL` /
`UNKNOWN` token (`parse_deep_verdict`) also becomes `UNKNOWN`. An
invoker raise currently propagates. None of those bullet calls writes a
receipt or sidecar today.

`verify_plan` already receives `run_logger` and `receipt_phase` for the
rollup pass (`plan_tool/cli/review_cmd.py:_cmd_verify_body` passes
`receipt_phase="verify_rollup"`). It does not pass either into
`_run_deep_for_step`. `--dry-run` opens no run log
(`_run_logged_audit`) and `verify_plan` skips the deep pass. A rollup
call that exits non-zero never reaches the deep pass. `--deep` is
consumed only by the rollup worker; a `--mode` sweep does not call
`_run_deep_for_step`.

## Problem statement

An operator whose `--deep` bullet call exits non-zero, raises, or returns
a reply with no parseable verdict cannot tell which failure happened or
inspect the reply that produced it. The rollup `run_all_done_steps` calls
already answer both questions with the shared receipt.

## In scope

- The reply-owning site `launcher.py:_run_deep_for_step`, reached from
  `verify_plan` on logged `verify-all --rollup --deep` and the
  `reconcile-all` / `review-all` / `verify` aliases on that same rollup
  path.
- Passing the already-open run logger and `verify_rollup` phase from
  `verify_plan` into `_run_deep_for_step`.
- The verify-all producer entries in `DATA_CONTRACT.md`,
  `docs/OPERATIONS.md` and `RUNBOOK.md`, which currently say the
  `--deep` per-bullet calls write no receipt.
- The source backlog entry in `BUG_BACKLOG.md` and one `changelog.d`
  fragment.
- Existing tests that currently require `--deep` bullet failures to emit
  no receipt.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no output
is `no-response` and writes no sidecar. Whitespace is a real rejected
response. The receipt is delivered, not verified. Classify on returned
`stdout`; retain `_invoker_stats(invoker).final_text or stdout`.

- **Pass the existing logger; do not open a second one.** The CLI already
  opens the log and `verify_plan` already holds it. Thread that logger
  and `receipt_phase` into `_run_deep_for_step`. Emission uses the same
  completeness gate as the shipped verify-all producer: not `--dry-run`,
  `receipt_phase` present, and the logger carries `repo_root`, `slug`,
  and `run_id`. Direct `verify_plan(..., deep=True)` and
  `_run_deep_for_step` calls that receive no logger stay silent.
- **Reuse the shared owners unchanged.** Emission uses
  `model_response_sidecar.store_model_response_sidecar` and
  `RunLogWriter.model_failure_receipt`. This producer does not import
  `roadmap.record_model_failure_receipt` and does not call
  `_record_reconcile_failure_receipt`. No new field, disposition,
  namespace, phase or shared reason vocabulary. Deliberately not a new
  phase: bullet calls already run under the `verify_rollup` sink
  (`tests/test_run_log_call_coverage.py:CALLER_BOUND_SITES`).
  Deliberately not `malformed-findings`: the deep prompt requires
  `## Verdict`, not `## Findings`.
- **Captured outcomes for each bullet call.** The set is closed. No call
  retries, so `attempt` is 1. Phase is `verify_rollup`. The sidecar lives
  under `.plan-tool/parse-failures/<plan-slug>/` with identity
  `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`, where `NN` is the
  zero-padded step id and `MM` is the zero-padded 1-based bullet index,
  so two bullets of one step stay distinct from each other and from that
  step's rollup receipt.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoke` | the invoker returns non-zero, including 127 | the final reply, if any |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `parse` | exit 0 and `parse_deep_verdict(stdout)` is `None` | the final reply, if any |

  A parseable `PASS`, `FAIL`, or `UNKNOWN` verdict emits no receipt.
  Precedence: a raise is `invoker-raised`; else a non-zero exit is
  `invoke`; else an unparseable exit-0 reply is `parse`. Today's
  continue-on-failure and `UNKNOWN` rollup stay as they are.
- **Ordering and best-effort.** Classify the rejection, write the sidecar,
  emit the receipt, then continue or re-raise as today. Length-zero
  retained reply is handed to the leaf as `None`. A sidecar or receipt
  write failure warns and leaves the rollup, bullet results, and exit
  code unchanged. The run log holds no reply, prompt, report or
  exception prose.
- **Deep runs only after a zero-exit rollup call.** A failed rollup
  already receipts on the shipped `run_all_done_steps` path and does not
  start bullet calls. When `_run_deep_for_step` returns `None`, no
  bullet call starts and no bullet receipt is written.

## Out of scope

- The other remaining producers: `reconcile-plan --refresh`,
  completeness-audit drift auto-reconcile, a walk's follow-on
  `detail-reconcile`, walks' `apply_finding` calls, and the uncovered
  completeness paths. Each is its own later plan.
- The shipped `verify-all` sweep and rollup `run_all_done_steps`
  receipts, except where an existing `--deep` test must stop asserting
  that bullet calls emit none.
- Changing deep classification, `UNKNOWN` fallback, rollup aggregation,
  `--fail-on-findings`, or exit code.
- Making an unparseable exit-0 bullet reply a command failure.
- Coercing `is_error` on this path.
- Adding a retry loop.
- Opening a run log on a direct `verify_plan` or `_run_deep_for_step`
  call that has none.
- Plan-quota classification. A quota exit stays `invoke`.
- The entry's `Not this effort` list.
- Sidecar retention or cleanup, and a sidecar reader.
- `--mode` sweeps: they never enter `_run_deep_for_step`.

## Allowed behavior changes

- Logged `plan-tool verify-all --rollup --deep` and the aliases on that
  rollup path emit a `model_failure_receipt` for each captured rejection
  of a `_run_deep_for_step` bullet call.
- A retained reply is written under
  `.plan-tool/parse-failures/<plan-slug>/`.
- Existing tests that require bullet failures to emit no receipt are
  updated to the new contract.

Nothing else changes: stderr, rollup verdicts, bullet results,
`--fail-on-findings` and exit codes stay as they are.

## Allowed reorganization

`_run_deep_for_step` may take an optional run logger and receipt phase.
`verify_plan` may forward those values. The existing verify-all receipt
helper may take a bullet index for the sidecar identity. No other
reorganization.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or verdict-parse text
  in the run-log JSONL.
- Do not change any `verify-all --deep` rollup verdict, bullet result,
  `--fail-on-findings` result or exit code. A failed sidecar write never
  replaces the command's real result.
- Do not add a store, namespace beyond the plan slug, sidecar
  disposition, shared reason vocabulary, phase or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add a retry loop.
- Do not start treating an unparseable exit-0 bullet reply as a command
  failure.
- Do not start coercing `is_error` on this path.
- Do not use `malformed-findings` for a deep bullet reply.

## Audit guardrails

- Judge only the `_run_deep_for_step` bullet calls owned by logged
  `verify-all --rollup --deep`. A missing receipt at any producer named
  in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not ask this path to start failing a step because
  `parse_deep_verdict` returns `None`. Today's `UNKNOWN` fallback stays.
- Do not treat a parseable `PASS` / `FAIL` / `UNKNOWN` reply, a skipped
  deep pass, or `--dry-run` as a missing receipt.
- Do not reopen the shipped sweep/rollup receipt contract except to
  retire the "bullet calls emit none" test obligation.

## Expected placement

The logger is already opened in `plan_tool/cli/review_cmd.py` and already
reaches `verify_plan`. Emission lives in `plan_tool/launcher.py` at
`_run_deep_for_step`. The sidecar write stays in
`plan_tool/model_response_sidecar.py` and the event in
`plan_tool/run_log.py`. Tests go in `tests/test_launcher.py` and
`tests/cli/test_review_cmds.py`. Docs go in `DATA_CONTRACT.md`,
`docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result
  exists can name a missing file. The ordering above guards this.
- **Two bullets share one identity.** The per-step, per-bullet identity
  above guards this.
- **A bullet identity collides with the rollup receipt.** The rollup
  identity has no `bullet` segment; the deep identity does.
- **JSONL starts holding replies.** The receipt helper never writes reply
  text.
- **A direct call without a complete logger starts writing files.**
  Emission stays behind the shipped completeness gate.
- **A receipt turns a failed bullet into a command failure.** The
  allowed-behavior fence keeps today's continue-and-return-0 contract.
- **`UNKNOWN` as a parsed verdict is treated as a rejection.** Only
  `parse_deep_verdict(...) is None` is `parse`.

## Testing

Deterministic tests with a stubbed invoker prove the Outcome on the
logged `--rollup --deep` path, including the `verify` alias: each closed
rejection emits one receipt with the matching reason, phase and sidecar
disposition; a parseable verdict, a skipped deep pass, `--dry-run`, a
failed rollup, and a missing or incomplete logger emit no bullet
receipt; retained replies, redaction, distinct identities, and unchanged
rollup verdicts / exit code hold, including when a diagnostic write
fails. Existing verify-all tests stay green except those that currently
require bullet failures to emit no receipt.

Bare-plan audit retains this producer, the closed reason set, the logger
pass-through, the identity rule and the `UNKNOWN`-is-usable fence, and
defers fixture matrices to detail. The detail-grounded audit may require
the named tests and the docs producer entries.

## Acceptance criteria

- Each captured rejection on a logged `plan-tool verify-all --rollup --deep`
  bullet call emits exactly one receipt with the reason from the
  matching table, and a `sidecar_path` only when the disposition is
  `written`.
- A non-zero bullet exit is `invoke`. An exit-0 reply with no parseable
  verdict is `parse`. A raised invoker is `invoker-raised`. A parseable
  `PASS`, `FAIL`, or `UNKNOWN` reply emits no receipt.
- Bullet receipts use phase `verify_rollup`. Two bullets of one step stay
  distinct from each other and from that step's rollup receipt.
- Rollup verdicts, bullet results, `--fail-on-findings` and exit code do
  not change, including when a diagnostic write fails.
- Length-zero rejected final reply records `no-response` and writes no
  sidecar file; a whitespace-only retained reply is kept.
- A non-empty `final_text` is retained over verbose stdout; parse
  judgment stays on returned stdout.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- A failed rollup call does not start bullet receipts.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the
  `--deep` bullet calls as covered by the verify-all producer and no
  longer say those calls write no receipt; a `changelog.d` fragment
  names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for `verify-all --rollup --deep`, narrows
  the `Files`, `Symptom` and `Remaining slices` lines to the still-open
  reconcile calls and the uncovered completeness paths, updates the
  `Route` readiness sentence so it no longer counts `--deep` among
  remaining producers, and keeps the `Remaining follow-ups`, `Not this
  effort`, `Approach` and `Seed` lines. It removes the entry only when
  nothing remains.

## Deferred

- The later open reconcile calls and uncovered completeness paths, each
  its own later plan.
- Receipts for a direct `verify_plan(..., deep=True)` or
  `_run_deep_for_step` call, once that caller attaches a run logger.
- Coercing `is_error` on `_run_deep_for_step`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). The resulting plan
  updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt, disposition
  and redaction rules. Current text says `_run_deep_for_step` is not
  this producer.
- `docs/OPERATIONS.md` and `RUNBOOK.md`: current producer lists still
  exclude per-bullet `--rollup --deep` calls.
- `plan_tool/launcher.py`: `verify_plan`, `_run_deep_for_step`,
  `parse_deep_verdict`, `_record_verify_all_failure_receipt`,
  `_verify_all_failure_receipt_enabled`, `_invoker_stats`.
- `plan_tool/cli/review_cmd.py`: `cmd_verify_all`, `cmd_verify`,
  `_cmd_verify_body`, `_cmd_review_all_body`, `_run_logged_audit`.
- `plan_tool/prompts/reconcile-deep.md`: the `## Verdict` contract.
- `plan_tool/response_contract.py:DEEP_VERDICT_RESPONSE_CONTRACT`.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar`.
- `tests/cli/test_review_cmds.py:TestVerifyAllCmdRunLogReceipts`:
  current `--deep` tests pin bullet failures as emitting no receipt
  when the rollup call succeeds, and one rollup receipt when it fails.
- `tests/test_launcher.py:test_contract_miss_treated_as_unknown`:
  today's `UNKNOWN` fallback on an unparseable deep reply.
- `tests/test_run_log_call_coverage.py:CALLER_BOUND_SITES`:
  `_run_deep_for_step` is already bound under `verify_rollup`.
- `docs/implementation-plans/plan-seeds/archive/verify-all-model-failure-receipts.replaced.md`:
  the previous slice's settled decisions.
