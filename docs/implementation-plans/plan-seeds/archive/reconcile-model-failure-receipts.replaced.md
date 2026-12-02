> **Replaced**: this file has been superseded by `docs/implementation-plans/2-reconcile-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for step-scoped reconcile

## Outcome

Every `detail --reconcile` and `reconcile-code` (`run --reconcile`) model call that fails, or returns a reply with no usable findings block, leaves one redacted `model_failure_receipt` in the run log, backed by the shared sidecar owner. The reconcile's verdict, saved report, walk, `[REDIRECT]` lines and exit code stay exactly as they are today.

## Overview

Both step-scoped reconcile directions make their one model call inside `launcher.py:run_step` (invoke at `launcher.py:1978`), reached from `cli/reconcile.py:_run_detail_reconcile_path` (`:1335`, mode `detail-reconcile`) and `_run_run_reconcile_step` (`:1632`, mode `run-reconcile`), single-step and `--all` alike. Each opens one run log per audited step and passes it in. `run_step` already emits the receipt for `run` through `_record_step_failure_receipt` (`launcher.py:1678`), but only for `mode in MUTATING_MODES` (`launcher.py:198`, `{"run"}`), so a reconcile call's failure is not retained.

Today a reconcile run log keeps `claude_call_start` (prompt bytes and digest), `claude_call_end` (`rc`, `stdout_bytes`) and `phase_end`. A non-zero exit leaves a stderr line and `err_msg`. A raised invoker propagates with only `phase_end` outcome `error`. An exit-0 reply without a usable findings block is saved with `outcome_evidence_valid=False` on the detail side (`cli/reconcile.py:989`) and with no marker on the code side; neither saved report holds the raw reply. No reason token, response digest or raw reply is retained on any of these paths.

## Problem statement

An operator whose reconcile step exits non-zero, raises, or saves zero findings cannot tell which failure happened or inspect the reply that produced it. `run`, `create`, `detail`, roadmap stages, candidate runs and `completeness-audit --iterate` already answer both questions with the shared receipt.

## In scope

- The reconcile branch of the reply-owning site, `launcher.py:run_step`, for modes `detail-reconcile` and `run-reconcile`.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`, `docs/OPERATIONS.md` (the `model_failure_receipt` producer list) and `RUNBOOK.md` (the receipt-reading passage): one reconcile producer entry each, in the shape of the existing entries.
- The source backlog entry in `BUG_BACKLOG.md` and one `changelog.d` fragment.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason set. A failed diagnostic write never changes the command's real outcome. Run-log JSONL never holds raw reply text. Sidecar disposition is always explicit, from the closed four-value contract. A failed call with no output is `no-response` and writes no sidecar. The receipt write catches `OSError` only; the builder's invariant `ValueError`s propagate. A logger without a run identity (`slug` or `run_id` missing) is skipped.

- **Reuse the shared owners unchanged.** Emission uses `model_response_sidecar.store_model_response_sidecar` and `RunLogWriter.model_failure_receipt`, with `run`'s existing naming: `phase: "claude_call"`, `attempt: 1` (matching the call's `claude_call_*` rows; `run_step` has no retry loop), a sidecar under `.plan-tool/parse-failures/_run/<run-log-slug>/`, and the per-call identity `_record_step_failure_receipt` already mints. No new helper store, field, disposition, namespace or shared reason vocabulary.
- **Captured outcomes for the two reconcile modes.** Emission keys on `mode`, not on the command, so it covers every caller of these two modes.

  | `reason` | When | Response handed to the sidecar |
  | --- | --- | --- |
  | `invoke` | non-zero exit, including 127 and an `is_error` envelope; `run_step` does not classify plan quota, so a quota exit lands here | the final reply, else stdout |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `malformed-findings` | exit 0 and `launcher.py:findings_output_is_valid(stdout)` is false, judged on the same `stdout` the save path parses | the final reply, else stdout |

  An empty reply on any reason records `no-response`, because the shared call path hands an empty reply on as no response. A reply with a usable findings block emits no receipt, whatever its findings say.
- **Emit only where a run logger is attached.** No logger means no sidecar and no receipt.
- **Ordering and best-effort.** `run_step` classifies the outcome, writes the sidecar, emits the receipt, and only then returns or re-raises. A sidecar `OSError` becomes `write-failed`. A receipt-write `OSError` is caught and warned on stderr. Neither changes `RunResult`, the saved report, the walk or the exit code.
- **`run` stays byte-identical.** The `run` receipts, their reasons and their exception and error-propagation behavior do not change; the reconcile branch may share the run helper only where that holds.

## Out of scope

