> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Count equivalent legacy and current audits as one round

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A legacy report with absolute detail paths and a current report of the same plan and details count as one revision in both the audit round display and the saved-only questions count. In `plan_tool/completeness_report.py`, both counts use step 2’s shared path conversion when building the round key. The current audit’s captured revision supplies the path reference when available. `tests/test_completeness_report.py` covers mixed-format history, real detail edits, and the fallback when live paths are unavailable.

## Table of Contents

- [Summary](#summary) — What both round counts report.
- [Table of Contents](#table-of-contents) — Where to find each part of the step.
- [Why](#why) — How path spelling creates a false round.
- [Input](#input) — The saved evidence and live paths each count can use.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files to edit.
- [Implementation](#implementation) — How to build comparable keys and preserve saved evidence.
- [Tests](#tests) — Coverage for both counts and their fallback behavior.
- [Acceptance criteria](#acceptance-criteria) — Observable results required before completion.
- [References](#references) — The round-count and saved-revision contracts.
- [Applicable guardrails](#applicable-guardrails) — The limits on comparison and persistence.
- [Deferred](#deferred) — Related comparisons owned by other steps.

## Why

`plan_tool/completeness_report.py:_audit_round_key` uses the audited plan digest and the saved detail-bundle digest. The bundle digest includes the detail path strings, so absolute and relative spellings can give the same audited files two keys. Both `audit_round_number` and `saved_audit_revision_count` share that key, so the extra round can appear in the audit report and in questions about saved audit history.

## Input

- Step 2 supplies the shared comparison-only conversion in `plan_tool/review_persistence.py`, alongside `normalize_audit_revision`. Use the interface that lands with step 2. The saved entries and their original digest remain the integrity evidence.
- `plan_tool/completeness_report.py:audit_round_number` already receives the current audited revision. `plan_tool/cli/completeness_phases.py:_persist_and_present_report` obtains it from the qualified result through `plan_tool/completeness_report.py:audited_revision_of`. Its captured detail entries supply the selected paths for this count.
- `plan_tool/questions.py:_audit_rounds_row` calls `plan_tool/completeness_report.py:saved_audit_revision_count` with the plan path and repository root. This route has no current audit capture and counts only the eligible saved revisions.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/completeness_report.py` — Apply the shared path conversion at `_audit_round_key` and supply the path reference through the existing round-count flow.
- `tests/test_completeness_report.py` — Exercise both round counts against mixed-format history and verify the saved identity fallback.

## Implementation

The core rule is **compare each audit’s own plan and detail evidence using a common spelling for matched detail paths**.

**Requirements**

- **Keep one key for both counts.** Use step 2’s conversion in `plan_tool/completeness_report.py:_audit_round_key` and keep the key as the audited `plan_digest` and the comparison `detail_bundle_digest`. Each report supplies its own detail entries, including their content digests, resolution and state. Live inputs supply path references only. Source seed, project context and sibling paths stay outside the round key.
- **Use the captured paths for the current-run count.** `plan_tool/completeness_report.py:audit_round_number` can pass the detail paths already present in its `audit_revision` argument to the shared saved-key loop. This keeps the reference tied to what the audit read if the live plan changes before the report is written. Keep the existing requirement for a current audited revision and the set union with its key.
- **Look up live selections lazily for the saved-only count.** In `plan_tool/completeness_report.py:_saved_audit_round_keys`, get the live step paths only when an eligible final holds an absolute detail path and the caller supplies no capture. An old record and a new record of an outside file look the same, so both trigger the lookup. One way is to parse the plan once with `plan_tool/parser.py:parse_plan` and use `plan_tool/detail_artifacts.py:resolve_detail_artifact` for pointer and canonical selection. Resolve that path the way `AuditInputSnapshot.capture` does (`resolve(strict=False)`) before making it relative, so a symlinked detail gives the same spelling in both round counts; cover that case in the tests. The count needs selected paths, so it can avoid a full audit capture and the unrelated inputs that capture reads.
- **Preserve evidence per entry.** Let the shared conversion decide which absolute entries match. An unmatched entry must keep its saved spelling while other entries can convert. If the live plan cannot supply a reference, use the saved identity for the affected entry or, if no reference is available at all, the original key. Keep every otherwise eligible report in the count.
- **Keep selection and writes at their existing boundaries.** The saved-key loop must keep the completeness sidecar suffix check, load-error handling, `is_reusable_audit_sidecar` final-role filter, and requirement for a usable audited revision. Comparison must be read-only. `plan_tool/completeness_report.py:write_completeness_report` keeps the existing targets and timing for the report, sidecar and optional data-contract payload.

Use the existing shared loop and the current revision argument as the smallest path through both callers. Converting at load time would change the evidence available to writers such as `plan_tool/review_persistence.py:update_annotation`. A direct comparison-time call keeps the questions and completeness CLI wiring intact.

## Tests

### Tests for this step

Add these cases beside the existing round-count tests in `tests/test_completeness_report.py`. Every case must be green before the step is complete.

- `test_both_round_counts_merge_mixed_formats_with_an_unmatched_entry` — Save valid legacy and current revisions with a matching in-repository detail and a second entry whose absolute spelling stays fixed. Both counts return one, and the historical report and sidecar bytes remain unchanged.
- `test_both_round_counts_preserve_a_real_detail_edit_after_merging_formats` — Save a mixed-format pair, edit one detail at the same path and capture it again. The current-run count returns two before the edited revision is saved, and the saved-only count returns two after it is saved. The original pair still contributes one.
- `test_current_round_uses_captured_paths_when_live_input_is_unavailable` — Supply a captured current revision, make the live plan unavailable, and verify that equivalent legacy history still contributes only one round.
- `test_saved_round_count_keeps_saved_keys_when_live_input_is_unavailable` — With valid mixed-format history and no usable live path reference, verify that the saved-only count uses the distinct saved pairs and completes without changing the artifacts.
- `test_saved_round_count_reads_live_paths_only_for_eligible_legacy_keys` — Verify that finals holding only relative paths are counted without a live path lookup and that an excluded checkpoint with absolute paths does not trigger one.

Keep the existing round-count cases for checkpoints, missing revisions, reverts, and optional input digests green. Keep the existing report and payload persistence tests green.

## Acceptance criteria

- With matching live step paths, an unchanged legacy and current report pair must contribute one revision to both round counts, including a bundle with an unchanged external or unmatched entry.
- A real detail edit at the same selected path must add one distinct revision. The earlier mixed-format pair must still contribute one.
- The current-run count must work from its captured path reference when the live plan is unavailable. The saved-only count must preserve the distinct saved identities when it cannot obtain live paths.
- Counting must preserve the existing final-report eligibility and must leave saved artifacts byte-identical. The normal report, sidecar and optional payload writes must retain their existing targets and timing.

## References

- [Plan architecture](../../2-audit-revision-relative-paths.md#architecture) — Read the approved path match, per-entry fallback and history comparison rules.
- [Audit round number](../../../how-to/pipeline/audit.md#round-number--display-only) — Read what the display counts and which reports it skips.
- [Saved audit revision contract](../../../../DATA_CONTRACT.md) — Read the `qualified_result.audit_revision` description for the evidence carried by each saved revision.

## Applicable guardrails

- The plan’s **Scope guardrails** limit this step to path spelling in round-key comparison. Actual differences in audited plan or detail evidence must stay visible.
- The plan’s **Expected placement** assigns conversion to `plan_tool/review_persistence.py`. The round-count code supplies the reference paths and consumes the comparison result.
- The plan’s **Audit guardrails** limit verification to the round-count commitments in **Architecture** and **Acceptance criteria**.
- The plan’s **Out of scope** section keeps persisted formats, fingerprint compatibility and unrelated path outputs outside this step.

## Deferred

- Freshness comparisons in `plan_tool/review_persistence.py:project_saved_completeness_result`, `plan_tool/completeness_report.py:resolve_reusable_audit`, and `plan_tool/cli/authoring.py:_tail_result_freshness` — Steps 2 and 3 own those verdicts.
- Trend grouping in `plan_tool/convergence_diagnosis.py:_audit_trend_revision` — Step 5 owns history grouping for the trend.
