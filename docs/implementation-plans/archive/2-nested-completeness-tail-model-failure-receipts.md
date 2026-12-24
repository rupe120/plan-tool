> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Nested Completeness Tail Model Failure Receipts
intent: Every conceptual `plan_audit` call spent by the nested completeness tail of
  `plan-tool detail`, `split`, or `merge` that raises, exits non-zero (including a
  plan-quota exit), or returns a reply missing a required findings heading leaves
  one redacted `model_failure_receipt` in the parent command's run log, backed by
  the shared sidecar owner. Printed findings, saved reports, coverage verdicts and
  exit codes stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/nested-completeness-tail-model-failure-receipts.md
steps:
- id: 1
  intent: Let nested iterate completeness tails reuse the parent's single JSONL without
    opening or closing a second run log.
  files:
  - plan_tool/cli/authoring.py
  - plan_tool/cli/completeness_cmd.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/01-before-tail-cmd-detail-cmd-split-cmd.md
  status: done
  description: 'Before the tail, cmd_detail, cmd_split, and cmd_merge set args._parent_run_logger
    to their open RunLogWriter. cmd_split and cmd_merge set it before _structural_authoring_tail.
    vars(args) copies that field into the completeness namespace inside _run_completeness_tail,
    so the structural wrapper keeps its signature. cmd_completeness reads _parent_run_logger
    with getattr. Keep _suppress_run_log so completeness never calls RunLogWriter.start(command="completeness"),
    and leave _iter_run_logger None on a nested tail. The copied completeness args
    also leave purity false, so the parent JSONL gains no purity_scan rows. Pass the
    completeness-owned _iter_run_logger when it is set, otherwise the borrowed parent
    writer, as the existing run_logger argument of _run_iterate_convergence_loop and
    finalize_completeness_run. Never assign the parent writer to _iter_run_logger.
    Because _iter_run_logger stays None on a nested tail, finally does not call run_end
    and KeyboardInterrupt still re-raises to the parent. The parent command writes
    the single run_end after the tail. Destructive operations: none new.'
- id: 2
  intent: Make default detail's nested audit-only conceptual pass emit plan_audit
    receipts on the parent log.
  files:
  - plan_tool/cli/completeness_phases.py
  - plan_tool/cli/completeness_cmd.py
  complexity: low
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: finalize_completeness_run must receive the borrowed parent logger before the
      sampler can forward it.
  detail: docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/02-optional-run-logger-parameter-sample.md
  status: done
  description: 'Add an optional run_logger parameter to _sample_conceptual_audit and
    forward it into audit_plan_until_stable. Thread finalize_completeness_run''s run_logger
    into the audit-only _sample_conceptual_audit call so default detail tails (no
    --iterate) hit the same check_plan_audit receipt producer as standalone completeness-audit
    --iterate. Destructive operations: check_plan_audit''s store_model_response_sidecar
    and model_failure_receipt writes stay best-effort and unchanged — diagnostic failure
    still does not change audit stdout, saved reports, or exit codes.'
- id: 3
  intent: Prove operators can diagnose nested-tail plan_audit failures from the parent
    run log without changing audit outcomes.
  files:
  - tests/cli/test_completeness_cmd.py
  - tests/cli/test_authoring_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Both the iterate and audit-only logger paths must exist before integration
      cases can assert receipts.
  detail: docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/03-deterministic-tests-stubbed-review.md
  status: done
  description: 'Add deterministic tests with a stubbed review invoker and no live
    model: default detail whose nested audit-only plan_audit reply lacks required
    headings yields phase plan_audit model_failure_receipt rows on the parent detail
    JSONL, a sidecar under .plan-tool/parse-failures/<plan-slug>/, and no completeness
    command JSONL; that parent JSONL has exactly one run_end, written by the parent
    after the tail; a nested KeyboardInterrupt still propagates to the parent; conforming
    nested replies emit no receipt; split or merge nested iterate tails record the
    same plan_audit receipt on the parent log; --no-completeness writes none; blocked
    sidecar OSError still yields write-failed and leaves the parent command rc unchanged;
    rewrite tests/cli/test_completeness_cmd.py:test_nested_tail_suppress_run_log_emits_no_receipt
    so dropping args._parent_run_logger or omitting sampler run_logger fails; a borrowed
    parent logger missing slug or run_id emits no plan_audit receipt and no sidecar;
    keep TestConceptualAuditFailureReceipts standalone --iterate behavior green. Use
    @pytest.mark.integration for main([...]) paths per TESTING.md; keep unit cases
    beside existing _sample_conceptual_audit and tail helpers.'
