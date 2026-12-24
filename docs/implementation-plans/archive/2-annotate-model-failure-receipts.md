> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Annotate Model Failure Receipts
intent: Every `plan-tool annotate` model call that fails or returns an unusable reply
  leaves one redacted `model_failure_receipt` in that command's run log, backed by
  the shared sidecar owner. Annotate's reports, seeds, batch summary, source files
  and exit code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/annotate-model-failure-receipts.md
steps:
- id: 1
  intent: Prepare annotate to see backend exit codes without breaking existing stdout-only
    test stubs.
  files:
  - plan_tool/annotate.py
  - tests/test_annotate.py
  complexity: low
  change_type: refactor
  detail: docs/implementation-plans/plan-details/annotate-model-failure-receipts/01-annotate-invocation-parts-plan-tool.md
  status: done
  description: Add `_annotate_invocation_parts` in `plan_tool/annotate.py`, mirroring
    `review.py:_plan_audit_invocation_parts`, so a stdout-only stub maps to exit 0
    and a production `(rc, stdout)` tuple can land next without rewriting callers.
    Widen the invoker result type to accept `str | tuple[int, str]` while `shell_annotate_invoker`
    still returns stdout only; change `classify_plan_implementation` to read the reply
    string only through the helper so behavior stays identical at HEAD. Add a `tests/test_annotate.py`
    case that a stdout-only stub still classifies as today.
