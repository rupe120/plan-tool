> **Replaced**: this file has been superseded by `docs/implementation-plans/2-reconcile-plan-refresh-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for reconcile-plan --refresh

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the next remaining open-reconcile slice,
`reconcile-plan --refresh` (`plan_tool/refresh.py:refresh_plan`). Not
promoted to Jira. The resulting plan updates that entry when this slice
ships. If this slice opens a `--refresh` run log, it also updates
`BACKLOG.md` #176 so that entry no longer lists `--refresh` as unlogged.

## Outcome

Every logged `plan-tool reconcile-plan --refresh` `detail-reconcile` call
that fails, raises, or returns an exit-0 reply without a usable findings
block leaves one redacted `model_failure_receipt` in that command's run
log, backed by the shared sidecar owner. The same holds for the
`reconcile` / `review` aliases with `--refresh`. The command's printed
outcome, saved findings, grounding re-stamp rule and exit code stay
exactly as they are today.

## Overview

`reconcile-plan --refresh` currently returns before the logged audit.
`cli/review_cmd.py:cmd_review` calls `refresh_plan(path, ctx.repo_root)`
and renders the outcome. `refresh_plan` already accepts `run_logger` and
forwards it to `auto_reconcile.run_auto_reconcile_on_drift`, which already
passes it to `launcher.run_step(..., mode="detail-reconcile")`.
`run_step` already emits the shipped step-scoped receipt when that logger
is complete. The CLI never opens a log and never passes one, so those
calls write none. The shipped audit log uses command `reconcile-plan` and
slug `args.name`; a `--refresh` log reuses that identity.

`refresh_plan` spends Claude only on missing baseline, content drift, or
a still-declared path that vanished from disk. No-drift and a
footprint-only restamp spend none. `create` and `detail` already pass
their run loggers into the same auto-reconcile seam; those receipts are
already shipped. Completeness-audit drift auto-reconcile still passes no
logger and is a later slice.

`--refresh` currently ignores `--dry-run` and still reconciles on drift.
This slice does not start treating that combination as a no-spend path.

## Problem statement

An operator whose `--refresh` reconcile call fails, raises, or returns an
unusable findings reply cannot tell which failure happened or inspect the
reply that produced it. Step-scoped `detail-reconcile` already answers
both questions when a run logger is attached. `--refresh` is this
slice's remaining CLI path that spends those calls with no logger.
Completeness-audit drift auto-reconcile and a walk's follow-on
`detail-reconcile` remain later slices.

## In scope

- The CLI `--refresh` branch of `cmd_review` for `reconcile-plan` and its
  `reconcile` / `review` aliases.
- Opening a run log when that branch spends Claude, and passing that
  logger into `refresh_plan`.
- Reusing the shipped `run_step` step-scoped receipt. No new producer.
- The producer entries in `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and
  `RUNBOOK.md` that currently treat `--refresh` as a silent path of the
  `reconcile-plan` audit producer.
- The source backlog entry in `BUG_BACKLOG.md`, the `--refresh` mention
  in `BACKLOG.md` #176 if a log now exists, and one `changelog.d`
  fragment.
- Existing tests that currently require `--refresh` to call
  `refresh_plan` with no logger.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no
output is `no-response` and writes no sidecar. Whitespace is a real
rejected response. The receipt is delivered, not verified. Classify on
returned `stdout`; retain `_invoker_stats(invoker).final_text or stdout`.

- **Open a log only when `--refresh` spends Claude; pass that logger
  through.** No-drift and footprint-only restamp stay unlogged, matching
  today's no-spend / no-log contract and BACKLOG #176. The CLI does not
  re-implement the drift gate. `refresh_plan` already knows when it will
  call auto-reconcile. Direct `refresh_plan` calls that receive no logger
  stay silent. Completeness-audit drift auto-reconcile stays out of
  scope even though it uses the same seam.
