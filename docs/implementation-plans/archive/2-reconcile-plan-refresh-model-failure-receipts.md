> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Reconcile Plan Refresh Model Failure Receipts
intent: Every logged `plan-tool reconcile-plan --refresh` `detail-reconcile` call
  that fails, raises, or returns an exit-0 reply without a usable findings block leaves
  one redacted `model_failure_receipt` in that command's run log, backed by the shared
  sidecar owner. The same holds for the `reconcile` / `review` aliases with `--refresh`.
  The command's printed outcome, saved findings, grounding re-stamp rule and exit
  code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/reconcile-plan-refresh-model-failure-receipts.md
steps:
- id: 1
  intent: Let the drift gate inside `refresh_plan` decide when Claude will run so
    the CLI does not re-implement that gate just to open a run log.
  files:
  - plan_tool/refresh.py
  - tests/test_refresh.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/01-optional-keyword-only-run-logger-opener.md
  status: done
  description: Add an optional keyword-only `run_logger_opener` callable to `plan_tool/refresh.py:refresh_plan`
    that opens a run logger only when a `detail-reconcile` call is about to spend
    Claude. Entering the auto-reconcile tail is not enough; `run_auto_reconcile_on_drift`
    returns without `run_step` when no drifted file maps to a plan step. If `run_logger`
    is already set, use it and never call the opener. If neither is provided, keep
    today's silent behavior for direct callers. Do not call the opener on the fast
    no-drift return, on the footprint-only `write_grounding` restamp branch that skips
    reconcile, or on a reconcile tail that spends no Claude — those paths must stay
    free of opener side effects. Cache the opened logger for the rest of the call.
    Extend `tests/test_refresh.py` with cases that assert the resolved logger is forwarded
    on content-drift and no-baseline paths that spend, that no-drift, footprint-only
    restamp, and a zero-spend reconcile tail never call the opener, that a direct
    call without opener or logger passes `run_logger=None`, and that when both `run_logger`
    and opener are supplied the explicit logger wins. Preserve `write_grounding`,
    `save_review` via auto-reconcile, and telemetry `record_drift_gate` behavior unchanged
    on every branch.
- id: 2
  intent: Attach a complete run logger on the logged `reconcile-plan --refresh` path
    so drift reconcile calls can reuse the existing step-scoped failure receipts.
  files:
  - plan_tool/cli/review_cmd.py
  - tests/cli/test_review_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies `run_logger_opener` and the contract that the opener fires only when
      a `detail-reconcile` call is about to spend Claude.
  detail: docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/02-wire-refresh-early-return-branch-plan.md
  status: done
  description: 'Wire the `--refresh` early-return branch in `plan_tool/cli/review_cmd.py:cmd_review`
    so it passes a lazy `run_logger_opener` into `refresh_plan`, opens `RunLogWriter.start`
    with `command` `reconcile-plan`, run-log slug `args.name`, resolved `plan_path`,
    `argv`, and flags including `refresh: True` (read dry-run via `getattr(args, "dry_run",
    False)` for the flags dict only), and closes the log in a `finally` with the same
    `run_end` outcome and KeyboardInterrupt→130 handling as `_run_logged_audit`. Keep
    returning through `_render_refresh` with unchanged stdout, stderr, and exit codes.
    This branch must still run before reuse-prompt and `review_plan_full`, and must
    not apply `_run_logged_audit`''s dry-run no-log rule — `--refresh --dry-run` still
    reconciles on drift and must still open a log when the opener fires. Update `tests/cli/test_review_cmds.py::TestCmdReviewRefreshBranch::test_refresh_calls_entry_point_with_repo_root`
    so it expects the opener kwarg (or a forwarded complete logger) instead of empty
    kwargs. Do not change `plan_tool/launcher.py` or add receipt emission here — reuse
    the shipped `run_step` producer unchanged.'
