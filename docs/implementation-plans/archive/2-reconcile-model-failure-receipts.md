> **Auto-archived**: this plan was swept on 2026-12-03 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Reconcile Model Failure Receipts
intent: Every `detail --reconcile` and `reconcile-code` (`run --reconcile`) model
  call that fails, or returns a reply with no usable findings block, leaves one redacted
  `model_failure_receipt` in the run log, backed by the shared sidecar owner. The
  reconcile's verdict, saved report, walk, `[REDIRECT]` lines and exit code stay exactly
  as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/reconcile-model-failure-receipts.md
steps:
- id: 1
  intent: Keep the reason, byte count, digest and raw reply of a failed or malformed
    reconcile model call, so an operator can tell which failure happened and inspect
    the reply.
  files:
  - plan_tool/launcher.py
  - tests/test_launcher.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/reconcile-model-failure-receipts/01-have-plan-tool-launcher-py-run-step.md
  status: done
  description: 'Have `plan_tool/launcher.py:run_step` record a `model_failure_receipt`
    for the two reconcile modes, `detail-reconcile` and `run-reconcile`, and leave
    every other mode alone. Use `run`''s naming: `phase="claude_call"`, `attempt=1`,
    and a sidecar under `.plan-tool/parse-failures/_run/<run-log-slug>/` named with
    the per-call identity that `_record_step_failure_receipt` already builds. Record
    three outcomes: `invoke` when the call exits non-zero, which includes rc 127 and
    the synthesized `is_error` rc, with the reply taken from the final text or else
    stdout; `invoker-raised` when the invoker raises, recorded inside the existing
    `except Exception` branch after its `phase_end` call, with no response (so `no-response`),
    after which the same exception is re-raised unchanged; and `malformed-findings`
    when the call exits 0 but `findings_output_is_valid(stdout)` is false, judged
    on the same `stdout` returned in `RunResult` and recorded just before the existing
    non-mutating early return. An empty reply records `no-response` and writes no
    sidecar. A reply with a valid findings block, `_(none)_` included, records nothing.
    The order is: work out the outcome, write the sidecar, write the receipt, then
    return or re-raise. On the reconcile branch, skip a logger that has no `repo_root`,
    `slug` or `run_id`. A failed sidecar write becomes `write-failed`, which the shared
    owner already does. Catch only an `OSError` from the receipt write and print a
    warning to stderr; let the builder''s `ValueError`s propagate. Keep the `MUTATING_MODES
    = {"run"}` gate and every `run` receipt call exactly as they are, including the
    current behavior where a receipt-write error propagates on `run`. Reuse `_record_step_failure_receipt`
    only through an addition that leaves `run` byte-identical, such as a keyword-only
    option whose default keeps today''s behavior. Otherwise use a small reconcile-only
    wrapper. Destructive operations: none. The sidecar store only creates new uniquely
    named files, and nothing here deletes, overwrites or truncates. Add tests to `tests/test_launcher.py`
    beside the existing `run` receipt tests, using a stubbed invoker and a recording
    run logger, for each reconcile mode: non-zero exit gives `invoke` with the right
    byte count and digest, a `written` sidecar holding the reply, and no reply text
    in the JSONL; a raised invoker gives `invoker-raised` / `no-response` and the
    same exception still reaches the caller; an exit-0 reply with no usable block
    gives `malformed-findings`; a valid block or `_(none)_` gives no receipt; an empty
    reply gives `no-response` and no sidecar file, both for a non-zero exit and for
    an exit-0 `malformed-findings` call; a forced sidecar `OSError` gives `write-failed`
    with byte count and digest kept; a receipt-write `OSError` still returns the same
    `RunResult`; no logger, or a logger missing `slug`/`run_id`, gives no sidecar
    and no receipt; and a non-mutating, non-reconcile mode such as `check` gives none.
    In every case assert that `RunResult` matches what the same input returns without
    receipts. The existing `run` receipt tests must stay unchanged and green, and
    one test must pin that an exit-0 `run` call with no findings block still records
    no `malformed-findings` receipt. Removing the emission, or moving it ahead of
    the sidecar write, has to turn a test red.'
