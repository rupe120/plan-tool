> **Replaced**: this file has been superseded by `docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for reconcile-plan

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the first remaining open-reconcile slice,
`reconcile-plan` and its `reconcile`/`review` aliases. Not promoted to Jira.
The resulting plan updates that entry when this slice ships.

## Outcome

Every `plan-tool reconcile-plan` model call that fails or returns an unusable
reply leaves one redacted `model_failure_receipt` in that command's run log,
backed by the shared sidecar owner. The command's report, saved review, walk,
lessons append and exit code stay exactly as they are today.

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

## In scope

- The reply-owning sites `review.py:review_plan_full` and
  `review.py:extract_and_append_review_lessons`, reached from
  `cli/review_cmd.py:cmd_review` for `reconcile-plan` and its
  `reconcile`/`review` aliases.
- Passing the CLI's already-open run logger into those sites.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`, `docs/OPERATIONS.md` (the
  `model_failure_receipt` producer list) and `RUNBOOK.md` (the
  receipt-reading passage, including the sentence that currently says
  `reconcile-plan`'s own audit call writes none): one producer entry each,
  in the shape of the existing entries.
- The source backlog entry in `BUG_BACKLOG.md` and one `changelog.d`
  fragment.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no output
is `no-response` and writes no sidecar. Whitespace is a real rejected
response. The receipt is delivered, not verified.

- **Pass the existing logger; do not open a second one.** `cmd_review`
  already opens the log. Thread that logger into `review_plan_full` and
  from there into `extract_and_append_review_lessons`. Direct calls that
  receive no logger stay silent. `--dry-run`, saved-review reuse and
  `--refresh` stay silent because they never reach a captured call with a
  logger.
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
  | `invoke` | the invoker returns non-zero, including 127 | stdout, if any |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |
  | `empty` | exit 0 and `stdout.strip()` is empty | the raw stdout, including whitespace |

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
  | `invoke` | non-zero exit, or exit 0 with empty or whitespace-only stdout | stdout, if any |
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
  emit the receipt, then skip, return or re-raise as today. A sidecar
  `OSError` becomes `write-failed`. Neither a sidecar failure nor a
  receipt write changes the report, saved review, walk, lessons append or
  exit code.
- **JSONL stays redacted.** The run log holds no reply, prompt, report or
  exception prose.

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

## Allowed behavior changes

- `plan-tool reconcile-plan` emits a `model_failure_receipt` for each
  captured rejection of the semantic-review call and, when `--lessons`
  runs, of the lessons call.
- A retained reply is written under
  `.plan-tool/parse-failures/<plan-slug>/`.

Nothing else changes: stderr, reports, saved reviews, walks, lessons
appends and exit codes stay as they are.

## Allowed reorganization

`review_plan_full` and `extract_and_append_review_lessons` may take an
optional run logger. No other reorganization.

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
`plan_tool/run_log.py`. Tests go in `tests/test_review.py` and
`tests/cli/test_review_cmds.py`. Docs go in `DATA_CONTRACT.md`,
`docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result
  exists can name a missing file. The ordering above guards this.
- **The two calls share one phase.** The existing sink binds both to
  `reconcile_plan`. Distinct receipt phases above guard this.
- **JSONL starts holding replies.** The receipt helper never writes reply
  text. A test that searches the JSONL for the rejected reply guards this.
- **A direct call without a logger starts writing files.** Emission stays
  behind an attached run logger.
- **A receipt turns a skipped review into a command failure.** The
  allowed-behavior fence keeps today's skip-and-return-0 contract.

## Testing

Deterministic tests with a stubbed invoker and no live model call, on a
`reconcile-plan` path that has a run logger:

- A non-zero backend exit, including 127, yields `invoke` with the
  correct byte count and digest when stdout is non-empty, and
  `no-response` when it is empty; the JSONL holds no reply text.
- An exit-0 empty review reply yields `empty` with `no-response`. A
  whitespace-only review reply yields `empty` and retains the whitespace
  bytes.
- A raised review invoker yields `invoker-raised` with `no-response`, and
  the exception still propagates.
- A non-empty exit-0 review reply yields no receipt.
- A `--lessons` non-zero or empty reply yields `invoke`. An unparseable
  lessons reply yields `parse` with a `written` sidecar. A raised lessons
  invoker yields `invoker-raised`, and the review still succeeds.
- A forced sidecar `OSError` yields `write-failed` with byte count and
  digest kept, and the CLI result still matches a run without receipts.
- No logger means no sidecar and no receipt.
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
  including when the sidecar write fails.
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
