> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Reconcile Plan Walk Detail Reconcile Model Failure Receipts
intent: Every follow-on `detail-reconcile` call started by a logged standalone `plan-tool
  reconcile-plan-walk` that fails, raises, or returns an exit-0 reply without a usable
  findings block leaves one redacted `model_failure_receipt` in that command's run
  log, backed by the shared sidecar owner. The same holds for the `reconcile-walk`
  / `review-walk` aliases. The walk's printed result, saved findings, apply outcomes
  and exit code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/reconcile-plan-walk-detail-reconcile-model-failure-receipts.md
steps:
- id: 1
  intent: Attach a complete run logger on the only reconcile-plan-walk path that can
    spend follow-on detail-reconcile calls but today passes none.
  files:
  - plan_tool/cli/review_cmd.py
  - tests/test_review_walk.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/01-cmd-review-walk-open-runlogwriter-when.md
  status: done
  description: 'In `cmd_review_walk`, open a `RunLogWriter` when a TTY standalone
    walk builds `_build_review_action_fn` (`plan_path` resolved, after validation/empty-save/remote/non-TTY
    early exits): `command` `reconcile-plan-walk`, `slug` `args.name`, `plan_path`,
    `argv`, and walk flags (`rewalk`, `include_info`, structural-remedy flags). Pass
    that logger into `_build_review_action_fn` so follow-on `detail-reconcile` `run_step`
    calls reuse the shipped `_record_reconcile_failure_receipt` in `launcher.py` unchanged.
    Track `rc` for every return path. Wrap the logged walk in `try`/`finally`. On
    `KeyboardInterrupt`, set `rc=130` and `error="interrupted"`, then raise `SystemExit(130)`,
    matching `_run_logged_audit` in the same file. `finally` calls `run_end` with
    `outcome="success"` only when `rc == 0`, otherwise `outcome="error"`, and passes
    the tracked `rc` and error. Leave validation exits, empty saves, remote skip-only
    walks, non-TTY report-only walks, `plan_path is None` (no action handler), and
    `cmd_review`/`reconcile.py` already-logged walks untouched — no second log. This
    path only appends run-log JSONL and may trigger existing sidecar writes via `run_step`;
    it does not delete, truncate, or overwrite walk findings, saved reviews, or operator
    stdout/stderr. Land the walk log lifecycle tests in `tests/test_review_walk.py`
    with this step: TTY `run_logger` on the builder, `run_start`/`run_end` only when
    an action handler is built, no log on no-spend paths, and interrupt `rc=130`.
    Receipt-matrix tests stay in step 2.'
- id: 2
  intent: Prove the outcome and no-spend fences with deterministic tests before docs
    claim the slice shipped.
  files:
  - tests/test_review_walk.py
  - tests/cli/test_review_actions.py
  - tests/cli/test_review_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: standalone walk opens a run log and forwards it into `_build_review_action_fn`
  detail: docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/02-pin-standalone-reconcile-plan-walk.md
  status: done
  description: 'Pin standalone `reconcile-plan-walk` logging and step-scoped `detail-reconcile`
    receipts with stubbed invokers (reuse helpers/fixtures from `tests/cli/test_review_cmds.py`
    refresh receipt tests where they fit): on a logged TTY walk, each closed rejection
    (`invoke`, `invoker-raised`, `malformed-findings`) emits one `model_failure_receipt`
    with phase `claude_call` and the shipped sidecar rules; a length-zero retained
    reply keeps `reason` in that trio and records `sidecar_disposition` `no-response`
    with no sidecar file; a whitespace-only retained reply writes a sidecar; usable
    findings, saved `detail-reconcile` reuse, an incomplete logger, and diagnostic-write
    failure leave printed walk outcome and exit code unchanged; JSONL holds no raw
    reply text. Step 1 already lands the `test_review_walk.py` lifecycle cases (`run_logger`
    on the builder, log only when an action handler is built, no-spend silence, unresolved
    plan, interrupt `rc=130`); this step does not re-author them. Assert `reconcile-plan`
    inline walks still use the existing command logger and create no `reconcile-plan-walk`
    JSONL. Drive the receipt matrix through `main([...,''reconcile-plan-walk'',...])`
    in `test_review_cmds.py`; dispatch/detail-reconcile seams in `test_review_actions.py`
    as needed. No new runtime dependencies.'
