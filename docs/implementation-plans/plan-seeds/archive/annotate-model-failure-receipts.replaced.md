> **Replaced**: this file has been superseded by `docs/implementation-plans/2-annotate-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for annotate

Source: `BUG_BACKLOG.md` — "Model-backed commands do not share one complete
terminal failure receipt" — the annotate remaining slice. Not promoted to
Jira. The resulting plan updates that entry when this slice ships.

## Outcome

Every `plan-tool annotate` model call that fails or returns an unusable reply
leaves one redacted `model_failure_receipt` in that command's run log, backed
by the shared sidecar owner. Annotate's reports, seeds, batch summary, source
files and exit code stay exactly as they are today.

## Overview

Annotate owns its reply in `annotate.py:classify_plan_implementation`. That
function calls `invoker(prompt)` once, then `_parse_annotation_result`. There
is no retry loop. The production invoker is `shell_annotate_invoker`, which
calls `claude_invoke` and returns only stdout, discarding the exit code. A
non-zero backend exit with empty stdout therefore looks like a parse failure.
`AnnotateInvoker` is `Callable[[str], str]`.

`cmd_annotate` opens no `RunLogWriter`. `docs/OPERATIONS.md` and
`DATA_CONTRACT.md` record that `annotate` produces no JSONL trail and no
in-flight snapshot. A failed or unparseable reply raises `AnnotateError`; the
CLI prints it and returns 1. Batch mode continues past a per-source failure.
No reason token, response digest or raw reply is retained.

A receipt cannot be written without a run logger. This slice therefore opens
one command-owned run log for `annotate`, the same way `lessons-consolidate`
opens a fixed-slug log so `runs list/show` can attribute the call. Direct
`classify_plan_implementation` calls that receive no logger stay silent.

## Problem statement

An operator whose annotate call exits 1 cannot tell whether the backend
failed or the reply was unparseable, and cannot inspect the rejected reply.
Roadmap stages, `create`, `detail`, candidate runs, `completeness-audit
--iterate`, step-scoped reconcile and seed materialization already answer
both questions with the shared receipt.

## In scope

- The reply-owning site `annotate.py:classify_plan_implementation`, reached
  from `cli/annotate_cmd.py:cmd_annotate` for one source and for a batch.
- Opening one `annotate` run log on the CLI path and threading that logger
  to the reply-owning site.
- Surfacing the production backend exit code far enough to classify `invoke`
  separately from `parse`, without changing the stdout-only test seam's
  successful-call contract.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`, `docs/OPERATIONS.md` (the
  `model_failure_receipt` producer list and the "annotate opens no run log"
  sentences) and `RUNBOOK.md` (the receipt-reading passage): one annotate
  producer entry each, in the shape of the existing entries.
- The source backlog entry in `BUG_BACKLOG.md` and one `changelog.d`
  fragment.

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no output
is `no-response` and writes no sidecar. Whitespace is a real rejected
response. The receipt is delivered, not verified.

- **Open one command run log.** `cmd_annotate` starts one `RunLogWriter`
  with command `annotate` and a fixed slug `annotate`, matching
  `lessons-consolidate`'s fixed-slug pattern. One log covers a single source
  and a batch. Direct `classify_plan_implementation` calls with no logger
  write neither a sidecar nor a receipt.
- **Reuse the shared owners unchanged.** Emission uses
  `model_response_sidecar.store_model_response_sidecar` and
  `RunLogWriter.model_failure_receipt`. Annotate does not import
  `roadmap.record_model_failure_receipt`. No new helper, field, disposition,
  namespace or shared reason vocabulary.
