---
format_version: 1
title: Completeness Audit Drift Model Failure Receipts
intent: Every logged `plan-tool completeness-audit --iterate` drift `detail-reconcile`
  call that fails, raises, or returns an exit-0 reply without a usable findings block
  leaves one redacted `model_failure_receipt` in that command's run log, backed by
  the shared sidecar owner. The command's printed halt, saved findings, drift-halt
  rule and exit code stay exactly as they are today. `invoke` and `malformed-findings`
  still halt on drift with today's exit `2`; `invoker-raised` still fails the command
  after the receipt.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/completeness-audit-drift-model-failure-receipts.md
steps:
- id: 1
  intent: Let logged standalone `completeness-audit --iterate` drift auto-reconcile
    use the same run log the loop already opened.
  files:
  - plan_tool/cli/completeness_phases.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/01-pass-iterate-loop-existing-run-logger.md
  status: done
  description: 'Pass the iterate loop''s existing `run_logger` into both pre-apply
    and post-apply `_run_auto_reconcile_on_drift` calls in `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop`,
    matching `plan_tool/cli/reconcile.py:_iterate_reconcile_loop`, `plan_tool/create.py`,
    and `plan_tool/detail.py`. When `run_logger` is `None` (nested tail with `_suppress_run_log`,
    or a caller with no logger), auto-reconcile stays silent. Reuse the shipped `run_step`
    / `_record_reconcile_failure_receipt` producer unchanged — do not open a second
    run log, alter drift halt, saved findings, or exit codes. Destructive operations:
    none; this only adds `run_logger=` on two calls and does not retire or change
    any write or delete path.'
- id: 2
  intent: Prove operators get the same step-scoped failure receipts on completeness
    drift reconcile. `invoke` and `malformed-findings` keep today's drift halt; `invoker-raised`
    still fails the command after the receipt.
  files:
  - tests/test_cli.py
  - tests/test_auto_reconcile.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Both drift call sites must pass `run_logger` before integration cases can observe
      receipts.
  detail: docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/02-deterministic-coverage-completeness.md
  status: done
  description: 'Add deterministic coverage for completeness iterate drift auto-reconcile
    receipts without changing `plan_tool/launcher.py` (existing `TestRunStepReconcileFailureReceipts`
    stays the producer contract). In `tests/test_cli.py`, extend `TestCmdCompletenessConceptWiring.test_auto_reconcile_on_drift_runs_reconcile_per_affected_step`
    so the stubbed `run_step` records a non-`None` `run_logger` when the command opens
    a log. In `tests/test_auto_reconcile.py`, add a hermetic case that `run_auto_reconcile_on_drift`
    forwards a supplied `run_logger` to `run_step` and passes `None` when omitted.
    In `tests/cli/test_completeness_cmd.py`, add `@pytest.mark.integration` cases
    driving real `main([... completeness-audit ... --iterate ...])` with drift and
    a stub invoker through real `run_step` (the shipped `tests/cli/test_review_cmds.py:_bind_run_step_invoker_stub`
    pattern), not a full `run_step` stub: each closed rejection (`invoke`, `invoker-raised`,
    `malformed-findings`) emits exactly one `model_failure_receipt` with `phase` `claude_call`
    and sidecars under `.plan-tool/parse-failures/_run/<run-log-slug>/` when disposition
    is `written`; usable findings, `--no-auto-reconcile-on-drift`, `--allow-drift`,
    an empty step bucket, a nested tail with `_suppress_run_log`, and a missing or
    incomplete logger emit none; rejected reply text never appears in JSONL. For `invoke`
    and `malformed-findings`, printed drift halt and exit code match a baseline when
    receipt or sidecar write is blocked (`OSError`). The `invoker-raised` case asserts
    receipt fields and no rejected text in JSONL, and still fails the command after
    the receipt rather than completing the drift halt. Cover at least one sidecar-before-receipt
    ordering assert and pre-apply vs post-apply drift branches where practical. Keep
    existing drift auto-reconcile behavior tests green.'
