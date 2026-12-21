> **Replaced**: this file has been superseded by `docs/implementation-plans/2-reconcile-plan-walk-detail-reconcile-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for a standalone walk's follow-on detail-reconcile

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the next remaining open-reconcile slice, a
walk's follow-on `detail-reconcile` call when that walk carries no logger
(`plan_tool/cli/review_cmd.py:cmd_review_walk`). Not promoted to Jira.
The resulting plan updates that entry when this slice ships. If this
slice opens a `reconcile-plan-walk` run log, it also updates
`BACKLOG.md` #176 so that entry no longer lists `reconcile-plan-walk`
as unlogged.

## Outcome

Every follow-on `detail-reconcile` call started by a logged standalone
`plan-tool reconcile-plan-walk` that fails, raises, or returns an exit-0
reply without a usable findings block leaves one redacted
`model_failure_receipt` in that command's run log, backed by the shared
sidecar owner. The same holds for the `reconcile-walk` / `review-walk`
aliases. The walk's printed result, saved findings, apply outcomes and
exit code stay exactly as they are today.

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

## In scope

- The standalone `cmd_review_walk` path for `reconcile-plan-walk` and
  its `reconcile-walk` / `review-walk` aliases.
- Opening a run log when that TTY walk builds an action handler, and
  passing that logger into `_build_review_action_fn`.
- Reusing the shipped `run_step` step-scoped receipt. No new producer.
- The producer entries in `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and
  `RUNBOOK.md` that currently describe step-scoped reconcile receipts
  without naming this standalone walk. `RUNBOOK.md` currently also
  says the walk spends no Claude.
- The source backlog entry in `BUG_BACKLOG.md`, the
  `reconcile-plan-walk` mention in `BACKLOG.md` #176 if a log now
  exists, and one `changelog.d` fragment.
- Existing standalone-walk tests that drive `cmd_review_walk`.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no
output is `no-response` and writes no sidecar. Whitespace is a real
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
- **The new log records the walk's real end.** `run_end` uses the body's
  real rc, including an interrupt, matching other logged CLI verbs.
  This slice does not change walk prompts, apply outcomes, or the
  command's exit code.
- **Ordering and best-effort.** Classify, write the sidecar, emit the
  receipt, then skip, continue, or re-raise as today. Length-zero
  retained reply is handed to the leaf as `None`. A sidecar or receipt
  write failure warns and leaves the printed walk result, saved
  findings, apply outcomes, and exit code unchanged.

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

## Allowed behavior changes

- A standalone TTY `reconcile-plan-walk` that builds an action handler
  writes one run log under `.plan-tool/runs/<plan-slug>/`.
- That logged walk emits a `model_failure_receipt` for each captured
  rejection of a follow-on `detail-reconcile` call it starts.
- A retained reply is written under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`.
- Attaching the walk logger may also record `apply_finding` call events
  that `apply_finding` already writes when a logger is present.

Nothing else changes: stdout, stderr, saved findings, apply outcomes,
and exit codes stay as they are.

## Allowed reorganization

`cmd_review_walk` may open a run log and pass it into
`_build_review_action_fn`. No other reorganization.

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
follow-on `detail-reconcile` emits one receipt with the matching reason,
phase and sidecar disposition; a usable findings reply, saved-reconcile
reuse, a no-spend walk path, and a missing or incomplete logger emit no
receipt; retained replies, redaction, and unchanged printed walk result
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
- Printed walk result, saved findings, apply outcomes and exit code do
  not change, including when a diagnostic write fails.
- Length-zero rejected final reply records `no-response` and writes no
  sidecar file; a whitespace-only retained reply is kept.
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
  `reconcile-plan-walk` among verbs that open no run log.

## Stop / defer

Stop and file separate backlog work if delivery requires changing
follow-on reuse, walk apply outcomes, or already-logged walk logger
wiring. Record any out-of-scope producer in the existing backlog
entries rather than expanding this plan.

## Deferred

- Walk `apply_finding` receipts, once this walk logger exists.
- The uncovered completeness paths, each its own later plan.
- BACKLOG #176's remaining `jira` verb.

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