- id: 2
  intent: Show that each reconcile command's real run log receives the receipt while
    its verdict, saved report and exit code stay the same.
  files:
  - tests/cli/test_run_cmd.py
  - tests/cli/test_authoring_cmds.py
  - tests/cli/test_reconcile_engine.py
  complexity: low
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: the reconcile-mode receipt emission in `run_step` that these CLI tests observe
  detail: docs/implementation-plans/plan-details/reconcile-model-failure-receipts/02-one-end-end-test-per-reconcile.md
  status: done
  description: Add one end-to-end test per reconcile direction, using a stubbed invoker
    and no live model call, showing that the CLI path's own run log gets the receipt
    and that nothing else the command produces changes. For `detail --reconcile` (`plan_tool/cli/reconcile.py:_run_detail_reconcile_path`,
    covered in `tests/cli/test_authoring_cmds.py` or `tests/cli/test_reconcile_engine.py`,
    whichever already drives that path), have the stub return exit 0 with no findings
    block, then assert exactly one `malformed-findings` receipt in that step's run-log
    JSONL, a sidecar under `.plan-tool/parse-failures/_run/<run-log-slug>/`, `outcome_evidence_valid=False`
    still in the saved report, and the same exit code as before. For `reconcile-code`
    / `run --reconcile` (`_run_run_reconcile_step`, covered in `tests/cli/test_run_cmd.py`),
    have the stub exit non-zero, then assert exactly one `invoke` receipt, unchanged
    stderr failure lines and exit code, that no saved report is written (a non-zero
    exit returns before the save, in both reconcile directions), and no reply text
    in the JSONL. Only tests change here. If the CLI threads a logger the way `run_step`
    expects, no production code is touched; if it does not, the gap belongs in the
    launcher step and must not be patched here.
- id: 3
  intent: Give operators and future slices an accurate record of the new reconcile
    receipt producer, and leave the backlog entry describing only the work still left.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/reconcile-model-failure-receipts.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: the landed reason names, phase, attempt and sidecar path to document
    2: end-to-end confirmation that both directions ship, which justifies the shipped-slice
      line
  detail: docs/implementation-plans/plan-details/reconcile-model-failure-receipts/03-document-reconcile-producer-close-out.md
  status: done
  description: 'Document the reconcile producer and close out the backlog slice. In
    `DATA_CONTRACT.md` § `ModelFailureReceipt`, add one reconcile producer paragraph
    shaped like the `run` and completeness ones: modes `detail-reconcile` and `run-reconcile`
    of `run_step`, `phase: claude_call`, `attempt: 1`, reasons `invoke` / `invoker-raised`
    / `malformed-findings`, and the sidecar path `.plan-tool/parse-failures/_run/<run-log-slug>/`,
    and the coverage rule (any call in these modes with a run logger writes the receipt
    into that run log, whichever command started it, so a `create` or `detail` log
    can hold one; a call with no run logger writes none; state the rule, not a list
    of commands), and that an empty reply on any reason is `no-response` with no sidecar
    (unlike the completeness producer, which keeps a zero-byte sidecar for an empty
    exit-0 reply), and that a runner failure the production invoker catches is recorded
    as `invoke` with the error text in the sidecar, not as `invoker-raised` (state
    it in `DATA_CONTRACT.md` and `RUNBOOK.md`). Add one reconcile entry to the `model_failure_receipt`
    producer list in `docs/OPERATIONS.md` and one to the receipt-reading passage in
    `RUNBOOK.md`, near the existing `detail`/`create`/completeness lines. Read the
    reason spellings and path off the landed code, which wins if it disagrees with
    this plan. Add a `changelog.d/` fragment naming the change. Update the `BUG_BACKLOG.md`
    entry "Model-backed commands do not share one complete terminal failure receipt"
    (not promoted to Jira): add a dated shipped-slice line for step-scoped reconcile;
    narrow only the reconcile wording in `Files`, `Symptom`, `Remaining slices`, the
    `**Status:**` line and the Route/Readiness triage note to the reconcile model
    calls that the plan''s Out of scope lists as excluded (every one of them; that
    list is the authority); keep every other still-open producer (seed materialization,
    annotate and the uncovered completeness paths) listed where it appears today;
    record step-scoped reconcile as shipped in the `**Status:**` line; keep the `Remaining
    follow-ups`, `Not this effort`, `Approach` and `Seed` lines. Do not remove the
    entry, because slices remain. The one destructive edit is narrowing existing backlog
    lines, which happens only after steps 1 and 2 are green. This step is `non-code`,
    so the plan''s test-authoring gate does not apply. Check it instead by grepping
    each documented reason and the sidecar path in `plan_tool/launcher.py`, and by
    running `uv run pytest tests/test_data_contract.py -q`.'
---
# Reconcile Model Failure Receipts

## Overview

Both step-scoped reconcile directions make their one model call inside `launcher.py:run_step` (invoke at `launcher.py:1978`), reached from `cli/reconcile.py:_run_detail_reconcile_path` (`:1335`, mode `detail-reconcile`) and `_run_run_reconcile_step` (`:1632`, mode `run-reconcile`), single-step and `--all` alike. Each opens one run log per audited step and passes it in. `run_step` already emits the receipt for `run` through `_record_step_failure_receipt` (`launcher.py:1678`), but only for `mode in MUTATING_MODES` (`launcher.py:198`, `{"run"}`), so a reconcile call's failure is not retained.

