> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Document annotate model failure receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step makes the annotate `model_failure_receipt` contract visible in operator docs and records that the backlog slice shipped. It adds an **`annotate` producer paragraph** to `DATA_CONTRACT.md` § `ModelFailureReceipt`, folds **`plan-tool annotate`** into the `model_failure_receipt` producer list in `docs/OPERATIONS.md` (and drops the claim that annotate opens no run log), extends **`RUNBOOK.md`** with the same grep-and-sidecar reading pattern used for completeness, reconcile, and seed materialize, adds **`changelog.d/annotate-model-failure-receipts.md`**, and narrows **`BUG_BACKLOG.md`** entry "Model-backed commands do not share one complete terminal failure receipt" without touching its follow-up, approach, or seed bullets. No production code or tests change here; steps 2–5 must already emit receipts before this step lands.

## Table of Contents

- [Summary](#summary) — docs outcome and file set.
- [Why](#why) — why receipts need published contracts after code ships.
- [Input](#input) — behavior steps 2–5 must have landed before editing docs.
- [Files (creates vs edits)](#files-creates-vs-edits) — new changelog fragment and doc edits.
- [Implementation](#implementation) — what each doc must say and how to match siblings.
- [Tests](#tests) — non-code verification checklist.
- [Acceptance criteria](#acceptance-criteria) — reviewer-checkable outcomes.
- [References](#references) — contracts and precedent paragraphs.
- [Applicable guardrails](#applicable-guardrails) — plan fences for this doc step.
- [Deferred](#deferred) — work this step does not document.

## Why

Steps 2–5 wire `classify_plan_implementation` and `cmd_annotate` to emit redacted `model_failure_receipt` rows and `_annotate` sidecars, but `DATA_CONTRACT.md` and `docs/OPERATIONS.md` still describe annotate as log-free, and `RUNBOOK.md` does not tell an operator how to correlate a failed `plan-tool annotate` run with its JSONL and sidecar. Without this step, the shipped behavior is only knowable from tests and plan prose, and the umbrella backlog entry still lists annotate among open producers.

## Input

- **Step 2 (`plan_tool/annotate.py`)** — `classify_plan_implementation` accepts keyword-only `run_logger` and `phase`; with a logger it pairs `claude_call_start` / `claude_call_end`, writes sidecars through `store_model_response_sidecar` with `producer_slug="_annotate"`, and emits at most one terminal `model_failure_receipt` per failed invoke. Reasons are `invoke`, `parse`, or `invoker-raised`; `attempt` is always `1`; parse success emits no receipt even when rc ≠ 0.
- **Step 3 (`plan_tool/cli/annotate_cmd.py`)** — `cmd_annotate` opens one `RunLogWriter` per command at `.plan-tool/runs/annotate/` after cmd-level validation and a non-empty source list; validation-only exits (including `--iterate` and zero matched sources) open no log. Phase is `annotate` for a single source and `annotate:<source-key>` per batch row, with `source-key` per plan Architecture in `docs/implementation-plans/2-annotate-model-failure-receipts.md`.
- **Steps 4–5** — `tests/test_annotate.py` and `tests/cli/test_annotate_cmd.py` pin reason matrix, redaction, sidecar paths, batch distinct phases, and validation-only no-log behavior; docs must match those tests, not restate their mechanics line by line.
- **Sibling doc precedent** — existing producer paragraphs under `DATA_CONTRACT.md` § `ModelFailureReceipt` (for example seed materialization and step-scoped reconcile), the long `model_failure_receipt` bullet in `docs/OPERATIONS.md`, and `RUNBOOK.md` "Cross-check against the parse-failure archive" subsections for other producers.

**What this step cannot verify** — that a live backend returns correct rc values; documentation describes the contract the deterministic tests lock.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/annotate-model-failure-receipts.md` — user-facing release fragment under `### Added`.
- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — add one **`annotate` emits this receipt** paragraph under § `ModelFailureReceipt` (`run_log.py`), and remove `annotate` from the `run_end` lists that still treat it as log-free or as a run with no backend call.
  - `docs/OPERATIONS.md` — extend the `model_failure_receipt` event bullet; fix the in-flight snapshot bullet that names commands with no run log.
  - `RUNBOOK.md` — add annotate reading instructions in the parse-failure / receipt cross-check section (same subsection family as completeness, reconcile, and seed materialize).
  - `BUG_BACKLOG.md` — update entry "Model-backed commands do not share one complete terminal failure receipt" only as specified below; leave `Remaining follow-ups`, `Not this effort`, `Approach`, and `Seed` bullets unchanged.

## Implementation

### Foundational logic

**Publish the annotate producer contract in the same places and shape as the other migrated `model_failure_receipt` producers, and record the backlog slice without widening the umbrella entry.**

### `DATA_CONTRACT.md` (`ModelFailureReceipt`)

Add a dedicated paragraph **`annotate` emits this receipt** (or equivalent title matching sibling tone — bold lead sentence like other producers). Anchor emission at `plan_tool/annotate.py:classify_plan_implementation` when `cmd_annotate` passes a run logger from `plan_tool/cli/annotate_cmd.py:cmd_annotate`.

**Hard requirements the paragraph must state:**

- **`phase`:** literal `annotate` for a single-source command; `annotate:<source-key>` for each batch row, with `source-key` defined briefly (path relative to repo root when inside it, else resolved path; sanitize to `[A-Za-z0-9._-]`; empty stem → `source`; append `-` plus first 12 hex chars of SHA-256 of the unsanitized path string). Point to plan Architecture for the full rule rather than duplicating every edge case if the paragraph grows too long.
- **`attempt`:** always `1` (no retry loop).
- **`reason`:** closed set `invoke` (non-zero rc before successful parse), `parse` (exit 0 or stdout-only stub and `_parse_annotation_result` rejects), `invoker-raised` (invoker raised; receipt before re-raise). Note that a parseable reply produces no receipt.
- **Sidecar:** under `.plan-tool/parse-failures/_annotate/` via `store_model_response_sidecar` with `producer_slug="_annotate"`; filename identity from filename-safe stem of `phase` (`re.sub` on non-allowed characters, empty → `annotate`) so `:` from batch phases never appears in the leaf name; identity pattern `{run_id}-{safe_phase}-attempt1`.
- **Run logger:** receipt only when a run logger is attached on the CLI path; direct `classify_plan_implementation(..., run_logger=None)` writes neither sidecar nor receipt.
- **Validation-only exits:** `cmd_annotate` returns before `RunLogWriter.start` (no JSONL, no receipt) — name examples aligned with step 3 (`--iterate`, empty source list, duplicate-output preflight, multi-source with `--report` / `--seed`, expansion errors).
- **Best-effort / outcome:** sidecar `OSError` → `write-failed`; neither sidecar nor receipt write changes annotate reports, seeds, batch summary, or exit code (mirror seed materialization paragraph wording).
- **No `parse_failure` row** — annotate is receipt-only on this path (unlike `detail` / `create`).

Place the new paragraph after the seed materialization block (or adjacent to other command-owned producers) so reader order stays command-family grouped. Do not add receipt fields, dispositions, or shared reason vocabulary beyond what `ModelFailureReceipt` already defines.

Also update the earlier `run_end` lifecycle prose in `DATA_CONTRACT.md`:

- In the `termination_reason` paragraph, remove `annotate` from the list of commands that never open a `RunLogWriter`. Keep `jira` and `create.py`'s slug-generation call on that list.
- In the `run_end.usage` paragraph, remove `annotate` from the “run with no backend call” example. A successful `plan-tool annotate` run that logged a classify call can populate `run_end.usage`; a validation-only exit still opens no log.

**Rejected alternative:** a new top-level DATA_CONTRACT section for annotate — the established pattern is one paragraph per producer under `ModelFailureReceipt`.

### `docs/OPERATIONS.md`

- In the **`model_failure_receipt` bullet** (the long enumerated list under run-log events), **add `plan-tool annotate`** with: fixed run slug `annotate` under `.plan-tool/runs/annotate/`; phases `annotate` / `annotate:<source-key>`; reasons `invoke` / `parse` / `invoker-raised`; `attempt` 1; sidecar under `.plan-tool/parse-failures/_annotate/`; no `parse_failure` partner. Keep list grammar parallel to the seed materialize and completeness entries (semicolon-separated producer clauses).
- In **"The in-flight snapshot"** (or wherever the sentence lives that says annotate opens no `RunLogWriter`), **remove `annotate` from that list** and state that `plan-tool annotate` now owns one command run log and snapshot like other backend-backed commands. **Keep** `jira` and `create`'s slug-generation call as log-free unless code at HEAD says otherwise — grep `RunLogWriter` in those handlers before editing so the sentence stays true.
- If a nearby cross-link to `DATA_CONTRACT.md#modelfailurereceipt` exists, confirm it still resolves after your edit (heading text unchanged).

### `RUNBOOK.md`

In **§ "Cross-check against the parse-failure archive"** (the subsection that already walks completeness, reconcile, and seed materialize receipts), add an **annotate** block in the same shape:

- Run logs live under `.plan-tool/runs/annotate/` (fixed slug, not per-source plan slug).
- One command may hold multiple receipts in batch runs — filter JSONL by `"phase": "annotate"` or `"phase": "annotate:<source-key>"`.
- `plan-tool runs show` may omit `reason` and `sidecar_path` — read them from JSONL (`grep model_failure_receipt .plan-tool/runs/annotate/<run_id>.jsonl`) like other producers.
- When `sidecar_disposition` is `written`, `cat` the repo-relative `sidecar_path` under `.plan-tool/parse-failures/_annotate/` (no colon in filenames; batch phases use `annotate:…` only in JSONL).
- Note there is no `parse_failure` pointer for annotate failures.
- Optional one-liner: validation-only exits (e.g. `--iterate`) leave no run log — matches step 5 tests.

Do not add a gate or exit-code change keyed on finding a receipt; this is operator reading guidance only.

### `changelog.d/annotate-model-failure-receipts.md`

Follow `changelog.d/README.md` and mirror brevity of `changelog.d/seed-materialize-model-failure-receipts.md` / `changelog.d/completeness-audit-failure-receipts.md`:

```markdown
### Added

- `plan-tool annotate` records a redacted `model_failure_receipt` in the command
  run log when a model reply is rejected or the backend fails, and keeps the reply
  locally when retention applies.
```

User-facing wording only — no implementation file list.

### `BUG_BACKLOG.md` (surgical edit)

On entry **"Model-backed commands do not share one complete terminal failure receipt"**:

- **Add** a dated shipped-slice bullet, e.g. **`Annotate slice shipped 2026-12-18:`** (use the ship date of this plan slice) summarizing: `plan-tool annotate` via `classify_plan_implementation` with `cmd_annotate` run logger; phases `annotate` / `annotate:<source-key>`; reasons `invoke` / `parse` / `invoker-raised`; `attempt` 1; sidecars under `.plan-tool/parse-failures/_annotate/`; receipt only with logger; validation-only exits open no log; diagnostic write failure does not change command outcome.
- **Narrow `Files`:** remove annotate orchestrators; list only owners of open reconcile calls and uncovered completeness paths (the symbols already named under `Remaining slices` / `Remaining follow-ups`).
- **Narrow `Symptom`:** remove annotate from the opening symptom list; keep reconcile and completeness gaps.
- **Narrow `Remaining slices`:** drop the annotate clause and the "each its own later plan" pairing for annotate; keep only the open reconcile call enumeration (bulleted list intact).
- **Update `Route` readiness:** triage text must no longer count annotate among remaining producers — only open reconcile calls and uncovered completeness paths.
- **Do not edit** bullets `Remaining follow-ups`, `Not this effort`, `Approach`, or `Seed` except to fix accidental grammar breaks from neighboring edits.

**Class sweep before commit:** grep `BUG_BACKLOG.md` for "annotate" in this entry and ensure no sentence still implies annotate lacks receipts.

### Documentation style constraints

- Forward tense; describe what the tool does now.
- No raw line numbers as anchors; cite symbols and section headings.
- Keep paragraphs scannable — bullets for field lists where siblings use tables or bullets.

## Tests

This step is **`change_type: non-code`**: the test-authoring gate does not apply. Verification is a manual/reviewer checklist (below).

### Verification (non-code step)

Run after all doc edits; fix any failure before calling the step done.

1. **`rg -n 'annotate.*emits this receipt|`\`annotate\` emits`' DATA_CONTRACT.md`** — annotate producer paragraph exists under `ModelFailureReceipt` and mentions `_annotate`, `attempt` 1, and the three reasons.
2. **`rg -n 'plan-tool annotate' docs/OPERATIONS.md`** — annotate appears in the `model_failure_receipt` producer enumeration.
3. **`rg -n 'annotate.*open no|open no.*annotate' docs/OPERATIONS.md`** — must not claim annotate opens no run log (jira / slug-generation carve-outs may remain).
3a. **`rg -n 'jira.*annotate|annotate.*no backend' DATA_CONTRACT.md`** — must not still list `annotate` among commands that never open a `RunLogWriter` or never record a backend call.
4. **`rg -n 'runs/annotate' RUNBOOK.md`** — runbook tells operators where JSONL lives and how to grep receipts / read sidecars.
5. **`test -f changelog.d/annotate-model-failure-receipts.md`** and file contains `### Added` plus `plan-tool annotate`.
6. **`rg -n 'Annotate slice shipped' BUG_BACKLOG.md`** — dated shipped line present; **`rg -n 'Remaining slices: annotate'` BUG_BACKLOG.md`** — must be empty / annotate not listed as remaining slice.
7. **Link check (spot):** open `docs/OPERATIONS.md` link to `DATA_CONTRACT.md#modelfailurereceipt` in preview or markdown linter if available.
8. **`uv run pytest tests/test_annotate.py tests/cli/test_annotate_cmd.py -q`** — docs must not have been written against divergent behavior; if red, fix code in earlier steps, not by weakening docs.

## Acceptance criteria

- `DATA_CONTRACT.md` documents the annotate `model_failure_receipt` producer with `phase` `annotate` or `annotate:<source-key>`, reasons `invoke` / `parse` / `invoker-raised`, `attempt=1`, sidecar root `.plan-tool/parse-failures/_annotate/` with filename-safe phase stem, receipt only when a run logger is attached, and no run log on validation-only `cmd_annotate` exits. Its `run_end` prose no longer lists `annotate` among commands that never open a `RunLogWriter` or never record a backend call.
- `docs/OPERATIONS.md` lists annotate among `model_failure_receipt` producers and no longer states that annotate opens no `RunLogWriter`.
- `RUNBOOK.md` includes annotate receipt and sidecar reading steps consistent with completeness / reconcile / seed materialize subsections.
- `changelog.d/annotate-model-failure-receipts.md` exists with an `### Added` user-facing bullet for annotate failure receipts.
- `BUG_BACKLOG.md` entry gains an annotate shipped-slice dated line; `Files`, `Symptom`, and `Remaining slices` exclude annotate; `Route` readiness no longer treats annotate as an open producer; `Remaining follow-ups`, `Not this effort`, `Approach`, and `Seed` text unchanged in substance.
- No files outside the declared `files:` list are modified.

## References

- [`DATA_CONTRACT.md`](DATA_CONTRACT.md) § `ModelFailureReceipt` — shared receipt field table and sibling producer paragraphs to imitate.
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) — run-log event catalog and in-flight snapshot section (`model_failure_receipt` bullet ~line 299 area; annotate-no-log sentence ~line 469 area at HEAD).
- [`RUNBOOK.md`](RUNBOOK.md) — "Cross-check against the parse-failure archive" (`model_failure_receipt` subsections for completeness, reconcile, seed materialize).
- [`docs/implementation-plans/2-annotate-model-failure-receipts.md`](docs/implementation-plans/2-annotate-model-failure-receipts.md) — Architecture table for reasons, `source-key`, and validation-only run log rule.
- [`docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md`](docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md) — emission and sidecar identity detail step 2 owns.
- [`docs/implementation-plans/plan-details/annotate-model-failure-receipts/03-plan-tool-cli-annotate-cmd-py-open-one.md`](docs/implementation-plans/plan-details/annotate-model-failure-receipts/03-plan-tool-cli-annotate-cmd-py-open-one.md) — when `cmd_annotate` opens the log and how `phase` is chosen.
- [`changelog.d/seed-materialize-model-failure-receipts.md`](changelog.d/seed-materialize-model-failure-receipts.md) — changelog fragment tone and length.
- [`BUG_BACKLOG.md`](BUG_BACKLOG.md) — umbrella entry to update; seed materialize slice bullet is the template for the new annotate shipped line.

## Applicable guardrails

- **Plan step intent** — documentation and backlog bookkeeping only; do not change receipt emission, annotate UX, or tests in this step.
- **Plan scope guardrails, JSONL redaction** — docs describe redaction; do not suggest logging raw replies in JSONL.
- **Plan scope guardrails, observable outcomes** — docs must not imply receipts change exit codes, reports, seeds, or batch summary.
- **Plan out of scope** — do not document reconcile or completeness producers still listed on the backlog entry; missing receipts there are not gaps for this step.
- **Plan audit guardrails** — do not add operator gates keyed on receipt presence; documentation is deliver-only.

## Deferred

- **Reconcile and completeness producer docs** — still open on `BUG_BACKLOG.md`; each slice gets its own plan (per umbrella entry `Remaining slices` / `Remaining follow-ups`).
- **`jira` and `create` slug-generation run-log gaps** — BACKLOG #332 and related entries; OPERATIONS may still list them as log-free after this edit.
- **`CAPABILITIES.md` / CLI reference regeneration** — only if a separate step registers annotate run-log behavior on a catalog surface; not in this step's `files:` list unless `plan-tool validate` starts failing without it (grep consumers before expanding scope).
