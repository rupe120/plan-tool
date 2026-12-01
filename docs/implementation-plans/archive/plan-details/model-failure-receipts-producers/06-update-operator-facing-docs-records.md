> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Update operator docs and records for the four migrated producers

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step brings the operator docs and backlog records in line with the four producers migrated by steps 1–5: `create`, `detail`, candidate proposal and candidate review. `DATA_CONTRACT.md` § `ModelFailureReceipt` gains a producer list. `RUNBOOK.md` and `docs/OPERATIONS.md` describe the new `create` and candidate-run sidecar file names, and show the receipt next to the unchanged `parse_failure` pointer. The `BUG_BACKLOG.md` entry is narrowed to the producers still not migrated, and `BACKLOG.md` #332 gets a cross-reference and stays in place. A new fragment, `changelog.d/model-failure-receipts-remaining-producers.md`, records the user-visible change. No code changes. The key decision is that every name, path and phase the docs state is read off the landed code from steps 1–5, not copied from the earlier detail files.

## Table of Contents

- [Summary](#summary) — outcome, files and key decision
- [Table of Contents](#table-of-contents) — this list
- [Why](#why) — what is stale in the docs after steps 1–5
- [Input](#input) — what steps 3–5 hand this step
- [Files (creates vs edits)](#files-creates-vs-edits) — the six files touched
- [Implementation](#implementation) — requirements, approach and gotchas
- [Tests](#tests) — verification for a non-code step
- [Acceptance criteria](#acceptance-criteria) — checkable end state
- [References](#references) — contract and sibling records
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

At HEAD, `DATA_CONTRACT.md` § `ModelFailureReceipt` names only roadmap stages and `plan-tool run` as emitters. `docs/OPERATIONS.md` lists the receipt for the same two producers only. `RUNBOOK.md` § "Cross-check against the parse-failure archive" shows a sidecar file name under `.plan-tool/parse-failures/<plan-slug>/` and nothing about a receipt. After steps 1–5 those statements are false or incomplete. The `BUG_BACKLOG.md` entry "Model-backed commands do not share one complete terminal failure receipt" still lists `create`, `detail` and candidate review as unmigrated, so a reader would plan work that is already done.

## Input

- **Steps 3, 4 and 5 (landed code).** They add `model_failure_receipt` emission in `plan_tool/create.py` (three captured-rejection sites), `plan_tool/detail.py` (the parse-retry loop in `_author_step_detail`), and `plan_tool/roadmap_candidate_run.py:record_candidate_failure_diagnostics` (which also covers `plan_tool/roadmap_candidate_review.py:_finish_log`). Step 1 moves `create` onto `store_model_response_sidecar`, and step 2 does the same for the candidate helper and its `response_capture` values.
- **Facts to read off HEAD before writing.** For each producer, read the phase strings, reason strings, attempt numbers and the `receipt_identity` shape (hence the sidecar file name). Also read the producer slug each one uses for the `.plan-tool/parse-failures/<slug>/` directory. If this file and the landed code disagree, the code wins.
- **Existing doc anchors.** `DATA_CONTRACT.md` § `ModelFailureReceipt`; `docs/OPERATIONS.md` run-log events list (the `parse_failure` and `model_failure_receipt` bullets); `RUNBOOK.md` § "Cross-check against the parse-failure archive" and the `plan-tool run` failure passage that mentions `reason: no-edits-applied`; `BUG_BACKLOG.md` entry above; `BACKLOG.md` **#332**.
- **Limit.** Nothing here checks the quality of any reason string.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/model-failure-receipts-remaining-producers.md` — one fragment in the style of the sibling fragments (`changelog.d/questions-command.md`: a `### Added` heading plus one dense bullet).
- **Existing files (edits only):**
  - `DATA_CONTRACT.md`: in § `ModelFailureReceipt`, name all four producer groups (roadmap stages, `plan-tool run`, `create` and `detail`, candidate proposal and review). Change "every migrated producer" wording only if it is wrong, and add a short per-producer statement of phase and sidecar location, parallel to the existing `plan-tool run` paragraph.
  - `RUNBOOK.md`: in § "Cross-check against the parse-failure archive", state that a rejected reply from these producers also leaves a `model_failure_receipt` beside the `parse_failure` row. Give the new `create` and candidate-run sidecar file names and keep the `detail` example as is.
  - `docs/OPERATIONS.md`: extend the `model_failure_receipt` bullet to list the new producers and their phases, and extend the `parse_failure` bullet's path description for the new file names.
  - `BUG_BACKLOG.md`: narrow the entry (see Implementation).
  - `BACKLOG.md`: add a one-line cross-reference at **#332**; do not remove or reword the entry.

## Implementation

**Hard requirements**

- **Read names off the landed code.** Run `rg` over `plan_tool/create.py`, `plan_tool/detail.py`, `plan_tool/roadmap_candidate_run.py` and `plan_tool/roadmap_candidate_review.py` for `model_failure_receipt`, then write the phases, reasons and file-name shapes you find. Do not transcribe them from the step 1–5 detail files.
- **`parse_failure` stays documented as unchanged.** The pointer keeps its fields and its `failure_path` meaning for `create`, `detail` and the candidate run. State the receipt as an addition beside it. The one documented difference is the candidate run's `response_capture` vocabulary (the four shared values, from step 2); say so only where the candidate run is described.
- **Document only what shipped.** Do not describe a reader command, retention rule, cleanup, shared reason vocabulary or a fifth sidecar disposition. Where a reader might expect one, a single sentence may say the sidecar files are local evidence read by hand with `cat`, as the existing runbook example does.
- **Keep the raw-text boundary stated.** The new docs repeat nothing that implies the JSONL carries response text; the receipt carries bytes, digest, disposition and a repository-relative path only when `written`.
- **Narrow the `BUG_BACKLOG.md` entry to unmigrated producers only.** After editing, its Files list, Symptom and Fix name only seed materialization (`plan_tool/roadmap.py:_materialize_plan_seed`), annotate, reconcile and completeness. It states which producers are covered now and when (dated, past tense, framed as history), in the same style as its existing "Roadmap slice shipped 2026-09-21" line. Add one similarly dated line for this slice, using today's date from the commit.
- **Forward-looking wording.** Delete present-tense statements that describe the pre-migration state (for example "`create`, `detail`, roadmap stages, and candidate review will still require command-specific interpretation"). Keep only dated history that a reader needs, such as the "Do-not-merge look-alike" note, and verify that note still holds before keeping it.
- **Cross-reference #332, do not close it.** The note at #332 says `create`'s `propose_references` receipt is emitted only where a `run_logger` already exists, so installing the sink there remains #332's work. Keep its Outcome, scope and status unchanged. Do not mark it shipped.
- **Changelog fragment.** One bullet. It states what an operator sees now: a rejected `create`, `detail` or candidate reply leaves a `model_failure_receipt` in the run log, and `create` and candidate-run sidecars use new file names under `.plan-tool/parse-failures/<slug>/`. It does not name any coding assistant and uses no first-person narration.

**Suggested approach (latitude)**

- One way: edit `DATA_CONTRACT.md` first, since the other docs cite it. Then write the runbook and operations text as short pointers to it instead of re-listing every field.
- One way: keep the `BUG_BACKLOG.md` rewrite to the Files, Symptom and Fix bullets plus one dated shipped line, and leave the entry's heading text alone unless it is wrong. Check `rg` for inbound links to the heading anchor before renaming it; the narrowing needs no rename.
- Rejected alternative: a new doc page for failure receipts. The three existing pages already own this content.

## Tests

### Verification (non-code step)

This step changes no production code. The test-authoring gate keys on `change_type` and does not apply. Verify with these reviewer-runnable checks:

1. **Symbols and paths resolve.** `rg` each cited symbol and path (`record_candidate_failure_diagnostics`, `_finish_log`, `_log_parse_failure`, `store_model_response_sidecar`, `_materialize_plan_seed`, every sidecar path pattern) and confirm each exists at HEAD.
2. **File-name shapes match code.** For `create` and the candidate run, compare the documented sidecar file name against what the landed code builds; they must agree.
3. **Producer coverage.** `rg -n "model_failure_receipt" DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md` shows all four producer groups named.
4. **Backlog entry names only unmigrated producers.** `BUG_BACKLOG.md`'s entry mentions seed materialization, annotate, reconcile and completeness as open, and does not list `create`, `detail` or candidate review as open work.
5. **No stale present-tense rationale.** Read the entry and the three docs for sentences describing the pre-migration state in present tense; none remain outside dated history.
6. **#332 intact.** `git diff BACKLOG.md` shows only an added cross-reference line at #332.
7. **No new surface claimed.** `rg -n "reader command|retention|cleanup|reason vocabulary" ` over the diff adds no claim that one exists.
8. **Changelog fragment present.** The file exists in `changelog.d/` and follows the sibling heading style; `git status` is clean after commit.
9. **Doc suite.** Run `uv run pytest tests/test_data_contract.py -q` (the contract doc is drift-guarded) and `plan-tool validate` if it covers doc links.

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` names `create`, `detail`, candidate proposal and candidate review as emitters, with their phases, as read from the landed code.
- `RUNBOOK.md` and `docs/OPERATIONS.md` give the `create` and candidate-run sidecar file names and describe the receipt alongside the unchanged `parse_failure` pointer.
- The `BUG_BACKLOG.md` entry's open work names only seed materialization, annotate, reconcile and completeness, with a dated line recording this slice.
- `BACKLOG.md` #332 carries a cross-reference and is otherwise byte-unchanged.
- `changelog.d/model-failure-receipts-remaining-producers.md` exists with one user-visible bullet.
- No edited document states a reader command, retention policy, shared reason vocabulary or fifth sidecar disposition.
- Verification checks 1–9 pass.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the shipped receipt and disposition contract this step extends.
- `plan_tool/run_log.py:ModelFailureReceipt` and `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owners the docs describe.
- `plan_tool/roadmap.py:record_model_failure_receipt` and `plan_tool/launcher.py:_record_step_failure_receipt` — the two producers the docs already cover.
- `docs/history/backlog-decisions.md` — the discarded #217 provenance cited by the backlog entry.
- `changelog.d/questions-command.md` — the fragment style to match.

## Applicable guardrails

- **The plan's "## Scope guardrails" (no raw text in the JSONL, `parse_failure` unchanged, no new store or reader, no outcome change, no new vocabulary).** The docs must describe the receipt without implying any of these, and must keep `parse_failure` documented as unchanged apart from the candidate run's `response_capture` values.
- **The plan's "## Audit guardrails" and "## Out of scope".** The `BUG_BACKLOG.md` entry names the other model-backed commands as unmigrated work, not as gaps in this plan. Do not document them as covered.
- **The plan's "## Expected placement".** Edits land only in `DATA_CONTRACT.md`, `RUNBOOK.md`, `docs/OPERATIONS.md` and `BUG_BACKLOG.md`, plus the `BACKLOG.md` cross-reference and the changelog fragment named in this step's file list.

## Deferred

- Seed materialization, annotate, reconcile and completeness receipts — each is a later slice; the narrowed `BUG_BACKLOG.md` entry is where they stay tracked.
- Installing the run-log sink for `create`'s developer-doc research call — `BACKLOG.md` #332 keeps it.
- A sidecar reader command, retention cleanup and a shared reason vocabulary — outside the plan's fence.