- id: 4
  intent: Keep operator docs and the bug backlog accurate once nested-tail plan_audit
    receipts ship.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  - changelog.d/nested-completeness-tail-model-failure-receipts.md
  creates:
  - changelog.d/nested-completeness-tail-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 3
  depends_on_notes:
    3: Doc claims must match the tested nested-tail receipt behavior.
  detail: docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/04-update-data-contract-md-docs-operations.md
  status: done
  description: 'Update DATA_CONTRACT.md, docs/OPERATIONS.md, and RUNBOOK.md so plan_audit
    model_failure_receipt coverage names nested detail, split, and merge tails on
    the parent command JSONL (not only standalone completeness-audit --iterate), still
    stating standalone non-iterate completeness opens no log and emits none. Those
    same three docs also say a nested iterate tail records already-shipped drift detail-reconcile
    receipts on the parent JSONL, and that a tail with no parent logger still emits
    none. Add changelog.d/nested-completeness-tail-model-failure-receipts.md. Update
    BUG_BACKLOG.md entry "Model-backed commands do not share one complete terminal
    failure receipt": mark this nested-tail slice shipped and leave purity scan, apply_finding,
    and standalone non-iterate audit in Remaining follow-ups. No production code;
    enforce_step_tests does not apply — verify with rg checks that docs mention nested
    tails and the backlog no longer lists that follow-on audit as uncovered.'
---
# Nested Completeness Tail Model Failure Receipts

## Overview

Default `detail` leaves `--iterate` off
(`plan_tool/cli/authoring.py` detail `--iterate` default `False`). After a
clean write, `cmd_detail` calls `_run_completeness_tail`, which copies the
parent args and sets `_suppress_run_log`. Completeness then runs
audit-only: `cmd_completeness` opens no run log unless `--iterate` is on
and the log is not suppressed, and `_sample_conceptual_audit` calls
`audit_plan_until_stable` with no `run_logger`. `check_plan_audit` already
emits the shipped `plan_audit` receipt when a complete logger is attached.
The parent `detail` logger stays open across the tail and currently
records no `plan_audit` phase.

`split` and `merge` default `--iterate` on and reach the same tail helper
through `_structural_authoring_tail`. Their nested tails are therefore
iterate completeness with a suppressed log. The iterate loop already
forwards `run_logger` into `audit_plan_until_stable`; that logger is
`None` today.

Standalone `completeness-audit` without `--iterate` also opens no run log
and uses the same unlogged `_sample_conceptual_audit` path. Retained logs
in this clone show no standalone non-`--iterate` completeness runs. The
used uncovered path is the nested tail after default `detail`.

`check_plan_audit` skips emission when `run_logger` is `None`, or when
the logger lacks `slug` or `run_id`. Sidecar identity stays
`plan-audit-<run-id>-pass<N>-reply<K>`. Reasons stay the shipped closed
set.

## Problem statement

An operator whose default `detail` run finishes authoring and then fails
the nested completeness audit cannot tell which `plan_audit` failure
happened or inspect the rejected reply. Standalone
`completeness-audit --iterate` already answers both questions. The nested
tail spends the same producer with no logger, so those failures stay
undiagnosable. Purity-scan receipts, `apply_finding` receipts, and a run
log for standalone non-`--iterate` completeness remain later slices.

## Architecture

Settled earlier and not reopened here: each producer owns a closed
reason set. A failed diagnostic write never changes the command's real
outcome. Run-log JSONL never holds raw reply text. Sidecar disposition
is always explicit, from the closed four-value contract. A failed call
with no output is `no-response` and writes no sidecar. Whitespace is a
real rejected response. The receipt is delivered, not verified.

- **Reuse the parent logger; do not open a second log.** `detail`,
  `split` and `merge` already open one run log for the parent command.
  Each sets `args._parent_run_logger` to that writer before the tail.
  `cmd_split` and `cmd_merge` set it before `_structural_authoring_tail`.
  `vars(args)` copies the field, so that wrapper keeps its signature.
  `cmd_completeness` reads the same name with `getattr`. The nested tail
  keeps `_suppress_run_log`, leaves `_iter_run_logger` unset, and leaves
  purity off so the parent log gains no `purity_scan` rows. Completeness
  forwards the parent writer only as the existing `run_logger` argument.
  `finally` therefore does not call `run_end`, and a nested interrupt
  still re-raises. The call sites pass `_iter_run_logger` when
  completeness owns the log, and the borrowed parent writer only when
  that owned logger is unset. The parent writes the one `run_end` after
  the tail. Deliberately not a nested completeness log, because the
  parent already owns the "exactly one JSONL per run" contract named in
  `_run_completeness_tail`.
- **Emit in the shipped producer.** `check_plan_audit` already writes
  the receipt when a complete logger is attached. This slice attaches
  that logger. It adds no helper, field, disposition, namespace or
  shared reason vocabulary.
