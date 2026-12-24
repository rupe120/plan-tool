> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Operator docs and backlog for nested-tail plan_audit receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

After steps 1–3 land, operator docs must describe where nested completeness tails write `plan_audit` `model_failure_receipt` rows: the parent `detail`, `split`, or `merge` JSONL under `.plan-tool/runs/<plan-slug>/`, not a second `command` `completeness` log. This step edits `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` to match tested wiring (`args._parent_run_logger`, `_run_completeness_tail`, `cmd_completeness`, `_sample_conceptual_audit`), keeps standalone non-`--iterate` `completeness-audit` explicitly log-free and receipt-free, documents nested iterate drift `detail-reconcile` receipts on the parent log when a parent logger exists, and states that a tail without a forwarded parent logger emits neither `plan_audit` nor drift receipts. Add `changelog.d/nested-completeness-tail-model-failure-receipts.md` and update the BUG backlog entry so the nested-tail slice is shipped while purity scan, `apply_finding`, and standalone non-iterate audit stay in **Remaining follow-ups**. No production code.

## Table of Contents

- [Summary](#summary) — Outcome and touch list.
- [Why](#why) — Stale docs today and why step 4 follows tests.
- [Input](#input) — Behavior step 3 pins that prose must match.
- [Files (creates vs edits)](#files-creates-vs-edits) — New changelog and per-file edits.
- [Implementation](#implementation) — Doc placement, required claims, and consistency rules.
- [Tests](#tests) — Non-code verification checklist.
- [Acceptance criteria](#acceptance-criteria) — Checkable done gates.
- [References](#references) — Plan pointers and doc precedents.
- [Applicable guardrails](#applicable-guardrails) — Plan fences on this step.
- [Deferred](#deferred) — Producer slices this step does not document.

## Why

At HEAD, `DATA_CONTRACT.md` § `ModelFailureReceipt`, the long `model_failure_receipt` bullet in `docs/OPERATIONS.md` **Run logs**, and the parse-failure cross-check block in `RUNBOOK.md` treat completeness `plan_audit` receipts as belonging only to logged standalone `completeness-audit --iterate`. The same passages also say nested completeness tails with a suppressed run log never emit drift reconcile receipts — which was true before the parent logger handoff but wrong once steps 1–3 forward `RunLogWriter` from `cmd_detail`, `cmd_split`, and `cmd_merge`. Operators grep the parent JSONL after default `detail` and would miss receipts that tests now prove exist. Step 4 closes that gap in the three operator docs and the bug backlog without reopening the shared receipt schema or claiming coverage for paths still open in **Remaining follow-ups**.

## Input

- **Step 3 outcome** — `tests/cli/test_completeness_cmd.py` and `tests/cli/test_authoring_cmds.py` pin nested-tail `plan_audit` receipts on the parent log (audit-only default `detail`, iterate nested `split`/`merge`, no second `completeness` `run_start`, conforming replies emit no receipt, missing `args._parent_run_logger` or sampler `run_logger` fails). Treat those tests as the source of truth for what the docs claim; do not document behavior the suite does not exercise.
- **Receipt producer (unchanged)** — `plan_tool/review.py:check_plan_audit` with `phase` `plan_audit`, reasons `invoker-raised`, `plan-quota`, `invoke`, `missing-headings`, attempt encoding `2 * (pass - 1) + reply`, sidecars under `.plan-tool/parse-failures/<plan-slug>/plan-audit-<run-id>-pass<N>-reply<K>.txt`. Field rules stay in the existing `ModelFailureReceipt` table.
- **Wiring anchors (landed in steps 1–2)** — `plan_tool/cli/authoring.py:cmd_detail`, `cmd_split`, `cmd_merge` set `args._parent_run_logger`; `plan_tool/cli/authoring.py:_run_completeness_tail` sets `_suppress_run_log` and calls `plan_tool/cli/completeness_cmd.py:cmd_completeness`; borrowed `run_logger` must not become `_iter_run_logger`; `plan_tool/cli/completeness_phases.py:_sample_conceptual_audit` forwards `run_logger` into `plan_tool/review.py:audit_plan_until_stable`.
- **Standalone non-iterate completeness** — `cmd_completeness` without `--iterate` still opens no run log and still has no logger for conceptual sampling; docs must keep saying it emits no `plan_audit` receipt (out of scope for this plan to fix).
- **Drift on nested iterate tails** — Already-shipped step-scoped drift receipts (`phase` `claude_call`, `_run/<run-log-slug>/` sidecars) apply when auto-reconcile runs with a complete logger. After step 1, that logger is the parent command’s writer on nested iterate tails that auto-reconcile; docs must say so and must still list gates where drift does not run (see plan guardrails).

## Files (creates vs edits)

- **New files:**
  - `changelog.d/nested-completeness-tail-model-failure-receipts.md` — user-facing **### Added** fragment (mirror `changelog.d/completeness-audit-failure-receipts.md` tone).

- **Existing files (edits only):**
  - **`DATA_CONTRACT.md`** — Extend § `ModelFailureReceipt` (`plan_tool/run_log.py:ModelFailureReceipt`): (1) nested `detail` / `split` / `merge` completeness tails append `plan_audit` receipts to the parent command JSONL; (2) standalone non-`--iterate` `completeness-audit` opens no log and emits none; (3) nested iterate tails with a forwarded parent logger append drift `detail-reconcile` receipts to that same parent JSONL; (4) nested tail without a parent logger (or incomplete logger) emits neither. Narrow or replace prose that equates “suppressed run log” with “no receipts at all” when a parent logger is forwarded.
  - **`docs/OPERATIONS.md`** — Extend the **Run logs** `model_failure_receipt` bullet (and the short **Rejected model replies** grep note if needed) with the same nested-tail `plan_audit` and parent-log drift claims; keep standalone non-iterate completeness explicitly receipt-free.
  - **`RUNBOOK.md`** — Extend the **Cross-check against the parse-failure archive** `model_failure_receipt` subsection (~`completeness-audit --iterate` paragraph) with parent-command JSONL guidance for nested tails, grep examples using the parent `run_id`, and the non-iterate standalone negative.
  - **`BUG_BACKLOG.md`** — Entry **Model-backed commands do not share one complete terminal failure receipt**: add a dated **Nested completeness tail plan_audit slice shipped** bullet; trim **Symptom** and **Remaining follow-ups** so the follow-on `detail` / `split` / `merge` audit is no longer “uncovered”; leave purity scan, `launcher.apply_finding`, and standalone non-`--iterate` audit in **Remaining follow-ups**; refresh **Status** shipped list.

## Implementation

**Hard requirements**

- **Docs must match step 3 tests**, not aspirational wiring. If a test is absent for a parent command (for example one of `split` vs `merge`), still name all three parent verbs because the plan outcome covers them and step 1 sets `_parent_run_logger` on each — but use the same receipt shape and gates the tests use.
- **Do not widen the `ModelFailureReceipt` field table** or mint new `phase` / `reason` values. Describe routing only: which JSONL file, which existing producer, which negative paths.
- **Standalone non-iterate completeness** must remain explicit in all three docs: no `RunLogWriter.start` for that invocation, no `plan_audit` receipt. Do not imply this slice opens a log for one-shot `completeness-audit`.
- **One JSONL per parent run** — State that `_suppress_run_log` prevents a second `command` `completeness` log; receipts land on the parent’s `.plan-tool/runs/<plan-slug>/<parent-run-id>.jsonl` with `run_start.command` `detail`, `split`, or `merge` as appropriate.
- **Parent logger absent** — Document that a missing `_parent_run_logger`, or a forwarded logger missing `slug` or `run_id`, emits no `plan_audit` receipt. `check_plan_audit` does not read `repo_root` from the logger; the sidecar uses the `repo_root` argument. Drift `detail-reconcile` receipts still require `repo_root`, `slug`, and `run_id` on the logger.

**Recommended approach (one way per file)**

### `DATA_CONTRACT.md`

- **Primary edit** — Rework the paragraph that begins **`completeness-audit --iterate` emits this receipt** so it covers two routed paths with the same `plan_audit` contract:
  - **Standalone logged iterate** — unchanged: `cmd_completeness` opens `command` `completeness`, `--iterate` on, log not suppressed.
  - **Nested completeness tail** — `plan-tool detail`, `split`, or `merge` via `plan_tool/cli/authoring.py:_run_completeness_tail` → `cmd_completeness` with `_suppress_run_log` and borrowed `args._parent_run_logger` passed as `run_logger` into `finalize_completeness_run` / `_run_iterate_convergence_loop` / `_sample_conceptual_audit` (audit-only default `detail` uses the sampler path; default `split` / `merge` use iterate). Receipts append to the **parent** JSONL already opened in `cmd_detail` / `cmd_split` / `cmd_merge`.
- **Add a short negative paragraph** immediately after: standalone `plan-tool completeness-audit <slug>` **without** `--iterate` opens no run log, attaches no logger to conceptual sampling, and emits **no** `plan_audit` receipt.
- **Drift paragraph** (inside **Step-scoped reconcile**, the block that mentions logged standalone `completeness-audit --iterate` drift) — Replace the blanket “nested completeness tails … emit no drift reconcile receipts” with a split rule:
  - **When** the nested iterate tail forwards a complete parent `run_logger` and auto-reconcile runs, failed `detail-reconcile` calls record the same `claude_call` receipts on the **parent** JSONL as standalone iterate drift (shared with `plan_audit` rows on that file).
  - **When** no parent logger is forwarded, or drift is skipped by existing gates (`--no-auto-reconcile-on-drift`, `--allow-drift`, empty bucket, collision-merge continue, incomplete logger), **no** drift receipt — keep the existing gate list, only fix the nested-tail/logger nuance.
- **Rejected alternative** — A separate top-level “Nested completeness” subsection duplicating the field table; instead extend the existing `completeness-audit` and drift paragraphs so operators still have one contract section.

### `docs/OPERATIONS.md`

- **Primary edit** — Fold nested-tail `plan_audit` into the existing **Run logs** `model_failure_receipt` bullet where standalone `completeness-audit --iterate` is already named (~conceptual-audit clause). Add parent `detail` / `split` / `merge` and “grep the parent `<run-id>.jsonl`”, not a completeness slug run id.
- **Drift sub-clause** — Change “no drift receipt on a nested suppressed completeness tail” to “no drift receipt when the nested tail has no forwarded parent logger” plus the existing skip gates; affirm parent-log drift when iterate auto-reconcile spends with a complete borrowed logger.
- **Optional one-liner** under **Run logs** — Default `detail` runs an audit-only nested tail (no `--iterate` on the copied args); `split` and `merge` default nested iterate — only if it helps operators choose which parent command to inspect.

### `RUNBOOK.md`

- **Primary edit** — After the standalone `completeness-audit --iterate` `plan_audit` paragraph in **Cross-check against the parse-failure archive**, add a bullet block for nested tails: parent command names, that `plan_audit` receipts live in the parent JSONL, example `grep model_failure_receipt .plan-tool/runs/<slug>/<parent-run-id>.jsonl`, and that nested iterate auto-reconcile drift `claude_call` receipts share that file when applicable.
- **Standalone negative** — One sentence: one-shot `completeness-audit` without `--iterate` has no run log row to grep for `plan_audit`.
- **Drift lines** (~2150–2154) — Align with `DATA_CONTRACT.md`: parent logger forwarded vs absent; keep collision-prompt and `--allow-drift` negatives.

### `changelog.d/nested-completeness-tail-model-failure-receipts.md`

- **Format** — `changelog.d/README.md`: `### Added`, user-facing bullets.
- **Content** — Nested `detail` / `split` / `merge` completeness tails record redacted `plan_audit` `model_failure_receipt` rows on the parent command run log when conceptual audit fails; sidecars under `.plan-tool/parse-failures/<plan-slug>/` when applicable; no second completeness run log; standalone non-`--iterate` `completeness-audit` still opens no log and emits none; nested iterate drift reconcile receipts on the parent log when auto-reconcile runs with a forwarded logger.

### `BUG_BACKLOG.md`

- **Shipped bullet** — Add **Nested completeness tail plan_audit slice shipped** with ship-date calendar day matching the commit, naming `_run_completeness_tail`, parent `_parent_run_logger`, `check_plan_audit` / `audit_plan_until_stable`, parent JSONL, diagnostic write failure does not change audit stdout, reports, or exit codes (same density as **Completeness-audit drift auto-reconcile slice shipped 2026-12-20**).
- **Remaining follow-ups** — Remove “the follow-on audit that `detail`, `split` and `merge` run, whose run log `cli/authoring.py:_run_completeness_tail` suppresses” (or equivalent). **Must retain:** purity scan (`detail._cached_purity_findings`); `launcher.apply_finding`; non-`--iterate` standalone completeness audit (opens no run log).
- **Symptom** — Stop listing the nested follow-on audit among gaps that lack terminal records; keep open reconcile / purity / apply_finding / standalone non-iterate wording.
- **Status** — Append this slice to the shipped list in the entry’s **Status** line.
- **Files** — Optional trim of `_run_completeness_tail` from the “uncovered completeness paths” owner list if the only remaining completeness gaps are purity, `apply_finding`, and standalone non-iterate; keep owners for still-open paths.

**Cross-doc consistency**

- After edits, `rg` nested-tail phrases across the four markdown targets (three docs + backlog) and fix contradictions (for example one file still saying nested tails never emit any receipt).
- Keep symbolic anchors (function names, flags, event names); **no line-number citations** in new prose.
- Relative links from `docs/OPERATIONS.md` to `DATA_CONTRACT.md#modelfailurereceipt` (or current heading slug) must still resolve; if the `ModelFailureReceipt` heading text changes, grep inbound `#` links first (documentation-style habit).

## Tests

### Verification (non-code step)

`enforce_step_tests` does not apply (`change_type: non-code`). Run this checklist after edits (no `uv run pytest` required for this step; step 3 already owns the test gate):

1. `rg -n 'nested' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` — each hit in the completeness / `model_failure_receipt` context must describe parent-command nested tails, not only standalone iterate.
2. `rg -n '_parent_run_logger|_run_completeness_tail' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` — at least one symbolic anchor across the three docs tying prose to the wiring path.
3. `rg -n 'non-`--iterate`|without `--iterate`|opens no run log' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` — standalone non-iterate completeness explicitly emits no `plan_audit` receipt.
4. `rg -n 'follow-on audit|_run_completeness_tail suppresses' BUG_BACKLOG.md` — must **not** list the nested follow-on audit under **Remaining follow-ups** or **Symptom** as uncovered; shipped bullet must exist.
5. `rg -n 'purity|apply_finding|non-`--iterate`' BUG_BACKLOG.md` — **Remaining follow-ups** still names purity scan, `launcher.apply_finding`, and standalone non-iterate audit.
6. `test -f changelog.d/nested-completeness-tail-model-failure-receipts.md` and fragment has `### Added`.
7. `git diff --name-only` for the step commit ⊆ declared files only (no `plan_tool/` or `tests/`).
8. Optional regression after step 3 on the same branch: `uv run pytest tests/cli/test_completeness_cmd.py tests/cli/test_authoring_cmds.py -q` exits 0 (docs-only step does not require it to pass in isolation, but the branch should stay green).

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` states nested `detail` / `split` / `merge` tails write `plan_audit` `model_failure_receipt` rows to the parent command JSONL with the same phase, reason, attempt, and sidecar rules as standalone `completeness-audit --iterate`.
- The same section states standalone `completeness-audit` without `--iterate` opens no run log and emits no `plan_audit` receipt.
- `DATA_CONTRACT.md` states nested iterate tails with a forwarded complete parent logger record drift `detail-reconcile` `model_failure_receipt` rows on that parent JSONL when auto-reconcile runs; a nested tail without a parent logger emits neither `plan_audit` nor drift receipts on auto-reconcile paths.
- `docs/OPERATIONS.md` and `RUNBOOK.md` agree with those three claims without contradicting each other or the existing standalone iterate wording.
- `changelog.d/nested-completeness-tail-model-failure-receipts.md` exists with at least one **### Added** user-facing bullet.
- `BUG_BACKLOG.md` entry **Model-backed commands do not share one complete terminal failure receipt** includes a dated nested-tail shipped line; **Remaining follow-ups** lists only purity scan, `apply_finding`, and standalone non-`--iterate` completeness among uncovered completeness paths (not the nested follow-on audit).
- `rg -n 'nested' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` returns matches in `model_failure_receipt` / completeness receipt context.
- `rg 'follow-on audit.*detail.*split.*merge' BUG_BACKLOG.md` under **Remaining follow-ups** returns no match.

## References

- [docs/implementation-plans/2-nested-completeness-tail-model-failure-receipts.md](docs/implementation-plans/2-nested-completeness-tail-model-failure-receipts.md) — Step 4 description and plan guardrails.
- [docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/03-deterministic-tests-stubbed-review.md](docs/implementation-plans/plan-details/nested-completeness-tail-model-failure-receipts/03-deterministic-tests-stubbed-review.md) — Test-owned behavior this step documents.
- [DATA_CONTRACT.md](DATA_CONTRACT.md) — § `ModelFailureReceipt` and **Step-scoped reconcile** drift paragraph to extend.
- [docs/OPERATIONS.md](docs/OPERATIONS.md) — **Run logs** `model_failure_receipt` bullet.
- [RUNBOOK.md](RUNBOOK.md) — **Cross-check against the parse-failure archive** completeness receipt subsection.
- [changelog.d/completeness-audit-failure-receipts.md](changelog.d/completeness-audit-failure-receipts.md) — Changelog tone for `plan_audit` receipts.
- [changelog.d/completeness-audit-drift-model-failure-receipts.md](changelog.d/completeness-audit-drift-model-failure-receipts.md) — Drift receipt negatives and nested-tail wording to revise.
- [docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/03-update-producer-docs-data-contract-md.md](docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/03-update-producer-docs-data-contract-md.md) — Doc/backlog/changelog sweep pattern for a receipt slice.

## Applicable guardrails

- **Plan step intent** — Operator docs and backlog only; no production or test edits in this step.
- **Plan scope guardrails — no second run log** — Prose must describe borrowed parent logger + `_suppress_run_log`, not a nested `command` `completeness` log.
- **Plan scope guardrails — standalone non-iterate** — Do not document opening a run log for one-shot `completeness-audit`.
- **Plan audit guardrails** — Do not imply purity-scan or `apply_finding` receipts; do not ask for receipt gates or exit-code changes; missing receipts on out-of-scope producers remain out of scope, not doc defects for this step.
- **Plan out of scope** — Do not update `runs list` nesting flags, sidecar retention tooling, or BACKLOG #176 / #332 in this step unless a stray reference forces a one-line consistency fix (prefer leaving them untouched).

## Deferred

- Purity-scan `model_failure_receipt` for `plan_tool/detail.py:_cached_purity_findings` — separate backlog plan; stays in BUG backlog **Remaining follow-ups**.
- `plan_tool/launcher.py:apply_finding` receipts (including reconcile-walk apply paths) — separate slice; stays in **Remaining follow-ups**.
- Standalone `completeness-audit` without `--iterate` run log + receipts — explicitly out of plan scope; docs only record the current no-log behavior.
- `runs list` / telemetry surfacing nested-tail flags — plan out of scope.
