> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Verify All Deep Model Failure Receipts
intent: Every logged `plan-tool verify-all --rollup --deep` acceptance-bullet call
  that fails, raises, or returns a reply with no parseable `## Verdict` token leaves
  one redacted `model_failure_receipt` in that command's run log, backed by the shared
  sidecar owner. The same holds for the `reconcile-all` / `review-all` / `verify`
  aliases when they run the rollup worker with `--deep`. The command's rollup verdicts,
  bullet results, `--fail-on-findings` gate and exit code stay exactly as they are
  today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/verify-all-deep-model-failure-receipts.md
steps:
- id: 1
  intent: Make the open run logger and verify_rollup phase reachable inside the deep
    bullet loop before any emission logic lands.
  files:
  - plan_tool/launcher.py
  - tests/test_launcher.py
  complexity: low
  change_type: refactor
  detail: docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/01-optional-keyword-only-run-logger.md
  status: done
  description: Add optional keyword-only `run_logger` and `receipt_phase` parameters
    to `plan_tool/launcher.py:_run_deep_for_step`, and forward the values `verify_plan`
    already receives from the logged verify-all CLI when it calls the deep pass after
    a zero-exit rollup step. Do not classify rejections or emit receipts in this step
    — behavior stays as today. Extend `tests/test_launcher.py` with a capture test
    (monkeypatch `_run_deep_for_step`) proving `verify_plan(..., deep=True, run_logger=...,
    receipt_phase=...)` passes those kwargs through; keep the existing test that default
    `None` preserves verdicts.
- id: 2
  intent: Give each captured `--deep` bullet rejection the same redacted receipt contract
    rollup steps already use, without changing rollup verdicts or exit codes.
  files:
  - plan_tool/launcher.py
  - tests/test_launcher.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Deep bullet loop receives the same optional run_logger and receipt_phase the
      CLI already opens for verify_rollup.
  detail: docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/02-emit-verify-all-bullet-receipts-plan.md
  status: done
  description: 'Emit verify-all bullet receipts in `plan_tool/launcher.py:_run_deep_for_step`
    for logged `--rollup --deep` paths only: gate with the existing `_verify_all_failure_receipt_enabled`
    (dry_run is always false on this path because `verify_plan` skips deep when dry-run).
    For each acceptance bullet, classify with closed precedence — invoker raise →
    `invoker-raised` (re-raise after receipt), non-zero exit → `invoke`, exit 0 with
    `parse_deep_verdict(stdout)` None → `parse` — then call the shared sidecar and
    receipt owners; parseable `PASS`/`FAIL`/`UNKNOWN` emit nothing. Retained reply
    bytes use `_invoker_stats(invoker).final_text or stdout`; length-zero becomes
    `no-response` via the existing helper. Extend `_record_verify_all_failure_receipt`
    with optional keyword-only `bullet_index` so rollup calls keep identity `{run_id}-verify-all-step{NN}-attempt1`
    and bullet calls use `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`. Mirror
    the ordering from `run_all_done_steps` (classify, `store_model_response_sidecar`
    preserved, then `RunLogWriter.model_failure_receipt` preserved; `OSError` on receipt
    write still warns only and does not change bullet `UNKNOWN` continuation, rollup
    lines, or exit code). Foundational rule matches the rollup loop in `run_all_done_steps`;
    do not duplicate the sidecar sequence in a new helper. Unit tests in `tests/test_launcher.py`:
    one case per reason, parseable verdict emits no receipt, direct `_run_deep_for_step`
    without logger stays silent, a missing or incomplete logger writes neither sidecar
    nor receipt, length-zero reply records `no-response`, whitespace-only reply is
    retained, parse classification uses returned stdout while the sidecar retains
    `_invoker_stats(invoker).final_text or stdout`, two bullets get distinct sidecar
    stems, sidecar-before-receipt ordering, and receipt `OSError` leaves the deep
    verdict tuple unchanged. A direct call that attaches a complete logger emits under
    the same gate; this slice does not open a log for a caller that has none.'
