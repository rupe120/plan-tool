> **Auto-archived**: this plan was swept on 2026-12-02 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Document the completeness audit receipt and update the backlog entry

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can find the completeness audit in all three places that list `model_failure_receipt` producers: `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md`. `BUG_BACKLOG.md` records the `--iterate` conceptual-call slice as shipped and keeps every uncovered producer and path open. A changelog fragment announces the new run-log event. The main rule is that every documented value comes from the code step 1 landed in `plan_tool/review.py`, and the code wins over this file and the plan.

## Table of Contents

- [Why](#why) — what the docs and backlog get wrong once step 1 lands
- [Input](#input) — the step 1 contract to read from code
- [Files (creates vs edits)](#files-creates-vs-edits) — four edits and one new fragment
- [Implementation](#implementation) — what each file must say
- [Tests](#tests) — verification for a docs-only step
- [Acceptance criteria](#acceptance-criteria) — checks a reviewer can run
- [References](#references) — in-repo contracts to match
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — related text and work left alone

## Why

Step 1 makes the completeness audit emit `model_failure_receipt`. The producer lists in `DATA_CONTRACT.md`, `docs/OPERATIONS.md` and `RUNBOOK.md` do not name it, so an operator cannot learn its reasons or read its `attempt` number. The backlog entry "Model-backed commands do not share one complete terminal failure receipt" still counts all of completeness as unbuilt.

## Input

Step 1 produces the receipt emission in `plan_tool/review.py:check_plan_audit`, wired from `audit_plan_until_stable`.

- **Confirm step 1 is landed first.** `rg -n "model_failure_receipt" plan_tool/review.py` must return a match. If it returns none, this step cannot start.
- **Read these from the code:**
  - the phase string
  - each reason token and its condition
  - the receipt `attempt` formula
  - the `producer_slug` and `receipt_identity` passed to `store_model_response_sidecar`
  - when `raw_response` is `None`
  - which exception the receipt call catches
- **Read the sidecar filename shape** from `plan_tool/model_response_sidecar.py:store_model_response_sidecar`.
- **Expected values, to check against the code and not to copy:**
  - phase `plan_audit`
  - reasons `invoker-raised`, `plan-quota`, `invoke`, `missing-headings`
  - `attempt = 2 * (pass_number - 1) + reply`, where `reply` is 1 or 2
- **Run-log owner:** `plan_tool/cli/completeness_cmd.py` opens the run log with `RunLogWriter.start`. Check its condition there before writing the "only under `--iterate`" rule.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/completeness-audit-failure-receipts.md`
- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — one producer paragraph in § `ModelFailureReceipt`.
  - `docs/OPERATIONS.md` — extend the `model_failure_receipt` bullet.
  - `RUNBOOK.md` — extend the paragraph that names the commands emitting the receipt.
  - `BUG_BACKLOG.md` — update the one source entry.

## Implementation

Make direct text edits. No new section, table or shared description is needed.

**`DATA_CONTRACT.md`**

- Add one paragraph after the candidate proposal and review paragraph, before the closing paragraph about what the sidecar holds. Open it in the same bold-lead style as its siblings.
- It must state:
  - **Scope:** the conceptual-audit call of `completeness-audit --iterate`.
  - **Phase** and the four **reasons**, each with its condition in a few words.
  - **`attempt`:** the formula. The pass is `(attempt + 1) // 2`, which matches `attempt` on that pass's `claude_call_*` rows. An odd value is the first reply and an even value is the re-prompted one.
  - **Attempt numbering across resume:** a resumed sampler continues the pass count. Confirm this in `audit_plan_until_stable`.
  - **Sidecar:** the path under `.plan-tool/parse-failures/<plan-slug>/` and the filename built from the landed identity.
  - **Emission condition:** only under `--iterate` with a run logger attached.
  - **Empty output:** a failed call with no output is `no-response` and has no sidecar. An empty exit-0 reply is different: it is kept as a zero-byte sidecar.
  - **Write failure:** this producer catches and warns on an `OSError` from the run-log write. The receipt builder's invariant `ValueError`s still propagate.
- Do not add a field-table row or change the sibling paragraphs. The step adds no receipt field.

**`docs/OPERATIONS.md` and `RUNBOOK.md`**

- Add the completeness audit to each list with its phase, its reasons, and how `attempt` maps to a pass.
- In `docs/OPERATIONS.md`, edit only the `model_failure_receipt` bullet.
- `RUNBOOK.md`'s sentence says these commands emit the receipt "beside each `parse_failure` row". Check whether the landed audit code writes `parse_failure`. Step 1 does not plan to, so add a separate sentence instead of putting the audit into that list.
- The `parse_failure` bullet in `docs/OPERATIONS.md` stays unchanged for the same reason.

**`BUG_BACKLOG.md`** (only the named entry)

- Add a dated shipped-slice line, using the date step 1 landed. Name the scope exactly: the completeness audit's conceptual call under `--iterate`.
- Change **Remaining slices** to seed materialization, annotate and reconcile, each its own later plan.
- List the uncovered completeness paths (the plan's Out of scope defines the term) as remaining follow-ups in the entry:
  - the purity scan (`detail._cached_purity_findings`)
  - `apply_finding` (defined in the launcher; confirm the path with `rg`)
  - the non-`--iterate` audit, which opens no run log
  - the follow-on audit that `detail`, `split` and `merge` run (`cli/authoring.py:_run_completeness_tail` suppresses its run log)
- **Files** line: keep `roadmap.py:_materialize_plan_seed`, annotate and reconcile. Replace "completeness orchestrators" with the files that own the uncovered completeness paths.
- **Symptom** line: replace the bare word "completeness" with the uncovered completeness paths.
- **Route/Readiness** note: replace "the four named under Remaining slices" with a count that matches the new text: three producers plus the uncovered completeness paths.
- Keep the entry. Work remains.

**Changelog fragment**

- Use a `### Added` section with one bullet, written for a tool user: `completeness-audit --iterate` records a redacted `model_failure_receipt` in the run log for each failed or rejected conceptual-audit call, and keeps the reply locally when there is one.
- No ticket key: the backlog entry is not promoted. `changelog.d/README.md` allows a slug name.

**Writing rules for all edits:** present tense for current behavior, dates only on the shipped line, and no raw line numbers.

## Tests

### Verification (non-code step)

This step changes no production code, so the test-authoring gate does not apply.

1. `rg -n "plan_audit|invoker-raised|plan-quota|missing-headings|\"invoke\"" plan_tool/review.py` — the phase and every reason in the new docs match the receipt code.
2. `uv run pytest tests/test_data_contract.py -q` — stays green.
3. Read the new `attempt` formula against `check_plan_audit` — the two agree.
4. Read the backlog entry — it names seed materialization, annotate, reconcile and the uncovered completeness paths as open.
5. `git diff --stat` — only the five files above change.

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` has exactly one new paragraph, covering every item listed in Implementation.
- `docs/OPERATIONS.md` and `RUNBOOK.md` each name the completeness audit with its phase, reasons and `attempt`-to-pass mapping.
- No document says the audit writes a `parse_failure` row unless the landed code does.
- Phase, reasons and `attempt` formula are identical across the docs and `plan_tool/review.py`.
- The backlog entry has a dated shipped line limited to the `--iterate` conceptual call.
- The backlog entry's **Remaining slices**, **Files**, **Symptom** and triage note agree on what is still open.
- `changelog.d/completeness-audit-failure-receipts.md` exists with a recognized category heading.
- `tests/test_data_contract.py` passes.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — field meanings and the shape of the existing producer paragraphs.
- `plan_tool/review.py:check_plan_audit` and `audit_plan_until_stable` — the source of every documented value.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — sidecar path and dispositions.
- `changelog.d/README.md` — fragment naming and categories.

## Applicable guardrails

- **The plan's "## Scope guardrails", shared contracts:** document the existing receipt fields and dispositions only; describe the reasons as this producer's own.
- **The plan's "## Scope guardrails", other emitters:** do not describe a receipt from any path outside the conceptual-audit call.
- **The plan's "## Audit guardrails":** describe the receipt as evidence an operator reads, with no gate or exit-code effect.
- **The plan's "## Out of scope":** the other producers and paths stay recorded as open work.
- **The plan's "## Expected placement":** documentation edits stay in the named documents, plus the changelog fragment this step requires.

## Deferred

- The "Current queue facts" text in `BACKLOG.md` also lists completeness as remaining — it is a dated snapshot outside this step's files.
- The entry's older shipped-slice lines, **Seed** line and **Status** wording elsewhere in the entry — they do not depend on this slice.
- Receipts for seed materialization, annotate, reconcile and the uncovered completeness paths — tracked in the backlog entry.
