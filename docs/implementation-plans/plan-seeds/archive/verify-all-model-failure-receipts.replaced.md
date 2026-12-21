> **Replaced**: this file has been superseded by `docs/implementation-plans/2-verify-all-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for verify-all

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the next remaining open-reconcile slice,
`verify-all` and its `reconcile-all` / `review-all` / `verify` aliases,
including `--rollup`. Not promoted to Jira. The resulting plan updates that
entry when this slice ships.

## Outcome

Every `plan-tool verify-all --mode` or `verify-all --rollup`
`run_all_done_steps` call that fails or returns an unusable reply leaves one
redacted `model_failure_receipt` in that command's run log, backed by the
shared sidecar owner. The same holds for the `reconcile-all` / `review-all`
/ `verify` aliases. `--deep` per-bullet calls stay uncovered. The command's
per-step reports, rollup verdicts, `--fail-on-findings` gate and exit code
stay exactly as they are today.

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

## In scope

- The reply-owning site `launcher.py:run_all_done_steps`, reached from
  `cli/review_cmd.py` for `verify-all --mode` and `verify-all --rollup`
  (and the `reconcile-all` / `review-all` / `verify` aliases).
- Passing the CLI's already-open run logger into `run_all_done_steps` and
  forwarding it through `verify_plan`.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`, `docs/OPERATIONS.md` (the
  `model_failure_receipt` producer list) and `RUNBOOK.md` (the
  receipt-reading passage, including the sentence that currently says
  the `verify-all` sweep and rollup calls write none): one producer entry
  each, in the shape of the existing entries. `--deep` stays named as
  still uncovered.
- The source backlog entry in `BUG_BACKLOG.md` and one `changelog.d`
  fragment.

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
  | `invoke` | the invoker returns non-zero, including 127 | stdout, if any |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `malformed-findings` | exit 0 and `findings_output_is_valid(stdout)` is false | stdout, if any |

  A usable findings reply emits no receipt, whatever its findings say.
  This path does not start coercing an `is_error` envelope: `run_all_done_steps`
  does not do that today, unlike `run_step`. Precedence on this call: a
  raise is `invoker-raised`; else a non-zero exit is `invoke`; else an
  unusable exit-0 reply is `malformed-findings`. The consumer is the
  operator reading the JSONL. The command's per-step report, rollup
  verdict and exit stay as they are.
- **Ordering and best-effort.** Classify the rejection, write the sidecar,
  emit the receipt, then continue, return or re-raise as today.
  Length-zero stdout is handed to the leaf as `None`, so disposition is
  `no-response` and no sidecar file is written;
  `store_model_response_sidecar` treats `""` as a real zero-byte
  response. Whitespace-only stdout is retained. A sidecar `OSError`
  becomes `write-failed`. A receipt-write `OSError` warns on stderr with
  the existing `warning: could not record model failure receipt` line.
  Neither a sidecar failure nor a receipt write changes the reports,
  rollup, or exit code.
- **JSONL stays redacted.** The run log holds no reply, prompt, report or
  exception prose.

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

## Allowed behavior changes

- `plan-tool verify-all --mode` and `verify-all --rollup` emit a
  `model_failure_receipt` for each captured rejection of a
  `run_all_done_steps` call.
- A retained reply is written under
  `.plan-tool/parse-failures/<plan-slug>/`.

Nothing else changes: stderr, per-step reports, rollup verdicts,
`--fail-on-findings` and exit codes stay as they are.

## Allowed reorganization

`run_all_done_steps` and `verify_plan` may take an optional run logger.
No other reorganization.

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
- Length-zero rejected stdout records `no-response` and writes no
  sidecar file; whitespace-only stdout is retained.
- Two done steps in one run leave two distinct sidecar identities.
- A diagnostic write failure leaves the per-step reports, rollup
  verdicts, `--fail-on-findings` result and exit code unchanged.
- The JSONL holds no rejected reply text.
- A `--deep` run still receipts its rollup `run_all_done_steps` calls
  and does not receipt bullet calls.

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
- Length-zero rejected stdout records `no-response` and writes no sidecar
  file; whitespace-only stdout is retained.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- A `--deep` run still receipts its rollup calls. `--deep` bullet calls
  emit no receipt in this slice.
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
