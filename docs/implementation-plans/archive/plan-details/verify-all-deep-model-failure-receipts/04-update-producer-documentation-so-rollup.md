> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Document verify-all deep bullet `model_failure_receipt` producers

<!-- plan-tool:detail-format-version: 1 -->

## Summary

After steps 1–2 land emission in `plan_tool/launcher.py`, this non-code step updates `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` so operators and audits see per-bullet `--rollup --deep` calls as first-class `verify_rollup` producers beside the existing rollup `run_all_done_steps` contract. Rollup reason triple and `{run_id}-verify-all-step{NN}-attempt1` identity stay as documented today; bullet calls gain `invoke`, `invoker-raised`, and `parse` with `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`. Remove prose that excludes `plan_tool/launcher.py:_run_deep_for_step` or defers bullet receipts to a later migration. Add `changelog.d/verify-all-deep-model-failure-receipts.md` for release notes. No production code changes.

## Table of Contents

- [Summary](#summary) — outcome and files at a glance.
- [Why](#why) — stale docs still claim bullets are uncovered.
- [Input](#input) — behavior step 2 owns that this step must transcribe.
- [Files (creates vs edits)](#files-creates-vs-edits) — touch list.
- [Implementation](#implementation) — how to edit each doc without rewriting rollup rules.
- [Tests](#tests) — non-code verification checklist.
- [Acceptance criteria](#acceptance-criteria) — checkable done conditions.
- [References](#references) — contracts and precedents.
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step.
- [Deferred](#deferred) — work intentionally left to later steps.

## Why

Steps 1–2 wire logged `verify-all --rollup --deep` so each failing acceptance-bullet model call in `plan_tool/launcher.py:_run_deep_for_step` can emit the same redacted receipt envelope as rollup reconcile calls in `run_all_done_steps`. `DATA_CONTRACT.md` § `ModelFailureReceipt` still ends by saying per-bullet `_run_deep_for_step` calls are not this producer, and `docs/OPERATIONS.md` / `RUNBOOK.md` echo “not per-bullet” or “still write no receipt until a later migration.” Operators grepping the contract or runbook get the wrong picture, and completeness audits treat the gap as still open even after the code ships.

## Input

- **Depends on step 2** — Bullet receipt behavior lives in `plan_tool/launcher.py:_run_deep_for_step`, gated by `plan_tool/launcher.py:_verify_all_failure_receipt_enabled`, recorded through `plan_tool/launcher.py:_record_verify_all_failure_receipt` (optional keyword-only `bullet_index` per step 2 detail). On disagreement between this detail and disk, **landed code wins** — open the modules after step 2 and mirror what shipped.
- **Rollup contract (unchanged by this step)** — `plan_tool/launcher.py:run_all_done_steps` still classifies rollup reconcile failures with `REASON_INVOKER_RAISED`, `REASON_INVOKE`, and `REASON_MALFORMED_FINDINGS`, uses `findings_output_is_valid` on invoker `stdout`, retains bytes via `plan_tool/launcher.py:_invoker_stats`, and writes sidecar identity `{run_id}-verify-all-step{step_id:02d}-attempt1` through `store_model_response_sidecar` (no `-bullet` segment).
- **Bullet contract (new doc surface)** — Same `receipt_phase` as rollup (`verify_rollup` when the CLI threads it). Reasons are the string literals `invoke`, `invoker-raised`, and `parse` (not `malformed-findings`). Parseability is `plan_tool/launcher.py:parse_deep_verdict` on returned stdout; `None` is a contract miss → bullet verdict `UNKNOWN`, still a receipt when other gates pass. Sidecar identity `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1` with 1-based, zero-padded `MM` from the bullet loop. Parseable `PASS` / `FAIL` / `UNKNOWN` emit no receipt.
- **Depends on step 1** — `plan_tool/launcher.py:verify_plan` forwards `run_logger` and `receipt_phase` into `_run_deep_for_step` only when `deep and not dry_run` and the per-step rollup `RunResult` has `exit_code == 0`. CLI wiring (`plan_tool/cli/review_cmd.py`) is already correct; this step does not edit it.
- **Global receipt rules** — The `ModelFailureReceipt` field table and redaction rules at the top of § `ModelFailureReceipt` in `DATA_CONTRACT.md` apply to bullets the same as rollup; do not duplicate the full table.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/verify-all-deep-model-failure-receipts.md` — user-facing note for `--rollup --deep` bullet receipts (format per `changelog.d/README.md`).

- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — extend the existing **`verify-all` emits this receipt** block under § `ModelFailureReceipt`; add bullet call-site prose; delete the exclusion sentence naming `_run_deep_for_step`.
  - `docs/OPERATIONS.md` — extend the `model_failure_receipt` producer enumeration in the run-log events section (~lines 317–324): drop “not per-bullet”; document bullet coverage under `verify_rollup` with `parse`.
  - `RUNBOOK.md` — revise the `plan-tool verify-all` receipt paragraph (~lines 2171–2184): rollup reasons unchanged; bullets documented; remove “still write no receipt until a later migration.”

## Implementation

**Design choice:** extend the existing verify-all producer paragraph in `DATA_CONTRACT.md` into two explicit call sites (rollup loop vs deep bullets) instead of a second top-level producer heading. That keeps one verify-all entry in the registry and avoids re-litigating sweep/`review_sweep` prose this slice does not touch.

**Rejected alternative:** rewriting the whole verify-all subsection as one merged reason table — that would blur the rollup `malformed-findings` vs bullet `parse` split and invite audit churn on sweep wording.

### `DATA_CONTRACT.md` (§ `ModelFailureReceipt`, verify-all block)

- **Opening emitter line** — Change “from `run_all_done_steps` … only for this slice” to state logged verify-all emits from **two** helpers in `plan_tool/launcher.py`: `run_all_done_steps` (rollup reconcile per done step) and `_run_deep_for_step` (acceptance bullets after a zero-exit rollup reconcile when `--deep` is set). Keep the existing carve-out that other producers (`run_step`, `_record_reconcile_failure_receipt`, `roadmap.record_model_failure_receipt`) are not verify-all.
- **CLI context (correct routing, then tune)** — Keep command `verify-all` and slug equals plan name. Correct the alias routing to match `plan_tool/cli/review_cmd.py`: `reconcile-all`, `review-all`, and `verify` all register to `cmd_verify_all`; rollup including `--deep` goes `cmd_verify_all` → `cmd_verify` → `_cmd_verify_body` → `verify_plan` → `_run_deep_for_step` under `_audit_sink(..., "verify_rollup")`. `_cmd_review_all_body` / `cmd_review_all` serve only `--mode` sweeps (`review_sweep`). Clarify that `--deep` adds bullet invocations under the **same** `verify_rollup` phase after rollup succeeds for that step.
- **Rollup call site (`run_all_done_steps`)** — Leave the shipped contract intact:
  - Closed reasons `invoke` (`REASON_INVOKE`), `invoker-raised` (`REASON_INVOKER_RAISED`), `malformed-findings` (`REASON_MALFORMED_FINDINGS`).
  - Precedence: invoker raise → non-zero exit → exit-0 reply failing `findings_output_is_valid` on invoker `stdout` only.
  - Usable exit-0 findings → no receipt.
  - Sidecar under `.plan-tool/parse-failures/<plan-slug>/` with identity `{run_id}-verify-all-step{step.id:02d}-attempt1`, `producer_slug` plan slug, `attempt` always `1`, ordering sidecar then receipt, `OSError` warn-only.
- **Bullet call site (`_run_deep_for_step`)** — Add a parallel sub-bullet block:
  - Runs only when `_verify_all_failure_receipt_enabled` passes (same guards: not `--dry-run`, complete logger, non-null `receipt_phase`, etc.).
  - One model call per acceptance bullet from the step’s detail; mode `reconcile-deep` / `## Verdict` contract (`plan_tool/prompts/reconcile-deep.md`, `plan_tool/response_contract.py:DEEP_VERDICT_RESPONSE_CONTRACT`).
  - Closed reasons `invoke`, `invoker-raised`, `parse` — **must not** document `malformed-findings` for bullets.
  - Precedence: invoker raise → non-zero exit → exit-0 reply where `parse_deep_verdict(stdout)` is `None`. Parseable verdict tokens emit no receipt even when the bullet is `FAIL` or `UNKNOWN` in the rollup report.
  - Sidecar identity `{run_id}-verify-all-step{step_id:02d}-bullet{bullet_index:02d}-attempt1` via `_record_verify_all_failure_receipt` when `bullet_index` is set; same directory and `producer_slug` as rollup; same retained-byte rule (`_invoker_stats` / length-zero → `None` for `no-response`).
  - Explicitly state bullet receipts do not change deep rollup lines, `[WARN]`/`[FAIL]` aggregation, `--fail-on-findings`, or command exit code; failed sidecar/receipt write does not replace the command result.
- **Delete** the closing pair “Per-bullet calls via `_run_deep_for_step` … are not this producer.”

One way to keep rollup and bullet sections distinct: label them **Rollup reconcile (`run_all_done_steps`)** and **Deep bullets (`_run_deep_for_step`)** as bold lead-ins inside the same verify-all paragraph.

### `docs/OPERATIONS.md`

In the existing `model_failure_receipt` bullet that already mentions `plan-tool verify-all` (~`review_sweep` / `verify_rollup`):

- **Rollup** — Keep `reason` is one of `invoke`, `invoker-raised`, `malformed-findings`; identity stem `verify-all-step` without `-bullet`.
- **Bullets** — Replace “not per-bullet `--rollup --deep` calls” with forward-state prose: logged `--rollup --deep` acceptance-bullet calls also emit under phase `verify_rollup`, with `reason` one of `invoke`, `invoker-raised`, `parse`, and sidecar paths including `verify-all-step` plus `-bullet` before `-attempt1`.
- **Unchanged clauses** — logged CLI only, not `--dry-run`, diagnostic write failure does not change command outcome, run log under `.plan-tool/runs/<plan-slug>/`.

Keep one continuous clause; do not add a second top-level bullet.

### `RUNBOOK.md`

Revise the `plan-tool verify-all` `model_failure_receipt` paragraph:

- **Sweep and rollup rollup-pass** — Keep existing sweep/`review_sweep` and rollup `verify_rollup` wording for `run_all_done_steps`; reasons remain `invoke`, `invoker-raised`, `malformed-findings`.
- **Deep bullets** — Replace the migration deferral sentence with: when `--rollup --deep` runs after successful per-step reconcile, each rejecting bullet call in `_run_deep_for_step` emits a `verify_rollup` receipt with reasons `invoke`, `invoker-raised`, or `parse`; JSONL grep and sidecar paths match rollup except identity includes `-bullet{MM}-` (zero-padded). Note `plan-tool runs show` may still omit `reason` / `sidecar_path` — read JSONL as today.
- **Remove** “still write no receipt until a later migration” and any wording that treats all `--deep` traffic as uncovered.

Do not change unrelated reconcile-plan or completeness receipt paragraphs unless they incorrectly claim deep bullets lack receipts.

### `changelog.d/verify-all-deep-model-failure-receipts.md`

Mirror sibling fragments (`changelog.d/verify-all-model-failure-receipts.md` tone):

```markdown
### Added

- `plan-tool verify-all --rollup --deep` (and aliases) records a redacted
  `model_failure_receipt` in the command run log when an acceptance-bullet
  model call fails, raises, or returns a reply with no parseable `## Verdict`,
  with the reply kept locally when retention applies.
```

Adjust only if landed step 2 behavior differs; name `--rollup --deep` explicitly.

### Hard requirements (all docs)

- **Must not** change documented command outcomes — exit codes, rollup verdict lines, bullet `[WARN]`/`[FAIL]` display, `--fail-on-findings`.
- **Must not** use `malformed-findings` for deep bullet replies.
- **Must not** put raw reply, prompt, or parse error text in JSONL.
- **Must not** invent new phases, reason strings, or sidecar layouts beyond step 2.
- **Must not** edit `plan_tool/data_contract.py` — `DATA_CONTRACT.md` is human reference only; no drift-guard strings exist for verify-all prose today.

### Doc hygiene

- Before editing `DATA_CONTRACT.md` headings, `rg` the repo for inbound links to § anchors you rename.
- After edits, `rg -n 'not per-bullet|still write no receipt|are not this producer' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` must return no matches for the old exclusion/migration claims.

## Tests

This step is `change_type: non-code`; the test-authoring gate does not apply (`enforce_step_tests` keys on `feature` / `refactor` only).

### Verification (non-code step)

1. **`plan-tool validate`** — `uv run plan-tool validate` exits 0 from repo root.
2. **Stale exclusion grep** — `rg -n 'not per-bullet|still write no receipt until|are not this producer' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` returns no hits.
3. **Rollup contract preserved** — `rg -n 'malformed-findings|verify-all-step\{.*\}-attempt1' DATA_CONTRACT.md` still documents rollup `run_all_done_steps` with the three reconcile-style reasons and non-bullet identity (read the verify-all block — both rollup and bullet identities may appear; rollup must remain without `-bullet`).
4. **Bullet contract present** — `rg -n '_run_deep_for_step|bullet\{MM\}|-bullet|reason.*parse' DATA_CONTRACT.md` shows bullet call site with `parse` and `-bullet` identity pattern.
5. **OPERATIONS alignment** — `rg -n 'verify_rollup|parse|bullet' docs/OPERATIONS.md` in the `model_failure_receipt` producer list shows bullet coverage and no “not per-bullet”.
6. **RUNBOOK alignment** — `RUNBOOK.md` documents deep bullet receipts under `verify_rollup` with `parse`; no migration deferral for bullets.
7. **Changelog fragment** — `changelog.d/verify-all-deep-model-failure-receipts.md` exists with `### Added` naming `--rollup --deep` bullet failures.
8. **Code/doc reason spot-check** — `rg -n 'REASON_MALFORMED_FINDINGS|parse_deep_verdict|bullet_index' plan_tool/launcher.py` matches the doc split (rollup uses `REASON_MALFORMED_FINDINGS`; bullets use `parse` via `parse_deep_verdict`, not `findings_output_is_valid`).

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` documents verify-all receipts from both `run_all_done_steps` (rollup reasons `invoke`, `invoker-raised`, `malformed-findings`; identity `{run_id}-verify-all-step{NN}-attempt1`) and `_run_deep_for_step` (reasons `invoke`, `invoker-raised`, `parse`; identity `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`), with no sentence excluding `_run_deep_for_step`. The CLI routing sentence names `cmd_verify_all` for the `reconcile-all` / `review-all` / `verify` aliases and keeps `_cmd_review_all_body` as the `--mode` sweep worker only.
- `docs/OPERATIONS.md` lists bullet `--rollup --deep` coverage under `verify_rollup` with `parse` and does not say per-bullet calls are excluded.
- `RUNBOOK.md` describes deep bullet receipts and does not defer them to a later migration.
- `changelog.d/verify-all-deep-model-failure-receipts.md` exists with an Added entry for the deep bullet receipt slice.
- `uv run plan-tool validate` completes with exit code 0.
- Stale phrases `not per-bullet`, `still write no receipt until a later migration`, and `are not this producer` (for `_run_deep_for_step`) are absent from the three edited docs.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — registry style for producer paragraphs; field table and redaction rules bullets inherit.
- `docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/02-emit-verify-all-bullet-receipts-plan.md` — step 2 classification, identity, and precedence (reference by outcome; do not contradict landed code).
- `changelog.d/README.md` — fragment naming and `### Added` format.
- `plan_tool/prompts/reconcile-deep.md` and `plan_tool/response_contract.py:DEEP_VERDICT_RESPONSE_CONTRACT` — bullet parse contract named in docs.
- `tests/test_run_log_call_coverage.py:CALLER_BOUND_SITES` — `_run_deep_for_step` already bound under `verify_rollup` for coverage metadata (doc should match).

## Applicable guardrails

- **Plan intent** — docs must reflect that every logged rejecting bullet call on `--rollup --deep` leaves a receipt without changing verdicts or exit behavior.
- **Step intent** — documentation only; no code, tests, or runtime registry edits in this step’s file list.
- **Scope guardrails** — do not add reason vocabulary, phases, or receipt fields; do not document receipt gating on exit codes; do not claim `malformed-findings` for bullets.
- **Audit guardrails** — do not ask for behavior changes in `_run_deep_for_step` or CLI; do not reopen rollup/sweep contracts except to remove the obsolete “bullets emit none” operator claim.
- **Out of scope** — other producers listed in the plan (reconcile-plan refresh, completeness paths, walks, etc.); `BUG_BACKLOG.md` bookkeeping (step 5).

## Deferred

- **`BUG_BACKLOG.md` partial close for the deep slice** — step 5; depends on steps 3–4.
- **`plan_tool/data_contract.py` / `tests/test_data_contract.py` embedding** — verify-all producer prose is not machine-registered today; a future step would need an explicit contract if that changes.
- **Sweep-only (`--mode`) doc pass** — unchanged by this slice unless an edit accidentally regresses existing `review_sweep` wording; fix only if touched.
