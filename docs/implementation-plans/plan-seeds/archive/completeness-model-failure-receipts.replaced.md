> **Replaced**: this file has been superseded by `docs/implementation-plans/2-completeness-model-failure-receipts.md`.
> Preserved here for history; do not edit.

# Seed: model-failure receipts for the completeness audit

## Outcome

Every conceptual-audit model call that `completeness-audit --iterate` fails or rejects leaves one redacted `model_failure_receipt` in the run log. The receipt records phase, attempt, reason, response byte count, digest and sidecar disposition, and is backed by the shared sidecar owner. The audit's findings, coverage verdict, saved report and exit code stay exactly as they are today.

## Overview

The conceptual audit is the model call `review.py:check_plan_audit` makes (`review.py:7916`). Each pass of `review.py:audit_plan_until_stable` calls it once, and a second time when the reply lacks a required findings heading. A failed or rejected reply is discarded today. The run log keeps `claude_call_start`/`claude_call_end` (phase `plan_audit`, `rc`, `stdout_bytes`) and an `audit_pass_end` outcome (`errored`, `failed_or_malformed`, `terminal_plan_quota`). Stderr gets a free-text skip line. The saved report keeps only `failed_or_malformed_pass_count`. No reason token, digest or raw reply is retained.

## Problem statement

An operator whose audit pass ends `failed_or_malformed` cannot tell which failure happened: a raised invoker, a non-zero exit, a terminal plan quota, a missing heading, or an empty reply. The operator also cannot inspect the reply that was rejected, because it is not kept anywhere. `create`, `detail`, roadmap stages, candidate proposal/review and `run` already answer both questions with the shared receipt.

## In scope

- The reply-owning site of the conceptual audit in `plan_tool/review.py`, reached from `completeness-audit --iterate` (`cli/completeness_phases.py`, which passes the run logger opened at `cli/completeness_cmd.py:846`).
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: one producer paragraph for the completeness audit, in the same shape as the existing `create`/`detail`/candidate paragraphs.
- The source backlog entry in `BUG_BACKLOG.md`.

## Architecture

Decided earlier and not reopened here: each producer decides which rejections it captures. A failed optional diagnostic write never changes the command's real outcome. Run-log JSONL never holds raw reply text. A missing or failed sidecar capture is stated explicitly in `sidecar_disposition`. The sidecar vocabulary stays the closed four-value contract.

- **Reuse the shared owners unchanged.** The audit calls `model_response_sidecar.store_model_response_sidecar` and then `RunLogWriter.model_failure_receipt` directly, the same way `create.py` and `detail.py` do. It does not import `roadmap.record_model_failure_receipt`, which would add a `review` → `roadmap` edge. It adds no helper, field, disposition or store.
- **Captured rejections and their reasons.** The set is closed and producer-owned. `reason` is always a token and never contains exception or reply prose.

  | `reason` | When | Response handed to the leaf |
  | --- | --- | --- |
  | `invoker-raised` | the invoker raises | none, so the disposition is `no-response` |
  | `plan-quota` | non-zero exit classified as a terminal plan quota | stdout |
  | `invoke` | any other non-zero exit, including 127 | stdout |
  | `missing-headings` | exit 0 but a required heading is absent, both on the re-prompted first reply and on the final reply. An empty reply lands here with zero bytes. | stdout |

  A conforming reply emits no receipt.
- **Emit only where a run logger is attached.** No logger means no sidecar and no receipt. The non-`--iterate` audit and a nested detail/split tail call open no run log, so they stay byte-identical. Installing a log there is a separate effort.
- **Joinable and distinguishable.** Phase is `plan_audit`, matching the pass's existing `claude_call_*` rows. A receipt must join to its pass, and the first and re-prompted replies of one pass must stay distinguishable. `create` chooses the `attempt`/identity encoding and pins it in `DATA_CONTRACT.md`. The sidecar goes under the plan slug the run log already uses (no new namespace). `receipt_identity` is unique per reply across runs.
- **Ordering and best-effort.** The audit classifies the failure, writes the sidecar, emits the receipt, and only then re-prompts or ends the pass. A sidecar `OSError` becomes `write-failed`. A run-log write failure is caught and warned the same way `audit_pass_end` is (`review.py:9042`). Neither one changes recs, pass outcomes, coverage counts, the saved report or the exit code.

## Out of scope

