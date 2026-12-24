> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Document reconcile-plan `model_failure_receipt` and trim the backlog

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step records the shipped `plan-tool reconcile-plan` producer in the operator-facing docs and closes the backlog slice for that command. You add a `ModelFailureReceipt` producer paragraph in `DATA_CONTRACT.md` (phases, closed reason sets, attempt `1`, sidecar identity under `.plan-tool/parse-failures/<plan-slug>/`), extend the long `model_failure_receipt` bullet in `docs/OPERATIONS.md`, and fix `RUNBOOK.md` so it no longer claims the command’s own audit call writes no receipt. You also add `changelog.d/reconcile-plan-model-failure-receipts.md` and update `BUG_BACKLOG.md` with a dated shipped line plus a narrowed `Files` / `Symptom` / `Remaining slices` / `Route` that still describe only open producers. No production code changes; verification is grep-style doc checks and `plan-tool validate`.

## Table of Contents

- [Summary](#summary) — outcome, files, and verification style
- [Input](#input) — what steps 2–4 must land before you write
- [Why](#why) — missing operator docs today
- [Files (creates vs edits)](#files-creates-vs-edits) — paths touched
- [Implementation](#implementation) — what each edit must say
- [Tests](#tests) — reviewer-runnable checks (no pytest)
- [Acceptance criteria](#acceptance-criteria) — checkable behaviors
- [References](#references) — contracts and precedents
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step
- [Deferred](#deferred) — explicitly not this step

## Input

**Steps 2–4** (`depends_on: 2, 3, 4`) must be on disk before this step’s prose can match reality. Open the landed code (or the step 2–4 detail files if code is still in flight) and copy names from there, not from memory.

**Step 2** — semantic review in `plan_tool/review.py:review_plan_full`: `phase` `reconcile_plan`, `attempt` `1`, closed reasons `invoke` / `empty` / `invoker-raised`, sidecar via `plan_tool/model_response_sidecar.py:store_model_response_sidecar` with `producer_slug` equal to the run logger’s plan slug and leaf identity `{run_id}-reconcile-plan-attempt1` under `.plan-tool/parse-failures/<plan-slug>/`.

**Step 3** — lessons in `plan_tool/review.py:extract_and_append_review_lessons`: `phase` `reconcile_plan_lessons`, `attempt` `1`, reasons `invoke` / `parse` / `invoker-raised`, identity `{run_id}-reconcile-plan-lessons-attempt1`, same sidecar parent directory. Emission only when the existing lesson guard passes and a complete logger was forwarded from `review_plan_full`.

**Wiring (step 1 + CLI proof in step 4)** — `plan_tool/cli/review_cmd.py:_cmd_review_body` passes the open `RunLogWriter` from `_run_logged_audit` into `review_plan_full` inside `_audit_sink(run_logger, "reconcile_plan")`. Silent paths with no receipt: `--dry-run` (no log), saved-review reuse (no fresh model path), `reconcile-plan --refresh` (returns before the logged audit), and any call with `run_logger=None` or a logger missing `repo_root`, `slug`, or `run_id`.

**If plan text and code disagree**, the landed modules win for `DATA_CONTRACT.md`; file a follow-up for code, do not document wishful behavior.

## Why

Operators already read `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` to interpret `model_failure_receipt` rows and sidecar files. Step-scoped reconcile, completeness audit, annotate, and seed materialization are documented; `reconcile-plan` is implemented in steps 2–4 but still described as receipt-less beside the step-scoped reconcile passage in `RUNBOOK.md`, and `BUG_BACKLOG.md` still lists `review_plan_full` under open reconcile calls. This step aligns docs and backlog with the shipped producer so later migrations do not repeat stale guidance.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/reconcile-plan-model-failure-receipts.md` — user-facing “Added” note for reconcile-plan receipts (same shape as `changelog.d/annotate-model-failure-receipts.md` and `changelog.d/completeness-audit-failure-receipts.md`).

- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — one new producer paragraph under `### ModelFailureReceipt` (`run_log.py`), after the step-scoped reconcile paragraph and before seed materialization (keeps reconcile-family producers together).
  - `docs/OPERATIONS.md` — extend the `model_failure_receipt` event bullet (the long producer list around the roadmap / annotate / run enumeration) with `reconcile-plan`’s two phases, reasons, attempt, and sidecar directory.
  - `RUNBOOK.md` — in “Cross-check against the parse-failure archive”, revise the step-scoped reconcile paragraph so it documents `reconcile-plan` receipts and removes the claim that `reconcile-plan`’s own audit call writes none (target the sentence paired with the `verify-all` / rollup mention near the `detail-reconcile` / `run-reconcile` receipt text).
  - `BUG_BACKLOG.md` — under `### Model-backed commands do not share one complete terminal failure receipt`, add a dated shipped slice for `reconcile-plan`, narrow `Files`, `Symptom`, `Remaining slices`, and `Route`; keep `Not this effort`, `Approach`, `Seed`, shipped slices for other commands, and `Do-not-merge look-alike` unchanged unless a narrow edit is required for consistency.

## Implementation

### Design choice

**One way:** mirror the existing `ModelFailureReceipt` producer paragraphs (`annotate`, seed materialization, completeness audit) — same section voice, field references to the table above, closed reason sets spelled out, explicit silent paths, no new schema fields. **Rejected:** a separate ops-only doc or a RUNBOOK-only description without `DATA_CONTRACT.md`, which would split the contract operators already treat as authoritative.

### `DATA_CONTRACT.md`

Add a bold lead-in paragraph **`reconcile-plan` emits this receipt** (backticks on the command name match neighboring producers). Ground it in:

- **Owners:** `plan_tool/review.py:review_plan_full` (semantic review) and `plan_tool/review.py:extract_and_append_review_lessons` (optional `--lessons` call).
- **CLI attachment:** `plan_tool/cli/review_cmd.py:_cmd_review_body` on the logged path opened by `_run_logged_audit` with command `reconcile-plan` and run-log slug equal to the plan slug (`args.name`).
- **Shared write path:** `store_model_response_sidecar` then `RunLogWriter.model_failure_receipt`; ordering, `OSError` on receipt write (warn only), and disposition rules match the global `ModelFailureReceipt` section — do not re-define the four disposition values.
- **Semantic review call:** `phase` `reconcile_plan` (matches `_audit_sink` shell phase string), `attempt` `1`, reasons:
  - `invoke` — non-zero invoker exit (including plan-quota-style exits classified as invoke per plan; no separate `plan-quota` reason on this producer);
  - `empty` — exit 0 and empty `stdout.strip()` (producer-local token, not shared vocabulary);
  - `invoker-raised` — invoker raised; exception still propagates after receipt on this call.
  - No receipt on a non-empty exit-0 reply (no `findings_output_is_valid` on this path).
- **Lessons call:** `phase` `reconcile_plan_lessons`, `attempt` `1`, reasons `invoke` (non-zero exit or empty strip), `parse` (non-empty stdout but `plan_tool/lessons.py:parse_lessons_extract_response` returns `None`), `invoker-raised` (receipt then existing swallow). No receipt when lessons are skipped by the existing guards or when JSON parses successfully.
- **Sidecar:** repository-relative path under `.plan-tool/parse-failures/<plan-slug>/` with identities `{run_id}-reconcile-plan-attempt1` and `{run_id}-reconcile-plan-lessons-attempt1`; `producer_slug` is the plan slug. State `no-response` when there are no bytes to retain (including length-zero stdout handed as `None` to the leaf) and that whitespace-only stdout can still be `written` when retained.
- **Silent by design:** `--dry-run`, saved-review reuse without a fresh `review_plan_full` call, `--refresh`, direct `review_plan_full(..., run_logger=None)` (including `plan_tool/bench.py` unless a future change passes a logger — out of scope here), and incomplete loggers.

Keep the paragraph forward-looking and present tense. Do not cite line numbers; anchor on symbol names only.

### `docs/OPERATIONS.md`

Insert `reconcile-plan` into the existing `model_failure_receipt` bullet list (same parenthetical style as other commands): both phases, all reason tokens, `attempt` always `1`, sidecar directory `.plan-tool/parse-failures/<plan-slug>/`, and that receipts appear only on the logged CLI audit path (not `--dry-run`, reuse, or `--refresh`). One compact clause is enough; do not duplicate the full precedence tables from the plan body — `DATA_CONTRACT.md` owns depth.

**Do not hand-edit `docs/cli/*.md`** — generated reference; this step does not touch it.

### `RUNBOOK.md`

In the subsection that already contrasts step-scoped reconcile receipts with commands that lack them:

- **Remove** the sentence that `reconcile-plan`’s own audit call writes no receipt (and the paired claim that only `verify-all` / rollup / `--deep` share that absence — split the sentence so step-scoped reconcile + `reconcile-plan` are documented, while `verify-all`, `--refresh`, and the other out-of-scope producers remain without receipts until their plans land).
- **Add** operator guidance parallel to the completeness-audit receipt paragraph: phases `reconcile_plan` and `reconcile_plan_lessons`, grep JSONL under `.plan-tool/runs/<plan-slug>/`, read `reason` and `sidecar_path` from JSONL when `plan-tool runs show` omits them, sidecar under `.plan-tool/parse-failures/<plan-slug>/` when disposition is `written`.
- **Preserve** the existing step-scoped reconcile (`run_step` / `_run/<run-log-slug>/`) content; only fix the false blanket about `reconcile-plan`.

### `changelog.d/reconcile-plan-model-failure-receipts.md`

Use `### Added` and one or two user-facing bullets naming `plan-tool reconcile-plan` (and `--lessons` when the second call fails), redacted JSONL receipt, and local sidecar when retention applies — same tone as `changelog.d/annotate-model-failure-receipts.md`.

### `BUG_BACKLOG.md`

- **Add shipped slice** (date when the plan ships; use the merge date, e.g. `2026-12-18` if that is the ship day): `reconcile-plan` / `review` / `reconcile` aliases via `review_plan_full` and optional `extract_and_append_review_lessons` with `cmd_review`’s run logger; name phases, reason sets, `attempt` 1, sidecar directory, and that diagnostic write failure does not change command outcome (one bullet block matching other shipped slices).
- **`Files`:** drop `plan_tool/review.py:review_plan_full` from the open reconcile owner list; keep owners for still-open reconcile calls (`plan_tool/launcher.py:run_all_done_steps`, `_run_deep_for_step`, `apply_finding`, `plan_tool/refresh.py:refresh_plan`, `plan_tool/cli/reconcile.py:_run_auto_reconcile_on_drift`, `plan_tool/cli/completeness_phases.py`, etc.) and the uncovered completeness paths already listed.
- **`Symptom`:** describe missing receipts only for producers still in `Remaining slices` / `Remaining follow-ups`, not `reconcile-plan`.
- **`Remaining slices`:** remove the bullet for `reconcile-plan` and its aliases; leave the other open reconcile bullets.
- **`Route`:** adjust the readiness sentence so it no longer implies `reconcile-plan` is outstanding (entry stays **plan · ready · architect** while work remains on other slices).
- **Do not remove** the whole entry while reconcile and completeness paths remain open.
- **Keep** `Not this effort`, `Approach`, `Seed`, `Do-not-merge look-alike`, and unrelated shipped slices unchanged.

### Hard requirements

- **Doc names must match landed code** from steps 2–3 (phase strings, reason spellings, sidecar identity pattern, directory layout).
- **Do not add** receipt fields, shared reason vocabulary, or new disposition values in prose.
- **Do not document** out-of-scope producers as if they now emit receipts (`--refresh`, `verify-all`, drift auto-reconcile, etc.).
- **No line-number anchors** in any edited file.

### Suggested checks while editing

- After `RUNBOOK.md`, `rg -n "reconcile-plan.*no receipt|writes none.*reconcile-plan|neither do .reconcile-plan"` should find nothing false.
- After `DATA_CONTRACT.md`, `rg -n 'reconcile_plan'` should show the new producer paragraph.
- Compare new prose to `tests/cli/test_review_cmds.py` receipt cases from step 4 when wording on silent paths or reasons is ambiguous.

## Tests

This step is `change_type: non-code`. The plan’s `enforce_step_tests` gate does not require a new pytest file; verification is manual/doc checks below.

### Verification (non-code step)

1. **`plan-tool validate`** — exits 0 from repo root (`uv run plan-tool validate` or installed equivalent).
2. **`DATA_CONTRACT.md`** — the `reconcile-plan` producer paragraph exists under `### ModelFailureReceipt`, names both phases, all reasons, `attempt` 1, sidecar path pattern, and silent paths (`--dry-run`, reuse, `--refresh`, no logger).
3. **`docs/OPERATIONS.md`** — the `model_failure_receipt` bullet lists `reconcile-plan` with the same phase and reason tokens as `DATA_CONTRACT.md`.
4. **`RUNBOOK.md`** — no sentence states that `reconcile-plan`’s audit call writes no receipt; the subsection documents how to grep/read reconcile-plan receipts.
5. **`changelog.d/reconcile-plan-model-failure-receipts.md`** — exists with at least one `### Added` bullet naming the command.
6. **`BUG_BACKLOG.md`** — contains a dated shipped slice for `reconcile-plan`; `Remaining slices` omits `reconcile-plan`; `Files` and `Symptom` no longer treat `review_plan_full` as an open reconcile migration target.
7. **Link sanity (optional)** — `rg -n 'reconcile-plan-model-failure-receipts' docs/` stays empty unless the plan itself references the changelog; internal `DATA_CONTRACT.md` anchors linked from `docs/OPERATIONS.md` still resolve.

## Acceptance criteria

- `DATA_CONTRACT.md` documents the `reconcile-plan` producer with phases `reconcile_plan` and `reconcile_plan_lessons`, attempt `1`, closed reason sets matching steps 2–3, and sidecars under `.plan-tool/parse-failures/<plan-slug>/` with identities `{run_id}-reconcile-plan-attempt1` and `{run_id}-reconcile-plan-lessons-attempt1`.
- `docs/OPERATIONS.md` includes `reconcile-plan` in the `model_failure_receipt` producer enumeration with consistent phase/reason/sidecar facts.
- `RUNBOOK.md` no longer says `reconcile-plan`’s own audit call emits no receipt; it tells operators how to find reconcile-plan receipts next to the step-scoped reconcile guidance.
- `changelog.d/reconcile-plan-model-failure-receipts.md` exists and describes the user-visible addition.
- `BUG_BACKLOG.md` lists a dated shipped slice for `reconcile-plan`, narrows `Files` / `Symptom` / `Remaining slices` / `Route` to remaining work, and keeps `Not this effort` and related lines.
- `plan-tool validate` completes successfully after the doc edits.
- No production code files change in this step.

## References

- [Reconcile Plan Model Failure Receipts plan — `docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md`](docs/implementation-plans/2-reconcile-plan-model-failure-receipts.md) — acceptance criteria and architecture tables for phases/reasons.
- [`DATA_CONTRACT.md` — `ModelFailureReceipt`](DATA_CONTRACT.md) — shared field and redaction contract this paragraph extends.
- [`docs/OPERATIONS.md` — run log events](docs/OPERATIONS.md) — where operators first scan event types.
- [`RUNBOOK.md` — parse-failure / receipt cross-check](RUNBOOK.md) — subsection this step corrects.
- [`changelog.d/README.md`](changelog.d/README.md) — fragment naming and category rules.
- Step detail files under `docs/implementation-plans/plan-details/reconcile-plan-model-failure-receipts/` (`02-…`, `03-…`, `04-…`) — landed behavior to transcribe into the contract doc.

## Applicable guardrails

- **Plan scope guardrails — no JSONL secrets:** docs describe redaction; do not add examples that embed raw model replies in JSONL samples.
- **Plan scope guardrails — no behavior change:** prose must not imply receipts gate exit codes, walks, or saved-review semantics.
- **Plan out of scope:** do not document or require receipts for `verify-all`, `--refresh`, drift auto-reconcile, walks’ `apply_finding`, or completeness paths not shipped in this plan.
- **Plan audit guardrails:** do not add validation gates keyed on receipts; documentation is deliver-only.
- **Plan expected placement:** cite emission owners `review_plan_full` and `extract_and_append_review_lessons`, CLI `_cmd_review_body` / `_run_logged_audit`, and shared `store_model_response_sidecar` / `RunLogWriter.model_failure_receipt` — do not document a new helper module.

## Deferred

- Receipt migration for remaining reconcile producers listed in `BUG_BACKLOG.md` (`verify-all`, `--rollup --deep`, `reconcile-plan --refresh`, drift auto-reconcile, walk follow-ons) — separate plans per backlog bullets.
- Uncovered completeness paths (`_cached_purity_findings`, non-iterate audit, `_run_completeness_tail`, etc.) — stay in the backlog entry, not this doc step.
- `tests/test_data_contract.py` anchor guards for every new doc phrase — only add if an existing drift test already covers producer names; this step does not require new pytest.
- Consolidating duplicate sidecar-then-receipt sequences (`launcher._record_step_failure_receipt` vs `roadmap.record_model_failure_receipt`) — backlog `Do-not-merge look-alike`, not documentation.