- id: 3
  intent: Keep contracts and runbooks honest so audits do not treat completeness drift
    reconcile as an uncovered producer.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  creates:
  - changelog.d/completeness-audit-drift-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 1
  depends_on_notes:
    1: Doc bullets must describe the wiring landed in step 1.
  detail: docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/03-update-producer-documentation-so.md
  status: done
  description: 'Update producer documentation so completeness-audit drift auto-reconcile
    is listed beside the existing `plan_audit` completeness receipt, not left implicit
    under generic step-scoped reconcile text alone. In `DATA_CONTRACT.md`, extend
    the step-scoped reconcile bullet (and keep the `plan_audit` completeness bullet
    accurate) to state that logged standalone `completeness-audit --iterate` writes
    drift `detail-reconcile` failures into the same `command` `completeness` run log
    with `phase` `claude_call`, the closed reason set, and `.plan-tool/parse-failures/_run/<run-log-slug>/`
    sidecars when a complete iterate logger is attached — missing `run_logger`, or
    missing any of `repo_root`, `slug`, or `run_id`, writes none; nested suppressed
    tails, `--no-auto-reconcile-on-drift`, and `--allow-drift` still write none. In
    `docs/OPERATIONS.md` and `RUNBOOK.md`, add the same operator-facing summary and
    grep guidance next to the existing completeness `plan_audit` and step-scoped reconcile
    paragraphs. Add `changelog.d/completeness-audit-drift-model-failure-receipts.md`
    for release notes. Read landed names from code; do not cite symbols from modules
    this plan did not change. Destructive operations: none.'
- id: 4
  intent: Record that this slice shipped and narrow the bug entry to still-open receipt
    producers.
  files:
  - BUG_BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 2
  - 3
  depends_on_notes:
    2: Bookkeeping should follow tests that pin the shipped behavior.
    3: Bookkeeping should match the updated producer docs.
  detail: docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/04-update-bug-backlog-md-entry-model.md
  status: current
  status_note: 'test gate failed (rc=2); step not advanced. Tail: ool-clones/plan-tool-1/.venv/bin/python

    worker ''gw2'' crashed while running ''tests/test_launcher.py::TestHelpers::test_run_test_gate_interrupt_kills_a_child_that_outlives_the_shell''

    =========================== short test summary info ============================

    FAILED tests/test_launcher.py::TestHelpers::test_run_test_gate_interrupt_kills_a_child_that_outlives_the_shell

    ! xdist.dsession.Interrupte'
  description: 'Update `BUG_BACKLOG.md` entry "Model-backed commands do not share
    one complete terminal failure receipt": add a dated shipped-slice line for completeness-audit
    drift auto-reconcile (logged standalone `--iterate` through `completeness_phases`
    → `_run_auto_reconcile_on_drift` → `run_step` with the iterate `run_logger`; same
    step-scoped receipt as 2026-12-03). Remove that slice from **Remaining slices**,
    **Files**, and **Symptom** / **Route** readiness wording that still count it among
    open producers; keep walk `detail-reconcile`, walk `apply_finding`, and uncovered
    completeness paths listed. Leave **Remaining follow-ups**, **Not this effort**,
    **Approach**, and **Seed** unchanged. Do not remove the entry while other slices
    remain. Destructive operations: none.'
---
# Completeness Audit Drift Model Failure Receipts

## Overview

Standalone `completeness-audit --iterate` already opens a run log
(`plan_tool/cli/completeness_cmd.py:cmd_completeness`, command
`completeness`) and already passes that logger into
`_run_iterate_convergence_loop`. The loop already passes it to
`apply_finding`. On pre-apply and post-apply drift it calls
`_run_auto_reconcile_on_drift` without `run_logger`. That helper already
forwards `run_logger` to
`auto_reconcile.run_auto_reconcile_on_drift`, which already passes it to
`launcher.run_step(..., mode="detail-reconcile")`. `run_step` already
emits the shipped step-scoped receipt when that logger is complete. The
two completeness call sites never pass the logger, so those calls write
none.

