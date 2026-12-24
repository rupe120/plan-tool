> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Reconcile Plan Model Failure Receipts
intent: Every `plan-tool reconcile-plan` model call that fails or returns an unusable
  reply leaves one redacted `model_failure_receipt` in that command's run log, backed
  by the shared sidecar owner. The command's report, saved review, walk, lessons append
  and exit code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/reconcile-plan-model-failure-receipts.md
steps:
- id: 1
  intent: Let the reconcile-plan CLI run log reach the two model-call owners before
    receipt emission lands.
  files:
  - plan_tool/review.py
  - plan_tool/cli/review_cmd.py
  - tests/test_review.py
  complexity: low
  change_type: refactor
  detail: docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/01-optional-keyword-only-run-logger-none.md
  status: done
  description: 'Add optional keyword-only `run_logger=None` to `review_plan_full`
    and `extract_and_append_review_lessons` in `plan_tool/review.py`, forward it through
    the `review_plan` wrapper, and pass the open logger from `plan_tool/cli/review_cmd.py:_cmd_review_body`
    into `review_plan_full` and from there into `extract_and_append_review_lessons`
    without emitting receipts yet. Every other caller (`plan_tool/bench.py`, library
    tests, hand-built namespaces) stays zero-diff because the default is `None`. `tests/test_review.py`
    proves the logger is forwarded and that a default-`None` call still matches today''s
    report. Destructive operations: none — this step only threads a reference.'
- id: 2
  intent: Retain a redacted receipt and sidecar when reconcile-plan's semantic review
    call is rejected.
  files:
  - plan_tool/review.py
  - tests/test_review.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies the threaded `run_logger` parameter the emission gate reads.
  detail: docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/02-review-plan-full-when-run-logger.md
  status: done
  description: 'In `review_plan_full`, when `run_logger` is attached with `repo_root`,
    `slug`, and `run_id`, record one terminal `model_failure_receipt` per captured
    semantic-review rejection using `store_model_response_sidecar` (`producer_slug`
    = plan slug, identity `{run_id}-reconcile-plan-attempt1`, sidecar under `.plan-tool/parse-failures/<plan-slug>/`)
    and `run_logger.model_failure_receipt` with `phase` `reconcile_plan` and `attempt`
    1. Closed reasons only: `invoker-raised` if the invoker raises (write receipt
    then re-raise unchanged); else `invoke` on non-zero exit including 127; else `empty`
    on exit 0 with empty `stdout.strip()`. Hand the leaf `None` when stdout has length
    zero (`no-response`, no sidecar file); retain whitespace-only stdout as `written`.
    A non-empty exit-0 reply emits no receipt and does not call `findings_output_is_valid`.
    Order: classify, sidecar, receipt, then today''s progress skip/note paths. Sidecar
    `OSError` becomes `write-failed`. Receipt-write `OSError` warns and leaves the
    review outcome unchanged. Neither changes `ReviewResult`, report text, recommendations,
    or exceptions. JSONL must never contain reply text. Unit proof lives in `tests/test_review.py`:
    stubbed `review_plan_full` with a logger covers `invoke`, `empty`, `invoker-raised`,
    a non-empty success with no receipt, `run_logger=None` writing nothing, a parametrized
    silent skip when the logger is missing `repo_root`, `slug`, or `run_id`, JSONL
    holding no reply text, sidecar storage completing before `model_failure_receipt`,
    and receipt-write `OSError` leaving the review result unchanged. CLI proof stays
    in step 4. Destructive operations: the sidecar helper only creates new uniquely
    named files under `.plan-tool/parse-failures/`; no deletes, overwrites, or truncations
    on this path.'