- **Audit-only sampling must receive the logger.** Default `detail`
  tails are audit-only. `_sample_conceptual_audit` currently calls
  `audit_plan_until_stable` without `run_logger`. Passing the parent
  logger only into the iterate loop would miss the used path.
- **Keep the shipped `plan_audit` contract.** Phase `plan_audit`.
  Reasons `invoker-raised` / `plan-quota` / `invoke` /
  `missing-headings`. `attempt` stays `2 * (pass - 1) + reply`.
  Sidecars stay under
  `.plan-tool/parse-failures/<plan-slug>/plan-audit-<run-id>-pass<N>-reply<K>.txt`.
  A conforming reply emits no receipt. A logger missing `slug` or
  `run_id` writes none.
- **Nested iterate tails keep their shipped producers.** Once the
  parent logger is attached, iterate `plan_audit` receipts use the
  same producer. Drift `detail-reconcile` receipts already emit from
  `run_step` when a complete logger is present; attaching the parent
  logger is enough for those receipts to appear. `apply_finding` still
  writes no receipt.
- **Ordering and best-effort.** Classify, write the sidecar, emit the
  receipt, then re-prompt or end the pass as today. A sidecar or
  receipt write failure warns and leaves printed findings, saved
  reports, coverage verdicts and exit codes unchanged. A nested-tail
  audit failure still does not rewrite the parent authoring rc, except
  the existing `DetailFormatError` / unsupported-format refusals.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or findings-parse
  text in the run-log JSONL.
- Do not change any completeness finding, saved report, coverage
  verdict, nested-tail warning policy or exit code. A failed sidecar
  write never replaces the command's real result.
- Do not add a store, namespace, sidecar disposition, shared reason
  vocabulary, phase or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not open a second run log for the nested tail.
- Do not open a run log for standalone non-`--iterate` completeness.
- Do not add a retry loop.

## Audit guardrails

- Judge nested-tail `plan_audit` receipts on the parent `detail` /
  `split` / `merge` run log. A missing receipt on standalone
  non-`--iterate` completeness, the purity scan, or `apply_finding` is
  out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a
  receipt. The receipt is delivered, not verified.
- Do not treat a conforming `plan_audit` reply, `--no-completeness`, a
  dry-run, a failed authoring run that never starts the tail, or a
  direct helper call with no logger as a missing receipt.
- Do not reopen the shared receipt contract except to attach the parent
  logger and forward it through audit-only sampling.
- Do not ask this slice to finish purity receipts, `apply_finding`
  receipts, the standalone non-`--iterate` log, BACKLOG #176, or
  BACKLOG #332.

## Expected placement

Parent log ownership stays in `plan_tool/cli/authoring.py` (`cmd_detail`,
`cmd_split`, `cmd_merge`, `_run_completeness_tail`,
`_structural_authoring_tail`). Completeness orchestration stays in
`plan_tool/cli/completeness_cmd.py:cmd_completeness` and
`finalize_completeness_run`. Audit-only sampling stays in
`plan_tool/cli/completeness_phases.py:_sample_conceptual_audit`. Emission
stays in `plan_tool/review.py:check_plan_audit`. The sidecar write stays
in `plan_tool/model_response_sidecar.py` and the event in
`plan_tool/run_log.py`. Tests go in `tests/cli/test_completeness_cmd.py`,
`tests/cli/test_authoring_cmds.py` and `tests/test_review.py`. Docs go in
`DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md`
and `changelog.d/`.

## References

- `BUG_BACKLOG.md` entry: Model-backed commands do not share one
  complete terminal failure receipt (not promoted to Jira). Remaining
  follow-ups name the non-`--iterate` audit and the nested
  `detail` / `split` / `merge` tail. The resulting plan updates that
  entry when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: completeness
  `plan_audit` receipts today require `--iterate` and a run logger.
- `plan_tool/cli/authoring.py:_run_completeness_tail`: copies parent
  args, sets `_suppress_run_log`, calls `cmd_completeness`. Parent
  loggers open in `cmd_detail`, `cmd_split` and `cmd_merge`.
- `plan_tool/cli/authoring.py` detail `--iterate` default `False`;
  `detail --detail-only` pins `args.iterate = True`. Split and merge
  `--iterate` default `True`.
- `plan_tool/cli/completeness_cmd.py:cmd_completeness`: opens a
  completeness log only when iterate is enabled and the log is not
  suppressed. Audit-only finalize calls `_sample_conceptual_audit`.
- `plan_tool/cli/completeness_phases.py:_sample_conceptual_audit`:
  calls `audit_plan_until_stable` with no `run_logger`. The iterate
  loop already passes `run_logger`.