`create`, `detail`, and the reconcile iterate loop already pass their
run loggers into the same auto-reconcile seam; those receipts are
already shipped. A nested completeness tail from `detail`, `split`, or
`merge` sets `_suppress_run_log`, so the iterate loop's `run_logger` is
`None`. Passing that value keeps the nested tail silent. Installing a
parent logger there is a later uncovered completeness path.

`--no-auto-reconcile-on-drift` skips the spend. An empty auto-reconcile
bucket spends no `run_step`. `--allow-drift` skips the drift halt.

## Problem statement

An operator whose completeness-audit drift reconcile call fails, raises,
or returns an unusable findings reply cannot tell which failure happened
or inspect the reply that produced it. Step-scoped `detail-reconcile`
already answers both questions when a run logger is attached.
Completeness-audit `--iterate` is this slice's remaining iterate-loop
caller that spends those calls with a logger in hand and does not pass
it. A walk's follow-on `detail-reconcile` and walks' `apply_finding`
calls remain later slices.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no
output is `no-response` and writes no sidecar. Whitespace is a real
rejected response. The receipt is delivered, not verified. Classify on
returned `stdout`; retain `_invoker_stats(invoker).final_text or stdout`.

- **Pass the iterate loop's existing logger; do not open a second log.**
  Standalone `--iterate` already owns one `completeness` run log. The
  two call sites pass that same `run_logger`. Nested tails keep
  `_suppress_run_log` and a `None` logger, so they stay silent. Direct
  helper calls that receive no logger stay silent.
- **Reuse the shipped step-scoped producer unchanged.** Emission stays in
  `run_step` via `_record_reconcile_failure_receipt`. This slice does not
  add a completeness-specific helper, phase, identity, or reason set.
  Phase stays `claude_call`. Sidecars stay under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`. Reasons stay the
  closed set `invoke` / `invoker-raised` / `malformed-findings`.
  `attempt` stays 1. The completeness gate stays the shipped one: a
  logger missing `repo_root`, `slug`, or `run_id` writes none.
- **Captured outcomes stay the shipped `detail-reconcile` contract.**
  A raise is `invoker-raised` and is re-raised after the receipt.
  Auto-reconcile does not catch that raise, so the completeness iterate
  loop never reaches the drift halt; `app.py` catches the exception and
  the command still fails with exit `1`. Else a
  non-zero exit, including coerced `is_error`, is `invoke`. Else an
  exit-0 reply that fails `findings_output_is_valid` is
  `malformed-findings` and `run_step` still returns exit 0. A usable
  findings reply emits no receipt. Auto-reconcile's current skip,
  continue, and save rules stay as they are. For `invoke` and
  `malformed-findings`, the drift halt still returns as today after
  auto-reconcile finishes or is skipped.
- **Ordering and best-effort.** Classify, write the sidecar, emit the
  receipt, then skip, continue, or re-raise as today. Length-zero
  retained reply is handed to the leaf as `None`. A sidecar or receipt
  write failure warns and leaves the printed halt, saved findings,
  drift-halt rule, and exit code unchanged. `invoke` and
  `malformed-findings` keep today's drift-halt exit `2`;
  `invoker-raised` still fails the command after the receipt.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or findings-parse text
  in the run-log JSONL.
- Do not change any completeness-audit printed halt, saved finding,
  drift-halt rule or exit code. A failed sidecar write never replaces
  the command's real result. `invoke` and `malformed-findings` keep
  today's drift-halt exit `2`; `invoker-raised` still fails the command
  after the receipt.
- Do not add a store, namespace beyond the shipped `_run/<slug>/` path,
  sidecar disposition, shared reason vocabulary, phase or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add a retry loop.
- Do not start treating an unusable exit-0 findings reply as a command
  failure.
- Do not open a second run log for completeness-audit `--iterate`.
- Do not open a run log for a nested completeness tail.

## Audit guardrails

- Judge only the drift `detail-reconcile` calls owned by logged
  standalone `completeness-audit --iterate`. A missing receipt at any
  producer named in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not treat a usable findings reply, `--no-auto-reconcile-on-drift`,
  `--allow-drift`, an empty auto-reconcile bucket, a nested tail with a
  suppressed log, or a direct helper call with no logger as a missing
  receipt.
- Do not reopen the shipped step-scoped receipt contract except to
  attach the completeness iterate logger that contract already requires.
- Do not ask this slice to finish the uncovered completeness paths or
  BACKLOG #176.

## Expected placement

The two call sites live in
`plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop`.
`_run_auto_reconcile_on_drift` already forwards `run_logger`.
Auto-reconcile already passes it to `run_step`. Emission stays in
`plan_tool/launcher.py`. The sidecar write stays in
`plan_tool/model_response_sidecar.py` and the event in
`plan_tool/run_log.py`. Tests go in `tests/test_cli.py`,
`tests/test_auto_reconcile.py` and `tests/cli/test_completeness_cmd.py`.
Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`,
`BUG_BACKLOG.md` and `changelog.d/`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). Remaining slices list
  completeness-audit drift auto-reconcile first. The resulting plan
  updates it when this slice ships.