- id: 3
  intent: Retain a redacted receipt when reconcile-plan's `--lessons` call fails without
    breaking the review.
  files:
  - plan_tool/review.py
  - tests/test_review.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: Supplies the threaded `run_logger` from `review_plan_full` into this callee.
    2: Establishes the shared sidecar-then-receipt emission pattern this step copies.
  detail: docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/03-extract-append-review-lessons-when-run.md
  status: done
  description: 'In `extract_and_append_review_lessons`, when `run_logger` is attached
    with `repo_root`, `slug`, and `run_id`, emit one `model_failure_receipt` per captured
    `--lessons` rejection with `phase` `reconcile_plan_lessons`, `attempt` 1, sidecar
    identity `{run_id}-reconcile-plan-lessons-attempt1`, and the same shared sidecar/receipt
    owners as step 2. Reasons only: `invoker-raised` on raise (receipt then re-raise
    for `review_plan_full` to swallow); else `invoke` on non-zero exit or empty `stdout.strip()`;
    else `parse` when `parse_lessons_extract_response` returns `None`. Hand the leaf
    `None` when stdout has length zero; retain whitespace-only stdout. A parseable
    reply or `run_logger=None` emits none. After recording, still return `(0, 0)`
    for invoke/parse failures so lesson capture never changes review outcome. Preserve
    best-effort ordering and `OSError` handling from step 2. Unit proof lives in `tests/test_review.py`:
    stubbed lessons extraction with a logger covers `invoke`, `parse`, `invoker-raised`
    with the review still succeeding, a parseable reply with no receipt, `run_logger=None`
    writing nothing, a parametrized silent skip when the logger is missing `repo_root`,
    `slug`, or `run_id`, sidecar-before-receipt ordering, and receipt-write `OSError`
    leaving the review result unchanged. CLI proof stays in step 4. Destructive operations:
    sidecar writes remain create-only; lesson `append_lessons` file updates are unchanged
    and only run on success today.'
- id: 4
  intent: Prove the reconcile-plan operator sees receipts in the real run log without
    changing command outcomes.
  files:
  - tests/cli/test_review_cmds.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  - 3
  depends_on_notes:
    2: Semantic-review receipt reasons and phases to assert in JSONL.
    3: Lessons receipt phase and swallow contract to assert alongside unchanged review
      success.
  detail: docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/04-cli-level-coverage-tests-cli-test.md
  status: done
  description: 'Add CLI-level coverage in `tests/cli/test_review_cmds.py` (stub invoker,
    no live backend) that drives `cmd_review` / `main` on the real reconcile-plan
    path with an open run log: assert `model_failure_receipt` rows and sidecar dispositions
    for semantic-review `invoke`, `empty`, and `invoker-raised`, including `invoke`
    with length-zero stdout asserting `no-response`, no sidecar file, and no reply
    text in the JSONL; assert `--lessons` failures under `reconcile_plan_lessons`,
    including `invoke` with length-zero stdout (`no-response`, no sidecar, redacted
    JSONL), whitespace-only stdout retained, `parse` with a `written` sidecar, and
    `invoker-raised` with the command still succeeding; assert a successful non-empty
    review and parseable lessons reply emit no receipts; assert forced sidecar `OSError`
    yields `write-failed` while exit code, saved review, and report match a run without
    receipts; assert receipt-write `OSError` warns and leaves those same outcomes
    unchanged; assert sidecar storage completes before `model_failure_receipt` on
    both reply owners; assert the JSONL never contains rejected reply text. Add cases
    that `--dry-run` creates no run log and saved-review reuse never calls the model
    path. Direct `review_plan_full(..., run_logger=None)` and partial-identity silence
    stay in steps 2 and 3. Reuse patterns from `tests/test_launcher.py` and annotate
    receipt CLI tests for reading `.plan-tool/runs/<slug>/*.jsonl`.'
- id: 5
  intent: Record the shipped reconcile-plan producer and trim the bug backlog to the
    remaining slices.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/reconcile-plan-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 2
  - 3
  - 4
  depends_on_notes:
    2: Semantic-review phase, reasons, and sidecar path to document.
    3: Lessons phase and reason set to document.
    4: End-to-end evidence that CLI outcomes stayed unchanged.
  detail: docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/05-document-new-producer-data-contract-md.md
  status: done
  description: 'Document the new producer in `DATA_CONTRACT.md` (a `reconcile-plan`
    paragraph matching landed phases, reasons, attempt, and `.plan-tool/parse-failures/<plan-slug>/`
    identity), extend the `model_failure_receipt` producer list in `docs/OPERATIONS.md`,
    and update `RUNBOOK.md` so it no longer says reconcile-plan''s own audit call
    writes no receipt (replace the sentence beside the step-scoped reconcile receipt
    passage). Add `changelog.d/reconcile-plan-model-failure-receipts.md`. Update `BUG_BACKLOG.md`
    per acceptance: dated shipped slice for `reconcile-plan`, narrow `Files` / `Symptom`
    / `Remaining slices` / `Route` to the still-open producers, keep `Not this effort`
    and related lines. Verification is reviewer-runnable doc checks plus `plan-tool
    validate`; no pytest (non-code step).'
---
# Reconcile Plan Model Failure Receipts

## Overview