Today a reconcile run log keeps `claude_call_start` (prompt bytes and digest), `claude_call_end` (`rc`, `stdout_bytes`) and `phase_end`. A non-zero exit leaves a stderr line and `err_msg`. A raised invoker propagates with only `phase_end` outcome `error`. An exit-0 reply without a usable findings block is saved with `outcome_evidence_valid=False` on the detail side (`cli/reconcile.py:989`) and with no marker on the code side; neither saved report holds the raw reply. No reason token, response digest or raw reply is retained on any of these paths.

## Problem statement

An operator whose reconcile step exits non-zero, raises, or saves zero findings cannot tell which failure happened or inspect the reply that produced it. `run`, `create`, `detail`, roadmap stages, candidate runs and `completeness-audit --iterate` already answer both questions with the shared receipt.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason set. A failed diagnostic write never changes the command's real outcome. Run-log JSONL never holds raw reply text. Sidecar disposition is always explicit, from the closed four-value contract. A failed call with no output is `no-response` and writes no sidecar. The receipt write catches `OSError` only; the builder's invariant `ValueError`s propagate. A logger without a run identity (`slug` or `run_id` missing) is skipped.

- **Reuse the shared owners unchanged.** Emission uses `model_response_sidecar.store_model_response_sidecar` and `RunLogWriter.model_failure_receipt`, with `run`'s existing naming: `phase: "claude_call"`, `attempt: 1` (matching the call's `claude_call_*` rows; `run_step` has no retry loop), a sidecar under `.plan-tool/parse-failures/_run/<run-log-slug>/`, and the per-call identity `_record_step_failure_receipt` already mints. No new helper store, field, disposition, namespace or shared reason vocabulary.
- **Captured outcomes for the two reconcile modes.** Emission keys on `mode`, not on the command. **The coverage rule:** any `run_step` call in mode `detail-reconcile` or `run-reconcile` with an attached run logger writes the receipt into that logger's run log, whichever command started it (a drift auto-reconcile can put one in a `create` or `detail` run log); a call with no run logger writes none. Documentation states this rule and does not list the commands that can start such a call.

  | `reason` | When | Response handed to the sidecar |
  | --- | --- | --- |
  | `invoke` | non-zero exit, including 127 and an `is_error` envelope; `run_step` does not classify plan quota, so a quota exit lands here; a runner failure that the production `shell_invoker` catches also lands here, because it returns exit 1 with the error text as stdout | the final reply, else stdout (error text, not a model reply, for a caught runner failure) |
  | `invoker-raised` | the invoker itself raises (the production `shell_invoker` catches runner failures instead, see `invoke`); the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `malformed-findings` | exit 0 and `launcher.py:findings_output_is_valid(stdout)` is false, judged on the same `stdout` the save path parses | the final reply, else stdout |

  An empty reply on any reason records `no-response`, because the shared call path hands an empty reply on as no response. A reply with a usable findings block emits no receipt, whatever its findings say.
- **Emit only where a run logger is attached.** No logger means no sidecar and no receipt.
- **Ordering and best-effort.** `run_step` classifies the outcome, writes the sidecar, emits the receipt, and only then returns or re-raises. A sidecar `OSError` becomes `write-failed`. A receipt-write `OSError` is caught and warned on stderr. Neither changes `RunResult`, the saved report, the walk or the exit code.
- **`run` stays byte-identical.** The `run` receipts, their reasons and their exception and error-propagation behavior do not change; the reconcile branch may share the run helper only where that holds.

## Scope guardrails

- Do not put raw reply, prompt, exception or validation text in the run-log JSONL.
- Do not change any reconcile verdict, saved report, `outcome_evidence_valid` value, walk, sweep halt or exit code. A failed sidecar or receipt write never replaces the reconcile's real result.
- Do not change `run`-mode receipts or behavior.
- Do not add a store, namespace, sidecar disposition, shared reason vocabulary or receipt field.
- Do not emit receipts from any model call named in Out of scope.

## Audit guardrails

- Judge only the two reconcile modes of `run_step`. A missing receipt at any model call named in Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt. The receipt is delivered, not verified.
- Do not ask for an assessment of a reply's quality beyond the existing `findings_output_is_valid` predicate.

## Expected placement