- id: 2
  intent: Record one redacted terminal receipt for every rejected annotate model reply
    when a run logger is present.
  files:
  - plan_tool/annotate.py
  - tests/test_run_log_call_coverage.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Supplies `_annotate_invocation_parts` so stubs stay exit-0 while production
      can return non-zero rc.
  detail: docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md
  status: done
  description: 'In `plan_tool/annotate.py`, make `shell_annotate_invoker` return `(rc,
    stdout)` from `claude_invoke`, and extend `classify_plan_implementation` with
    optional `run_logger` and `phase` (default `annotate`). When a logger is attached,
    emit `claude_call_start` with `prompt_bytes` and `prompt_sha256=hash_prompt(prompt)`
    for the rendered annotate prompt, then `bind_shell_sink` around the single invoke.
    A spawned production `claude_invoke` writes the paired `claude_call_end` through
    that sink. Any logged invoke that does not produce a shell `claude_call_end` —
    a stdout-only stub, a raised invoker, or the missing binary path that returns
    `(127, "")` with no subprocess, or an explicit `(rc, stdout)` tuple stub — gets
    exactly one synthetic `claude_call_end` from classify after `_annotate_invocation_parts`
    normalizes the result, via `launcher._emit_claude_call_end`. Synthesize when `invoker
    is not shell_annotate_invoker`, or when the real shell wrapper returned `exit_code
    == 127`. The helper only maps `str | tuple[int, str]` to `(exit_code, stdout)`
    and does not emit logging. Classify never writes a second end for a call the sink
    already closed. Parse stdout with `_parse_annotation_result` as today, so a parseable
    reply still succeeds even when normalized rc is non-zero, and `AnnotateError`
    text stays the text HEAD would have printed for that stdout. After a parse failure,
    a normalized non-zero rc, including 127, records `invoke`; exit 0 or a stdout-only
    stub records `parse`. A raised invoker records `invoker-raised` and re-raises
    unchanged after the receipt. Every receipt uses `attempt=1`. JSONL keeps the human-readable
    `phase`. The sidecar identity uses a filename-safe stem of that phase: replace
    each run of characters outside `[A-Za-z0-9._-]` with a single `-`, then strip
    leading and trailing `-`. If that stem is empty, use `annotate`. Write the sidecar
    through `store_model_response_sidecar` with `producer_slug="_annotate"` and identity
    `{run_id}-{safe_phase}-attempt1`, then `run_logger.model_failure_receipt`, then
    surface `AnnotateError` as today. Order: sidecar, receipt, then raise. Best-effort
    on sidecar or receipt `OSError` (`write-failed` when bytes exist); never change
    `AnnotateError` text, reports, seeds, archive, batch summary, or exit codes. A
    parseable reply and `run_logger=None` emit no sidecar and no receipt. The CLI
    report/seed `write_text` / default-seed `open("x")` paths are untouched because
    this function still returns or raises before any disk writes. In the same step,
    move `annotate.py:classify_plan_implementation` from `DEFERRED_SITES` to `LOGGED_SITES`
    in `tests/test_run_log_call_coverage.py`, because classify now binds a sink when
    a logger is present and the deferred-site check fails as soon as that bind lands.'
- id: 3
  intent: Give `plan-tool annotate` a JSONL trail and in-flight snapshot so receipts
    and `claude_call_*` rows have an owner.
  files:
  - plan_tool/cli/annotate_cmd.py
  - tests/cli/test_annotate_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Receipt emission in classify only fires when a run logger is attached from
      the CLI.
  detail: docs/implementation-plans/plan-details/annotate-model-failure-receipts/03-plan-tool-cli-annotate-cmd-py-open-one.md
  status: done
  description: In `plan_tool/cli/annotate_cmd.py`, open one `RunLogWriter.start` per
    command with `command="annotate"`, fixed slug `annotate`, and argv/flags (matching
    `lessons_cmd` / `lessons-consolidate`), covering single-source and batch runs.
    Start that writer only after the current cmd-level validation exits have passed
    (`--iterate`, expansion errors, no matched plans, `--report`/`--seed` with more
    than one source, and duplicate-output checks) and the source list is non-empty.
    Those validation-only exits open no run log. Per-source guards inside `_annotate_one`
    that run before classify, such as a default seed collision, still sit inside an
    opened log. Wrap the batch loop in `try` / `finally` so `run_end` always runs
    with the same rc the handler returns today. Pass the logger and phase (`annotate`
    for one source, `annotate:<source-key>` per batch row, using the Architecture
    `source-key` rule) into `classify_plan_implementation`. Preserve batch continue-on-error,
    stderr messages, artifact writes, `--archive` moves, and exit codes. No change
    to `annotate_render` or archive destructive moves. Add one CLI test in `tests/cli/test_annotate_cmd.py`
    that a classify path creates `.plan-tool/runs/annotate/*.jsonl`.
- id: 4
  intent: Lock the annotate receipt contract without a live backend.
  files:
  - tests/test_annotate.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Receipt and invoke/parse paths must exist before the suite can assert them.
  detail: docs/implementation-plans/plan-details/annotate-model-failure-receipts/04-deterministic-receipt-coverage-tests.md
  status: done
  description: 'Add deterministic receipt coverage in `tests/test_annotate.py` beside
    existing classify fixtures: a parseable reply with non-zero rc still succeeds
    and emits no receipt; a non-zero rc with unparseable stdout yields `invoke` with
    correct bytes/digest and no reply text in JSONL, and the `AnnotateError` text
    matches a parse of that same stdout; empty stdout invoke is `no-response`; exit-0
    unparseable yields `parse` with `written` sidecar under `.plan-tool/parse-failures/_annotate/`;
    a missing-binary `(127, "")` path leaves one `claude_call_end`; whitespace-only
    unparseable retains bytes; raised invoker yields `invoker-raised` with `no-response`
    and the exception still propagates; success emits no receipt; monkeypatched `model_response_sidecar.durable_write_bytes`
    `OSError` yields `write-failed` with digest kept and the same `AnnotateError`
    as without receipts; `run_logger=None` writes no sidecar. Keep all existing classify
    tests green on stdout-only stubs.'
- id: 5
  intent: Prove the public annotate command actually records receipts, not only the
    orchestrator in isolation.
  files:
  - tests/cli/test_annotate_cmd.py
  complexity: low
  change_type: feature
  depends_on:
  - 3
  depends_on_notes:
    3: CLI must open the run log and thread phase/logger before JSONL assertions can
      pass.
  detail: docs/implementation-plans/plan-details/annotate-model-failure-receipts/05-one-cli-wiring-test-tests-cli-test.md
  status: done
  description: Add one CLI wiring test in `tests/cli/test_annotate_cmd.py` that drives
    `cmd_annotate` with a stub invoker on the real `_annotate_one` path, reads `.plan-tool/runs/annotate/*.jsonl`,
    and asserts a `model_failure_receipt` plus paired `claude_call_start` / `claude_call_end`
    rows with no rejected reply text in the log. Add a batch case proving two sources
    that share a basename get distinct `annotate:<source-key>` phases and filename-safe
    sidecar identities in one run, with the Architecture `source-key` digest rule
    applied so sanitized paths that would otherwise collide stay distinct. Add one
    CLI case that drives a validation-only `cmd_annotate` exit such as `--iterate`
    or no matched plans and asserts no `.plan-tool/runs/annotate/` JSONL was created.
- id: 6
  intent: Make the annotate receipt discoverable and record that this backlog slice
    shipped.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/annotate-model-failure-receipts.md
  complexity: medium
  change_type: non-code
  depends_on:
  - 4
  - 5
  depends_on_notes:
    4: Backlog closure assumes classify receipt tests pass.
    5: Backlog closure assumes CLI receipt wiring and JSONL assertions pass.
  detail: docs/implementation-plans/plan-details/annotate-model-failure-receipts/06-document-annotate-producer-data.md
  status: done
  description: 'Document the annotate producer in `DATA_CONTRACT.md` (`ModelFailureReceipt`:
    phase `annotate` or `annotate:<source-key>`, reasons `invoke` / `parse` / `invoker-raised`,
    `attempt=1`, sidecar under `.plan-tool/parse-failures/_annotate/` named from the
    filename-safe phase stem, receipt only with a run logger, and no run log on validation-only
    exits), `docs/OPERATIONS.md` (add annotate to the `model_failure_receipt` producer
    list and remove the sentence that annotate opens no run log), `DATA_CONTRACT.md`
    `run_end` prose that still lists `annotate` among commands that never open a `RunLogWriter`
    or never record a backend call, and `RUNBOOK.md` (how to read annotate receipts
    and sidecars, in the same shape as other producers). Add `changelog.d/annotate-model-failure-receipts.md`.
    Update `BUG_BACKLOG.md` entry "Model-backed commands do not share one complete
    terminal failure receipt": dated shipped-slice line for annotate; narrow `Files`,
    `Symptom`, and `Remaining slices` to the open reconcile calls and uncovered completeness
    paths; update `Route` readiness so annotate is not counted among remaining producers;
    keep `Remaining follow-ups`, `Not this effort`, `Approach`, and `Seed` intact.'
---
# Annotate Model Failure Receipts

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

## Architecture

Settled earlier and not reopened here: each producer owns a closed reason
set. A failed diagnostic write never changes the command's real outcome.
Run-log JSONL never holds raw reply text. Sidecar disposition is always
explicit, from the closed four-value contract. A failed call with no output
is `no-response` and writes no sidecar. Whitespace is a real rejected
response. The receipt is delivered, not verified.

- **Open one command run log.** After `cmd_annotate`'s current cmd-level
  validation exits have passed and the source list is non-empty, it starts
  one `RunLogWriter` with command `annotate` and a fixed slug `annotate`,
  matching `lessons-consolidate`'s fixed-slug pattern. Validation-only exits
  (`--iterate`, expansion errors, no matched plans, `--report`/`--seed` with
  more than one source, duplicate-output checks) open no run log. Per-source
  guards that run before classify still sit inside an opened log. One log
  covers a single source and a batch. Direct `classify_plan_implementation`
  calls with no logger write neither a sidecar nor a receipt.
- **Reuse the shared owners unchanged.** Emission uses
  `model_response_sidecar.store_model_response_sidecar` and
  `RunLogWriter.model_failure_receipt`. Annotate does not import
  `roadmap.record_model_failure_receipt`. No new helper, field, disposition,
  namespace or shared reason vocabulary.
- **Captured outcomes.** The set is closed.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoke` | normalized `exit_code` is non-zero, including 127, and `_parse_annotation_result` raises `AnnotateError` | stdout, if any |
  | `parse` | exit 0, or a stdout-only test invoker, and `_parse_annotation_result` raises `AnnotateError` | the raw reply |
  | `invoker-raised` | the invoker raises; the exception is re-raised unchanged after the receipt | none, so `no-response` |

  A parseable reply emits no receipt, including when normalized rc is
  non-zero, because HEAD already treats that stdout as success. Annotate
  has no retry, so `attempt` is 1. Classify always parses the returned
  stdout as today; the receipt reason is chosen only after that parse
  fails. Phase is `annotate` for a single
  source. A batch uses `annotate:<source-key>` so two sources in one log
  stay distinguishable. `source-key` starts from the source path relative to
  the repo root when the source sits inside it, otherwise the resolved path.
  Replace each run of characters outside `[A-Za-z0-9._-]` with a single `-`,
  strip leading or trailing `-`, and if that stem is empty use `source`.
  Then append `-` and the first 12 hex characters of the SHA-256 of the
  unsanitized path string, so two paths that sanitize alike still get
  distinct keys. JSONL keeps that human-readable `phase`. The sidecar
  identity uses the same character replacement on the full phase, and if
  that stem is empty uses `annotate`, so `{run_id}-{safe_phase}-attempt1`
  stays one filename and a batch `:` never lands in the leaf name. Two
  sources that share a basename, or whose paths sanitize alike, therefore
  keep distinct phases and sidecar identities.
  The sidecar lives under `.plan-tool/parse-failures/_annotate/`. An empty
  reply records `no-response`. A whitespace-only reply is retained.
- **Keep the test seam.** Existing tests that pass a stdout-only invoker
  stay valid: a successful stub is exit 0. Invoke-failure coverage uses the
  production wrapper or an explicit non-zero stub, not a rewrite of every
  annotate test. When a logger is attached, classify writes one
  `claude_call_end` via `launcher._emit_claude_call_end` for every invoke
  the shell sink does not close, including a stdout-only stub, an explicit
  `(rc, stdout)` tuple stub, and the missing-binary `(127, "")` path.
  The matching `claude_call_start` carries `prompt_bytes`
  and `prompt_sha256=hash_prompt(prompt)` for the rendered annotate prompt.
- **Ordering and best-effort.** Classify the rejection, write the sidecar,
  emit the receipt, then raise `AnnotateError` or re-raise. A sidecar
  `OSError` becomes `write-failed`. Neither a sidecar failure nor a receipt
  write changes the CLI result, artifacts or exit code.
- **JSONL stays redacted.** The annotate log holds no reply, prompt,
  source body or `AnnotateError` prose.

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

## Steps

See the `steps:` block in the frontmatter.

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

## Risks

- **The receipt lies about capture.** Emitting before the sidecar result
  exists can name a missing file. The ordering above guards this.
- **Invoke and parse stay collapsed.** Leaving `shell_annotate_invoker`
  discarding the exit code would keep a failed backend reply looking like a
  parse failure. The invoke/parse split after parse failure guards this
  without changing a parseable non-zero reply's success.
- **JSONL starts holding replies.** The receipt helper never writes reply
  text. A test that searches the JSONL for the rejected reply guards this.
- **A direct call without a logger starts writing files.** Emission stays
  behind an attached run logger.
- **A batch receipt cannot be joined to its source.** The per-source
  `source-key` phase above guards this, including two sources that share a
  basename or whose paths sanitize alike.

## Testing

Deterministic tests with a stubbed invoker and no live model call, on an
annotate path that has a run logger:

- A non-zero backend exit with unparseable stdout yields `invoke` with the
  correct byte count and digest when stdout is non-empty, and `no-response`
  when it is empty; the JSONL holds no reply text. The `AnnotateError` text
  matches a parse of that same stdout.
- A parseable reply with non-zero rc still succeeds and emits no receipt.
- An exit-0 unparseable reply yields `parse` with a `written` sidecar.
- A missing-binary `(127, "")` invoke leaves one `claude_call_end`.
- A whitespace-only unparseable reply retains the whitespace bytes.
- A raised invoker yields `invoker-raised` with `no-response`, and the
  exception still propagates.
- A parseable reply yields no receipt.
- A forced sidecar `OSError` yields `write-failed` with byte count and
  digest kept, and the CLI result still matches a run without receipts.
- No logger means no sidecar and no receipt.
- A batch of two sources records a distinguishable phase per source,
  including two sources that share a basename and two paths that sanitize
  to the same stem. Sidecar leaf names use the filename-safe phase stem
  and contain no `:`.
- A validation-only `cmd_annotate` exit opens no run log.
- A logger-backed stub invoke leaves one `claude_call_start` and one
  `claude_call_end` in the annotate run log. The start row carries
  `prompt_sha256` for the rendered prompt and does not carry the prompt
  text.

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
- After parse failure, a non-zero backend exit is `invoke`, not `parse`.
  An unparseable exit-0 reply is `parse`. A raised invoker is
  `invoker-raised`. A parseable reply still succeeds, including when
  normalized rc is non-zero.
- Annotate report, seed, archive move, batch summary and exit code do not
  change, including when the sidecar write fails.
- The run-log JSONL holds no rejected reply text.
- A batch of two sources that share a basename, or whose paths sanitize to
  the same stem, records distinct phases and sidecar identities. Sidecar
  leaf names stay filename-safe.
- Validation-only `cmd_annotate` exits open no run log.
- `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` list the
  annotate producer and no longer say that `annotate` opens no run log
  or records no backend call; a `changelog.d` fragment names the change.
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
