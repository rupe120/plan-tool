> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Verify All Model Failure Receipts
intent: Every `plan-tool verify-all --mode` or `verify-all --rollup` `run_all_done_steps`
  call that fails or returns an unusable reply leaves one redacted `model_failure_receipt`
  in that command's run log, backed by the shared sidecar owner. The same holds for
  the `reconcile-all` / `review-all` / `verify` aliases. `--deep` per-bullet calls
  stay uncovered. The command's per-step reports, rollup verdicts, `--fail-on-findings`
  gate and exit code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/verify-all-model-failure-receipts.md
steps:
- id: 1
  intent: Let the verify-all run log reach `run_all_done_steps` before receipt emission
    lands.
  files:
  - plan_tool/launcher.py
  - plan_tool/cli/review_cmd.py
  - tests/test_launcher.py
  complexity: low
  change_type: refactor
  detail: docs/implementation-plans/plan-details/verify-all-model-failure-receipts/01-optional-keyword-only-run-logger-none.md
  status: done
  description: 'Add optional keyword-only `run_logger=None` and `receipt_phase=None`
    to `run_all_done_steps` and `verify_plan` in `plan_tool/launcher.py`, forward
    both from `plan_tool/cli/review_cmd.py:_cmd_review_all_body` (`receipt_phase="review_sweep"`)
    and `_cmd_verify_body` (`receipt_phase="verify_rollup"` through `verify_plan`)
    without emitting receipts yet. Every other caller (`tests/test_launcher.py`, direct
    library use) stays zero-diff on defaults. Destructive operations: none — this
    step only threads references.'
- id: 2
  intent: Retain a redacted receipt and sidecar when a verify-all sweep or rollup
    step call is rejected.
  files:
  - plan_tool/launcher.py
  - tests/test_launcher.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies the threaded `run_logger` and `receipt_phase` values the emission
      gate reads.
  detail: docs/implementation-plans/plan-details/verify-all-model-failure-receipts/02-run-all-done-steps-when-receipt-phase.md
  status: done
  description: 'In `run_all_done_steps`, when `receipt_phase` is set and `run_logger`
    carries `repo_root`, `slug`, and `run_id`, record one terminal `model_failure_receipt`
    per captured rejection using `store_model_response_sidecar` (`producer_slug` =
    plan slug, identity `{run_id}-verify-all-step{step.id:02d}-attempt1`, sidecar
    under `.plan-tool/parse-failures/<plan-slug>/`) and `RunLogWriter.model_failure_receipt`
    with that `receipt_phase` and `attempt` 1 — not `_record_reconcile_failure_receipt`
    (that uses the `_run/` namespace and `claude_call` phase for `run_step`). Closed
    reasons only: `invoker-raised` if `invoker(prompt)` raises (write receipt then
    re-raise unchanged); else `invoke` on non-zero exit; else `malformed-findings`
    on exit 0 when `findings_output_is_valid(stdout)` is false. Classify on returned
    `stdout`; retain `_invoker_stats(invoker).final_text or stdout`. Hand the leaf
    `None` when that chosen payload has length zero (`no-response`, no sidecar file);
    retain a whitespace-only payload. A usable findings block on exit 0, `dry_run`,
    `receipt_phase=None`, or an incomplete logger emits none. Do not coerce `is_error`
    on this path. Order: classify, sidecar, receipt, then today''s sweep continue
    / `RunResult` return. Sidecar `OSError` becomes `write-failed`; receipt-write
    `OSError` warns with `warning: could not record model failure receipt` and leaves
    reports, rollup handling, and per-step exit codes unchanged. JSONL must never
    hold reply text. Unit proof in `tests/test_launcher.py`: stub invoker with a complete
    logger covers `invoke`, `malformed-findings`, `invoker-raised`, success with no
    receipt, missing or incomplete logger, `dry_run`, length-zero vs whitespace-only
    retained reply, two steps in one run with distinct sidecar identities, sidecar-before-receipt
    ordering, receipt-write `OSError` leaving `RunResult` unchanged, and no rejected
    text in JSONL. Destructive operations: sidecar writes remain create-only under
    `.plan-tool/parse-failures/`; no deletes, overwrites, or truncations; the sweep
    still continues after a failed step exactly as today.'