- The other `Remaining slices` producers: seed materialization (`roadmap.py:_materialize_plan_seed`) and annotate, each its own later plan.
- Reconcile entry points with a different reply owner or no attached logger, each a later reconcile slice: `reconcile-plan` and its `reconcile`/`review` aliases (`review.py:review_plan_full`, invoke at `:9469`; the CLI's log is open but not passed in); `verify-all` and its `reconcile-all`/`review-all`/`verify` aliases, including `--rollup` (`launcher.py:run_all_done_steps`, invoke at `:3873`, no logger passed); `reconcile-plan --refresh` (`refresh_plan` is called with no logger, `cli/review_cmd.py:688`); and reconcile walks, which spend only through `launcher.apply_finding`.
- The entry's uncovered completeness paths: the purity scan, `launcher.apply_finding`, the non-`--iterate` audit and the follow-on audit of `detail`, `split` and `merge`.
- `run_step`'s other non-mutating modes (`check`, `security` and siblings).
- Opening or threading a run log where none is attached today (BACKLOG #176/#177), and plan-quota classification on the `run_step` path.
- The entry's `Not this effort` list: exception classification, CLI return-code policy, terminal status vocabulary, template-read normalization and interrupt lifecycle behavior.
- Sidecar retention or cleanup, a sidecar reader, and a receipt step-id field.

## Allowed behavior changes

- `detail --reconcile` and `reconcile-code`/`run --reconcile` emit a `model_failure_receipt` for each captured outcome, and write a sidecar under `.plan-tool/parse-failures/_run/<run-log-slug>/` when a reply exists.
- The same receipts appear for an auto-reconcile call made with an attached logger.

Nothing else changes: stderr lines, verdicts, saved reports, walks, `[REDIRECT]` lines, sweep halting and exit codes stay as they are.

## Allowed reorganization

None.

## Scope guardrails

- Do not put raw reply, prompt, exception or validation text in the run-log JSONL.
- Do not change any reconcile verdict, saved report, `outcome_evidence_valid` value, walk, sweep halt or exit code. A failed sidecar or receipt write never replaces the reconcile's real result.
- Do not change `run`-mode receipts or behavior.
- Do not add a store, namespace, sidecar disposition, shared reason vocabulary or receipt field.
- Do not emit receipts from any entry point named in Out of scope.

## Audit guardrails

- Judge only the two reconcile modes of `run_step`. A missing receipt at any entry point named in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt. The receipt is delivered, not verified.
- Do not ask for an assessment of a reply's quality beyond the existing `findings_output_is_valid` predicate.

## Expected placement

Emission lives in `plan_tool/launcher.py` at `run_step`. The sidecar write stays in `plan_tool/model_response_sidecar.py` and the event in `plan_tool/run_log.py`. Tests go in `tests/test_launcher.py`, with one end-to-end case per direction in `tests/test_run_cmd.py` or the existing reconcile CLI tests. Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## Risks

- **Indistinguishable receipts in a shared log.** An auto-reconcile inside a `create`, `detail` or completeness loop can make several reconcile calls under one logger with the same phase and attempt; only order and the sidecar name separate them. The per-call identity keeps sidecars apart; a receipt step-id field is out of scope.
- **`run` regresses.** Widening the existing mode gate can change `run`'s receipts or error propagation. The byte-identical rule and a `run` regression test guard this.
- **The receipt lies about capture.** Emitting before the sidecar result exists can name a missing file. The ordering above guards this.

## Testing

Deterministic tests with a stubbed invoker and no live model call, for each reconcile mode:

- A non-zero exit yields `invoke` with the correct byte count and digest and a `written` sidecar holding the reply; the JSONL holds no reply text.
- A raised invoker yields `invoker-raised` with `no-response`, and the same exception still reaches the caller.
- An exit-0 reply with no usable findings block yields `malformed-findings`; a reply with a valid block, or with `_(none)_`, yields none.
- An empty failed reply yields `no-response` and no sidecar file.
- A forced sidecar `OSError` yields `write-failed` with byte count and digest kept; a failing receipt write still completes the reconcile.
- No logger means no sidecar and no receipt.

In every case the `RunResult`, saved report and command exit code match a run without receipts, and the existing `run` receipt tests stay green unchanged. Dropping the emission, or moving it ahead of the sidecar write, turns a test red.

## Acceptance criteria

- Each captured outcome in the two reconcile modes emits exactly one receipt with the reason from the table, and a `sidecar_path` only when the disposition is `written`.
- Reconcile outcome, saved report and exit code do not change, including when the sidecar or receipt write fails; `run`-mode behavior is byte-identical.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the reconcile producer with its modes, phase, reasons, attempt and sidecar path; a `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds a dated shipped-slice line for step-scoped reconcile, narrows the `Files`, `Symptom` and `Remaining slices` lines to the reconcile entry points named in Out of scope plus seed materialization and annotate, and keeps the `Remaining follow-ups`, `Not this effort`, `Approach` and `Seed` lines. It removes the entry only when nothing remains.

## Deferred

- The later reconcile slices named in Out of scope, each once its reply owner receives a run logger.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete terminal failure receipt (not promoted to Jira). The resulting plan updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt and disposition contract and the `run` and completeness producer paragraphs.
- `plan_tool/launcher.py`: `run_step`, `_record_step_failure_receipt`, `MUTATING_MODES`, `findings_output_is_valid`.
- `plan_tool/review.py:check_plan_audit` (`_record_rejection`): the completeness slice's run-identity skip and `OSError`-only receipt catch.
- `plan_tool/cli/reconcile.py` (`_run_detail_reconcile_path`, `_run_run_reconcile_step`) and `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift`: the callers and their run-log owners.
- `docs/implementation-plans/plan-seeds/archive/completeness-model-failure-receipts.replaced.md`: the previous slice's settled decisions.
