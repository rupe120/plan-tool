> **Auto-archived**: this plan was swept on 2026-12-02 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Completeness Model Failure Receipts
intent: Every conceptual-audit model call that `completeness-audit --iterate` fails
  or rejects leaves one redacted `model_failure_receipt` in the run log. The receipt
  records phase, attempt, reason, response byte count, digest and sidecar disposition,
  and is backed by the shared sidecar owner. The audit''s findings, coverage verdict,
  saved report and exit code stay exactly as they are today.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/completeness-model-failure-receipts.md
steps:
- id: 1
  intent: Gives an operator whose audit pass ended failed_or_malformed the failure
    reason and the rejected reply, without changing any audit result.
  files:
  - plan_tool/review.py
  - tests/test_review.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/completeness-model-failure-receipts/01-emit-redacted-model-failure-receipt.md
  status: done
  description: 'Emit a redacted model_failure_receipt from the conceptual audit''s
    reply-owning site, plan_tool/review.py:check_plan_audit, whenever completeness-audit
    --iterate captures a rejected reply. Add optional keyword-only run_logger and
    pass_number to check_plan_audit, both defaulting to None. audit_plan_until_stable
    passes its existing run_logger and its pass counter through. It already gets that
    logger from cli/completeness_phases.py, which receives it from the RunLogWriter
    opened at cli/completeness_cmd.py:846, so no CLI file changes. The captured set
    is closed. `invoker-raised` is the except branch: no response, so the disposition
    is no-response. `plan-quota` is a non-zero exit classified as ClaudeFailureKind.PLAN_QUOTA.
    `invoke` is any other non-zero exit, including 127. A non-zero exit hands the
    sidecar its stdout only when that stdout is non-empty; empty output (exit 127
    returns none) is no-response with no sidecar, never a written empty file. `missing-headings`
    is exit 0 with a required heading absent; it applies to both the re-prompted first
    reply and the final reply, and an empty reply lands here with zero bytes. A conforming
    reply emits nothing. Each rejection calls model_response_sidecar.store_model_response_sidecar
    directly, with producer_slug=run_logger.slug and a producer-owned receipt_identity
    that is unique for each reply across runs. RunLogWriter.model_failure_receipt
    then fires with phase `plan_audit`. The order is: classify, write the sidecar,
    emit the receipt, and only then re-prompt or return. Pick an attempt/identity
    encoding that carries pass_number, so the receipt joins to its pass''s claude_call_*
    rows (which log attempt=passes), and that keeps a pass''s first and re-prompted
    replies apart, since today both log the same attempt. Use the existing create.py:2036–2054
    direct-call pattern. Do not import roadmap.record_model_failure_receipt (that
    would add a review → roadmap edge), and add no helper, field, disposition, store
    or reason vocabulary. A sidecar OSError surfaces as `write-failed` through the
    existing sidecar owner. A run-log write that raises OSError is caught with a warning,
    catching OSError and nothing wider; audit_pass_end at review.py:9042 is the model
    for the warning only, since it catches every Exception. The receipt builder''s
    invariant ValueErrors are not caught, as DATA_CONTRACT.md already states for every
    producer. Neither failure changes recs, the _AuditSampleEvidence pass outcomes,
    coverage counters, re-prompt count, stderr skip lines, the saved report or the
    exit code. When no run logger is attached (non-`--iterate` audit, nested detail/split
    tail with _suppress_run_log), nothing is written. Destructive operations: none
    on this path. The sidecar writer only creates new files under .plan-tool/parse-failures/<plan-slug>/.
    No existing delete, overwrite or cleanup is added, narrowed or retired, and the
    sampler checkpoint discard is untouched. Tests in tests/test_review.py use a stubbed
    invoker and a recording or real tmp_path RunLogWriter. Headings missing on both
    attempts gives two `missing-headings` receipts with the correct byte count and
    digest, `written` sidecars that hold the reply, and no reply text in the JSONL.
    A raised invoker gives `invoker-raised`/no-response. A non-zero exit with output
    gives `invoke`, and a quota-classified exit gives `plan-quota`. A non-zero exit
    with empty output (exit 127) gives `invoke` with no-response and no sidecar. A
    recovered pass (rejected, then conforming) keeps its one receipt. A forced sidecar
    OSError gives `write-failed` and keeps the bytes and digest. A receipt write raising
    OSError still returns the same recs. No run logger means no sidecar and no receipt.
    Equal recs and sample outcomes with and without the logger. The first and re-prompted
    receipts of one pass stay distinguishable. A case fails if the emission is dropped
    or moved ahead of the sidecar write. Add one integration test in tests/cli/test_completeness_cmd.py,
    marked @pytest.mark.integration because it drives main() end to end. It runs completeness-audit
    --iterate with a rejecting stub and asserts that receipts appear in the run log
    while the exit code and saved report match a run without receipts.'