- id: 3
  intent: Prove the verify-all operator sees receipts on the real command path without
    changing outcomes.
  files:
  - tests/cli/test_review_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Defines the reason table, phases, and sidecar identity the CLI assertions must
      match.
  detail: docs/implementation-plans/plan-details/verify-all-model-failure-receipts/03-cli-integration-tests-tests-cli-test.md
  status: done
  description: 'Add CLI integration tests in `tests/cli/test_review_cmds.py` that
    drive logged `plan-tool verify-all --mode` and `verify-all --rollup` through `main`
    with a stubbed invoker (mirror `TestReconcilePlanCmdRunLogReceipts`): each reason
    in the closed table emits one JSONL receipt with the matching `reason` and phase
    (`review_sweep` or `verify_rollup`); usable findings and `--dry-run` emit no receipt;
    `reconcile-all`, `review-all`, and `verify` aliases emit the same receipts as
    `verify-all`; `--rollup --deep` still receipts rollup `run_all_done_steps` calls
    only, not `_run_deep_for_step` bullet calls; diagnostic write failure leaves command
    exit code and printed reports unchanged; JSONL holds no rejected reply text. Destructive
    operations: none beyond the create-only sidecar files the production path already
    writes.'
- id: 4
  intent: Make the new producer discoverable in operator docs and record partial shipment
    in the bug backlog.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/verify-all-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 2
  depends_on_notes:
    2: Documents behavior that must match the landed emission contract.
  detail: docs/implementation-plans/plan-details/verify-all-model-failure-receipts/04-document-verify-all-producer-data.md
  status: done
  description: 'Document the `verify-all` producer in `DATA_CONTRACT.md` (closed reasons,
    phases `review_sweep` / `verify_rollup`, sidecar path and identity, no-receipt
    guards), extend the `model_failure_receipt` producer list in `docs/OPERATIONS.md`,
    revise `RUNBOOK.md` cross-check prose so sweep and rollup calls are listed as
    receipt producers and `--deep` per-bullet calls stay uncovered, add `changelog.d/verify-all-model-failure-receipts.md`,
    and update `BUG_BACKLOG.md` with a dated shipped-slice line for `verify-all` while
    narrowing `Files`, `Symptom`, and `Remaining slices` to the still-open producers
    (not removing the entry while other slices remain). Verification is reviewer-runnable
    doc checks plus `plan-tool validate`; the test-authoring gate does not apply because
    this step changes no production code. Destructive operations: none.'
---
# Verify All Model Failure Receipts

## Overview

`verify-all` already opens a run log. `cli/review_cmd.py:cmd_review_all`
runs under `_run_logged_audit` with command `verify-all` and binds
`_audit_sink(run_logger, "review_sweep")` around
`launcher.run_all_done_steps`. `cmd_verify` binds
`_audit_sink(run_logger, "verify_rollup")` around `launcher.verify_plan`,
which itself calls `run_all_done_steps` with mode `detail-reconcile`. The
sinks record `claude_call_*` rows. Neither worker passes the logger into
`run_all_done_steps` or `verify_plan`, which take no `run_logger` and emit
no receipt.

`run_all_done_steps` owns the per-step call: `invoker(prompt)` at
`launcher.py` around line 3933. It does not use `run_step`, so the shipped
step-scoped reconcile receipts never fire on this path. A non-zero exit
records the failed step and the sweep continues. Exit 0 keeps the stdout
even when `findings_output_is_valid` would be false; `--mode` still prints
the report, and `--rollup` still prints today's `summarize_findings`
verdict. An invoker raise currently propagates. `--dry-run` opens no run
log.

`--deep` still runs the rollup `run_all_done_steps` calls first; those
stay in this slice. The extra per-bullet calls in `_run_deep_for_step`
are a later slice.

## Problem statement

An operator whose `verify-all --mode` or `verify-all --rollup` step exits
non-zero, raises, or returns a reply with no usable findings block cannot
tell which failure happened or inspect the reply that produced it. Roadmap
stages, `create`, `detail`, candidate runs, `completeness-audit --iterate`,
step-scoped reconcile, seed materialization, annotate and `reconcile-plan`
already answer both questions with the shared receipt.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no output
is `no-response` and writes no sidecar. Whitespace is a real rejected
response. The receipt is delivered, not verified.

- **Pass the existing logger; do not open a second one.** The CLI already
  opens the log. Thread that logger into `run_all_done_steps` and from
  `verify_plan` into that same function. Emission runs only when that
  logger carries `repo_root`, `slug`, and `run_id`; a missing logger or a
  logger missing any of those fields writes neither sidecar nor receipt.
  Direct calls that receive no logger stay silent. `--dry-run` stays
  silent because it never reaches a captured call with a complete logger.
- **Reuse the shared owners unchanged.** Emission uses
  `model_response_sidecar.store_model_response_sidecar` and
  `RunLogWriter.model_failure_receipt`. This producer does not import
  `roadmap.record_model_failure_receipt` and does not call
  `_record_reconcile_failure_receipt`, which keys on `run_step` modes and
  a `_run/` sidecar namespace. No new helper, field, disposition,
  namespace or shared reason vocabulary.
