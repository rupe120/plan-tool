> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Count equivalent audit revisions once in the trend

<!-- plan-tool:detail-format-version: 1 -->

## Summary

The audit trend counts absolute-path and relative-path evidence for the same plan and detail contents as one revision, including when the command replays a legacy sidecar. `plan_tool/convergence_diagnosis.py` uses step 2’s shared conversion for grouping and keeps the selected evidence’s original digests for display. `plan_tool/cli/completeness_cmd.py` supplies the existing live capture as the path reference for both fresh and replayed results. A real content edit remains a separate revision, and duplicate path spellings cannot fill the three-revision recurring-finding window.

## Table of Contents

- [Summary](#summary) — What changes in the trend.
- [Table of Contents](#table-of-contents) — Where to find each part of the step.
- [Why](#why) — How path spelling can create a false recurrence.
- [Input](#input) — Which evidence supplies paths, digests, and qualification.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files to edit.
- [Implementation](#implementation) — How grouping, display, and replay fit together.
- [Tests](#tests) — Cases that prove the comparison and command wiring.
- [Acceptance criteria](#acceptance-criteria) — Observable results required to finish.
- [References](#references) — The plan and saved audit contracts.
- [Applicable guardrails](#applicable-guardrails) — The limits on comparison and persistence.
- [Deferred](#deferred) — Related comparison routes owned by other steps.

## Why

`plan_tool/convergence_diagnosis.py:_audit_trend_revision` returns the audited plan digest and the saved detail-bundle digest. `build_audit_trend` uses that pair both to group rows and to identify the distinct results that feed the recurrence window. Since the bundle digest includes detail paths, two path spellings for the same audited inputs can supply an extra row and turn two actual revisions into an apparent three-revision recurrence. On audit-only reuse, the selected sidecar also supplies the current row, so that row can carry legacy paths even when the command already has a portable live capture.

## Input

- Step 2 supplies the comparison-only conversion in `plan_tool/review_persistence.py` alongside `normalize_audit_revision`. Use the interface that lands with step 2. The saved revision’s original bundle digest validates its ordered detail entries before conversion.
- `plan_tool/convergence_diagnosis.py:AuditTrendEvidence.from_saved_final` supplies the replayed revision, stage, qualification, coverage, findings, annotations, and report position.
- `plan_tool/cli/completeness_cmd.py:finalize_completeness_run` already selects the effective `audit_input_snapshot`, preferring the capture on the iteration outcome when present. `plan_tool/review_persistence.py:AuditInputSnapshot.revision` supplies live paths for comparison. Each evidence item supplies its own audited content.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/convergence_diagnosis.py` — Use converted revision keys for trend selection and retain the selected evidence’s saved digest pair on each row.
- `plan_tool/cli/completeness_cmd.py` — Forward the effective capture’s revision at the existing trend call.
- `tests/test_convergence_diagnosis.py` — Cover mixed-format revisions, the recurrence window, and compatibility cases.
- `tests/cli/test_completeness_cmd.py` — Exercise legacy replay through the class-marked `TestAuditTrendFinalization` integration tests.

## Implementation

**Required behavior**

- **Compare each evidence item on its own.** In `plan_tool/convergence_diagnosis.py:build_audit_trend`, use step 2’s conversion for both current and historical evidence after the existing revision and attribution checks. Use the live capture only as the path reference. Keep unmatched entries at their recorded paths, and preserve each item’s own plan digest, detail order, resolution, state, and content digests.
- **Use the converted pair for all trend selection.** The audited plan digest and converted detail-bundle digest govern latest-final selection, replacement by the current result, and the set of prior results eligible for replay comparisons. Preserve the stage filter, qualification and coverage rules, annotation timing, and creation-time and filename ordering. For replay, only evidence before the selected final’s position feeds its recurrence window, even when newer finals appear among the prior rows.
- **Use the original pair for display.** `plan_tool/convergence_diagnosis.py:AuditTrendRow.revision` must carry the digests of the evidence that represents the row. Preserve the existing validation and display behavior when no live reference is available, including the unavailable row for evidence without an attributable stage and revision.
- **Pass the capture on the existing command path.** In `plan_tool/cli/completeness_cmd.py:finalize_completeness_run`, pass the effective capture’s revision when available for either evidence branch. On audit-only reuse, the selected saved final still owns the current row and its replay position. Keep history loading before the existing persistence call and trend construction after it. Fresh and iterative runs keep their existing report writes, and audit-only reuse still takes the `skip_sidecar_write` branch.

**Suggested approach**

Keep `plan_tool/convergence_diagnosis.py:_audit_trend_revision` as the point where evidence becomes attributable. One way to keep the change small is to derive a temporary comparison key alongside the validated display pair and use it directly in the two existing selection maps in `build_audit_trend`. Conversion at load time would change the revision consumed by display and persistence. Passing the existing capture into the trend builder is sufficient, including when the selected sidecar uses the old spelling.

## Tests

### Tests for this step

In `tests/test_convergence_diagnosis.py`, extend the cases around `_trend_evidence` and `_save_trend`. Use internally consistent bundle digests for both spellings so the fixtures exercise comparison after validation.

- `test_mixed_path_spellings_share_one_revision_without_inflating_recurrence` — Save old-form and new-form evidence with the same blocking finding, then change the detail content at the same path and keep the finding open. Assert two counted rows, the latest equivalent final’s original digest label, and a `too-early` outlook.
- `test_matching_detail_converts_independently_of_unmatched_entries` — Include one matching detail and one unchanged external detail in the equivalent pair, plus evidence with a distinct unmatched historical path. Assert the pair collapses and the unmatched path remains a separate revision.
- `test_trend_without_live_reference_preserves_saved_digest_grouping` — Omit the reference and assert the original digest-based grouping and labels for mixed spellings.
- `test_replay_groups_equivalent_revisions_before_its_saved_position` — Replay a legacy final with a current-format equivalent elsewhere in history. Assert the equivalent row is replaced, later evidence cannot affect the replay’s finding changes or recurrence, and the replay keeps its original label.

In `tests/cli/test_completeness_cmd.py`, use the real command and trend builder through the existing `@pytest.mark.integration` class. Keep the model sampler stubbed.

- `test_pinned_legacy_replay_uses_live_paths_without_writing_a_report` — Use a plan with a selected detail and pin a valid legacy final with a current-format equivalent in history. Assert one counted current row with the legacy digest and the saved final’s qualification and findings. Verify that replay adds no model sample and that the existing report files and bytes are unchanged.

Every listed test must be green before this step is finished. Run the existing trend cases in both files to check stage filtering, qualification, replay ordering, and fresh and iterative report writes.

## Acceptance criteria

- Equivalent absolute-path and relative-path evidence occupies one trend row with a live reference, including for bundles with an unchanged external entry.
- Changing the contents at the same path produces a separate revision, and a path that cannot be matched keeps its recorded identity.
- Two genuine revisions and a duplicate path spelling cannot produce a three-revision recurring outlook.
- Text and structured trend output continue to use the representative evidence’s original digests. Without a live reference, the existing saved-digest behavior applies.
- Pinned audit-only reuse uses the live path reference and preserves the selected final’s stage, qualification, findings, and replay position. It adds no report and leaves the saved files byte-identical.

## References

- [Audit Revision Relative Paths](docs/implementation-plans/2-audit-revision-relative-paths.md#architecture) — Read the accepted legacy-path matching rule and its limits.
- [Saved review sidecar contract](DATA_CONTRACT.md#saved-review-sidecar-tstypjson) — Read the completeness sidecar’s `qualified_result.audit_revision` contract.
- [Audit trend revision rules](docs/how-to/pipeline/audit.md#what-makes-a-revision-distinct) — Read how the trend chooses and orders the evidence for each row.

## Applicable guardrails

- **Plan intent and step intent.** Limit the change to recognizing equivalent trend revisions and preventing duplicates from inflating recurring-finding history.
- **Scope guardrails.** Preserve distinct trend revisions for real plan or detail changes and selections outside the matching limit in the plan’s Architecture.
- **Audit guardrails.** Verify the trend against the plan’s Architecture and Acceptance criteria. Keep other path-bearing outputs outside this step’s checks.
- **Expected placement.** Reuse step 2’s comparison owner in `plan_tool/review_persistence.py`. Keep evidence loading and serialization on their existing paths.
- **Out of scope.** Keep trend conversion in memory and within the existing revision format. Saved reports, fingerprints, and other saved path fields are outside this step’s changes.

## Deferred

- Round numbering and the saved-only revision count in `plan_tool/completeness_report.py:audit_round_number` and `saved_audit_revision_count` belong to step 4.
- Report-reuse eligibility in `plan_tool/completeness_report.py:resolve_reusable_audit` and post-authoring freshness in `plan_tool/cli/authoring.py:_tail_result_freshness` belong to step 3.