- `plan_tool/review.py:check_plan_audit` and
  `audit_plan_until_stable`: shipped `plan_audit` receipt when a
  logger with `slug` and `run_id` is attached.
- `tests/cli/test_completeness_cmd.py:test_nested_tail_suppress_run_log_emits_no_receipt`:
  pins today's silent nested iterate tail.
- Census 2026-12-21 of retained `.plan-tool/runs/` logs: both
  plan-tool clones ran default `detail` with nested audit-only
  completeness reports and no `--purity` or `detail --iterate`.
- `docs/implementation-plans/plan-seeds/archive/completeness-model-failure-receipts.replaced.md`
  and
  `docs/implementation-plans/plan-seeds/archive/completeness-audit-drift-model-failure-receipts.replaced.md`:
  prior completeness receipt slices that left nested tails silent.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Opening a run log for standalone `completeness-audit` without
  `--iterate`.
- Purity-scan receipts (`detail._cached_purity_findings`) and
  completeness or walk `apply_finding` receipts. Each is its own later
  plan.
- Changing `--purity`, `--iterate` defaults, nested-tail skip rules
  (`--no-completeness`, dry-run, failed authoring), or the nested
  tail's warning-only failure policy.
- The shipped standalone `completeness-audit --iterate` `plan_audit`
  and drift receipts.
- BACKLOG #176's remaining `jira` run-log writer, and BACKLOG #332.
- The entry's `Not this effort` list.
- Sidecar retention or cleanup, and a sidecar reader.
- Changing `runs list` to show nested-tail flags.

## Risks

- **A nested tail opens a second completeness log.** Keeping
  `_suppress_run_log` and reusing the parent logger guards against
  this. A test pins one JSONL for the parent run.
- **Audit-only sampling still drops the logger.** Default `detail`
  tails never enter the iterate loop. Forwarding `run_logger` through
  `_sample_conceptual_audit` guards against this.
- **The nested tail closes the parent log early.** At HEAD,
  `cmd_completeness` calls `run_end` and records interrupt exit 130
  whenever its own logger is set. A borrowed parent logger must stay
  out of that owned-logger path. The parent still writes the one
  `run_end` after the tail, and a nested interrupt still re-raises.
  A test pins both.
- **A diagnostic failure turns into an authoring or audit failure.**
  The shipped best-effort catch in `check_plan_audit` guards against
  this, and a test pins it.

## Testing

Deterministic tests with a stubbed invoker and no live model call:

- Default `detail` whose nested audit-only `plan_audit` reply is
  unusable yields a `plan_audit` receipt on the parent `detail` JSONL,
  a sidecar under the plan slug, and no second completeness JSONL.
  That parent JSONL has one `run_end`, written after the tail, and a
  nested interrupt still reaches the parent.
- The same nested tail with a conforming reply writes no receipt.
- A borrowed parent logger missing `slug` or `run_id` writes no
  receipt and no sidecar. A nested tail writes no `purity_scan` rows.
- `split` or `merge` nested iterate tails write the same `plan_audit`
  receipt onto the parent log when the conceptual audit rejects a
  reply.
- `--no-completeness` writes no nested-tail receipt.
- A forced sidecar `OSError` yields `write-failed` and still finishes
  the parent command with today's rc.
- Standalone `completeness-audit --iterate` receipts stay as they are.

In every case printed findings, saved reports and exit codes match a
run without the new nested-tail receipts. Dropping the parent-logger
pass, or leaving `_sample_conceptual_audit` without `run_logger`, must
turn a test red.

Bare stage retains the parent-logger reuse, the audit-only sampler
forward, and the no-second-log rule. Detail stage may require the
parent JSONL receipt, sidecar path, and unchanged nested-tail warning
policy.

## Acceptance criteria

- Each captured nested-tail `plan_audit` rejection emits exactly one
  receipt on the parent run log, with the shipped reason set, and a
  `sidecar_path` only when the disposition is `written`.
- The parent command still writes one JSONL and one `run_end`, after
  the tail. Completeness does not open a second log, does not call
  `run_end` on the borrowed logger, and does not swallow a nested
  interrupt.
- Audit outcome, saved report, nested-tail warning policy and exit
  code do not change, including when the sidecar or receipt write
  fails.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` record
  nested-tail `plan_audit` receipts on the parent `detail` / `split` /
  `merge` log, and record drift `detail-reconcile` receipts on that
  same log for a nested iterate tail.
- The final docs/status step updates `BUG_BACKLOG.md`. It records this
  nested-tail slice as shipped and leaves purity, `apply_finding`, and
  standalone non-`--iterate` completeness in the remaining follow-ups.

## Deferred

- Receipts for standalone non-`--iterate` completeness, once that path
  opens a run log.
- Purity-scan receipts and `apply_finding` receipts.