- `plan_tool/cli/completeness_cmd.py:cmd_completeness`: standalone
  `--iterate` opens `RunLogWriter.start(..., command="completeness")`
  unless `_suppress_run_log`; nested tails set that flag in
  `plan_tool/cli/authoring.py:_run_completeness_tail`.
- `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop`:
  receives `run_logger` and passes it to `apply_finding`; the pre-apply
  and post-apply `_run_auto_reconcile_on_drift` calls omit it.
- `plan_tool/cli/reconcile.py:_run_auto_reconcile_on_drift`: thin
  re-export of `run_auto_reconcile_on_drift`.
- `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift`: accepts
  `run_logger` and calls `run_step(..., mode="detail-reconcile",
  run_logger=run_logger)`. Empty buckets spend no Claude.
- `plan_tool/launcher.py:run_step`, `_record_reconcile_failure_receipt`:
  shipped `detail-reconcile` receipts when a complete logger is present.
- `plan_tool/detail.py`, `plan_tool/create.py`, and
  `plan_tool/cli/reconcile.py:_iterate_reconcile_loop`: already pass
  `run_logger` into the same auto-reconcile seam.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`: completeness
  receipts are documented only for the conceptual `plan_audit` call.
- `tests/test_cli.py:TestCmdCompletenessConceptWiring.test_auto_reconcile_on_drift_runs_reconcile_per_affected_step`:
  drives logged `completeness-audit --iterate` drift and records
  `run_step` `step_id` / `mode` only. No current test pins omission of
  `run_logger` on that call.
- `docs/implementation-plans/plan-seeds/archive/reconcile-plan-refresh-model-failure-receipts.replaced.md`:
  the previous slice's settled receipt decisions.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other remaining producers: a walk's follow-on `detail-reconcile`,
  walks' `apply_finding` calls, and the uncovered completeness paths.
  Each is its own later plan.
- Opening a run log for the non-`--iterate` audit or for a nested
  `detail` / `split` / `merge` completeness tail, and threading a parent
  logger into that tail.
- The shipped completeness conceptual-audit `plan_audit` receipts.
- `create`, `detail`, and reconcile-iterate auto-reconcile, which already
  pass a logger.
- Changing drift classification, auto-reconcile selection, finding save,
  collision-sidecar handling, or the drift-halt exit code.
- Making an unusable exit-0 findings reply a command failure.
- Adding a retry loop.
- Plan-quota classification. A quota exit stays `invoke`.
- BACKLOG #176's remaining unlogged verbs.
- The entry's `Not this effort` list.
- Sidecar retention or cleanup, and a sidecar reader.

## Risks

- **A nested completeness tail starts writing receipts into a second
  log.** Passing the iterate loop's existing logger, which is `None`
  when `_suppress_run_log` is set, keeps that tail silent.
- **A new completeness-specific producer drifts from the shipped
  step-scoped contract.** Reuse of `run_step` guards this.
- **JSONL starts holding replies.** The shipped receipt helper never
  writes reply text.
- **A helper call without a complete logger starts writing files.**
  Emission stays behind the shipped completeness gate.
- **A receipt turns an `invoke` or `malformed-findings` drift
  reconcile into a different halt or exit code.** The allowed-behavior
  fence keeps today's exits: those two still halt with exit `2`, and
  `invoker-raised` still fails the command after the receipt.
- **`--no-auto-reconcile-on-drift` starts spending or receipting.** The
  existing opt-out still skips the call.

## Testing

Deterministic tests prove the Outcome on logged standalone
`completeness-audit --iterate`. The existing concept-wiring test may stub
`run_step` only to pin that the iterate loop now passes a non-`None`
`run_logger`. Receipt JSONL and sidecar asserts keep `run_step` real and
inject only the invoker. Each closed rejection on a pre-apply or
post-apply drift reconcile emits one receipt with the matching reason,
phase and sidecar disposition; a usable findings reply,
`--no-auto-reconcile-on-drift`, `--allow-drift`, an empty bucket, a
nested tail with a suppressed log, and a missing or incomplete logger
emit no receipt; retained replies and redaction hold. For `invoke` and
`malformed-findings`, printed drift halt and exit code stay as today,
including when a diagnostic write fails. `invoker-raised` still fails
the command after the receipt. Existing completeness drift tests stay
green.

Bare-plan audit retains this producer reuse, the closed reason set, the
logger pass-through, and the nested-tail silence fence, and defers
fixture matrices to detail. The detail-grounded audit may require the
named tests and the docs producer entries.

## Acceptance criteria

- Each captured rejection on a logged standalone
  `completeness-audit --iterate` drift `detail-reconcile` call emits
  exactly one receipt with the reason from the shipped step-scoped set,
  and a `sidecar_path` only when the disposition is `written`.
- A non-zero exit is `invoke`. An exit-0 reply without a usable findings
  block is `malformed-findings`. A raised invoker is `invoker-raised`.
  A usable findings reply emits no receipt.
- Receipts use phase `claude_call` and the shipped `_run/<slug>/`
  sidecar namespace.
- Printed halt, saved findings, drift-halt rule and exit code do not
  change, including when a diagnostic write fails. `invoke` and
  `malformed-findings` still halt on drift with exit `2`;
  `invoker-raised` still fails the command after the receipt.
- Length-zero rejected final reply records `no-response` and writes no
  sidecar file; a whitespace-only retained reply is kept.
- A missing logger, or a logger missing `repo_root`, `slug`, or
  `run_id`, writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- `--no-auto-reconcile-on-drift`, `--allow-drift`, and an empty
  auto-reconcile bucket emit no receipt.
- A nested `detail` / `split` / `merge` completeness tail still opens no
  completeness run log and writes no drift receipt.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list
  completeness-audit drift auto-reconcile as covered by the step-scoped
  producer when a logger is attached; a `changelog.d` fragment names the
  change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for completeness-audit drift auto-reconcile,
  narrows the `Files`, `Symptom` and `Remaining slices` lines to the
  still-open reconcile calls and the uncovered completeness paths,
  updates the `Route` readiness sentence so it no longer counts
  completeness-audit drift auto-reconcile among remaining producers, and
  keeps the `Remaining follow-ups`, `Not this effort`, `Approach` and
  `Seed` lines. It removes the entry only when nothing remains.

## Deferred

- The later open reconcile calls and uncovered completeness paths, each
  its own later plan.
- Receipts for a nested completeness tail, once that tail attaches a
  run logger.
- BACKLOG #176's remaining unlogged verbs.