- id: 3
  intent: Prove the operator-facing `--refresh` path emits the same redacted receipts
    as other logged `detail-reconcile` calls.
  files:
  - tests/cli/test_review_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: CLI must open the run log and pass the opener before these cases can observe
      receipts.
  detail: docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/03-integration-coverage-tests-cli-test.md
  status: done
  description: Add integration coverage in `tests/cli/test_review_cmds.py` (new class
    beside `TestReconcilePlanCmdRunLogReceipts`, reusing `_reconcile_run_log_paths`,
    `_read_reconcile_cmd_events`, `_receipts`, `_assert_no_rejected_text_in_jsonl`,
    and the invoker stub helpers) that drives real `main([...])` for `reconcile-plan
    <slug> --refresh` and one alias (`review --refresh`) against a registered plan
    with drift, stubbing the shell invoker used by `run_step` mode `detail-reconcile`.
    Assert each closed rejection emits exactly one `model_failure_receipt` with `phase`
    `claude_call` and the matching step-scoped reason (`invoke`, `invoker-raised`,
    `malformed-findings`), usable findings emit no receipt, `invoke` and `malformed-findings`
    keep today's exit `0`, `invoker-raised` still fails the command after the receipt,
    rejected reply text never appears in JSONL, and sidecars live under `.plan-tool/parse-failures/_run/<slug>/`
    when disposition is `written`. A length-zero retained reply keeps that same reason
    and records `sidecar_disposition` `no-response` with no sidecar file. Cover no-drift,
    footprint-only restamp, and a zero-spend reconcile tail producing no JSONL under
    `.plan-tool/runs/`, `--refresh --dry-run` still emitting receipts when reconcile
    spends, a missing or incomplete logger producing neither sidecar nor receipt,
    receipt `OSError` leaving printed outcome and exit code unchanged, and at least
    one sidecar-before-receipt ordering assert mirroring the reconcile audit tests.
    Do not edit `tests/test_launcher.py` — existing `TestRunStepReconcileFailureReceipts`
    remains the producer contract proof because this slice adds no launcher code.
- id: 4
  intent: Keep the data contract and runbooks aligned with logged `--refresh` receipts
    so future audits do not treat drift reconcile as uncovered.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  creates:
  - changelog.d/reconcile-plan-refresh-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 2
  depends_on_notes:
    2: Docs must describe the spend-gated opener and CLI logging behavior that step
      2 ships.
  detail: docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/04-update-producer-documentation-so.md
  status: done
  description: Update producer documentation so operators and audits no longer treat
    `reconcile-plan --refresh` as a silent path. In `DATA_CONTRACT.md`, revise the
    step-scoped reconcile bullet and the `reconcile-plan` audit bullet to state that
    `--refresh` writes `detail-reconcile` receipts into a `reconcile-plan` run log
    only when a complete logger was opened on a spend path, while no-drift, footprint-only
    restamp, and a zero-spend reconcile tail still open no log. In `docs/OPERATIONS.md`
    and `RUNBOOK.md`, replace the lines that say `--refresh` opens no receipt path
    with the spend-gated logging and receipt rules (phase `claude_call`, reasons `invoke`
    / `invoker-raised` / `malformed-findings`, sidecars under `_run/<slug>/`). Add
    `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` naming the change.
    No production code edits.
- id: 5
  intent: Record that the `--refresh` producer slice shipped so the cross-command
    receipt backlog and run-log gap list stay truthful.
  files:
  - BUG_BACKLOG.md
  - BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 3
  - 4
  depends_on_notes:
    3: Integration tests are the evidence this slice actually closes.
    4: Operator docs should match the backlog claim before the entry is narrowed.
  detail: docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/05-update-backlog-bookkeeping-this-shipped.md
  status: done
  description: 'Update backlog bookkeeping for this shipped slice. Edit `BUG_BACKLOG.md`
    entry "Model-backed commands do not share one complete terminal failure receipt":
    add a dated shipped line for `reconcile-plan --refresh`, remove `--refresh` from
    `Files`, `Symptom`, `Remaining slices`, and the `Route` readiness sentence where
    it still counts an open producer, and narrow remaining text to the still-open
    reconcile calls and uncovered completeness paths while keeping `Remaining follow-ups`,
    `Not this effort`, `Approach`, and `Seed` intact; remove the entry only if nothing
    remains open. Edit `BACKLOG.md` #176 so `--refresh` is no longer listed among
    verbs that open no run log when drift reconcile spends, while leaving `jira`,
    `reconcile-plan-walk`, and any other still-unlogged verbs called out there. No
    production code edits.'
---
# Reconcile Plan Refresh Model Failure Receipts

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

`refresh_plan` spends Claude only when auto-reconcile actually calls
`run_step`: missing baseline, content drift, or a still-declared path
that vanished from disk, and only when at least one drifted file maps to
a plan step. No-drift, a footprint-only restamp, and a reconcile tail
with no mapped step spend none. `create` and `detail` already pass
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

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no
output is `no-response` and writes no sidecar. Whitespace is a real
rejected response. The receipt is delivered, not verified. Classify on
returned `stdout`; retain `_invoker_stats(invoker).final_text or stdout`.

