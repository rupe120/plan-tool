> **Replaced**: this file has been superseded by `docs/implementation-plans/2-nested-completeness-tail-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for the nested completeness tail

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the remaining follow-ups "the non-`--iterate`
audit, which opens no run log" and "the follow-on audit that `detail`,
`split` and `merge` run, whose run log
`cli/authoring.py:_run_completeness_tail` suppresses". Not promoted to
Jira. The resulting plan updates that entry when this slice ships.

## Outcome

Every conceptual `plan_audit` call spent by the nested completeness tail
of `plan-tool detail`, `split`, or `merge` that raises, exits non-zero
(including a plan-quota exit), or returns a reply missing a required
findings heading leaves one redacted `model_failure_receipt` in the
parent command's run log, backed by the shared sidecar owner. Printed
findings, saved reports, coverage verdicts and exit codes stay exactly
as they are today.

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

## In scope

- Passing the parent `detail` / `split` / `merge` run logger into
  `_run_completeness_tail` and then into `cmd_completeness`, while
  keeping `_suppress_run_log` so completeness does not open a second
  JSONL.
- Forwarding that logger through the audit-only sampler
  `_sample_conceptual_audit` into `audit_plan_until_stable`.
- Reusing the shipped `check_plan_audit` receipt. No new producer,
  reason, phase, or sidecar identity.
- Nested iterate tails (`split` / `merge` defaults, or `detail --iterate`
  / `detail --detail-only`) receiving the same parent logger, so the
  already-shipped iterate `plan_audit` receipts can fire. Drift
  `detail-reconcile` receipts that already emit when a logger is present
  may then appear on that parent log.
- The producer entries in `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and
  `RUNBOOK.md` that currently describe `plan_audit` receipts only for
  standalone `completeness-audit --iterate`.
- The source backlog entry in `BUG_BACKLOG.md` and one `changelog.d`
  fragment.
- Existing nested-tail and completeness receipt tests, including
  `tests/cli/test_completeness_cmd.py:test_nested_tail_suppress_run_log_emits_no_receipt`.

## Architecture

Settled earlier and not reopened here: each producer owns a closed
reason set. A failed diagnostic write never changes the command's real
outcome. Run-log JSONL never holds raw reply text. Sidecar disposition
is always explicit, from the closed four-value contract. A failed call
with no output is `no-response` and writes no sidecar. Whitespace is a
real rejected response. The receipt is delivered, not verified.

- **Reuse the parent logger; do not open a second log.** `detail`,
  `split` and `merge` already open one run log for the parent command.
  The nested tail keeps `_suppress_run_log`. Completeness uses the
  parent logger instead of starting a `command` `completeness` log.
  Deliberately not a nested completeness log, because the parent
  already owns the "exactly one JSONL per run" contract named in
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

## Allowed behavior changes

- A nested completeness tail of `detail`, `split`, or `merge` emits a
  `model_failure_receipt` on the parent run log for each captured
  `plan_audit` rejection.
- A retained reply is written under
  `.plan-tool/parse-failures/<plan-slug>/`.
- The parent JSONL may record `plan_audit` `claude_call_*` events for
  the nested conceptual audit.
- A nested iterate tail may also emit the already-shipped drift
  `detail-reconcile` receipts onto that same parent log.

Nothing else changes: stdout, stderr, findings, saved reports, coverage
verdicts, nested-tail warning policy and exit codes stay as they are.

## Allowed reorganization

`_run_completeness_tail` may accept the parent `run_logger`.
`cmd_completeness` may use a caller-supplied logger when
`_suppress_run_log` is set, without opening its own log.
`_sample_conceptual_audit` may take and forward `run_logger`. No other
reorganization.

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

## Risks

- **A nested tail opens a second completeness log.** Keeping
  `_suppress_run_log` and reusing the parent logger guards against
  this. A test pins one JSONL for the parent run.
- **Audit-only sampling still drops the logger.** Default `detail`
  tails never enter the iterate loop. Forwarding `run_logger` through
  `_sample_conceptual_audit` guards against this.
- **The parent log closes before the tail runs.** `cmd_detail` writes
  `run_end` in `finally` after the tail. Split and merge do the same.
  A receipt written during the tail still lands in the open parent
  log.
- **A diagnostic failure turns into an authoring or audit failure.**
  The shipped best-effort catch in `check_plan_audit` guards against
  this, and a test pins it.

## Testing

Deterministic tests with a stubbed invoker and no live model call:

- Default `detail` whose nested audit-only `plan_audit` reply is
  unusable yields a `plan_audit` receipt on the parent `detail` JSONL,
  a sidecar under the plan slug, and no second completeness JSONL.
- The same nested tail with a conforming reply writes no receipt.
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
- The parent command still writes one JSONL. Completeness does not
  open a second log for the nested tail.
- Audit outcome, saved report, nested-tail warning policy and exit
  code do not change, including when the sidecar or receipt write
  fails.
- `DATA_CONTRACT.md` records nested-tail `plan_audit` receipts on the
  parent `detail` / `split` / `merge` log.
- The final docs/status step updates `BUG_BACKLOG.md`. It records this
  nested-tail slice as shipped and leaves purity, `apply_finding`, and
  standalone non-`--iterate` completeness in the remaining follow-ups.

## Deferred

- Receipts for standalone non-`--iterate` completeness, once that path
  opens a run log.
- Purity-scan receipts and `apply_finding` receipts.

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
