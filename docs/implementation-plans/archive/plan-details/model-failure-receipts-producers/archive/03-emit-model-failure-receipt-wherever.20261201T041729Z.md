> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Emit model_failure_receipt at create's three captured-rejection sites

## Summary

`plan_tool/create.py` emits one redacted `model_failure_receipt` for each rejected reply it already captures: the terminal failure in `propose_steps_from_claude`, the discarded soft-rejection repair in `_note_discarded_repair`, and the repaired response in `propose_references_from_claude`. Each site calls `run_logger.model_failure_receipt` directly with the result step 1 gets back from `store_model_response_sidecar`. The receipt follows the sidecar write and comes before the return. The existing `parse_failure` rows and the command outcome do not change. The key decision is that create adds no new capture and no shared helper, so a first-attempt rejection the repair recovers still leaves nothing.

## Table of Contents

- [Summary](#summary) — outcome, files and key decision
- [Table of Contents](#table-of-contents) — this list
- [Why](#why) — what is missing today
- [Input](#input) — what step 1 hands this step
- [Files (creates vs edits)](#files-creates-vs-edits) — the two files touched
- [Implementation](#implementation) — requirements, approach and gotchas
- [Tests](#tests) — cases and the green gate
- [Acceptance criteria](#acceptance-criteria) — checkable end state
- [References](#references) — contract and sibling producers
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

Roadmap stages (`plan_tool/roadmap.py:record_model_failure_receipt`) and `plan-tool run` (`plan_tool/launcher.py:_record_step_failure_receipt`) already write a receipt carrying the byte count, SHA-256 digest and sidecar disposition. Create writes the sidecar and a `parse_failure` row only when the file was written. When the write fails, or the response is empty, create leaves no run-log record that a reply was rejected. After step 1, create holds the sidecar result (`outcome`, `digest`, `response_bytes`) at each capture site, so the receipt is a small addition there.

## Input

- **Step 1 output:** `plan_tool/create.py` no longer has `_dump_failed_response`. Each of the three capture sites calls `plan_tool/model_response_sidecar.py:store_model_response_sidecar` and keeps the `ModelResponseSidecarResult`. Read the landed code at HEAD for the exact helper shape and local variable names; HEAD wins over this file.
- **Receipt method:** `plan_tool/run_log.py:RunLogWriter.model_failure_receipt(*, phase, attempt, reason, response_bytes, response_sha256, sidecar_result)`. It raises `ValueError` when `response_bytes` is set but the digest is missing, or when a written path is outside `repo_root`. The sidecar result always carries both once a reply exists.
- **Writer attributes:** the run logger exposes `repo_root` and `run_id`. `RunLoggerLike` in `create.py` is `object`, so tests pass recording fakes.
- **Limit:** none of this checks the quality of a reason or of a response.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/create.py`:
    - `_note_discarded_repair`: emit a receipt for the discarded repair, phase `propose_steps`, attempt 2.
    - `propose_steps_from_claude`, the `steps is None` branch: emit a receipt with the existing `phase`, `attempt` and reason used for `parse_failure`.
    - `propose_references_from_claude`, the `result.outcome == "unparseable"` branch after the repair call: emit a receipt, phase `propose_references`, attempt 2.
  - `tests/test_create.py`: add the receipt cases below, using the file's existing recording run-logger fakes and invoker stubs.

## Implementation

**Hard requirements**

- **Emit only where a capture already exists.** The three sites are the only ones. A first-attempt rejection that the repair recovers has no dump and no `parse_failure` row today, so it keeps emitting nothing. Do not add capture to it.
- **Emission conditions.** Emit only when `run_logger` is not `None` and both `repo_root` and `slug` are present. The sidecar call already needs `repo_root` and `slug`, so the check follows from "no sidecar result, no receipt".
- **Order.** Emit after the sidecar write and before the return. At the terminal site, emit after `handle.fail`'s existing flow is unchanged in effect; the receipt must not alter the hint text or the returned value.
- **Disposition is the leaf's result.** Pass the sidecar result through. `written` and `write-failed` are the two cases this step covers. Do not add a fifth value and do not map outcomes locally.
- **`parse_failure` is unchanged.** Create keeps emitting it only when the file was written, with the same fields. The receipt is emitted whether or not the write succeeded, which is the point of the step.
- **No raw text in the JSONL.** Pass only `response_bytes` and `response_sha256` from the sidecar result. Never put `raw`, the validation `detail` prose, or prompt text in the receipt.
- **Reason string stays create-owned.** Reuse the strings create already computes (`fail_reason` at the propose_steps sites, `unparseable_references_json` for references). `fail_reason` is `Optional`; the method needs a `str`, so use a fixed create-owned fallback literal when it is `None`. Do not add the value to a shared vocabulary.
- **Never change the outcome.** A write failure comes back as `write-failed`, not an exception. Keep the receipt call from replacing the real result, the return value, the exit code or any retry. Do not add a new `try/except` around it unless the call can raise on inputs create supplies; the leaf's digest and byte count guarantee it does not.
- **Direct calls, no new helper.** Each site calls `run_logger.model_failure_receipt` itself. `roadmap.record_model_failure_receipt` lives in `plan_tool/roadmap.py`, and importing it into `create.py` adds a heavy edge. Consolidating the producers is not part of this plan.
- **References site only where a logger exists.** `propose_references_from_claude` emits only when its existing `run_logger` is set. Installing a sink for developer-doc research stays with BACKLOG #332.

**Suggested approach**

- One way: keep each receipt call a few lines beside its existing `parse_failure` block. At the terminal and references sites, restructure the current `if run_logger is not None and dump is not None` guard into two steps: receipt when a sidecar result exists, then `parse_failure` only when its outcome is `written`.
- Smallest proof: one direct call per site is enough. A local wrapper for three call sites with different phases and reasons would need its own tests and no requirement here asks for it.

**Foundational logic and sibling sites**

- The rule is "a captured rejected reply gets a receipt". Other create paths (distill, synthesis, `_invoke_or_fail`'s `attempt_failed`) capture no reply today, so they stay as they are. Adding a receipt there would add a capture, which this plan excludes.

## Tests

Test file: `tests/test_create.py`. Use a recording run-logger fake that records `model_failure_receipt` calls and exposes `repo_root` and `run_id`, plus invoker stubs like the ones already used for the repair cases.

- `test_terminal_propose_steps_failure_emits_one_receipt_written` — a failing first and repair reply gives exactly one receipt, with the phase, attempt and reason create already uses, `sidecar_disposition` `written`, and a path under `.plan-tool/parse-failures/<slug>/`.
- `test_terminal_propose_steps_failure_emits_write_failed_receipt` — with the sidecar write forced to fail, one receipt carries `write-failed`, no `parse_failure` row is emitted, and `propose_steps_from_claude` still returns `None`.
- `test_discarded_repair_emits_one_receipt` — a soft-rejection repair that is discarded gives one receipt (phase `propose_steps`, attempt 2) alongside the existing `discarded=True` `parse_failure`, and the first proposal is still returned.
- `test_discarded_repair_write_failure_emits_write_failed_receipt` — forced write failure gives one `write-failed` receipt and no `parse_failure` row; the returned steps are the first proposal.
- `test_references_repair_unparseable_emits_one_receipt` — an unparseable repaired references response gives one receipt (phase `propose_references`, attempt 2, reason `unparseable_references_json`) with `written`.
- `test_references_repair_write_failure_emits_write_failed_receipt` — forced write failure gives one `write-failed` receipt and the same `ReferenceResearchResult` outcome as before.
- `test_receipt_carries_no_response_text` — for each site, serialize the recorded receipt (and a real `RunLogWriter` JSONL line in one case) and assert the raw reply, the `detail` prose and the prompt text are absent; only byte count, digest, disposition and path appear.
- `test_receipt_digest_and_bytes_match_the_rejected_reply` — `response_bytes` equals the UTF-8 length of the reply and `response_sha256` equals its SHA-256, so the receipt identifies the exact reply.
- `test_recovered_first_attempt_rejection_emits_no_receipt` — a first reply the repair recovers leaves zero receipts and zero `parse_failure` rows. This pins the plan's decision to add no new capture; the name states why it is deliberate.
- `test_no_receipt_when_repo_root_or_slug_absent` — parametrized over missing `repo_root` and missing `slug` at all three sites: no receipt and no change to the result.
- `test_no_receipt_when_run_logger_absent` — `run_logger=None` at all three sites runs as before and raises nothing.
- `test_receipt_failure_path_leaves_outcome_unchanged` — the returned value and notices at each site are identical with and without a logger when the sidecar write fails.
- `test_dropping_the_receipt_call_turns_these_tests_red` — a mutation guard. Remove or no-op the receipt call at each site and confirm the matching site test fails. Run it by hand once (mutation, not reading) and record it in the handoff; the lasting guard is that every site test above asserts a receipt count of exactly one.

### Tests for this step

The cases above are the roster. Every one must be green before this step is finished, together with the existing `tests/test_create.py` cases that pin `parse_failure` emission (they must not change). Run `uv run pytest tests/test_create.py -q` and the full suite with `-n auto`. Do not add cases beyond the behavior this step changes.

## Acceptance criteria

- Each of the three captured-rejection sites emits exactly one `model_failure_receipt` per rejected reply.
- A first-attempt rejection recovered by the repair emits no receipt and no `parse_failure` row.
- The receipt's `sidecar_disposition` is the leaf's result: `written`, or `write-failed` when the write fails.
- `parse_failure` rows keep their current fields and are emitted only when the file was written.
- No receipt is emitted when `run_logger`, `repo_root` or `slug` is absent.
- The JSONL holds no response text, prompt text or validation prose.
- Return values, exit codes and retry behavior at all three sites are unchanged, including under a forced write failure.
- `rg 'roadmap\.record_model_failure_receipt|from plan_tool.roadmap import' plan_tool/create.py` shows no new import added by this step.
- Removing the receipt call at any one site turns at least one test red.
- `uv run pytest tests/test_create.py -q` is green.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the receipt and disposition contract.
- `plan_tool/run_log.py:ModelFailureReceipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owners.
- `plan_tool/roadmap.py:record_model_failure_receipt` and `plan_tool/launcher.py:_record_step_failure_receipt` — the producers to follow in shape, not to import.
- `RUNBOOK.md` § on the `parse_failure` event and `docs/OPERATIONS.md` § run-log events — operator-facing pointers owned by a later step.

## Applicable guardrails

- **The plan's "Scope guardrails", raw text in the JSONL:** this step passes only the byte count, digest, disposition and path to the receipt; the `detail` string create adds to `parse_failure` stays out of it.
- **The plan's "Scope guardrails", `parse_failure` event:** this step leaves the event and its fields as they are for create.
- **The plan's "Scope guardrails", store or reader:** this step adds no store, namespace, reader or cleanup.
- **The plan's "Scope guardrails", outcome and retry:** the three sites return what they returned before; a failed write never replaces the real result.
- **The plan's "Scope guardrails", shared vocabulary:** the reason stays create-owned and no fifth disposition is added.
- **The plan's "Out of scope", `propose_references` sink:** the references site emits only where a `run_logger` already exists; installing one is BACKLOG #332.
- **The plan's "Audit guardrails":** only the named producers are judged here; other create paths without a captured reply are not gaps.

## Deferred

- A sink for developer-doc research in `create` — stays with BACKLOG #332; the references site emits only when a logger already exists.
- Capture for a recovered first-attempt rejection — the plan adds no new capture; a later slice would need its own decision.
- Consolidating the create, roadmap and launcher receipt call shapes into one helper — a cross-module refactor for BACKLOG, not this plan.
- `detail`, candidate proposal and candidate review receipts — owned by the plan's other steps.
- Documentation updates in `DATA_CONTRACT.md`, `RUNBOOK.md`, `docs/OPERATIONS.md` and `BUG_BACKLOG.md` — owned by the plan's docs step.