- id: 2
  intent: Records the new producer''s contract where operators look for it, and closes
    the completeness slice in the backlog once it ships.
  files:
  - DATA_CONTRACT.md
  - docs/OPERATIONS.md
  - RUNBOOK.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/completeness-audit-failure-receipts.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  depends_on_notes:
    1: the landed phase, reason tokens, attempt/identity encoding and sidecar path
      to document
  detail: docs/implementation-plans/plan-details/completeness-model-failure-receipts/02-document-completeness-audit.md
  status: done
  description: 'Document the completeness audit as a ModelFailureReceipt producer
    and update the source backlog entry. In DATA_CONTRACT.md § `ModelFailureReceipt`,
    add one producer paragraph in the same shape as the create/detail/candidate paragraphs.
    Read every value off the landed code in plan_tool/review.py, not this plan; if
    they disagree, the landed code wins. The paragraph names the phase (`plan_audit`),
    the four reasons (`invoker-raised`, `plan-quota`, `invoke`, `missing-headings`),
    the attempt/identity encoding that step 1 chose, the sidecar path under .plan-tool/parse-failures/<plan-slug>/,
    the rule that a receipt is emitted only under --iterate when a run logger is attached,
    the rule that a failed call with empty output is no-response with no sidecar,
    and that this producer also catches and warns on an OSError from the run-log write
    (the receipt builder''s invariant ValueErrors still propagate). Also add the completeness
    audit to the two operator-facing producer lists: the `model_failure_receipt` bullet
    in docs/OPERATIONS.md and the sentence in RUNBOOK.md that names the commands that
    emit it, each with the phase, the reasons and how `attempt` maps to a pass. In
    BUG_BACKLOG.md''s entry ''Model-backed commands do not share one complete terminal
    failure receipt'', move the completeness audit''s conceptual call under --iterate
    out of `Remaining slices` into a dated shipped-slice line that names that scope,
    and keep seed materialization, annotate and reconcile there. List the completeness
    paths this slice does not cover (the uncovered completeness paths that the plan''s
    Out of scope names) as remaining follow-ups in the entry, and correct its **Files**
    and **Symptom** lines and its Route/Readiness triage note, which counts the remaining
    producers, to match. Remove the whole entry only if no slice remains. Add a changelog.d
    fragment for the new run-log receipt, because user-visible plan_tool/ changes
    ship one in the same branch. Verification for this non-code step: the reasons
    and phase named in DATA_CONTRACT.md match what `rg` finds in review.py; tests/test_data_contract.py
    stays green; the BUG_BACKLOG entry still lists seed materialization, annotate,
    reconcile and the uncovered completeness paths.'
---
# Completeness Model Failure Receipts

## Overview

The conceptual audit is the model call `review.py:check_plan_audit` makes (`review.py:7916`). Each pass of `review.py:audit_plan_until_stable` calls it once, and a second time when the reply lacks a required findings heading. A failed or rejected reply is discarded today. The run log keeps `claude_call_start`/`claude_call_end` (phase `plan_audit`, `rc`, `stdout_bytes`) and an `audit_pass_end` outcome (`errored`, `failed_or_malformed`, `terminal_plan_quota`). Stderr gets a free-text skip line. The saved report keeps only `failed_or_malformed_pass_count`. No reason token, digest or raw reply is retained.