`reconcile-plan` already opens a run log. `cli/review_cmd.py:cmd_review` runs
under `_run_logged_audit` with command `reconcile-plan` and slug `args.name`,
and `_cmd_review_body` binds `_audit_sink(run_logger, "reconcile_plan")`
around `review.review_plan_full`. The sink records `claude_call_*` rows. It
does not pass the logger into `review_plan_full`, which takes no
`run_logger` and emits no receipt.

`review_plan_full` owns the semantic-review call: `invoker(prompt)` at
`review.py` around line 9515. Exit 127 skips Claude with a "not found" note.
Any other non-zero exit skips Claude with an "exited with code" note. Exit 0
with non-empty `stdout.strip()` is accepted as the review, even when
`launcher.findings_output_is_valid` would be false. Exit 0 with empty or
whitespace-only stdout fails the progress handle and leaves Claude findings
unset. An invoker raise currently propagates. The command still assembles a
deterministic report and returns 0 on the skip paths.

`--lessons` spends a second call in `extract_and_append_review_lessons`.
Non-zero exit or empty stdout returns `(0, 0)`. Unparseable JSON from
`parse_lessons_extract_response` also returns `(0, 0)`. A raise is swallowed
by `review_plan_full`. Lesson capture must never break a review.

`--dry-run` opens no run log. A reused saved review never calls
`review_plan_full`. `reconcile-plan --refresh` returns before the log.
`bench.py:_run_reconcile` binds a sink and calls `review_plan_full` without
passing a logger.

## Problem statement

An operator whose `reconcile-plan` run skips Claude or silently drops
`--lessons` cannot tell whether the backend failed or the reply was
unusable, and cannot inspect the rejected reply. Roadmap stages, `create`, `detail`, candidate runs,
`completeness-audit --iterate`, step-scoped reconcile, seed materialization
and annotate already answer both questions with the shared receipt.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no output
is `no-response` and writes no sidecar. Whitespace is a real rejected
response. The receipt is delivered, not verified.

- **Pass the existing logger; do not open a second one.** `cmd_review`
  already opens the log. Thread that logger into `review_plan_full` and
  from there into `extract_and_append_review_lessons`. Emission runs only
  when that logger carries `repo_root`, `slug`, and `run_id`; a missing
  logger or a logger missing any of those fields writes neither sidecar
  nor receipt. Direct calls that receive no logger stay silent.
  `--dry-run`, saved-review reuse and `--refresh` stay silent because they
  never reach a captured call with a complete logger.
- **Reuse the shared owners unchanged.** Emission uses
  `model_response_sidecar.store_model_response_sidecar` and
  `RunLogWriter.model_failure_receipt`. This producer does not import
  `roadmap.record_model_failure_receipt`. No new helper, field,
  disposition, namespace or shared reason vocabulary.
- **Captured outcomes for the semantic-review call.** The set is closed.
  Neither call retries, so `attempt` is 1. Phase is `reconcile_plan`,
  matching the existing sink. The sidecar lives under
  `.plan-tool/parse-failures/<plan-slug>/` with identity
  `{run_id}-reconcile-plan-attempt1`.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoke` | the invoker returns non-zero, including 127 | stdout if length > 0, else `None` |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `empty` | exit 0 and `stdout.strip()` is empty | whitespace-only stdout, or `None` when length is zero |

  A non-empty exit-0 reply emits no receipt, even when it yields no claude
  findings. This path does not start calling `findings_output_is_valid`.
  `empty` is this producer's token for the existing empty-`strip` skip; it
  is not a shared vocabulary addition. Precedence on this call: a raise is
  `invoker-raised`; else a non-zero exit is `invoke`; else an empty
  `strip` is `empty`. The consumer is the operator reading the JSONL. The
  command's skip, report and exit stay as they are.
- **Captured outcomes for the `--lessons` call.** Phase is
  `reconcile_plan_lessons`, so the two calls in one log stay
  distinguishable. Identity is `{run_id}-reconcile-plan-lessons-attempt1`.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoke` | non-zero exit, or exit 0 with empty or whitespace-only stdout | stdout if length > 0, else `None` |
  | `parse` | exit 0, non-empty stdout, and `parse_lessons_extract_response` returns `None` | the raw reply |
  | `invoker-raised` | the invoker raises; the receipt is written, then the existing swallow keeps the review | none, so `no-response` |

  A parseable lessons reply emits no receipt. A skipped lessons call
  (`extract_lessons=False`, no invoker, no semantic review, or no
  recommendations) emits none. Precedence on this call: a raise is
  `invoker-raised`; else a non-zero exit or empty `strip` is `invoke`;
  else an unparseable non-empty reply is `parse`. The consumer is the
  operator reading the JSONL. The review result and exit stay as they
  are.