- **Reuse the shipped step-scoped producer unchanged.** Emission stays in
  `run_step` via `_record_reconcile_failure_receipt`. This slice does not
  add a refresh-specific helper, phase, identity, or reason set. Phase
  stays `claude_call`. Sidecars stay under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`. Reasons stay the
  closed set `invoke` / `invoker-raised` / `malformed-findings`.
  `attempt` stays 1. The completeness gate stays the shipped one: a
  logger missing `repo_root`, `slug`, or `run_id` writes none.
- **Captured outcomes stay the shipped `detail-reconcile` contract.**
  A raise is `invoker-raised` and is re-raised after the receipt. Else a
  non-zero exit, including coerced `is_error`, is `invoke`. Else an
  exit-0 reply that fails `findings_output_is_valid` is
  `malformed-findings` and `run_step` still returns exit 0. A usable
  findings reply emits no receipt. Auto-reconcile's current skip,
  continue, save, and restamp rules stay as they are.
- **`--refresh --dry-run` still spends on drift.** Today's refresh branch
  returns before the dry-run check. This slice keeps that spend. A
  logger is attached on that spend so the receipt can be written. This
  slice does not start making `--refresh` a dry-run no-spend path.
- **Ordering and best-effort.** Classify, write the sidecar, emit the
  receipt, then skip, continue, or re-raise as today. Length-zero
  retained reply is handed to the leaf as `None`. A sidecar or receipt
  write failure warns and leaves the printed outcome, saved findings,
  restamp rule, and exit code unchanged.

## Out of scope

- The other remaining producers: completeness-audit drift auto-reconcile,
  a walk's follow-on `detail-reconcile`, walks' `apply_finding` calls,
  and the uncovered completeness paths. Each is its own later plan.
- The shipped `reconcile-plan` semantic-review and `--lessons` receipts.
- BACKLOG #176's remaining unlogged verbs: `jira`, `annotate`, and
  `reconcile-plan-walk`.
- Changing drift classification, scoped-reconcile selection, finding
  save, grounding re-stamp, walk pointers, or exit code.
- Making an unusable exit-0 findings reply a command failure.
- Adding a retry loop.
- Opening a run log on a direct `refresh_plan` call that has none.
- Plan-quota classification. A quota exit stays `invoke`.
- The entry's `Not this effort` list.
- Sidecar retention or cleanup, and a sidecar reader.

## Allowed behavior changes

- Logged `plan-tool reconcile-plan --refresh` and the aliases on that
  path emit a `model_failure_receipt` for each captured rejection of a
  `detail-reconcile` call that `--refresh` starts.
- A retained reply is written under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`.
- A `--refresh` invocation that spends Claude writes one run log.
- Existing tests that require `--refresh` to pass no logger are updated
  to the new contract.

Nothing else changes: stdout, stderr, saved findings, grounding
re-stamp, walk pointers and exit codes stay as they are.

## Allowed reorganization

The `--refresh` branch may open a run log and pass that logger into
`refresh_plan`. `refresh_plan` may receive a logger factory or delayed
opener so the CLI does not duplicate the drift gate. No other
reorganization.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or findings-parse text
  in the run-log JSONL.
- Do not change any `--refresh` printed outcome, saved finding,
  grounding re-stamp, walk pointer or exit code. A failed sidecar write
  never replaces the command's real result.
- Do not add a store, namespace beyond the shipped `_run/<slug>/` path,
  sidecar disposition, shared reason vocabulary, phase or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add a retry loop.
- Do not start treating an unusable exit-0 findings reply as a command
  failure.
- Do not start making `--refresh --dry-run` skip the reconcile.
- Do not open a log on the no-drift or footprint-only restamp paths.
- Do not re-implement the drift gate in the CLI.

## Audit guardrails

- Judge only the `detail-reconcile` calls owned by logged
  `reconcile-plan --refresh`. A missing receipt at any producer named in
  Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not treat a usable findings reply, a no-drift refresh, a
  footprint-only restamp, or a direct `refresh_plan` call with no logger
  as a missing receipt.
- Do not reopen the shipped step-scoped receipt contract except to
  attach the `--refresh` logger that contract already requires.
- Do not ask this slice to finish BACKLOG #176's other unlogged verbs.

## Expected placement

The `--refresh` branch lives in `plan_tool/cli/review_cmd.py:cmd_review`.
`refresh_plan` already forwards `run_logger`. Auto-reconcile already
passes it to `run_step`. Emission stays in `plan_tool/launcher.py`. The
sidecar write stays in `plan_tool/model_response_sidecar.py` and the
event in `plan_tool/run_log.py`. Tests go in `tests/test_refresh.py`,
`tests/test_launcher.py` and `tests/cli/test_review_cmds.py`. Docs go in
`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`,
`BACKLOG.md` and `changelog.d/`.

## Risks

- **The CLI duplicates the drift gate to decide when to log.** The
  delayed-opener allowance keeps that decision inside `refresh_plan`.
- **A no-drift refresh starts writing a run log.** The no-spend / no-log
  fence keeps the hot path unlogged.
- **`--refresh --dry-run` is wrapped in `_run_logged_audit` and loses
  its logger while still spending.** The dry-run preservation rule
  guards this.
- **A new refresh-specific producer drifts from the shipped
  step-scoped contract.** Reuse of `run_step` guards this.
- **JSONL starts holding replies.** The shipped receipt helper never
  writes reply text.
- **A direct `refresh_plan` call without a complete logger starts
  writing files.** Emission stays behind the shipped completeness gate.
- **A receipt turns a failed refresh reconcile into a command
  failure.** The allowed-behavior fence keeps today's exit-0 contract.