- id: 3
  intent: Record where operators should look for receipts and mark this backlog slice
    shipped.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  - BACKLOG.md
  creates:
  - changelog.d/reconcile-plan-walk-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 2
  depends_on_notes:
    2: tests pin the logging and receipt behavior the docs and backlog entries describe
  detail: docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/03-update-producer-docs-data-contract-md.md
  status: done
  description: 'Update producer docs: in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`,
    and `RUNBOOK.md`, name logged standalone `reconcile-plan-walk` follow-on `detail-reconcile`
    as covered by the shipped step-scoped receipt when a complete logger is attached;
    correct `RUNBOOK.md` verb-table/claude-spend wording so it matches walk apply
    dispatch without editing argparse help. Add `changelog.d/reconcile-plan-walk-model-failure-receipts.md`.
    Close the slice in `BUG_BACKLOG.md` (dated shipped line for standalone-walk follow-on
    `detail-reconcile`, narrow `Files`/`Symptom`/`Remaining slices`/`Route` to still-open
    producers). If a walk log now exists, drop `reconcile-plan-walk` from `BACKLOG.md`
    #176''s unlogged-verb list, and drop that entry''s Test pin sentence that tells
    readers to add `reconcile-plan-walk` to `CALLER_BOUND_SITES` — this slice does
    not add a command-level bind in `cmd_review_walk`. Non-code step: `enforce_step_tests`
    does not apply; verify with reviewer checks — cited doc paths exist, producer
    bullets agree with step 1 wiring, backlog diffs match acceptance criteria, `uv
    run pytest` for step 2 tests green.'
---
# Reconcile Plan Walk Detail Reconcile Model Failure Receipts

## Overview

Standalone `reconcile-plan-walk` currently opens no run log.
`cli/review_cmd.py:cmd_review_walk` builds
`_build_review_action_fn` without `run_logger` when a TTY walk has a
resolved plan path. That builder already forwards `run_logger` into
`_dispatch_detail_reconcile`, which already calls
`launcher.run_step(..., mode="detail-reconcile", run_logger=run_logger)`.
`run_step` already emits the shipped step-scoped receipt when that
logger is complete. The standalone walk never opens a log and never
passes one, so those follow-on calls write none.

Logged walks already pass a logger and already receipt. `cmd_review`
passes the `reconcile-plan` audit logger into both of its walk builders.
`detail --reconcile`, `run --reconcile`, saved-reconcile reuse, and the
reconcile iterate loop pass their command loggers the same way. Nested
follow-on sub-walks already forward the parent builder's `run_logger`.
Those paths are already shipped.

A TTY standalone walk with a resolved plan path may spend Claude: the
operator can dispatch a follow-on `detail-reconcile`, `apply_finding`,
`generate_detail`, or a structural bridge. Validation exits, empty
saves, remote skip-only walks, non-TTY report-only walks, and a walk
whose plan path did not resolve spend none and stay unlogged. Reusing a
saved `detail-reconcile` spends no new `run_step` for that reuse.

`apply_finding` already records call events when a logger is attached.
This slice attaches the walk logger so the follow-on reconcile can
receipt. Walk `apply_finding` receipts remain a later slice.

## Problem statement

An operator whose standalone walk follow-on `detail-reconcile` fails,
raises, or returns an unusable findings reply cannot tell which failure
happened or inspect the reply that produced it. Step-scoped
`detail-reconcile` already answers both questions when a run logger is
attached. The standalone walk is this slice's remaining caller that
spends those calls with no logger. Walk `apply_finding` receipts and
the uncovered completeness paths remain later slices.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no
output keeps `reason` in the shipped trio and records
`sidecar_disposition` `no-response`, writing no sidecar. Whitespace is a real
rejected response. The receipt is delivered, not verified. Classify on
returned `stdout`; retain `_invoker_stats(invoker).final_text or stdout`.