- **Ordering and best-effort.** Classify the rejection, write the sidecar,
  emit the receipt, then skip, return or re-raise as today. Length-zero
  stdout is handed to the leaf as `None`, so disposition is `no-response`
  and no sidecar file is written; `store_model_response_sidecar` treats
  `""` as a real zero-byte response. A sidecar `OSError` becomes
  `write-failed`. A receipt-write `OSError` warns on stderr with
  `warning: could not record model failure receipt`. Neither a sidecar
  failure nor a receipt write changes the report, saved review, walk,
  lessons append or exit code.
- **JSONL stays redacted.** The run log holds no reply, prompt, report or
  exception prose.

## Scope guardrails

- Do not put raw reply, prompt, report, exception or lessons-parse text in
  the run-log JSONL.
- Do not change any `reconcile-plan` report, saved review, walk, lessons
  append or exit code. A failed sidecar write never replaces the
  command's real result.
- Do not add a store, namespace beyond the plan slug, sidecar
  disposition, shared reason vocabulary or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add a retry loop.
- Do not start rejecting non-empty exit-0 review replies.

## Audit guardrails

- Judge only the two model calls owned by `review_plan_full` on the
  `reconcile-plan` CLI path. A missing receipt at any producer named in
  Out of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not ask for an assessment of a review reply's quality beyond the
  existing empty-`strip` check. A non-empty exit-0 reply is success on
  this path today. Do not ask this path to adopt
  `findings_output_is_valid`.
- Do not treat a successful review, a reused saved review, `--dry-run` or
  `--refresh` as a missing receipt.

## Expected placement

The logger is already opened in `plan_tool/cli/review_cmd.py` and is
passed from `_cmd_review_body` into `review_plan_full`. Emission lives in
`plan_tool/review.py` at `review_plan_full` and
`extract_and_append_review_lessons`. The sidecar write stays in
`plan_tool/model_response_sidecar.py` and the event in
`plan_tool/run_log.py`. `tests/test_review.py` owns the unit receipt
invariants for the two reply owners. `tests/cli/test_review_cmds.py` owns
the CLI wiring, `--dry-run`, reuse, `write-failed` versus command outcome,
and JSONL redaction on the real run log. Docs go in `DATA_CONTRACT.md`,
`docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). The resulting plan
  updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt, disposition
  and redaction rules.
- `plan_tool/review.py`: `review_plan_full`,
  `extract_and_append_review_lessons`, `shell_review_invoker`.
- `plan_tool/cli/review_cmd.py`: `cmd_review`, `_cmd_review_body`,
  `_run_logged_audit`, `_audit_sink`.
- `plan_tool/lessons.py:parse_lessons_extract_response`.
- `plan_tool/launcher.py:findings_output_is_valid`: existing predicate
  this slice does not start applying to review replies.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar`.
- `docs/implementation-plans/plan-seeds/archive/annotate-model-failure-receipts.replaced.md`:
  the previous slice's settled decisions.
- `docs/implementation-plans/plan-seeds/archive/reconcile-model-failure-receipts.replaced.md`:
  the shipped step-scoped reconcile slice.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other remaining producers: the later open reconcile calls
  (`verify-all` / `run_all_done_steps`, `--rollup --deep`,
  `reconcile-plan --refresh`, completeness-audit drift auto-reconcile, a
  walk's follow-on `detail-reconcile`, and walks' `apply_finding` calls)
  and the uncovered completeness paths. Each is its own later plan.
- Step-scoped reconcile, already shipped.
- `jira`, and `create`'s slug-generation call. BACKLOG #332 stays its own
  entry.
- Changing `reconcile-plan` classification, report assembly, saved-review
  reuse, walk, `--lessons` swallow, or exit code.
- Making this path reject a non-empty exit-0 reply that
  `findings_output_is_valid` would reject.
- Adding a retry loop.
- Opening a run log on a direct `review_plan_full` or bench call that has
  none, or requiring bench to pass its logger.
- Plan-quota classification. A quota exit stays `invoke`.
- The entry's `Not this effort` list: exception classification, CLI
  return-code policy, terminal status vocabulary, template-read
  normalization and interrupt lifecycle behavior.