- **Captured outcomes.** The set is closed.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoke` | the production backend exits non-zero, including 127 | stdout, if any |
  | `parse` | exit 0, or a stdout-only test invoker, and `_parse_annotation_result` raises `AnnotateError` | the raw reply |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |

  A parseable reply emits no receipt. Annotate has no retry, so `attempt` is
  1. Phase is `annotate` for a single source. A batch uses
  `annotate:<source-stem>` so two sources in one log stay distinguishable.
  The sidecar lives under `.plan-tool/parse-failures/_annotate/`. An empty
  reply records `no-response`. A whitespace-only reply is retained.
- **Keep the test seam.** Existing tests that pass a stdout-only invoker
  stay valid: a successful stub is exit 0. Invoke-failure coverage uses the
  production wrapper or an explicit non-zero stub, not a rewrite of every
  annotate test.
- **Ordering and best-effort.** Classify the rejection, write the sidecar,
  emit the receipt, then raise `AnnotateError` or re-raise. A sidecar
  `OSError` becomes `write-failed`. Neither a sidecar failure nor a receipt
  write changes the CLI result, artifacts or exit code.
- **JSONL stays redacted.** The annotate log holds no reply, prompt,
  source body or `AnnotateError` prose.

## Out of scope

- The other remaining producers: the open reconcile calls listed on the
  source entry, and the uncovered completeness paths. Each is its own later
  plan.
- `jira`, and `create`'s slug-generation call. BACKLOG #332 stays its own
  entry.
- Changing annotate's classification, grounding floor, report, seed,
  `--archive` move or batch summary.
- Adding a retry loop to annotate.
- Opening a run log on a direct `classify_plan_implementation` call that
  has none.
- The entry's `Not this effort` list: exception classification, CLI
  return-code policy, terminal status vocabulary, template-read
  normalization and interrupt lifecycle behavior.
- Sidecar retention or cleanup, and a sidecar reader.

## Allowed behavior changes

- `plan-tool annotate` opens a run log and an in-flight snapshot, and
  writes the usual `claude_call_*` / `run_end` lifecycle events.
- Each captured rejection emits a `model_failure_receipt`.
- A retained reply is written under
  `.plan-tool/parse-failures/_annotate/`.

Nothing else changes: stderr, reports, seeds, archive moves, batch
summaries and exit codes stay as they are.

## Allowed reorganization

The production invoker may retain the backend exit code beside stdout.
The public stdout-only test seam stays. No other reorganization.

## Scope guardrails

- Do not put raw reply, prompt, source, exception or `AnnotateError` text
  in the run-log JSONL.
- Do not change any annotate report, seed, archive move, batch summary or
  exit code. A failed sidecar write never replaces the command's real
  result.
- Do not add a store, namespace beyond `_annotate`, sidecar disposition,
  shared reason vocabulary or receipt field.
- Do not emit receipts from any producer named in Out of scope.
- Do not add a retry loop.

## Audit guardrails

- Judge only annotate replies owned by `classify_plan_implementation` on
  the `annotate` CLI path. A missing receipt at any producer named in Out
  of scope is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt.
  The receipt is delivered, not verified.
- Do not ask for an assessment of a reply's quality beyond the existing
  `_parse_annotation_result` predicates.
- Do not treat a successful annotation as a missing receipt.

## Expected placement

The run log opens in `plan_tool/cli/annotate_cmd.py`. Emission lives in
`plan_tool/annotate.py` at `classify_plan_implementation`. The sidecar
write stays in `plan_tool/model_response_sidecar.py` and the event in
`plan_tool/run_log.py`. Tests go in `tests/test_annotate.py` and
`tests/cli/test_annotate_cmd.py`. Docs go in `DATA_CONTRACT.md`,
`docs/OPERATIONS.md`, `RUNBOOK.md`, `BUG_BACKLOG.md` and `changelog.d/`.

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result
  exists can name a missing file. The ordering above guards this.
- **Invoke and parse stay collapsed.** Leaving `shell_annotate_invoker`
  discarding the exit code would keep a backend failure looking like a
  parse failure. The invoke/parse split above guards this.
- **JSONL starts holding replies.** The receipt helper never writes reply
  text. A test that searches the JSONL for the rejected reply guards this.
- **A direct call without a logger starts writing files.** Emission stays
  behind an attached run logger.
- **A batch receipt cannot be joined to its source.** The per-source phase
  above guards this.

## Testing

Deterministic tests with a stubbed invoker and no live model call, on an
annotate path that has a run logger:

- A non-zero backend exit yields `invoke` with the correct byte count and
  digest when stdout is non-empty, and `no-response` when it is empty; the
  JSONL holds no reply text.
- An exit-0 unparseable reply yields `parse` with a `written` sidecar.
- A whitespace-only unparseable reply retains the whitespace bytes.
- A raised invoker yields `invoker-raised` with `no-response`, and the
  exception still propagates.
- A parseable reply yields no receipt.
- A forced sidecar `OSError` yields `write-failed` with byte count and
  digest kept, and the CLI result still matches a run without receipts.
- No logger means no sidecar and no receipt.
- A batch of two sources records a distinguishable phase per source.

In every case the annotate report, seed, batch summary and command exit
code match a run without receipts, and the existing annotate tests stay
green. Dropping the emission, or moving it ahead of the sidecar write,
turns a test red.

Bare-plan audit retains this producer, its three reasons, the run-log
opening, the invoke/parse split and the logger fence, and defers fixture
matrices to detail. The detail-grounded audit may require the named tests
and the docs producer entries.

## Acceptance criteria

- Each captured rejection on `plan-tool annotate` emits exactly one
  receipt with the reason from the table, and a `sidecar_path` only when
  the disposition is `written`.
- A non-zero backend exit is `invoke`, not `parse`. An unparseable exit-0
  reply is `parse`. A raised invoker is `invoker-raised`.
- Annotate report, seed, archive move, batch summary and exit code do not
  change, including when the sidecar write fails.
- The run-log JSONL holds no rejected reply text.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the
  annotate producer and no longer say that `annotate` opens no run log;
  a `changelog.d` fragment names the change.
- The final docs/status step updates the `BUG_BACKLOG.md` entry: it adds
  a dated shipped-slice line for annotate, narrows the `Files`, `Symptom`
  and `Remaining slices` lines to the open reconcile calls and the
  uncovered completeness paths, updates the `Route` readiness sentence so
  it no longer counts annotate among remaining producers, and keeps the
  `Remaining follow-ups`, `Not this effort`, `Approach` and `Seed` lines.
  It removes the entry only when nothing remains.

## Deferred

- The open reconcile calls and the uncovered completeness paths, each its
  own later plan.
- Receipts for a direct `classify_plan_implementation` call, once that
  caller attaches a run logger.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete
  terminal failure receipt (not promoted to Jira). The resulting plan
  updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt, disposition
  and redaction rules.
- `docs/OPERATIONS.md`: `annotate` currently opens no `RunLogWriter`.
- `plan_tool/annotate.py`: `classify_plan_implementation`,
  `shell_annotate_invoker`, `_parse_annotation_result`, `AnnotateError`.
- `plan_tool/cli/annotate_cmd.py:cmd_annotate`: the command owner that
  currently opens no run logger.
- `plan_tool/shell.py:claude_invoke`: returns `(rc, stdout)`; missing
  binary is `(127, "")`.
- `plan_tool/cli/lessons_cmd.py`: fixed-slug run-log precedent.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar`.
- `docs/implementation-plans/plan-seeds/archive/seed-materialize-model-failure-receipts.replaced.md`:
  the previous slice's settled decisions.