- **Captured outcomes for each `run_all_done_steps` call.** The set is
  closed and matches the shipped step-scoped reconcile reasons, because
  every `verify-all --mode` prompt and the `--rollup` `detail-reconcile`
  prompt already require a machine-parsed `## Findings` block. Neither
  call retries, so `attempt` is 1. Phase is the existing sink phase:
  `review_sweep` for `--mode`, `verify_rollup` for `--rollup`. The
  sidecar lives under `.plan-tool/parse-failures/<plan-slug>/` with
  identity `{run_id}-verify-all-step{NN}-attempt1`, where `NN` is the
  zero-padded step id, so two done steps in one log stay distinct.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoke` | the invoker returns non-zero, including 127 | the final reply, if any |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `malformed-findings` | exit 0 and `findings_output_is_valid(stdout)` is false | the final reply, if any |

  A usable findings reply emits no receipt, whatever its findings say.
  Classify `malformed-findings` on the returned `stdout`. The retained reply
  is `_invoker_stats(invoker).final_text or stdout` — the same truthiness
  rule step-scoped reconcile already uses, because production
  `shell_invoker` returns the verbose stream while a non-empty `final_text`
  is the post-tool assistant reply. An empty `final_text` falls back to
  stdout.
  This path does not start coercing an `is_error` envelope: `run_all_done_steps`
  does not do that today, unlike `run_step`. Precedence on this call: a
  raise is `invoker-raised`; else a non-zero exit is `invoke`; else an
  unusable exit-0 reply is `malformed-findings`. The consumer is the
  operator reading the JSONL. The command's per-step report, rollup
  verdict and exit stay as they are.
- **Ordering and best-effort.** Classify the rejection, write the sidecar,
  emit the receipt, then continue, return or re-raise as today.
  Length-zero retained reply is handed to the leaf as `None`, so disposition is
  `no-response` and no sidecar file is written;
  `store_model_response_sidecar` treats `""` as a real zero-byte
  response. A whitespace-only retained reply is kept. A sidecar `OSError`
  becomes `write-failed`. A receipt-write `OSError` warns on stderr with
  the existing `warning: could not record model failure receipt` line.
  Neither a sidecar failure nor a receipt write changes the reports,
  rollup, or exit code.
- **JSONL stays redacted.** The run log holds no reply, prompt, report or
  exception prose.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or findings-parse text
  in the run-log JSONL.
- Do not change any `verify-all` report, rollup verdict,
  `--fail-on-findings` result or exit code. A failed sidecar write never
  replaces the command's real result.
- Do not add a store, namespace beyond the plan slug, sidecar
  disposition, shared reason vocabulary or receipt field.
- Do not emit receipts from any producer named in Out of scope,
  including `_run_deep_for_step`.
- Do not add a retry loop.
- Do not start treating a malformed exit-0 reply as a command failure.
- Do not start coercing `is_error` on this path.

## Audit guardrails

- Judge only the `run_all_done_steps` calls owned by `verify-all --mode`
  and `verify-all --rollup` on the logged CLI path. A missing receipt at
  any producer named in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not ask this path to start failing a step because
  `findings_output_is_valid` is false. Today's `--mode` dump,
  `--rollup` verdict and exit stay.
- Do not treat a successful usable-findings reply or `--dry-run` as a
  missing receipt.
- Do not ask `--deep` bullet calls to emit receipts in this slice.

## Expected placement

The logger is already opened in `plan_tool/cli/review_cmd.py` and is
passed from `_cmd_review_all_body` into `run_all_done_steps` and from
`_cmd_verify_body` into `verify_plan`. Emission lives in
`plan_tool/launcher.py` at `run_all_done_steps`. The sidecar write stays
in `plan_tool/model_response_sidecar.py` and the event in
`plan_tool/run_log.py`. Tests go in `tests/test_launcher.py` and
`tests/cli/test_review_cmds.py`. Docs go in `DATA_CONTRACT.md`,
`docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). The resulting plan
  updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt, disposition
  and redaction rules.
- `plan_tool/launcher.py`: `run_all_done_steps`, `verify_plan`,
  `findings_output_is_valid`, `summarize_findings`, `_run_deep_for_step`.