- **Open a log when the standalone TTY walk may spend; pass that logger
  through.** The walk cannot know in advance which finding the operator
  will apply. Opening the log when `cmd_review_walk` builds an action
  handler matches BACKLOG #176's "log exists iff the verb may spend
  Claude" rule. Validation, empty-save, remote skip-only, non-TTY
  report-only, and unresolved-plan-path walks stay unlogged. Direct
  builder calls that receive no logger stay silent. Already-logged
  walks keep their existing command logger; this slice does not open a
  second log for them.
- **Reuse the shipped step-scoped producer unchanged.** Emission stays in
  `run_step` via `_record_reconcile_failure_receipt`. This slice does not
  add a walk-specific helper, phase, identity, or reason set. Phase
  stays `claude_call`. Sidecars stay under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`. Reasons stay the
  closed set `invoke` / `invoker-raised` / `malformed-findings`.
  `attempt` stays 1. The completeness gate stays the shipped one: a
  logger missing `repo_root`, `slug`, or `run_id` writes none. The new
  log uses command `reconcile-plan-walk` and slug `args.name`.
- **Captured outcomes stay the shipped `detail-reconcile` contract.**
  A raise is `invoker-raised` and is re-raised after the receipt. Else a
  non-zero exit, including coerced `is_error`, is `invoke`. Else an
  exit-0 reply that fails `findings_output_is_valid` is
  `malformed-findings` and `run_step` still returns exit 0. A usable
  findings reply emits no receipt. The walk's current skip, continue,
  save, reuse, and apply-failed rules stay as they are. A follow-on
  `LauncherError` or non-zero exit still marks the finding failed and
  continues the walk. `cmd_review_walk` still returns 0 after a
  completed TTY walk.
- **The new log records the walk's real end.** Track `rc` for every
  return path. On `KeyboardInterrupt`, set `rc=130` and
  `error="interrupted"`, write `run_end` with `outcome="error"`, then
  raise `SystemExit(130)`, matching `_run_logged_audit`. Every other
  path writes `run_end` with the tracked rc. This slice does not change
  walk prompts, apply outcomes, or the command's ordinary result exit
  codes. Interrupt on a logged walk exits 130, the same logged-verb
  contract.
- **Ordering and best-effort.** Classify, write the sidecar, emit the
  receipt, then skip, continue, or re-raise as today. Length-zero
  retained reply is handed to the leaf as `None`. A sidecar or receipt
  write failure warns and leaves the printed walk result, saved
  findings, apply outcomes, and exit code unchanged.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or findings-parse text
  in the run-log JSONL.
- Do not change any walk printed result, saved finding, apply outcome
  or exit code. A failed sidecar write never replaces the command's
  real result.
- Do not add a store, namespace beyond the shipped `_run/<slug>/` path,
  sidecar disposition, shared reason vocabulary, phase or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add a retry loop.
- Do not start treating an unusable exit-0 findings reply as a command
  failure.
- Do not open a second run log for an already-logged walk.
- Do not open a run log on a standalone walk that cannot spend Claude.

## Audit guardrails

- Judge only the follow-on `detail-reconcile` calls owned by a logged
  standalone `reconcile-plan-walk`. A missing receipt at any producer
  named in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not treat a usable findings reply, saved `detail-reconcile` reuse,
  a validation or empty-save exit, a remote skip-only walk, a non-TTY
  report-only walk, an unresolved plan path, or a direct builder call
  with no logger as a missing receipt.
- Do not reopen the shipped step-scoped receipt contract except to
  attach the standalone-walk logger that contract already requires.
- Do not ask this slice to finish walk `apply_finding` receipts, the
  uncovered completeness paths, or BACKLOG #176's remaining `jira`
  verb.

## Expected placement

The standalone walk lives in `plan_tool/cli/review_cmd.py:cmd_review_walk`.
`_build_review_action_fn` and `_dispatch_detail_reconcile` already
forward `run_logger`. Emission stays in `plan_tool/launcher.py`. The
sidecar write stays in `plan_tool/model_response_sidecar.py` and the
event in `plan_tool/run_log.py`. Tests go in `tests/test_review_walk.py`,
`tests/cli/test_review_actions.py` and `tests/cli/test_review_cmds.py`.
Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`,
`BUG_BACKLOG.md`, `BACKLOG.md` and `changelog.d/`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). Remaining slices list
  a walk's follow-on `detail-reconcile` when that walk carries no logger.
  The resulting plan updates it when this slice ships.
