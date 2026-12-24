> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Document the verify-all `model_failure_receipt` producer

<!-- plan-tool:detail-format-version: 1 -->

## Summary

After steps 1–2 land emission in `plan_tool/launcher.py:run_all_done_steps`, this step makes that contract visible to operators and the data-contract registry: a new producer subsection under `DATA_CONTRACT.md` § `ModelFailureReceipt`, a matching extension of the `model_failure_receipt` bullet in `docs/OPERATIONS.md`, and a fix to `RUNBOOK.md` prose that still claims sweep and rollup write no receipt. Add `changelog.d/verify-all-model-failure-receipts.md` for release notes and partially close `BUG_BACKLOG.md` with a dated verify-all shipped-slice line while narrowing `Files`, `Symptom`, and `Remaining slices` to producers that remain open. No production code; verification is reviewer-runnable doc checks plus `plan-tool validate`.

## Table of Contents

- [Summary](#summary) — outcome and files at a glance
- [Why](#why) — missing discoverability after code ships
- [Input](#input) — landed contract this step must transcribe accurately
- [Files (creates vs edits)](#files-creates-vs-edits) — paths that change
- [Implementation](#implementation) — doc edits keyed to real symbols
- [Tests](#tests) — non-code verification list
- [Acceptance criteria](#acceptance-criteria) — checkable doc outcomes
- [References](#references) — authoritative sources
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — explicitly not this step

## Why

Steps 1–2 thread `run_logger` and `receipt_phase` from `plan_tool/cli/review_cmd.py` into `run_all_done_steps` and emit terminal receipts for each rejecting per-step call on logged `verify-all --mode` and `verify-all --rollup` paths. Without this step, operators still read `RUNBOOK.md` and `BUG_BACKLOG.md` claiming those calls leave no receipt, and `DATA_CONTRACT.md` never names phases `review_sweep` / `verify_rollup`, the closed reason set, or sidecar identity `{run_id}-verify-all-step{NN}-attempt1`. That gap blocks the plan intent: the receipt is delivered for diagnosis, not gated on by CI.

## Input

- **Step 2 (owner of behavior)** — when the emission gate passes, each rejecting invocation inside `plan_tool/launcher.py:run_all_done_steps` calls `plan_tool/model_response_sidecar.py:store_model_response_sidecar` then `plan_tool/run_log.py:RunLogWriter.model_failure_receipt`. Reasons are the module constants `REASON_INVOKE`, `REASON_INVOKER_RAISED`, and `REASON_MALFORMED_FINDINGS` in `plan_tool/launcher.py` (same closed trio as step-scoped reconcile; no `empty` on this path). Classification uses `findings_output_is_valid` on invoker `stdout` only; retained bytes use `_invoker_stats(invoker).final_text or stdout`. `attempt` is always `1`. On disagreement between this detail and disk after step 2, **landed code wins** — open the modules and mirror what shipped.
- **Step 1 (CLI wiring)** — `plan_tool/cli/review_cmd.py:_cmd_review_all_body` passes `receipt_phase="review_sweep"` into `run_all_done_steps`; `plan_tool/cli/review_cmd.py:_cmd_verify_body` passes `receipt_phase="verify_rollup"` through `plan_tool/launcher.py:verify_plan`, which forwards into its internal `run_all_done_steps` call. Both bodies run under `plan_tool/cli/review_cmd.py:_run_logged_audit` with command `verify-all` and run-log slug equal to the plan name; `_audit_sink` phase strings must match receipt `phase` fields.
- **No-receipt paths (must match step 2 tests)** — `--dry-run` (`_run_logged_audit` passes `run_logger=None`); usable exit-0 findings; `run_logger=None` or `receipt_phase=None`; logger missing `repo_root`, `slug`, or `run_id`; direct `run_all_done_steps` / `verify_plan` without CLI logger; `--rollup --deep` bullet calls in `plan_tool/launcher.py:_run_deep_for_step` (out of scope for this slice).

## Files (creates vs edits)

- **New files:**
  - `changelog.d/verify-all-model-failure-receipts.md` — user-facing “Added” note for the slice (mirror tone of `changelog.d/reconcile-plan-model-failure-receipts.md` and `changelog.d/reconcile-model-failure-receipts.md`).

- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — add a `**verify-all emits this receipt**` producer block inside § `ModelFailureReceipt` (`run_log.py`), after the **Step-scoped reconcile** paragraph and before **reconcile-plan** (same reason vocabulary as step-scoped reconcile; different phase, sidecar namespace, and CLI entry).
  - `docs/OPERATIONS.md` — extend the run-log events bullet that lists `model_failure_receipt` producers (same subsection as `reconcile-plan` and `annotate` today).
  - `RUNBOOK.md` — revise the terminal-failure / cross-check prose that currently says verify-all sweep, rollup, and `--deep` write no receipt (`RUNBOOK.md` around the reconcile-plan receipt paragraph).
  - `BUG_BACKLOG.md` — under `### Model-backed commands do not share one complete terminal failure receipt`, append a **Verify-all slice shipped** dated line; narrow `Files`, `Symptom`, and `Remaining slices` so verify-all sweep/rollup are no longer open work; keep the entry while other slices remain.

## Implementation

**Design choice:** transcribe the landed producer beside sibling paragraphs in `DATA_CONTRACT.md` instead of a new doc file. That keeps `plan-tool validate` / operator greps on one registry and matches every prior receipt slice.

### `DATA_CONTRACT.md` (§ `ModelFailureReceipt`)

Mirror the bold-producer paragraph style used for **Step-scoped reconcile** and **reconcile-plan**. The new block must state:

- **Emitter** — `plan_tool/launcher.py:run_all_done_steps` only for this slice (not `run_step`, not `_record_reconcile_failure_receipt`, not `roadmap.record_model_failure_receipt`).
- **CLI wiring** — `plan_tool/cli/review_cmd.py:cmd_verify_all`, `cmd_review_all`, and `cmd_verify` (aliases `reconcile-all`, `review-all`, `verify`) through `_run_logged_audit` with command `verify-all`; `_cmd_review_all_body` → `run_all_done_steps` inside `_audit_sink(..., "review_sweep")`; `_cmd_verify_body` → `verify_plan` inside `_audit_sink(..., "verify_rollup")`, with `verify_plan` forwarding logger and phase into `run_all_done_steps` for rollup's per-step reconcile prompt (`mode` `detail-reconcile`).
- **Phases** — `review_sweep` for `--mode` sweeps; `verify_rollup` for `--rollup` (including when `--deep` is set, for the rollup `run_all_done_steps` pass only).
- **Closed `reason` set** — `invoke`, `invoker-raised`, `malformed-findings` only; cite `REASON_INVOKE`, `REASON_INVOKER_RAISED`, `REASON_MALFORMED_FINDINGS`. Precedence: raise → non-zero → unusable exit-0 per plan table. `invoke` covers non-zero exits (including plan-quota-style codes classified as invoke here). No `findings_output_is_valid` check on success paths — usable findings mean **no receipt**.
- **Validity and retained bytes** — `plan_tool/launcher.py:findings_output_is_valid(stdout)`; reply ` _invoker_stats(invoker).final_text or stdout`; hand `None` to the sidecar leaf when there is nothing to retain (`no-response`).
- **Sidecar** — `store_model_response_sidecar` with `producer_slug` equal to the plan slug (not `_run/<slug>/`); directory `.plan-tool/parse-failures/<plan-slug>/`; identity `{run_id}-verify-all-step{step.id:02d}-attempt1` so multiple done steps in one run stay distinct.
- **Receipt fields** — `attempt` `1`; `phase` equals the threaded `receipt_phase`; sidecar-before-receipt ordering; `OSError` on receipt write warns (`warning: could not record model failure receipt`) and does not change `RunResult`, rollup lines, reports, or exit code.
- **No-receipt guards** — enumerate the Input list explicitly (dry-run, silent defaults, incomplete logger, usable findings, library calls without logger). State that `_run_deep_for_step` bullet calls are **not** this producer.

One way to keep the registry honest: after drafting, `rg` every new constant string (`verify-all-step`, `review_sweep`, `verify_rollup`) in `plan_tool/launcher.py` and `plan_tool/cli/review_cmd.py` and fix any doc/code mismatch.

### `docs/OPERATIONS.md`

Insert one continuous clause into the existing `model_failure_receipt` producer enumeration (do not start a second bullet). Cover:

- Commands: `plan-tool verify-all` plus `reconcile-all` / `review-all` / `verify` aliases when they hit the same logged paths.
- Run log: `.plan-tool/runs/<plan-slug>/` (same slug rule as `reconcile-plan`).
- Phases `review_sweep` and `verify_rollup`; reasons the same closed trio as step-scoped reconcile; `attempt` always `1`.
- Sidecar under `.plan-tool/parse-failures/<plan-slug>/` with `verify-all-step` in the identity stem.
- Logged CLI only; not `--dry-run`; not `--rollup --deep` per-bullet calls.
- Diagnostic write failure does not change command outcome.

Keep the paragraph scannable — match the density of the existing `reconcile-plan` clause in the same bullet.

### `RUNBOOK.md`

Replace the sentence triplet that says verify-all sweep, rollup, and `--deep` **still write no receipt until their migrations land** with forward-state prose:

- **Sweep (`--mode`)** and **rollup (`--rollup`)** — document as receipt producers: phases, reasons, JSONL grep example under `.plan-tool/runs/<plan-slug>/`, sidecar path under `.plan-tool/parse-failures/<plan-slug>/`, `plan-tool runs show` may omit `reason` / `sidecar_path` (same pattern as reconcile-plan above in the same section).
- **`--rollup --deep`** — rollup `run_all_done_steps` pass may emit `verify_rollup` receipts; **per-bullet** calls via `_run_deep_for_step` remain **without** receipts until a later migration. Do not imply deep bullets are covered in this slice.

Leave unrelated “detail cross-check” prose (reconcile-plan heuristic) unchanged unless it incorrectly mentions receipts.

### `changelog.d/verify-all-model-failure-receipts.md`

```markdown
### Added

- `plan-tool verify-all` (`--mode` sweep and `--rollup`, including aliases)
  records a redacted `model_failure_receipt` in the command run log when a
  per-step model call fails or returns an unusable reply, and keeps the reply
  locally when retention applies.
```

Adjust wording only if step 2's shipped behavior differs; do not mention `--deep` bullets as covered.

### `BUG_BACKLOG.md`

Follow the existing **shipped-slice** sub-bullet pattern (dated line + compact contract):

- **Verify-all slice shipped YYYY-MM-DD** — use the ship date when this step lands (today when executing: 2026-12-19 unless the commit date differs). Name: `verify-all` and aliases; emitter `run_all_done_steps` on logged CLI; phases `review_sweep` / `verify_rollup`; closed reasons; sidecar identity and path; attempt `1`; no receipt on dry-run / usable findings / incomplete logger; diagnostic failure does not change outcomes; `--deep` bullets still open.

Then **narrow**:

- **`Files`** — drop `run_all_done_steps` as an owner of a still-open gap (sweep/rollup are closed). Keep `_run_deep_for_step`, `refresh_plan`, drift auto-reconcile owners, walk paths, completeness paths, and their tests as listed today unless the narrative clearly tied a symbol only to verify-all sweep.
- **`Symptom`** — remove verify-all sweep/rollup from the symptom enumeration; keep purity scan, `apply_finding`, uncovered completeness paths, and remaining reconcile calls.
- **`Remaining slices` / open reconcile list** — remove the bullet for verify-all and aliases including `--rollup` with “no logger passed”; **keep** the bullet for `--rollup --deep` / `_run_deep_for_step` and all other still-open producers.

Do **not** delete the backlog entry while any slice in `Remaining slices` or completeness follow-ups remains.

**Hard requirements for all docs:**

- Must not claim receipts change exit codes, rollup `[OK]/[WARN]/[FAIL]` lines, `--fail-on-findings`, or per-step report text.
- Must not put raw reply text in JSONL; only sidecar + redacted receipt fields.
- Must not document `_run_deep_for_step` as emitting receipts in this slice.
- Must not invent new reason strings, phases, or sidecar layouts beyond step 2.

## Tests

This step is `change_type: non-code`; the test-authoring gate does not apply (`enforce_step_tests` keys on `feature` / `refactor` only).

### Verification (non-code step)

1. **`plan-tool validate`** — exits 0 from repo root (`uv run plan-tool validate` or installed equivalent).
2. **Stale RUNBOOK grep** — `rg -n 'verify-all.*still write no receipt|sweep, rollup, and .--deep. calls still write no receipt'` on `RUNBOOK.md` returns no matches (wording may vary; zero hits on the old “migration not landed” claim).
3. **DATA_CONTRACT producer present** — `rg -n 'verify-all emits this receipt|review_sweep|verify_rollup|verify-all-step' DATA_CONTRACT.md` shows the new producer block with all three phase/reason anchors.
4. **OPERATIONS producer present** — `rg -n 'verify-all|review_sweep|verify_rollup' docs/OPERATIONS.md` shows the extended `model_failure_receipt` list includes verify-all.
5. **Deep exclusion** — both `DATA_CONTRACT.md` and `RUNBOOK.md` state that `_run_deep_for_step` / `--deep` per-bullet calls do not emit receipts in this slice (`rg -n '_run_deep_for_step|--deep' DATA_CONTRACT.md RUNBOOK.md` and read for forward-state exclusion, not “all verify-all” blanketed as uncovered).
6. **BUG_BACKLOG partial close** — entry still exists; new shipped-slice line present; `Remaining slices` no longer lists verify-all sweep/rollup as open; `_run_deep_for_step` still listed.
7. **Changelog file** — `changelog.d/verify-all-model-failure-receipts.md` exists under `### Added` with verify-all named.
8. **Cross-doc reason alignment** — `malformed-findings`, `invoker-raised`, and `invoke` appear in the new `DATA_CONTRACT.md` verify-all block and match `plan_tool/launcher.py` constant strings (no `empty` on verify-all).

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` includes a verify-all producer paragraph naming `run_all_done_steps`, phases `review_sweep` and `verify_rollup`, the three closed reasons, sidecar directory `.plan-tool/parse-failures/<plan-slug>/`, identity `{run_id}-verify-all-step{NN}-attempt1`, and the no-receipt guards from Input.
- `docs/OPERATIONS.md` lists verify-all (and aliases) in the same `model_failure_receipt` producer bullet as other migrated commands, with matching phase, reason, sidecar, and dry-run / deep exclusions.
- `RUNBOOK.md` describes sweep and rollup as receipt producers and explicitly leaves `--deep` per-bullet calls uncovered.
- `changelog.d/verify-all-model-failure-receipts.md` exists with an Added entry for the slice.
- `BUG_BACKLOG.md` records a dated verify-all shipped-slice bullet and narrows `Files`, `Symptom`, and `Remaining slices` without removing the parent entry.
- `uv run plan-tool validate` completes with exit code 0.
- No production files under `plan_tool/` change in this step's diff.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt`](DATA_CONTRACT.md) — registry shape and sibling producer paragraphs to imitate.
- [docs/OPERATIONS.md — run log events](docs/OPERATIONS.md) — long `model_failure_receipt` producer bullet to extend.
- [RUNBOOK.md — terminal failure / receipt cross-check](RUNBOOK.md) — prose to correct for verify-all.
- [BUG_BACKLOG.md — Model-backed commands do not share one complete terminal failure receipt](BUG_BACKLOG.md) — partial shipment bookkeeping.
- [docs/implementation-plans/2-verify-all-model-failure-receipts.md](docs/implementation-plans/2-verify-all-model-failure-receipts.md) — plan body Architecture table for reasons and precedence.
- [docs/implementation-plans/plan-details/verify-all-model-failure-receipts/02-run-all-done-steps-when-receipt-phase.md](docs/implementation-plans/plan-details/verify-all-model-failure-receipts/02-run-all-done-steps-when-receipt-phase.md) — emission contract to transcribe.
- [changelog.d/reconcile-plan-model-failure-receipts.md](changelog.d/reconcile-plan-model-failure-receipts.md) — changelog tone precedent.

## Applicable guardrails

- **Plan intent (receipt delivered, outcomes unchanged)** — docs must describe observability only; no new gates, exit-code policy, or report semantics in prose.
- **Step intent** — discoverability and backlog partial close only; no production edits.
- **Scope guardrails** — do not document raw JSONL payloads, new vocabulary, or `_run_deep_for_step` as in-scope producers.
- **Out of scope** — do not fold remaining producers (deep bullets, `reconcile-plan --refresh`, drift auto-reconcile, walk `apply_finding`, completeness gaps) into this step's file edits beyond narrowing the backlog entry to name them as still open.

## Deferred

- **`verify-all --rollup --deep` / `_run_deep_for_step`** — own migration and docs; this step only states they stay uncovered.
- **Other backlog slices** — `refresh_plan`, completeness purity / `apply_finding`, walk follow-ons, and drift auto-reconcile remain separate plans; BUG_BACKLOG narrowing must leave them listed.
- **Consolidating receipt helpers** — the backlog's do-not-merge note on `_record_step_failure_receipt` vs `roadmap.record_model_failure_receipt` is unchanged; no helper extraction in this doc step.
- **Automated doc-to-code drift tests** — beyond `plan-tool validate`; optional follow-up if the project adds registry tests later.