- The other `Remaining slices` producers: seed materialization (`roadmap.py:_materialize_plan_seed`), annotate and reconcile. Each one is its own later plan.
- Other model calls that run during `completeness-audit`: the purity scan (`detail._cached_purity_findings`) and `launcher.apply_finding`. Their owners and other callers belong to other producer slices. `review`'s semantic-review and extract-lessons calls are also excluded.
- Opening a run log for the non-`--iterate` audit or for a nested tail call.
- Exception classification, CLI return-code policy, terminal status vocabulary, template-read normalization, and interrupt lifecycle behavior.
- A shared reason vocabulary, sidecar retention or cleanup, a sidecar reader, and the sidecar-directory collision MINOR entry.

## Allowed behavior changes

- `completeness-audit --iterate` emits a `model_failure_receipt` for each captured rejection.
- It writes a sidecar under `.plan-tool/parse-failures/<plan-slug>/` for each captured rejection that has a reply.

Nothing else changes: stderr lines, findings, pass outcomes, coverage fields, saved report, re-prompt count and exit code all stay as they are.

## Allowed reorganization

None. Threading the run logger to the reply-owning site is the only plumbing allowed.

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

Emission lives in `plan_tool/review.py`, at the site that owns the reply. The sidecar write stays in `plan_tool/model_response_sidecar.py` and the event stays in `plan_tool/run_log.py`. Tests go in `tests/test_review.py` and `tests/cli/test_completeness_cmd.py`. Docs go in `DATA_CONTRACT.md` and `BUG_BACKLOG.md`.

## Risks

- **Attempt ambiguity.** Both calls in one pass already log the same `claude_call_*` attempt. A receipt that copies that attempt number cannot tell the re-prompted reply from the final one. The joinability decision above guards against this.
- **The receipt lies about capture.** If the receipt is emitted before the sidecar result exists, it can name a file that is not there. The ordering above guards against this.
- **A diagnostic failure turns into an audit failure.** The best-effort catch guards against this, and a test pins it.

## Testing

Deterministic tests with a stubbed invoker and no live model call:

- An unparseable reply (headings missing on both attempts) yields two `missing-headings` receipts with the correct byte count and digest, `written` sidecars that hold the reply, and no reply text in the JSONL.
- A raised invoker yields `invoker-raised` with `no-response`.
- A non-zero exit yields `invoke`.
- A recovered pass (rejected, then conforming on the re-prompt) keeps its receipt.
- A forced sidecar `OSError` yields `write-failed` with the byte count and digest kept.
- A failing receipt write still completes the audit.

In every case the returned recs, coverage counts and `completeness-audit --iterate` exit code match a run without receipts. A run without a run logger writes neither a sidecar nor a receipt. Dropping the emission, or moving it ahead of the sidecar write, must turn a test red.

## Acceptance criteria

- Each captured rejection under `--iterate` emits exactly one receipt with the reason from the table, and a `sidecar_path` only when the disposition is `written`.
- Audit outcome, saved report and exit code do not change, including when the sidecar or receipt write fails.
- `DATA_CONTRACT.md` lists the completeness audit as a producer, with its phase, reasons, attempt encoding and sidecar path.
- The final docs/status step updates `BUG_BACKLOG.md`. It moves completeness out of `Remaining slices` into a dated shipped-slice line and leaves the other slices unchanged. It removes the whole entry only when no slice remains.

## Deferred

- Receipts for the non-`--iterate` audit, once a run log exists on that path.

## References

- BUG_BACKLOG.md entry: Model-backed commands do not share one complete terminal failure receipt (not promoted to Jira). The resulting plan updates it when this slice ships.
- `DATA_CONTRACT.md` § `ModelFailureReceipt`: the receipt and disposition contract and the existing producer paragraphs.
- `plan_tool/run_log.py:RunLogWriter.model_failure_receipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar`: the shared owners.
- `plan_tool/create.py` (`store_model_response_sidecar` at 2036, receipt at 2047) and `plan_tool/detail.py` (receipt at 2950): the direct-call pattern to follow.
- `plan_tool/review.py:check_plan_audit` and `audit_plan_until_stable`, and `plan_tool/cli/completeness_cmd.py:846`: the producer and its run-log owner.
- `docs/implementation-plans/archive/2-model-failure-receipts-producers.md`: the previous slice's settled decisions.