- `plan_tool/cli/review_cmd.py:cmd_review_walk`: standalone walk; TTY
  path builds `_build_review_action_fn` with no `run_logger` and opens
  no `RunLogWriter`. Remote skip-only and non-TTY report-only paths
  build no action handler. `plan_path is None` leaves `action_fn` as
  `None`.
- `plan_tool/cli/review_cmd.py:cmd_review`: both walk builders already
  pass `run_logger`.
- `plan_tool/cli/reconcile.py`: saved-reuse, save-and-walk, and iterate
  walk builders already pass `run_logger`.
- `plan_tool/cli/review_actions.py:_build_review_action_fn` /
  `_dispatch_detail_reconcile`: already forward `run_logger` into
  `run_step(..., mode="detail-reconcile")` and into nested sub-walk
  builders.
- `plan_tool/launcher.py:run_step`, `_record_reconcile_failure_receipt`:
  shipped `detail-reconcile` receipts when a complete logger is present.
  A raise is re-raised after the receipt. `malformed-findings` still
  returns exit 0.
- `plan_tool/launcher.py:apply_finding`: already writes call events when
  `run_logger` is present; it does not emit `model_failure_receipt`.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`: step-scoped
  reconcile receipts name logged `--refresh` and completeness-audit
  drift auto-reconcile; they do not name standalone
  `reconcile-plan-walk`. `RUNBOOK.md`'s verb table currently says
  `reconcile-plan-walk` spends no Claude.
- `BACKLOG.md` #176: still lists `reconcile-plan-walk` among verbs that
  open no run log. `annotate` already opens a log; `jira` still does
  not.
- `tests/test_review_walk.py:TestCliReviewWalkSubcommand.test_cmd_review_walk_tty_keeps_full_policy_and_action_setup`:
  drives a TTY standalone walk and stubs the action builder. No current
  test pins omission of `run_logger` on that call.
- `docs/implementation-plans/plan-seeds/archive/completeness-audit-drift-model-failure-receipts.replaced.md`:
  the previous slice's settled receipt decisions.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other remaining producers: walk `apply_finding` receipts, and the
  uncovered completeness paths. Each is its own later plan.
- Receipts for already-logged walks: `reconcile-plan`, `detail
  --reconcile`, `run --reconcile`, saved-reconcile reuse, and the
  reconcile iterate loop.
- Opening a run log for `jira`, or finishing BACKLOG #176 beyond
  dropping `reconcile-plan-walk` if this slice opens that log.
- Changing follow-on reuse, save, nested-walk, non-TTY, or apply-failed
  rules.
- Making an unusable exit-0 findings reply a command failure.
- Adding a retry loop.
- Plan-quota classification. A quota exit stays `invoke`.
- The entry's `Not this effort` list.
- Sidecar retention or cleanup, and a sidecar reader.
- Rewriting the parser help text that currently says the walk makes no
  Claude call.

## Risks

- **An already-logged walk starts writing receipts into a second log.**
  Those walks keep their existing command logger. This slice opens a
  log only for the standalone walk that currently has none.
- **A new walk-specific producer drifts from the shipped step-scoped
  contract.** Reuse of `run_step` guards this.
- **JSONL starts holding replies.** The shipped receipt helper never
  writes reply text.
- **A helper call without a complete logger starts writing files.**
  Emission stays behind the shipped completeness gate.
- **A receipt turns a failed follow-on reconcile into a different walk
  result or exit code.** The allowed-behavior fence keeps today's walk
  contract.
- **A no-spend walk starts writing a log.** Validation, empty-save,
  remote skip-only, non-TTY report-only, and unresolved-plan-path
  walks stay unlogged.

## Testing

Deterministic tests with a stubbed invoker prove the Outcome on a logged
standalone TTY `reconcile-plan-walk`: each closed rejection on a
follow-on `detail-reconcile` emits one receipt with the matching reason
from the shipped trio, phase and sidecar disposition, including
`sidecar_disposition` `no-response` for a length-zero retained reply; a
whitespace-only retained reply writes a sidecar; a usable findings
reply, saved-reconcile reuse, a no-spend walk path, and a missing or
incomplete logger emit no receipt; retained replies, redaction, and
unchanged printed walk result
/ exit code hold, including when a diagnostic write fails. Existing
standalone-walk tests stay green. Already-logged walks keep their
current logger and are not re-proven here except to show this slice
opens no second log.

Bare-plan audit retains this producer reuse, the closed reason set, the
logger attach, and the no-spend silence fence, and defers fixture
matrices to detail. The detail-grounded audit may require the named
tests and the docs producer entries.

## Acceptance criteria

- Each captured rejection on a logged standalone
  `reconcile-plan-walk` follow-on `detail-reconcile` call emits exactly
  one receipt with the reason from the shipped step-scoped set, and a
  `sidecar_path` only when the disposition is `written`.
- A non-zero exit is `invoke`. An exit-0 reply without a usable findings
  block is `malformed-findings`. A raised invoker is `invoker-raised`.
  A usable findings reply emits no receipt.
- Receipts use phase `claude_call` and the shipped `_run/<slug>/`
  sidecar namespace. The new log uses command `reconcile-plan-walk`.
- Printed walk result, saved findings, apply outcomes and ordinary
  result exit codes do not change, including when a diagnostic write
  fails. A logged walk interrupt records `run_end` with `rc=130`,
  `outcome="error"`, and `error="interrupted"`, then exits 130.
- Length-zero rejected final reply keeps `reason` as `invoke` or
  `malformed-findings`, records `sidecar_disposition` `no-response`,
  and writes no sidecar file; a whitespace-only retained reply is kept.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- Validation, empty-save, remote skip-only, non-TTY report-only, and
  unresolved-plan-path walks open no log and emit no receipt.
- Saved `detail-reconcile` reuse emits no new follow-on receipt.
- An already-logged walk still uses its existing command logger and
  does not open a second log.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list
  standalone `reconcile-plan-walk` follow-on `detail-reconcile` as
  covered by the step-scoped producer when a logger is attached; a
  `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for standalone-walk follow-on
  `detail-reconcile`, narrows the `Files`, `Symptom` and `Remaining
  slices` lines to the still-open reconcile calls and the uncovered
  completeness paths, updates the `Route` readiness sentence so it no
  longer counts this walk follow-on among remaining producers, and
  keeps the `Remaining follow-ups`, `Not this effort`, `Approach` and
  `Seed` lines. It removes the entry only when nothing remains. If a
  walk run log now exists, `BACKLOG.md` #176 no longer lists
  `reconcile-plan-walk` among verbs that open no run log, and that
  entry's Test pin no longer tells readers to add the walk to
  `CALLER_BOUND_SITES`. Walk model calls stay callee-bound through
  existing `launcher.run_step` and `launcher.apply_finding` sinks.

## Deferred

- Walk `apply_finding` receipts, once this walk logger exists.
- The uncovered completeness paths, each its own later plan.
- BACKLOG #176's remaining `jira` verb.