Emission lives in `plan_tool/launcher.py` at `run_step`. The sidecar write stays in `plan_tool/model_response_sidecar.py` and the event in `plan_tool/run_log.py`. Tests go in `tests/test_launcher.py`, with one end-to-end case per direction in `tests/cli/test_run_cmd.py` or the existing reconcile CLI tests. Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete terminal failure receipt (not promoted to Jira). The resulting plan updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt and disposition contract and the `run` and completeness producer paragraphs.
- `plan_tool/launcher.py`: `run_step`, `_record_step_failure_receipt`, `MUTATING_MODES`, `findings_output_is_valid`.
- `plan_tool/review.py:check_plan_audit` (`_record_rejection`): the completeness slice's run-identity skip and `OSError`-only receipt catch.
- `plan_tool/cli/reconcile.py` (`_run_detail_reconcile_path`, `_run_run_reconcile_step`) and `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift`: the callers and their run-log owners.
- `docs/implementation-plans/plan-seeds/archive/completeness-model-failure-receipts.replaced.md`: the previous slice's settled decisions.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other `Remaining slices` producers: seed materialization (`roadmap.py:_materialize_plan_seed`) and annotate, each its own later plan.
- Reconcile **model calls** with a different reply owner or no attached logger, each a later reconcile slice. An exclusion names the call, not the command that started it: a walk's follow-on `detail-reconcile` call through `run_step` with an attached logger (`cli/review_actions.py:_dispatch_detail_reconcile`) is in scope, whichever command started the walk. The excluded calls are: `reconcile-plan` and its `reconcile`/`review` aliases (`review.py:review_plan_full`, invoke at `:9469`; the CLI's log is open but not passed in); `verify-all` and its `reconcile-all`/`review-all`/`verify` aliases, including `--rollup` (`launcher.py:run_all_done_steps`, invoke at `:3873`, no logger passed); `reconcile-plan --refresh` (`refresh_plan` is called with no logger, `cli/review_cmd.py:688`); the drift auto-reconcile inside `completeness-audit --iterate` (`cli/completeness_phases.py` through `cli/reconcile.py:_run_auto_reconcile_on_drift`, which passes no logger); a walk's follow-on `detail-reconcile` call when that walk carries no logger; and reconcile walks' own `launcher.apply_finding` calls.
- The entry's uncovered completeness paths: the purity scan, `launcher.apply_finding`, the non-`--iterate` audit and the follow-on audit of `detail`, `split` and `merge`.
- `run_step`'s other non-mutating modes (`check`, `security` and siblings).
- Opening or threading a run log where none is attached today (BACKLOG #176/#177), and plan-quota classification on the `run_step` path.
- The entry's `Not this effort` list: exception classification, CLI return-code policy, terminal status vocabulary, template-read normalization and interrupt lifecycle behavior.
- Sidecar retention or cleanup, a sidecar reader, and a receipt step-id field.

## Risks

- **Indistinguishable receipts in a shared log.** An auto-reconcile inside a `create`, `detail` or reconcile loop can make several reconcile calls under one logger with the same phase and attempt; only order and the sidecar name separate them. The per-call identity keeps sidecars apart; a receipt step-id field is out of scope.
- **`run` regresses.** Widening the existing mode gate can change `run`'s receipts or error propagation. The byte-identical rule and a `run` regression test guard this.
- **The receipt lies about capture.** Emitting before the sidecar result exists can name a missing file. The ordering above guards this.

## Testing

Deterministic tests with a stubbed invoker and no live model call, for each reconcile mode:

- A non-zero exit yields `invoke` with the correct byte count and digest and a `written` sidecar holding the reply; the JSONL holds no reply text.
- A raised invoker yields `invoker-raised` with `no-response`, and the same exception still reaches the caller.
- An exit-0 reply with no usable findings block yields `malformed-findings`; a reply with a valid block, or with `_(none)_`, yields none.
- An empty reply, from a non-zero exit or from an exit-0 `malformed-findings` call, yields `no-response` and no sidecar file.
- A forced sidecar `OSError` yields `write-failed` with byte count and digest kept; a failing receipt write still completes the reconcile.
- No logger means no sidecar and no receipt.

In every case the `RunResult`, saved report and command exit code match a run without receipts, and the existing `run` receipt tests stay green unchanged. Dropping the emission, or moving it ahead of the sidecar write, turns a test red.

## Acceptance criteria

- Each captured outcome in the two reconcile modes emits exactly one receipt with the reason from the table, and a `sidecar_path` only when the disposition is `written`.
- Reconcile outcome, saved report and exit code do not change, including when the sidecar or receipt write fails; `run`-mode behavior is byte-identical.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the reconcile producer with its modes, phase, reasons, attempt and sidecar path; a `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds a dated shipped-slice line for step-scoped reconcile and narrows only the reconcile wording in the `Files`, `Symptom`, `Remaining slices`, `Status` and Route/Readiness lines to the reconcile model calls named in Out of scope. Every other still-open producer (seed materialization, annotate and the uncovered completeness paths) stays listed where it appears today, and the `Remaining follow-ups`, `Not this effort`, `Approach` and `Seed` lines are kept. It removes the entry only when nothing remains.

## Deferred

- The later reconcile slices named in Out of scope, each once its reply owner receives a run logger.