## Testing

Deterministic tests with a stubbed invoker prove the Outcome on the
logged `--refresh` path, including one alias: each closed rejection
emits one receipt with the matching reason, phase and sidecar
disposition; a usable findings reply, a no-drift refresh, a
footprint-only restamp, and a missing or incomplete logger emit no
receipt; retained replies, redaction, and unchanged printed outcome /
exit code hold, including when a diagnostic write fails. Existing
refresh tests stay green except those that currently require
`refresh_plan` to be called with no logger.

Bare-plan audit retains this producer reuse, the closed reason set, the
logger pass-through, the spend-only log rule and the dry-run
preservation fence, and defers fixture matrices to detail. The
detail-grounded audit may require the named tests and the docs producer
entries.

## Acceptance criteria

- Each captured rejection on a logged `plan-tool reconcile-plan --refresh`
  `detail-reconcile` call emits exactly one receipt with the reason from
  the shipped step-scoped set, and a `sidecar_path` only when the
  disposition is `written`.
- A non-zero exit is `invoke`. An exit-0 reply without a usable findings
  block is `malformed-findings`. A raised invoker is `invoker-raised`.
  A usable findings reply emits no receipt.
- Receipts use phase `claude_call` and the shipped `_run/<slug>/`
  sidecar namespace.
- Printed outcome, saved findings, grounding re-stamp, walk pointers
  and exit code do not change, including when a diagnostic write fails.
- Length-zero rejected final reply records `no-response` and writes no
  sidecar file; a whitespace-only retained reply is kept.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- A no-drift or footprint-only `--refresh` opens no run log and writes
  no receipt.
- `--refresh --dry-run` still reconciles on drift and still receipts a
  captured rejection.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list
  `--refresh` as covered by the step-scoped producer when a logger is
  attached, and no longer treat `--refresh` as a silent path of the
  `reconcile-plan` audit producer; a `changelog.d` fragment names the
  change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for `reconcile-plan --refresh`, narrows
  the `Files`, `Symptom` and `Remaining slices` lines to the still-open
  reconcile calls and the uncovered completeness paths, updates the
  `Route` readiness sentence so it no longer counts `--refresh` among
  remaining producers, and keeps the `Remaining follow-ups`, `Not this
  effort`, `Approach` and `Seed` lines. It removes the entry only when
  nothing remains. If a `--refresh` run log now exists, the same step
  updates `BACKLOG.md` #176 so that entry no longer lists `--refresh`
  among unlogged verbs.

## Stop / defer

Stop and file separate backlog work if delivery requires changing drift
classification, restamp rules, or completeness-audit logger wiring.
Record any out-of-scope producer or #176 remainder in the existing
backlog entries rather than expanding this plan.

## Deferred

- The later open reconcile calls and uncovered completeness paths, each
  its own later plan.
- Receipts for a direct `refresh_plan` call, once that caller attaches a
  run logger.
- BACKLOG #176's remaining unlogged verbs.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). Remaining slices list
  `reconcile-plan --refresh` first. The resulting plan updates it when
  this slice ships.
- BACKLOG.md #176: `--refresh` opens no log even on drift; a logger
  attached here also gives the call its `model_failure_receipt`. This
  slice opens that log only as the receipt prerequisite.
- `plan_tool/cli/review_cmd.py:cmd_review`: `--refresh` returns
  `_render_refresh(refresh_plan(path, ctx.repo_root), args.name)` before
  `_run_logged_audit`.
- `plan_tool/refresh.py:refresh_plan`: accepts `run_logger` and passes
  it to `run_auto_reconcile_on_drift`. No-drift and footprint-only
  restamp spend no Claude.
- `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift`: calls
  `run_step(..., mode="detail-reconcile", run_logger=run_logger)`.
- `plan_tool/launcher.py:run_step`, `_record_reconcile_failure_receipt`:
  shipped `detail-reconcile` receipts when a complete logger is present.
- `plan_tool/detail.py` and `plan_tool/create.py`: already pass
  `run_logger` into the same auto-reconcile seam.
- `plan_tool/cli/completeness_phases.py`: drift auto-reconcile still
  passes no logger.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`: the
  `reconcile-plan` producer entries still treat `--refresh` as a silent
  path that returns before the logged audit.
- `tests/cli/test_review_cmds.py:test_refresh_calls_entry_point_with_repo_root`:
  currently pins `refresh_plan` called with two positional args and
  `kwargs == {}`.
- `tests/test_refresh.py`: direct `refresh_plan` calls with no logger.
- `docs/implementation-plans/plan-seeds/archive/verify-all-deep-model-failure-receipts.replaced.md`:
  the previous slice's settled receipt decisions.