- **Open a log only when `--refresh` spends Claude; pass that logger
  through.** No-drift, footprint-only restamp, and a reconcile tail that
  maps no drifted file to a plan step stay unlogged, matching today's
  no-spend / no-log contract and BACKLOG #176. The CLI does not
  re-implement the drift gate. `refresh_plan` already knows when it will
  call auto-reconcile; the opener still waits until a `detail-reconcile`
  call is about to spend, because auto-reconcile can return without
  `run_step`. Direct `refresh_plan` calls that receive no logger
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
- Do not open a log on the no-drift path, the footprint-only restamp
  path, or a reconcile tail that spends no Claude.
- Do not re-implement the drift gate in the CLI.

## Audit guardrails

- Judge only the `detail-reconcile` calls owned by logged
  `reconcile-plan --refresh`. A missing receipt at any producer named in
  Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not treat a usable findings reply, a no-drift refresh, a
  footprint-only restamp, a reconcile tail that spends no Claude, or a
  direct `refresh_plan` call with no logger as a missing receipt.
- Do not reopen the shipped step-scoped receipt contract except to
  attach the `--refresh` logger that contract already requires.
- Do not ask this slice to finish BACKLOG #176's other unlogged verbs.

## Expected placement

The `--refresh` branch lives in `plan_tool/cli/review_cmd.py:cmd_review`.
`refresh_plan` already forwards `run_logger`. Auto-reconcile already
passes it to `run_step`. Emission stays in `plan_tool/launcher.py`. The
sidecar write stays in `plan_tool/model_response_sidecar.py` and the
event in `plan_tool/run_log.py`. Tests go in `tests/test_refresh.py` and
`tests/cli/test_review_cmds.py`. `tests/test_launcher.py` remains the
existing producer-contract proof and is not a change target for this
slice. Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`,
`BUG_BACKLOG.md`, `BACKLOG.md` and `changelog.d/`.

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

## Steps

See the `steps:` block in the frontmatter.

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

## Risks

- **The CLI duplicates the drift gate to decide when to log.** The
  delayed-opener allowance keeps that decision inside `refresh_plan`.
- **A no-drift refresh, or a reconcile tail that maps no step, starts
  writing a run log.** The no-spend / no-log fence keeps those paths
  unlogged.
- **`--refresh --dry-run` is wrapped in `_run_logged_audit` and loses
  its logger while still spending.** The dry-run preservation rule
  guards this.
- **A new refresh-specific producer drifts from the shipped
  step-scoped contract.** Reuse of `run_step` guards this.
- **JSONL starts holding replies.** The shipped receipt helper never
  writes reply text.
- **A direct `refresh_plan` call without a complete logger starts
  writing files.** Emission stays behind the shipped completeness gate.
- **A receipt turns an `invoke` or `malformed-findings` refresh
  reconcile into a command failure.** The allowed-behavior fence keeps
  today's exits: those two stay `0`, and `invoker-raised` still fails
  the command after the receipt.

## Testing

Deterministic tests with a stubbed invoker prove the Outcome on the
logged `--refresh` path, including one alias: each closed rejection
emits one receipt with the matching reason, phase and sidecar
disposition; a usable findings reply, a no-drift refresh, a
footprint-only restamp, a zero-spend reconcile tail, and a missing or
incomplete logger emit no receipt; retained replies, redaction, and
unchanged printed outcome hold, including when a diagnostic write fails.
`invoke` and `malformed-findings` keep today's exit `0`; `invoker-raised`
still exits non-zero after the receipt. Existing refresh tests stay green
except those that currently require `refresh_plan` to be called with no
logger.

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
  `invoke` and `malformed-findings` stay exit `0`; `invoker-raised`
  still exits non-zero after the receipt.
- A length-zero rejected final reply keeps its step-scoped `reason` and
  records `sidecar_disposition` `no-response` with no sidecar file; a
  whitespace-only retained reply is kept.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- A no-drift `--refresh`, a footprint-only restamp, or a reconcile tail
  that spends no Claude opens no run log and writes no receipt.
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

## Deferred

- The later open reconcile calls and uncovered completeness paths, each
  its own later plan.
- Receipts for a direct `refresh_plan` call, once that caller attaches a
  run logger.
- BACKLOG #176's remaining unlogged verbs.
