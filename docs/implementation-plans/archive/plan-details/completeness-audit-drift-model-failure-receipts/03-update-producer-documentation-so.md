> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Document completeness-audit drift reconcile receipts beside `plan_audit`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators and contract readers today see `completeness-audit --iterate` conceptual failures documented under `phase: plan_audit`, while drift-owned `detail-reconcile` failures are only covered by the generic step-scoped reconcile prose (which names `create`, `detail`, and `reconcile-plan --refresh` but not standalone completeness iterate). This step adds explicit, parallel documentation in `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` so logged standalone `completeness-audit --iterate` drift auto-reconcile uses the same `command: completeness` run log, the shared step-scoped receipt shape (`phase: claude_call`, closed reason trio, `_run/<run-log-slug>/` sidecars), and the same grep workflow as the existing `plan_audit` receipt. It creates `changelog.d/completeness-audit-drift-model-failure-receipts.md` for release notes. Names and paths must match landed code after step 1; this step changes no production modules.

## Table of Contents

- [Summary](#summary) — outcome, files, and documentation goal
- [Input](#input) — what step 1 lands and which code to read for names
- [Why](#why) — gap today and why audits care
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths
- [Implementation](#implementation) — edit shape per file and constraints
- [Tests](#tests) — verification for a non-code step
- [Acceptance criteria](#acceptance-criteria) — checkable done state
- [References](#references) — plan and doc anchors
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this edit
- [Deferred](#deferred) — explicitly not this step

## Input

- **Step 1 outcome** — `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop` passes `run_logger=run_logger` into both `_run_auto_reconcile_on_drift(...)` invocations (pre-apply drift after `_emit_drift_halt_warning` with `phase="before"`; post-apply drift after post-apply detection). Documentation must describe behavior only when that wiring is present; if names at HEAD disagree with the plan, the landed code wins.
- **Iterate logger attachment** — `plan_tool/cli/completeness_cmd.py:cmd_completeness` sets `_iter_run_logger` with `RunLogWriter.start(..., command="completeness", ...)` when the iterate budget is enabled and `args._suppress_run_log` is false, then passes `run_logger=_iter_run_logger` into `_run_iterate_convergence_loop`. Nested completeness tails set `_suppress_run_log` in `plan_tool/cli/authoring.py:_run_completeness_tail`, so no logger and no drift receipts there.
- **Forwarding seam** — `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` accepts `run_logger` and passes it to `run_step(..., mode="detail-reconcile", run_logger=run_logger)`. Docs must not invent a second log or a new receipt vocabulary; they point at the existing step-scoped reconcile bullet in `DATA_CONTRACT.md` for field meanings and reason spellings (`invoke`, `invoker-raised`, `malformed-findings` per that section).
- **`plan_audit` bullet** — `DATA_CONTRACT.md` already documents conceptual-audit receipts (`phase: plan_audit`, distinct sidecar layout under `.plan-tool/parse-failures/<plan-slug>/`). Keep that block accurate; extend neighbors, do not merge the two producers into one paragraph.

## Why

After step 1, drift `detail-reconcile` during logged `completeness-audit --iterate` writes receipts into the same JSONL the operator already greps for `plan_audit` failures, but the contract docs still imply receipts appear only on generic reconcile call sites. That gap makes completeness drift look uncovered in audits and forces readers to infer behavior from `reconcile-plan --refresh` prose. Listing the producer beside `plan_audit` fixes traceability without changing runtime behavior.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/completeness-audit-drift-model-failure-receipts.md` — user-facing release note under `### Added`, matching `changelog.d/README.md` style (mirror `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` tone).
- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — in the `ModelFailureReceipt` section, extend the **Step-scoped reconcile emits this receipt** paragraph (and leave the **`completeness-audit --iterate` emits this receipt** `plan_audit` paragraph unchanged except for clarity if needed). State that drift `detail-reconcile` from logged standalone `completeness-audit --iterate` appends to the same run log (`command` `completeness`), not a separate file.
  - `docs/OPERATIONS.md` — extend the `model_failure_receipt` event bullet where it already lists `plan_audit` and step-scoped reconcile; add completeness drift in the same breath as `reconcile-plan --refresh` drift reconcile.
  - `RUNBOOK.md` — in the run-log / parse-failure cross-check area (the subsection that already separates `plan_audit` completeness receipts from generic step-scoped reconcile), add operator-facing summary plus JSONL grep examples for completeness drift receipts.

## Implementation

**Behavior the docs must describe (no code changes):**

- **Producer** — Logged standalone `plan-tool completeness-audit --iterate` when drift auto-reconcile runs `_run_auto_reconcile_on_drift` and a failing or unusable `detail-reconcile` `run_step` occurs.
- **Run log** — Same JSONL opened for the iterate command (`command` `completeness` under `.plan-tool/runs/<slug>/`), not a second log for drift reconcile alone.
- **Receipt shape** — Same as other step-scoped reconcile: `event` `model_failure_receipt`, `phase` `claude_call`, `attempt` `1`, closed `reason` set `invoke` / `invoker-raised` / `malformed-findings`, sidecars under `.plan-tool/parse-failures/_run/<run-log-slug>/` when disposition is `written`.
- **Negative paths (must say writes none)** — Nested completeness tail (`_suppress_run_log`), `--no-auto-reconcile-on-drift`, `--allow-drift`, empty drift buckets (no `run_step`), and a missing `run_logger` or a logger missing any of `repo_root`, `slug`, or `run_id`.

**Recommended edit shape:**

- **`DATA_CONTRACT.md`**
  - Locate `### ModelFailureReceipt` and the bold producer sub-bullets (`completeness-audit --iterate` `plan_audit` vs **Step-scoped reconcile**).
  - After the existing `reconcile-plan --refresh` sentence in the step-scoped paragraph, add a explicit sentence (or short sub-clause) for **logged standalone `completeness-audit --iterate` drift** `detail-reconcile`, naming `command` `completeness` and that receipts share that log with `plan_audit` events.
  - Reuse the same reason and sidecar path wording already in that paragraph; do not duplicate the full field table.
  - Replace the shared no-receipt logger sentence in that paragraph with the shipped three-field gate: missing `run_logger`, or missing any of `repo_root`, `slug`, or `run_id`, writes none. Do not copy the current "repository root or run identity" phrase, which does not name `slug`.
  - One way: mirror the `reconcile-plan --refresh` clause structure so readers see three call sites in one place: generic `run_step`, refresh drift, completeness iterate drift.

- **`docs/OPERATIONS.md`**
  - In the long `model_failure_receipt` bullet (around the `plan_audit` parenthetical), extend the step-scoped reconcile parenthetical to name **logged `completeness-audit --iterate` drift** alongside `--refresh` drift, and state the same three-field logger gate plus the `--allow-drift` / `--no-auto-reconcile-on-drift` / nested-tail no-receipt paths.
  - Add grep guidance in the same neighborhood as existing receipt text: `grep model_failure_receipt .plan-tool/runs/<slug>/<run-id>.jsonl`, noting both `plan_audit` and drift `claude_call` lines can appear in one completeness run.

- **`RUNBOOK.md`**
  - Immediately after the `plan_audit` completeness paragraph (~lines discussing `completeness-audit --iterate` and `grep model_failure_receipt`), add a short paragraph for drift `detail-reconcile` on the same command: same JSONL path, `phase` `claude_call`, reason trio, `_run/<run-log-slug>/` sidecars, three-field logger gate, and no receipt on `--allow-drift`, `--no-auto-reconcile-on-drift`, or a nested suppressed tail.
  - In the existing step-scoped reconcile paragraph, cross-reference completeness iterate so the two sections reinforce each other (drift receipts are not only `reconcile-plan --refresh`), and name `repo_root`, `slug`, and `run_id` rather than "run identity" alone.

- **`changelog.d/completeness-audit-drift-model-failure-receipts.md`**
  - `### Added` bullet: logged `completeness-audit --iterate` records `model_failure_receipt` for failed drift `detail-reconcile` in the command run log, with sidecar retention when applicable; no receipt when auto-reconcile is off, `--allow-drift` skips the spend, or the run log is suppressed.

**Design choices:**

- **Beside `plan_audit`, not inside it** — Drift reconcile uses the step-scoped receipt contract, not the `plan_audit` phase or plan-audit sidecar naming. Docs list both under the same command/log for discoverability.
- **Rejected alternative** — A new `DATA_CONTRACT` producer subsection only for completeness drift duplicates the step-scoped table and will drift; extend the existing step-scoped bullet instead.

**Constraints (not free to vary):**

- Do not document raw reply, prompt, or exception text in JSONL (plan scope guardrails).
- Do not claim receipts change halt text, exit codes, or saved findings.
- Do not document producers listed in the plan's out-of-scope list (walk follow-on reconcile, non-iterate audit, nested tail as its own log, and so on).
- Read reason strings and path templates from `DATA_CONTRACT.md`'s existing step-scoped reconcile text and from step-1 call sites; if code constants differ at HEAD, update docs to match code.

## Tests

### Verification (non-code step)

The test-authoring gate does not apply (`change_type: non-code`). Use this checklist before marking the step done:

1. **`DATA_CONTRACT.md`** — Grep confirms the step-scoped `ModelFailureReceipt` paragraph mentions logged standalone `completeness-audit --iterate` drift `detail-reconcile`, `command` `completeness`, the three-field logger gate (`repo_root`, `slug`, `run_id`), and negative paths (`--no-auto-reconcile-on-drift`, `--allow-drift`, nested suppressed log).
2. **`DATA_CONTRACT.md`** — The `plan_audit` producer bullet still documents `phase: plan_audit` and its distinct sidecar path; no accidental merge that implies drift uses `plan_audit`.
3. **`docs/OPERATIONS.md`** — The `model_failure_receipt` bullet lists completeness iterate drift beside `plan_audit` and step-scoped reconcile; grep examples mention the completeness run JSONL.
4. **`RUNBOOK.md`** — A reader can find drift completeness receipts adjacent to the existing `plan_audit` and step-scoped reconcile guidance without scrolling unrelated sections.
5. **Cross-file consistency** — Reason set and `phase` `claude_call` wording matches across all three docs and matches the step-scoped bullet in `DATA_CONTRACT.md`.
6. **`changelog.d/completeness-audit-drift-model-failure-receipts.md`** — Exists, uses `### Added`, and describes operator-visible behavior only (no test/module names).
7. **No production diff** — `git diff plan_tool/` is empty for this step.
8. **Link sanity** — Any new internal markdown links resolve (repo-relative paths only; no raw line-number anchors as primary references).

## Acceptance criteria

- `DATA_CONTRACT.md` step-scoped `ModelFailureReceipt` text states that logged standalone `completeness-audit --iterate` writes drift `detail-reconcile` failures into the same `command` `completeness` run log with `phase` `claude_call`, the closed reconcile reason set, and `.plan-tool/parse-failures/_run/<run-log-slug>/` sidecars when a complete iterate logger is attached, and that a missing `run_logger` or a logger missing any of `repo_root`, `slug`, or `run_id` writes none.
- The same `DATA_CONTRACT.md` section states that nested suppressed completeness tails, `--no-auto-reconcile-on-drift`, and `--allow-drift` emit no drift reconcile receipts.
- The `completeness-audit --iterate` `plan_audit` receipt bullet remains present and accurate (phase, reasons, sidecar path pattern).
- `docs/OPERATIONS.md` and `RUNBOOK.md` each carry an operator-facing summary equivalent to the contract text, including the three-field logger gate, `--allow-drift` as a no-receipt path, and grep guidance for `model_failure_receipt` on a completeness run JSONL.
- `changelog.d/completeness-audit-drift-model-failure-receipts.md` exists and follows `changelog.d/README.md` fragment format.
- `rg -n 'completeness-audit --iterate.*drift|drift.*completeness-audit --iterate' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` returns at least one hit per file (wording may vary slightly but all three must mention the pairing).
- No files outside the declared step file list are modified unless an implementer explicitly expands scope with user approval.

## References

- Plan **Completeness Audit Drift Model Failure Receipts** — step 3 scope and guardrails.
- `DATA_CONTRACT.md` — `### ModelFailureReceipt` (`plan_audit` and step-scoped reconcile producer bullets).
- `docs/OPERATIONS.md` — run-log event catalog (`model_failure_receipt` bullet).
- `RUNBOOK.md` — run-log cross-check / `model_failure_receipt` grep section.
- `changelog.d/README.md` — fragment naming and categories.
- `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` — sibling changelog tone for refresh drift receipts.
- `changelog.d/completeness-audit-failure-receipts.md` — sibling changelog for `plan_audit` receipts.
- `plan_tool/cli/completeness_cmd.py:cmd_completeness` — when `RunLogWriter.start(..., command="completeness")` attaches `_iter_run_logger`.
- `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop` — drift auto-reconcile call sites (step 1 wires `run_logger`).
- `plan_tool/cli/authoring.py:_run_completeness_tail` — sets `_suppress_run_log` on nested tails.
- `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` — `run_logger` forwarding to `run_step` with `mode="detail-reconcile"`.

## Applicable guardrails

- **Plan intent** — Docs must reflect delivered receipts only; no new gates, exit-code changes, or verification requirements keyed on receipts.
- **Step intent** — Contract and runbook honesty for this producer only; do not document out-of-scope producers or imply BACKLOG #176 is closed here.
- **Scope guardrails** — No new reason vocabulary, phases, sidecar namespaces, or retry semantics in prose; describe what step 1 attaches to the existing step-scoped contract.
- **Audit guardrails** — Negative paths (`--no-auto-reconcile-on-drift`, `--allow-drift`, suppressed nested tail, empty bucket, missing logger or missing `repo_root` / `slug` / `run_id`) must be explicit so audits do not flag them as gaps.

## Deferred

- `BUG_BACKLOG.md` slice bookkeeping when the plan ships — not in this step's `files:` list; handle in the plan's backlog/docs step if one exists.
- Receipt coverage for walk follow-on `detail-reconcile`, non-iterate completeness audit, and nested tail logging — separate plans per plan out-of-scope list.
- `CLAUDE.md` reference-doc sweep — no `model_failure_receipt` mention there at HEAD; optional follow-up only if product docs policy adds run-log receipts to that index.
