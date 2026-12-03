> **Auto-archived**: this plan was swept on 2026-12-03 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Document the reconcile failure receipt and narrow the backlog entry

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can read what the reconcile receipt means in `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md`, and a changelog fragment announces it. The `BUG_BACKLOG.md` entry records step-scoped reconcile as shipped and lists only the reconcile calls that still have no receipt. The key rule is that names and the sidecar path are read from the landed `plan_tool/launcher.py`, which wins over this file and the plan.

## Table of Contents

- [Why](#why) — what the docs get wrong once steps 1 and 2 land
- [Input](#input) — what to read off the landed code
- [Files (creates vs edits)](#files-creates-vs-edits) — what changes
- [Implementation](#implementation) — the edits to each file
- [Tests](#tests) — verification for a docs-only step
- [Acceptance criteria](#acceptance-criteria) — observable results
- [References](#references) — docs and code to read
- [Applicable guardrails](#applicable-guardrails) — plan limits that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

Steps 1 and 2 add a reconcile producer of `model_failure_receipt`. The producer lists in `DATA_CONTRACT.md` § `ModelFailureReceipt`, `docs/OPERATIONS.md` and `RUNBOOK.md` do not name it. The `BUG_BACKLOG.md` entry "Model-backed commands do not share one complete terminal failure receipt" still describes all of reconcile as open.

## Input

Start only after steps 1 and 2 are green. Read these from the landed code:

- **Modes, reasons and the skip rules:** `plan_tool/launcher.py:run_step`, the receipt reason constants beside `REASON_INVOKE`, and step 1's reconcile-only wrapper. The plan expects reasons `invoke`, `invoker-raised` and `malformed-findings`.
- **Phase, attempt and sidecar location:** `plan_tool/launcher.py:_record_step_failure_receipt`. It uses `producer_slug` `_run/<slug>`, so files land under `.plan-tool/parse-failures/_run/<run-log-slug>/`.
- **Sidecar content:** the reply is the invoker's `final_text`, or `stdout` when there is none. A raised invoker has no reply.
- **Walk follow-on:** `plan_tool/cli/review_actions.py:_build_review_action_fn` (its nested `_dispatch_detail_reconcile` closure) passes the `run_logger` to `run_step`.

## Files (creates vs edits)

**New files:**

- `changelog.d/reconcile-model-failure-receipts.md`

**Existing files (edits only):**

- `DATA_CONTRACT.md` — add one producer paragraph under `ModelFailureReceipt`.
- `docs/OPERATIONS.md` — add reconcile to the `model_failure_receipt` bullet.
- `RUNBOOK.md` — add reconcile to the receipt-reading passage.
- `BUG_BACKLOG.md` — add a shipped-slice line and narrow the reconcile wording.

## Implementation

Make small text edits that copy the shape of the neighbouring completeness entries. No new section or table is needed.

**`DATA_CONTRACT.md`**

- Add the paragraph after the completeness paragraph and before the one starting "Every sidecar above", so that warning about unfiltered replies also covers reconcile.
- State these facts:
  - The producer is `run_step` in modes `detail-reconcile` and `run-reconcile`.
  - `phase` is `claude_call` and `attempt` is 1.
  - `invoke` means a non-zero exit, including an `is_error` result.
  - `invoker-raised` means the invoker itself raised. It records `no-response`.
  - A runner failure the production `shell_invoker` catches is recorded as `invoke`, not `invoker-raised`: it returns exit 1 with the error text as stdout, so the sidecar holds that error text, not a model reply.
  - `malformed-findings` means an exit-0 reply that fails `findings_output_is_valid`.
  - The sidecar path is the one under [Input](#input).
  - The coverage rule: any call in these two modes with a run logger writes the receipt into that run log, whichever command started it (a drift auto-reconcile can put one in a `create` or `detail` run log). A call with no run logger writes none. State the rule; do not list the commands that can start such a call.
  - An empty reply on any reason is `no-response` with no sidecar file. State that this differs from the completeness producer, which keeps a zero-byte sidecar for an empty exit-0 reply.
- State when nothing is emitted, as the landed wrapper defines it: no logger, or a logger missing its repository root or run identity.
- State that a receipt-write `OSError` prints a warning and leaves the result unchanged, if that is what landed.
- Leave the `run` paragraph as it is. Its "not for a step that ends by exception" rule applies to `run` only, so the reconcile paragraph must state its raised-invoker receipt itself.

**`docs/OPERATIONS.md`**

- Add one reconcile entry to the `model_failure_receipt` bullet, near the `detail`, `create` and completeness entries.
- Name both modes and the three reasons, and state the coverage rule in a few words rather than naming commands.

**`RUNBOOK.md`**

- Add one short paragraph in "### 4. Cross-check against the parse-failure archive", after the completeness paragraph.
- Say that there is no `parse_failure` row, and give the three reasons and the sidecar directory.
- The completeness paragraph's advice on reading `reason` and `sidecar_path` from the JSONL applies here too. Point to it instead of repeating the command.
- State the coverage rule here too, not a command list, and say that `reconcile-plan`'s own audit call writes none.
- Say that a runner failure the production invoker catches appears as `invoke`, with the error text in the sidecar.

**Changelog fragment**

- Follow `changelog.d/README.md`: one `### Added` bullet written for a user of the tool.
- Say that a failed or unusable step-scoped reconcile call now leaves a redacted receipt, and keeps the reply locally when there is one.
- There is no ticket, so use the slug file name and no ticket key.

**`BUG_BACKLOG.md`**

- Add a "**Reconcile slice shipped <date>:**" line after the completeness slice line. Use the date the slice lands.
- Replace the broad word "reconcile" with every call the plan's "## Out of scope" lists as excluded. That list is the authority and gives the alias names and call sites; do not restate a shorter one.
- Apply that narrowing in `Files`, `Symptom`, `Remaining slices`, `**Status:**` and the Route/Readiness triage note.
  - `Files` must still point at the owners of the open reconcile calls: `plan_tool/review.py` (`review_plan_full`), `plan_tool/launcher.py` (`run_all_done_steps`, `apply_finding`), `plan_tool/refresh.py` (`refresh_plan`), `plan_tool/cli/reconcile.py` (`_run_auto_reconcile_on_drift`) and `plan_tool/cli/completeness_phases.py`.
  - `**Status:**` also lists step-scoped reconcile among the shipped slices.
  - The triage note counts "three producers". Keep the count only if it is still true.
- Keep every other open producer where it appears today.
- Keep the `Remaining follow-ups`, `Not this effort`, `Approach` and `Seed` lines unchanged.
- **Keep the entry.** Slices remain. Narrowing these lines is the only destructive edit in this step.

## Tests

The test-authoring gate does not apply: it fires on `feature` and `refactor` steps, and this step is `non-code`. No test file changes.

### Verification (non-code step)

1. Grep `plan_tool/launcher.py` for each documented reason string. Each must appear there.
2. Grep `plan_tool/launcher.py` for `_run/`, and `plan_tool/model_response_sidecar.py` for `parse-failures`. Together they must produce the documented path.
3. Confirm `plan_tool/cli/review_actions.py` passes `run_logger` to the follow-on `run_step` call.
4. Run `uv run pytest tests/test_data_contract.py -q`. It must pass. It is a regression check and does not verify the new paragraph's wording, so checks 1–3 are still needed.
5. Review `git diff BUG_BACKLOG.md`. Only the shipped-slice line and the reconcile wording may change.
6. Grep the backlog entry for `reconcile`. Every remaining mention must be the shipped slice or one of the open calls.

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` has one reconcile producer paragraph with both modes, phase, attempt, three reasons, sidecar path, the coverage rule and the empty-reply rule.
- `docs/OPERATIONS.md` and `RUNBOOK.md` each name the reconcile producer next to the existing producers.
- Every documented reason and the sidecar path match the landed code.
- `changelog.d/reconcile-model-failure-receipts.md` exists with an `### Added` bullet.
- The backlog entry still exists, has a dated reconcile slice line, and names only the open reconcile calls as remaining reconcile work.
- Seed materialization, annotate and the uncovered completeness paths are still listed as open.
- `uv run pytest tests/test_data_contract.py -q` passes.
- The step's diff touches only the five files listed above.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — field contract and neighbouring producer paragraphs.
- `plan_tool/launcher.py` — `run_step`, `_record_step_failure_receipt`, `findings_output_is_valid`.
- `changelog.d/README.md` — fragment naming and format.
- `BUG_BACKLOG.md`, "Model-backed commands do not share one complete terminal failure receipt" — the entry to update.

## Applicable guardrails

- **The plan's "## Scope guardrails":** this step only describes behaviour. It must not change production code, `run` documentation of behaviour, or any receipt field or vocabulary.
- **The plan's "## Out of scope":** the docs must not claim a receipt for any call listed there, and the backlog must keep those calls open.
- **The plan's "## Expected placement":** the edits stay in the documentation files named there.

## Deferred

- Receipts for the reconcile calls left open in the backlog entry — later reconcile slices.
- Seed materialization, annotate and the uncovered completeness paths — stay in the same backlog entry.
- Sidecar retention, cleanup or a reader — outside this plan.