- `plan_tool/cli/review_cmd.py`: `cmd_verify_all`, `cmd_review_all`,
  `cmd_verify`, `_run_logged_audit`, `_audit_sink`.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar`.
- `docs/implementation-plans/plan-seeds/archive/reconcile-plan-model-failure-receipts.replaced.md`:
  the previous slice's settled decisions.
- `docs/implementation-plans/plan-seeds/archive/reconcile-model-failure-receipts.replaced.md`:
  the shipped step-scoped reconcile slice.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other remaining producers: `verify-all --rollup --deep`
  (`_run_deep_for_step`), `reconcile-plan --refresh`, completeness-audit
  drift auto-reconcile, a walk's follow-on `detail-reconcile`, walks'
  `apply_finding` calls, and the uncovered completeness paths. Each is
  its own later plan.
- Step-scoped reconcile and `reconcile-plan`, already shipped.
- `jira`, and `create`'s slug-generation call. BACKLOG #332 stays its own
  entry.
- Changing `verify-all` classification, report rendering, rollup
  aggregation, `--fail-on-findings`, or exit code.
- Making this path treat a malformed exit-0 reply as a command failure.
- Coercing `is_error` on `run_all_done_steps`.
- Adding a retry loop.
- Opening a run log on a direct `run_all_done_steps` or `verify_plan`
  call that has none.
- Plan-quota classification. A quota exit stays `invoke`.
- The entry's `Not this effort` list: exception classification, CLI
  return-code policy, terminal status vocabulary, template-read
  normalization and interrupt lifecycle behavior.
- Sidecar retention or cleanup, and a sidecar reader.

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result
  exists can name a missing file. The ordering above guards this.
- **Two steps share one identity.** One run log covers the whole sweep.
  The per-step identity above guards this.
- **JSONL starts holding replies.** The receipt helper never writes reply
  text. A test that searches the JSONL for the rejected reply guards this.
- **A direct call without a complete logger starts writing files.**
  Emission stays behind a logger that carries `repo_root`, `slug`, and
  `run_id`.
- **A receipt turns a failed step into a command failure.** The
  allowed-behavior fence keeps today's continue-and-return-0 contract.

## Testing

Deterministic tests with a stubbed invoker and no live model call, on a
logged `verify-all --mode` path and a logged `verify-all --rollup` path:

- Each captured rejection in the reason table emits one receipt with the
  matching reason, phase and sidecar disposition; a usable findings
  reply, `--dry-run`, and a missing or incomplete logger emit none.
- Length-zero rejected final reply records `no-response` and writes no
  sidecar file; a whitespace-only retained reply is kept.
- A non-empty `final_text` is the retained sidecar reply even when
  returned stdout is the verbose stream; malformed judgment stays on
  returned stdout.
- Two done steps in one run leave two distinct sidecar identities.
- A diagnostic write failure leaves the per-step reports, rollup
  verdicts, `--fail-on-findings` result and exit code unchanged.
- The JSONL holds no rejected reply text.
- A `--deep` run still receipts its rollup `run_all_done_steps` calls
  and does not receipt bullet calls.
- The `reconcile-all`, `review-all`, and `verify` aliases emit the same
  receipts as `verify-all` on the matching `--mode` or `--rollup` path.

In every case the existing verify-all tests stay green. Dropping the
emission, or moving it ahead of the sidecar write, turns a test red.

Bare-plan audit retains this producer, its two CLI shapes, the closed
reason set, the logger pass-through and the `--deep` fence, and defers
fixture matrices to detail. The detail-grounded audit may require the
named tests and the docs producer entries.

## Acceptance criteria

- Each captured rejection on `plan-tool verify-all --mode` or
  `verify-all --rollup` emits exactly one receipt with the reason from
  the matching table, and a `sidecar_path` only when the disposition is
  `written`.
- A non-zero step exit is `invoke`. An exit-0 reply with no usable
  findings block is `malformed-findings`. A raised invoker is
  `invoker-raised`. A usable findings reply emits no receipt.
- `--mode` receipts use phase `review_sweep`. `--rollup` receipts use
  phase `verify_rollup`. Two done steps in one run stay distinct.
- Per-step reports, rollup verdicts, `--fail-on-findings` and exit code
  do not change, including when the sidecar write fails or the receipt
  write raises `OSError`.
- Length-zero rejected final reply records `no-response` and writes no sidecar
  file; a whitespace-only retained reply is kept.
- A non-empty `final_text` is retained over verbose stdout; malformed
  judgment stays on returned stdout.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- A `--deep` run still receipts its rollup calls. `--deep` bullet calls
  emit no receipt in this slice.
- The `reconcile-all` and `review-all` aliases on `--mode`, and `verify`
  on `--rollup`, emit the same receipts as `verify-all`.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the
  `verify-all` producer and no longer say that the sweep and rollup
  calls write no receipt; `--deep` stays named as still uncovered; a
  `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for `verify-all`, narrows the `Files`,
  `Symptom` and `Remaining slices` lines to the still-open reconcile
  calls and the uncovered completeness paths, updates the `Route`
  readiness sentence so it no longer counts `verify-all` among remaining
  producers, and keeps the `Remaining follow-ups`, `Not this effort`,
  `Approach` and `Seed` lines. It removes the entry only when nothing
  remains.

## Deferred

- `--deep` per-bullet receipts, and the later open reconcile calls and
  uncovered completeness paths, each its own later plan.
- Receipts for a direct `run_all_done_steps` or `verify_plan` call, once
  that caller attaches a run logger.
- Coercing `is_error` on `run_all_done_steps`.
