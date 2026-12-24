> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Update producer docs for spend-gated `--refresh` receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

After step 2 opens a run log on the `reconcile-plan --refresh` spend path, operator docs and `DATA_CONTRACT.md` still say `--refresh` never records failure receipts. This step updates `DATA_CONTRACT.md` (step-scoped reconcile and `reconcile-plan` semantic-audit bullets), `docs/OPERATIONS.md`, and `RUNBOOK.md` so they describe spend-gated `detail-reconcile` `model_failure_receipt` events (`phase` `claude_call`, reasons `invoke` / `invoker-raised` / `malformed-findings`, sidecars under `.plan-tool/parse-failures/_run/<slug>/`) while no-drift, footprint-only restamp, and zero-spend reconcile tails still open no log. Add `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` for release notes. No production code.

## Table of Contents

- [Summary](#summary) — outcome, files, and the semantic vs step-scoped split
- [Why](#why) — stale docs mislead operators and audits
- [Input](#input) — contracts from step 2 and existing receipt prose
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — what each doc must say and how to edit it
- [Tests](#tests) — non-code verification checklist
- [Acceptance criteria](#acceptance-criteria) — checkable doc behaviors
- [References](#references) — plan pointers and code anchors
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step
- [Deferred](#deferred) — explicitly later work

## Why

Steps 1–3 attach a complete run logger to `reconcile-plan --refresh` only when `refresh_plan` is about to run `run_step(..., mode="detail-reconcile")`, reusing `plan_tool/launcher.py:_record_reconcile_failure_receipt` unchanged. `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` still treat `--refresh` as having no receipt or run-log path (for example the `reconcile-plan` audit exclusion list and RUNBOOK’s “open no fresh audit receipt path”). That wording is wrong for drift reconcile failures and will push completeness audits to flag a gap that step 3 already closes in tests.

## Input

- **Step 2 outcome** — `plan_tool/cli/review_cmd.py:cmd_review` passes `run_logger_opener` into `refresh_plan`, calls `RunLogWriter.start` with `command="reconcile-plan"` and slug `args.name` when step 1 invokes the opener, and closes the log in `finally` (same interrupt handling as `_run_logged_audit`, but without that helper’s dry-run no-log rule). Read the landed `flags` dict and opener wiring from the module; do not copy field names from this detail if code differs.
- **Step 1 spend gate** — `plan_tool/refresh.py:refresh_plan` invokes `run_logger_opener` only when at least one drifted path maps to a plan step before the first spending `run_step`; never on no-drift, footprint-only restamp, or a reconcile tail that will not call `run_step` (including `run_auto_reconcile_on_drift` returning with empty buckets).
- **Receipt producer (unchanged)** — Step-scoped reconcile contract in `DATA_CONTRACT.md` under **Step-scoped reconcile emits this receipt** (`run_step` modes `detail-reconcile` / `run-reconcile`, `phase` `claude_call`, reasons from `REASON_INVOKE`, `REASON_INVOKER_RAISED`, `REASON_MALFORMED_FINDINGS` in `plan_tool/launcher.py`, sidecar dir `.plan-tool/parse-failures/_run/<run-log-slug>/`).
- **Semantic audit producer (unchanged for `--refresh`)** — **`\`reconcile-plan\` emits this receipt** still covers only `review_plan_full` / optional lessons via `_run_logged_audit`; `--refresh` still short-circuits before that path (`cmd_review` `--refresh` branch returns through `_render_refresh` without `review_plan_full`).
- **Stale doc anchors at HEAD (replace, do not duplicate)**:
  - `DATA_CONTRACT.md` — step-scoped bullet ending “whichever command started it”; `reconcile-plan` audit bullet clause listing `reconcile-plan --refresh` among paths that write no receipt.
  - `docs/OPERATIONS.md` — `model_failure_receipt` bullet for reconcile-plan ending with “not … `--refresh`”.
  - `RUNBOOK.md` — model-failure section sentence that `--refresh` opens no fresh audit receipt path.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` — user-facing **Added** note for `--refresh` drift reconcile failure receipts.

- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — extend **Step-scoped reconcile emits this receipt** with the logged `--refresh` case; revise **`\`reconcile-plan\` emits this receipt** so `--refresh` is excluded only from semantic/lessons receipts, with a pointer to step-scoped receipts on the spend path.
  - `docs/OPERATIONS.md` — split the reconcile-plan `model_failure_receipt` summary: semantic audit exclusions stay; add spend-gated `--refresh` `detail-reconcile` logging (run log under `.plan-tool/runs/<plan-slug>/`, same reason/phase/sidecar rules as other step-scoped reconcile).
  - `RUNBOOK.md` — replace the blanket `--refresh` no-receipt line; optionally add one sentence under **Refresh a stale plan against code** that a drift run that spends on `detail-reconcile` may leave JSONL under `.plan-tool/runs/<slug>/` with receipts grep-able like other reconcile commands.

## Implementation

### Design choice

**Two producers, one command.** `--refresh` must stay documented as skipping the semantic audit receipt path (`phase` `reconcile_plan` / `reconcile_plan_lessons`). Drift reconcile failures are covered by the existing **step-scoped** contract when a complete logger is present—not by widening the semantic-audit bullet. Rejected alternative: folding `--refresh` into the semantic-audit paragraph only; that hides `phase` `claude_call` and mislabels the producer for audits.

### Hard requirements

- **Forward tense only** — describe current behavior after steps 1–2 ship; do not narrate “previously” or “used to”.
- **No new receipt vocabulary** — use existing `phase`, `reason`, sidecar layout, and event name `model_failure_receipt` only; do not invent fields, phases, or reasons.
- **Spend-gated log** — document that a `reconcile-plan` run log appears only when the CLI opener runs (imminent `detail-reconcile` spend). Explicitly state that **no-drift**, **footprint-only restamp**, and **zero-spend reconcile tail** (no mapped step buckets / no `run_step`) still open **no** log and emit **no** receipts.
- **Semantic audit unchanged** — `--dry-run`, saved-review reuse, and `--refresh` remain exclusions for `reconcile_plan` / `reconcile_plan_lessons` receipts; clarify that exclusion is not “no receipts of any kind”.
- **Alias parity** — mention `reconcile` / `review` with `--refresh` wherever the command name matters for run-log `command` or operator entry points.
- **No production code** — docs and changelog only; do not edit tests (step 3) or backlog (step 5).

### `DATA_CONTRACT.md`

- **Step-scoped reconcile bullet** (`run_step` / `detail-reconcile`):
  - After the sentence that any command with a run logger can host these receipts, add a short clause: logged `plan-tool reconcile-plan --refresh` (and aliases) opens `command` `reconcile-plan` via `plan_tool/cli/review_cmd.py:cmd_review` and `refresh_plan`’s spend-gated `run_logger_opener`; failed `detail-reconcile` calls on that path write into that same JSONL under `.plan-tool/runs/<plan-slug>/` with the same `phase` `claude_call`, reason set, and `_run/<run-log-slug>/` sidecar rules as `create` / `detail` reconcile.
  - State the no-log branches once (no drift, footprint-only restamp, reconcile tail without spending `run_step`).
- **`reconcile-plan` audit bullet** (`review_plan_full` / lessons):
  - Replace the parenthetical that lumps `--refresh` with “writes none” for **all** receipts with: `--refresh` returns before this semantic audit path (no `reconcile_plan` / `reconcile_plan_lessons` receipt); **detail-reconcile** failures on a spend path are covered under step-scoped reconcile above when a complete logger was opened.
  - Keep existing exclusions (`--dry-run`, reuse without fresh `review_plan_full`, direct `run_logger=None`, incomplete logger).

One way to keep audits happy: use parallel structure in both bullets (“semantic audit” vs “step-scoped on `--refresh` spend path”) so a reader never infers `--refresh` is globally silent.

### `docs/OPERATIONS.md`

- In the long `model_failure_receipt` bullet (step-scoped reconcile + reconcile-plan audit):
  - Leave step-scoped `run_step` wording intact; add that logged `--refresh` drift reconcile uses the same step-scoped shape when the opener fired.
  - Change the reconcile-plan audit sub-clause from “not … `--refresh`” to “not `--dry-run`, saved-review reuse, or `--refresh` **for the semantic audit and lessons calls**”.
  - Add one follow-on phrase: on `--refresh`, when drift reconcile spends, run logs live under `.plan-tool/runs/<plan-slug>/` and rejecting `detail-reconcile` calls emit receipts per step-scoped rules (`claude_call`, reasons `invoke` / `invoker-raised` / `malformed-findings`, sidecars under `.plan-tool/parse-failures/_run/<slug>/`); no log when the spend gate does not run.

Match density and punctuation of neighboring producer clauses; do not duplicate the full `DATA_CONTRACT.md` precedence essay.

### `RUNBOOK.md`

- In **Run logs and model failure receipts** (or the section containing the reconcile-plan receipt paragraph ~`reconcile-plan --refresh` / no fresh audit path):
  - Delete the blanket “`reconcile-plan --refresh` open no fresh audit receipt path”.
  - Substitute: `--refresh` does not run the semantic audit receipt path; when code drift triggers scoped `detail-reconcile` and step 2 opened a logger, failures use the same step-scoped receipt shape as other logged reconcile modes (`phase` `claude_call`, reasons above, sidecars under `_run/<slug>/`, JSONL under `.plan-tool/runs/<plan-slug>/`); no drift / footprint-only restamp / zero-spend tail → no JSONL.
  - Keep the existing `grep model_failure_receipt` guidance; operators may need to grep the refresh run id after drift.

Optional under **Refresh a stale plan against code**: one line that successful no-drift refresh still spawns no Claude and leaves no run log; drift that reconciles may create a run log only when reconcile spends.

### `changelog.d/reconcile-plan-refresh-model-failure-receipts.md`

- Follow `changelog.d/README.md`: `### Added` bullet, user-facing wording, name the command and flag.
- Content shape (adapt wording): `plan-tool reconcile-plan --refresh` (and `reconcile` / `review` aliases) records a redacted `model_failure_receipt` in the command run log when a drift `detail-reconcile` call fails, raises, or returns exit 0 without usable findings, with local sidecar retention when applicable; no log on no-drift or other no-spend paths.

### Gotchas

- **Do not claim `--refresh --dry-run` skips reconcile** — dry-run still reconciles on drift; only document that it can still open a log when the opener fires (step 2 rule).
- **Do not document completeness-audit drift auto-reconcile** — that producer stays out of scope; no imply it gained logging.
- **Slug paths** — run-log slug is the plan name (`args.name`); sidecar `_run/<slug>/` uses the run logger’s slug field—keep consistent with step-scoped text (`run-log-slug` / plan slug for refresh).
- **Vocabulary sweep** — after edits, `rg` the four files for `refresh` near “no log”, “no receipt”, “silent”, or “before the logged audit” and fix any leftover blanket denial.

## Tests

### Verification (non-code step)

The test-authoring gate does not apply (`change_type: non-code`). Use this checklist instead:

1. `rg -n 'reconcile-plan --refresh|reconcile-plan.*--refresh' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` — no line still states `--refresh` never opens a run log or never emits **any** receipt without qualifying semantic vs step-scoped.
2. `rg -n 'malformed-findings' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` — refresh path mentions the same trio of reasons as step-scoped reconcile.
3. `rg -n '_run/<' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` — sidecar path documented for refresh spend path (accept `_run/<slug>/` or equivalent wording used elsewhere).
4. Read **Step-scoped reconcile** and **`reconcile-plan` emits** in `DATA_CONTRACT.md` — `--refresh` appears in both with consistent no-log vs spend-path rules.
5. `test -f changelog.d/reconcile-plan-refresh-model-failure-receipts.md` and fragment has at least `### Added`.
6. `rg -n 'run_logger_opener|RunLogWriter.start' DATA_CONTRACT.md` — optional one symbolic anchor to CLI wiring; if cited, confirm symbol exists at HEAD after step 2 (`rg` in `plan_tool/cli/review_cmd.py`).
7. `git diff --stat` — only the four declared paths change.
8. Documentation style: present/future tense; no line-number citations as primary anchors in new prose.

## Acceptance criteria

- `DATA_CONTRACT.md` step-scoped reconcile bullet states logged `reconcile-plan --refresh` can emit `detail-reconcile` `model_failure_receipt` rows into a `reconcile-plan` run log when a complete logger opened on a spend path, with `phase` `claude_call`, reasons `invoke`, `invoker-raised`, and `malformed-findings`, and sidecars under `.plan-tool/parse-failures/_run/<run-log-slug>/`.
- Same file’s `reconcile-plan` semantic-audit bullet excludes `--refresh` only from `reconcile_plan` / `reconcile_plan_lessons` receipts and points to step-scoped text for drift reconcile failures.
- Both bullets explicitly state no-drift, footprint-only restamp, and zero-spend reconcile tail open no run log and emit no receipts on `--refresh`.
- `docs/OPERATIONS.md` no longer lists bare `--refresh` as an absolute exclusion from all reconcile-plan receipts; it documents spend-gated logging and step-scoped receipt shape for drift spend.
- `RUNBOOK.md` no longer claims `--refresh` opens no fresh audit receipt path without the semantic vs step-scoped split and spend-gated rules.
- `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` exists with an **Added** entry describing the operator-visible behavior.
- `git diff` touches no files outside the step’s declared list.
- `rg 'reconcile-plan --refresh.*(no receipt|no log|writes none|open no)' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` returns no unqualified matches (or only semantic-audit-qualified matches).

## References

- [Plan — Reconcile Plan Refresh Model Failure Receipts](docs/implementation-plans/2-reconcile-plan-refresh-model-failure-receipts.md) — step 4 description and scope fence.
- [Step 2 detail — Wire `--refresh` CLI branch](docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/02-wire-refresh-early-return-branch-plan.md) — logging behavior this step must describe.
- [Step 3 detail — CLI integration tests](docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/03-integration-coverage-tests-cli-test.md) — observable receipt invariants docs should align with.
- [`DATA_CONTRACT.md` — `model_failure_receipt` global section and producer bullets](DATA_CONTRACT.md) — edit targets and shared vocabulary.
- [`changelog.d/README.md`](changelog.d/README.md) — fragment format.
- [`plan_tool/launcher.py:_record_reconcile_failure_receipt`](plan_tool/launcher.py) — producer precedence (cite behavior, do not duplicate full algorithm in docs).
- [`plan_tool/refresh.py:refresh_plan`](plan_tool/refresh.py) — spend gate for when a logger may open.

## Applicable guardrails

- **Plan scope guardrails — no production code** — this step edits only the declared doc paths and changelog fragment.
- **Plan scope guardrails — no new receipt surface** — documentation must not add phases, reasons, sidecar namespaces, or fields beyond what step-scoped reconcile already ships.
- **Plan audit guardrails — producer scope** — document only `detail-reconcile` on logged `--refresh`; do not imply receipts for completeness drift auto-reconcile, walks, or other out-of-scope producers.
- **Plan scope guardrails — no behavior change claims** — docs must not describe new exit codes, gates, retries, or outcomes; receipts are delivered evidence only.

## Deferred

- `BUG_BACKLOG.md` and `BACKLOG.md` updates — step 5; do not narrow backlog entries here.
- `tests/cli/test_review_cmds.py` — owned by step 3; this step does not edit tests.
- `CLAUDE.md` reference-docs sweep — no plan requirement unless a cardinality claim there contradicts the edited contract; route to reconcile/backlog if found during verification.
- Completeness-audit drift auto-reconcile logging — separate future slice per plan out-of-scope.