## Problem statement

An operator whose audit pass ends `failed_or_malformed` cannot tell which failure happened: a raised invoker, a non-zero exit, a terminal plan quota, a missing heading, or an empty reply. The operator also cannot inspect the reply that was rejected, because it is not kept anywhere. `create`, `detail`, roadmap stages, candidate proposal/review and `run` already answer both questions with the shared receipt.

## Architecture

Decided earlier and not reopened here: each producer decides which rejections it captures. A failed optional diagnostic write never changes the command's real outcome. Run-log JSONL never holds raw reply text. A missing or failed sidecar capture is stated explicitly in `sidecar_disposition`. The sidecar vocabulary stays the closed four-value contract.

- **Reuse the shared owners unchanged.** The audit calls `model_response_sidecar.store_model_response_sidecar` and then `RunLogWriter.model_failure_receipt` directly, the same way `create.py` and `detail.py` do. It does not import `roadmap.record_model_failure_receipt`, which would add a `review` → `roadmap` edge. It adds no helper, field, disposition or store.
- **Captured rejections and their reasons.** The set is closed and producer-owned. `reason` is always a token and never contains exception or reply prose.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoker-raised` | the invoker raises | none, so the disposition is `no-response` |
  | `plan-quota` | non-zero exit classified as a terminal plan quota | stdout when non-empty, otherwise none (`no-response`) |
  | `invoke` | any other non-zero exit, including 127 | stdout when non-empty, otherwise none (`no-response`); exit 127 returns no output |
  | `missing-headings` | exit 0 but a required heading is absent, both on the re-prompted first reply and on the final reply. An empty reply lands here with zero bytes. | stdout |

  A conforming reply emits no receipt.
- **Emit only where a run logger is attached.** No logger means no sidecar and no receipt. The non-`--iterate` audit and a nested detail/split tail call open no run log, so they stay byte-identical. Installing a log there is a separate effort.
- **Joinable and distinguishable.** Phase is `plan_audit`, matching the pass's existing `claude_call_*` rows. A receipt carries the audit pass number, which `audit_plan_until_stable` hands to the emitting site with the run logger, so it joins to its pass, and the first and re-prompted replies of one pass must stay distinguishable. Step 1 chooses the `attempt`/identity encoding and step 2 records it in `DATA_CONTRACT.md`. The sidecar goes under the plan slug the run log already uses (no new namespace). `receipt_identity` is unique per reply across runs.
- **Ordering and best-effort.** The audit classifies the failure, writes the sidecar, emits the receipt, and only then re-prompts or ends the pass. A sidecar `OSError` becomes `write-failed`. A run-log write that raises `OSError` is caught with a warning, catching `OSError` and nothing wider (`audit_pass_end` at `review.py:9042` is the model for the warning only, since it catches every `Exception`); the receipt builder's invariant `ValueError`s are not caught, as `DATA_CONTRACT.md` states for every producer. Neither one changes recs, pass outcomes, coverage counts, the saved report or the exit code.

## Scope guardrails

- Do not put raw reply text, prompt text, exception text or validation prose in the run-log JSONL.
- Do not change any audit outcome, coverage counter, convergence/stop rule, re-prompt count or exit code. A failed sidecar or receipt write never replaces the audit's real result.
- Do not add a store, namespace, sidecar disposition, shared reason vocabulary or receipt field.
- Do not emit receipts from the purity scan, `apply_finding`, or any other command.

## Audit guardrails

- Judge only the conceptual-audit call under `--iterate`. A missing receipt anywhere else is out of scope, not a gap.
- Do not ask for a gate, finding or exit-code change keyed on a receipt. The receipt is delivered, not verified.
- Do not ask for an assessment of the quality of a reason or a reply.

## Expected placement

Emission lives in `plan_tool/review.py`, at the site that owns the reply. The sidecar write stays in `plan_tool/model_response_sidecar.py` and the event stays in `plan_tool/run_log.py`. Tests go in `tests/test_review.py` and `tests/cli/test_completeness_cmd.py`. Docs go in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md` and `BUG_BACKLOG.md`.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete terminal failure receipt (not promoted to Jira). The resulting plan updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt and disposition contract and the existing producer paragraphs.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar`: the shared owners.
- `plan_tool/create.py` (`store_model_response_sidecar` at 2036, receipt at 2047) and `plan_tool/detail.py` (receipt at 2950): the direct-call pattern to follow.
- `plan_tool/review.py:check_plan_audit` and `audit_plan_until_stable`, and `plan_tool/cli/completeness_cmd.py:846`: the producer and its run-log owner.
- `docs/implementation-plans/archive/2-model-failure-receipts-producers.md`: the previous slice's settled decisions.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- The other `Remaining slices` producers: seed materialization (`roadmap.py:_materialize_plan_seed`), annotate and reconcile. Each one is its own later plan.
- Other model calls that run during `completeness-audit`: the purity scan (`detail._cached_purity_findings`) and `launcher.apply_finding`. Their owners and other callers belong to other producer slices. `review`'s semantic-review and extract-lessons calls are also excluded.
- Opening a run log for the non-`--iterate` audit or for the follow-on audit that `detail`, `split` and `merge` run with their run log suppressed (a nested tail call).
- **The uncovered completeness paths** are the completeness-audit model calls and paths this plan leaves without a receipt: the purity scan, `launcher.apply_finding`, the non-`--iterate` audit, and that nested tail audit. Every other section refers to this term and does not restate or count it.
- Exception classification, CLI return-code policy, terminal status vocabulary, template-read normalization, and interrupt lifecycle behavior.
- A shared reason vocabulary, sidecar retention or cleanup, a sidecar reader, and the sidecar-directory collision MINOR entry.

## Risks

- **Attempt ambiguity.** Both calls in one pass already log the same `claude_call_*` attempt. A receipt that copies that attempt number cannot tell the re-prompted reply from the final one. The joinability decision above guards against this.
- **The receipt lies about capture.** If the receipt is emitted before the sidecar result exists, it can name a file that is not there. The ordering above guards against this.
- **A diagnostic failure turns into an audit failure.** The best-effort catch guards against this, and a test pins it.

## Testing

Deterministic tests with a stubbed invoker and no live model call:

- An unparseable reply (headings missing on both attempts) yields two `missing-headings` receipts with the correct byte count and digest, `written` sidecars that hold the reply, and no reply text in the JSONL.
- A raised invoker yields `invoker-raised` with `no-response`.
- A non-zero exit with output yields `invoke`; a non-zero exit with empty output (exit 127) yields `invoke` with `no-response` and no sidecar.
- A recovered pass (rejected, then conforming on the re-prompt) keeps its receipt.
- A forced sidecar `OSError` yields `write-failed` with the byte count and digest kept.
- A receipt write that raises `OSError` still completes the audit.

In every case the returned recs, coverage counts and `completeness-audit --iterate` exit code match a run without receipts. A run without a run logger writes neither a sidecar nor a receipt. Dropping the emission, or moving it ahead of the sidecar write, must turn a test red.

## Acceptance criteria

- Each captured rejection under `--iterate` emits exactly one receipt with the reason from the table, and a `sidecar_path` only when the disposition is `written`.
- Audit outcome, saved report and exit code do not change, including when the sidecar or receipt write fails.
- `DATA_CONTRACT.md` lists the completeness audit as a producer, with its phase, reasons, attempt encoding and sidecar path, and the producer lists in `docs/OPERATIONS.md` and `RUNBOOK.md` name it too.
- The final docs/status step updates `BUG_BACKLOG.md`. It moves the conceptual audit under `--iterate` out of `Remaining slices` into a dated shipped-slice line that names that scope, keeps the other slices, lists the uncovered completeness paths named under Out of scope as remaining follow-ups, and corrects the entry's **Files** and **Symptom** lines and its triage note's count of remaining producers. It removes the whole entry only when no slice remains.

## Deferred

- Receipts for the uncovered completeness paths named under Out of scope, each once a run log or producer slice exists for it.