- Sidecar retention or cleanup, and a sidecar reader.

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result
  exists can name a missing file. The ordering above guards this.
- **The two calls share one phase.** The existing sink binds both to
  `reconcile_plan`. Distinct receipt phases above guard this.
- **JSONL starts holding replies.** The receipt helper never writes reply
  text. A test that searches the JSONL for the rejected reply guards this.
- **A direct call without a complete logger starts writing files.** Emission
  stays behind a logger that carries `repo_root`, `slug`, and `run_id`.
- **A receipt turns a skipped review into a command failure.** The
  allowed-behavior fence keeps today's skip-and-return-0 contract.

## Testing

Deterministic tests with a stubbed invoker and no live model call.
`tests/test_review.py` proves the unit receipt invariants on the two reply
owners. `tests/cli/test_review_cmds.py` proves the same outcomes on the
`reconcile-plan` CLI path that has a run logger:

- A non-zero backend exit, including 127, yields `invoke` with the
  correct byte count and digest when stdout is non-empty, and
  `no-response` when it is empty; the JSONL holds no reply text.
- An exit-0 empty review reply yields `empty` with `no-response`. A
  whitespace-only review reply yields `empty` and retains the whitespace
  bytes.
- A raised review invoker yields `invoker-raised` with `no-response`, and
  the exception still propagates.
- A non-empty exit-0 review reply yields no receipt.
- A `--lessons` non-zero or empty reply yields `invoke`. Length-zero
  stdout is `no-response`; whitespace-only stdout is retained. An
  unparseable lessons reply yields `parse` with a `written` sidecar. A
  raised lessons invoker yields `invoker-raised`, and the review still
  succeeds. Step 4 owns the CLI proof of those lessons dispositions.
- A forced sidecar `OSError` yields `write-failed` with byte count and
  digest kept, and the CLI result still matches a run without receipts.
- A forced receipt-write `OSError` warns on stderr with
  `warning: could not record model failure receipt` and leaves the report,
  saved review, walk, lessons append and exit code unchanged.
- Sidecar storage completes before `model_failure_receipt` on both reply
  owners.
- No logger, or a logger missing `repo_root`, `slug`, or `run_id`, means
  no sidecar and no receipt. Steps 2 and 3 own that unit proof.
- `--dry-run` and saved-review reuse emit no receipt.

In every case the report, saved review, walk eligibility, lessons append
and command exit code match a run without receipts, and the existing
review tests stay green. Dropping the emission, or moving it ahead of the
sidecar write, turns a test red.

Bare-plan audit retains this producer, its two calls, the closed reason
sets, the logger pass-through and the non-empty-reply fence, and defers
fixture matrices to detail. The detail-grounded audit may require the
named tests and the docs producer entries.

## Acceptance criteria

- Each captured rejection on `plan-tool reconcile-plan` emits exactly one
  receipt with the reason from the matching table, and a `sidecar_path`
  only when the disposition is `written`.
- A non-zero review exit is `invoke`. An empty exit-0 review reply is
  `empty`. A raised review invoker is `invoker-raised`. A non-empty
  exit-0 review reply emits no receipt.
- A failed `--lessons` call emits its own receipt under phase
  `reconcile_plan_lessons` and still leaves the review result unchanged.
- Report, saved review, walk, lessons append and exit code do not change,
  including when the sidecar write fails or the receipt write raises
  `OSError`.
- Length-zero rejected stdout records `no-response` and writes no sidecar
  file; whitespace-only stdout is retained.
- A missing logger, or a logger missing `repo_root`, `slug`, or `run_id`,
  writes neither sidecar nor receipt.
- The run-log JSONL holds no rejected reply text.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the
  `reconcile-plan` producer and no longer say that `reconcile-plan`'s own
  audit call writes no receipt; a `changelog.d` fragment names the
  change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for `reconcile-plan`, narrows the `Files`,
  `Symptom` and `Remaining slices` lines to the still-open reconcile
  calls and the uncovered completeness paths, updates the `Route`
  readiness sentence so it no longer counts `reconcile-plan` among
  remaining producers, and keeps the `Remaining follow-ups`, `Not this
  effort`, `Approach` and `Seed` lines. It removes the entry only when
  nothing remains.

## Deferred

- The later open reconcile calls and the uncovered completeness paths,
  each its own later plan.
- Receipts for a direct `review_plan_full` or bench call, once that
  caller attaches a run logger.
- Judging a non-empty review reply with `findings_output_is_valid`.