- id: 3
  intent: Prove the logged verify-all deep path emits bullet receipts end-to-end the
    way operators invoke it, including the verify alias.
  files:
  - tests/cli/test_review_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Launcher bullet classification and `_record_verify_all_failure_receipt` bullet
      identity must exist before CLI cases can assert receipts.
  detail: docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/03-drive-logged-plan-tool-verify-all.md
  status: done
  description: 'Drive logged `plan-tool verify-all --rollup --deep` (and the `verify`
    rollup alias) through `tests/cli/test_review_cmds.py` with a stub invoker: replace
    `test_rollup_deep_bullet_failures_do_not_emit_receipts_when_reconcile_succeeds`
    so three failing bullet calls each emit one `verify_rollup` receipt with reason
    `invoke` while rollup stdout and exit code stay unchanged; add cases for `parse`
    (exit 0, no `## Verdict`), `invoker-raised`, parseable bullet verdicts emitting
    no bullet receipt, two bullets with distinct `bullet` identity segments versus
    the rollup-only stem, failed rollup still producing exactly one rollup receipt
    and zero bullet receipts, missing/incomplete logger producing no bullet receipts,
    no rejected reply text in JSONL, and receipt `OSError` leaving exit code and printed
    report stable. Leave `plan_tool/cli/review_cmd.py` untouched — it already passes
    `run_logger` and `receipt_phase="verify_rollup"` into `verify_plan`.'
- id: 4
  intent: Make operator docs and the data contract match the new deep bullet receipt
    behavior so audits and runbooks stop claiming bullets are uncovered.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  creates:
  - changelog.d/verify-all-deep-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 2
  depends_on_notes:
    2: Doc text must describe the bullet reason table and identity rule implemented
      in launcher.
  detail: docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/04-update-producer-documentation-so-rollup.md
  status: done
  description: 'Update producer documentation so `--rollup --deep` per-bullet calls
    are covered by the verify-all producer without rewriting the shipped rollup contract:
    in `DATA_CONTRACT.md` keep the rollup `run_all_done_steps` reason triple (`invoke`,
    `invoker-raised`, `malformed-findings`) and identity `{run_id}-verify-all-step{NN}-attempt1`,
    and add the bullet call site with reasons `invoke`, `invoker-raised`, `parse`
    and identity `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`; remove the sentence
    that excludes `_run_deep_for_step`. Align `docs/OPERATIONS.md` and `RUNBOOK.md`
    the same way: rollup reasons stay `malformed-findings`; bullets use `parse`; replace
    "not per-bullet" / "still write no receipt until a later migration" with bullet
    coverage under `verify_rollup`. Add `changelog.d/verify-all-deep-model-failure-receipts.md`
    naming the change. Non-code step: cite landed symbols in `plan_tool/launcher.py`
    only for functions constants this plan already shipped in steps 1–2.'
- id: 5
  intent: Record that this deep bullet receipt slice shipped while leaving the rest
    of the cross-command receipt effort tracked.
  files:
  - BUG_BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 3
  - 4
  depends_on_notes:
    3: CLI tests green before claiming the slice closed.
    4: Docs and changelog land with the shipped contract.
  detail: docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/05-close-backlog-slice-edit-bug-backlog-md.md
  status: done
  description: 'Close the backlog slice: edit `BUG_BACKLOG.md` entry "Model-backed
    commands do not share one complete terminal failure receipt" with a dated shipped-slice
    line for `verify-all --rollup --deep`; revise the existing **Verify-all slice
    shipped 2026-12-19** bullet so it no longer says `--rollup --deep` per-bullet
    calls remain open; narrow `Files`/`Symptom`/`Remaining slices` so `_run_deep_for_step`
    on the deep path is no longer listed as open; update the `Route` readiness sentence
    and the `Status` line so neither still counts `--deep` among remaining producers;
    and keep `Remaining follow-ups`, `Not this effort`, `Approach`, and `Seed` as-is.
    Do not remove the entry — other reconcile and completeness producers remain.'
---
# Verify All Deep Model Failure Receipts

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

## Steps

See the `steps:` block in the frontmatter.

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
  longer say those calls write no receipt. Rollup `run_all_done_steps`
  keeps reasons `invoke` / `invoker-raised` / `malformed-findings` and
  identity `{run_id}-verify-all-step{NN}-attempt1`; bullet calls use
  `parse` and `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`. A
  `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for `verify-all --rollup --deep`, revises
  the existing 2026-12-19 verify-all slice line so it no longer says
  `--deep` bullets remain open, narrows the `Files`, `Symptom` and
  `Remaining slices` lines to the still-open reconcile calls and the
  uncovered completeness paths, updates the `Route` readiness sentence
  and the `Status` line so neither still counts `--deep` among remaining
  producers, and keeps the `Remaining follow-ups`, `Not this effort`,
  `Approach` and `Seed` lines. It removes the entry only when nothing
  remains.

## Deferred

- The later open reconcile calls and uncovered completeness paths, each
  its own later plan.
- Opening a run log for a direct `verify_plan(..., deep=True)` or
  `_run_deep_for_step` call that has none. Bullet receipts still emit
  whenever a caller attaches a complete logger and the shared
  completeness gate passes, including unit-test direct calls.
- Coercing `is_error` on `_run_deep_for_step`.
