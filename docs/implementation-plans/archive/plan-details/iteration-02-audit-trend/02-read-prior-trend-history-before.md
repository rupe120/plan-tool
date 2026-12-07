> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Show the revision trend when an audit finishes

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Every `completeness-audit` invocation that returns an audit result shows open findings by severity across audited revisions and an outlook. Human-readable output shows the trend after the audit result and before any optional commit message, and `--json` includes the same result in its single payload. Wire the calculation into `plan_tool/cli/completeness_cmd.py` and `plan_tool/cli/completeness_phases.py` by reading prior history before the final save and supplying the current result from memory. Extend `tests/cli/test_completeness_cmd.py` to verify both output modes and the existing audit behavior.

## Table of Contents

- [Summary](#summary) — What operators and scripts receive.
- [Table of Contents](#table-of-contents) — Where to find each part of the detail.
- [Why](#why) — Where a disk-only trend falls short.
- [Input](#input) — Which evidence drives each current row.
- [Files (creates vs edits)](#files-creates-vs-edits) — The command, phase helpers, and integration tests.
- [Implementation](#implementation) — How finalization supplies and presents the trend.
- [Tests](#tests) — Cases that prove evidence selection and preserve existing behavior.
- [Acceptance criteria](#acceptance-criteria) — Observable results that close the step.
- [References](#references) — The existing history, finalization, and audit contracts.
- [Applicable guardrails](#applicable-guardrails) — Boundaries on trend output and audit decisions.
- [Deferred](#deferred) — Work owned elsewhere.

## Why

`plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` can return an audit result even when no final findings sidecar lands. Audit-only replay skips the save, terminal plan quota withholds the sidecar, and some report write failures still allow an audit result. Reloading the report directory after persistence therefore misses current evidence on those paths. Replay also needs the selected report’s full findings and dispositions, while the current verdict uses live checks and the reused conceptual findings.

## Input

- **Step 1** provides the read-only history and revision trend calculation in `plan_tool/convergence_diagnosis.py`. Use its result for both renderers and follow its landed contract for row selection, count availability, and outlook.
- **Fresh finals and iterative replay** use the sampled revision and stage, selected audit coverage, final qualification and revision status, and final sidecar evidence available in memory. The current invocation’s headline comes from `plan_tool/cli/completeness_cmd.py:QualifiedAuditResult`.
- **Audit-only replay** uses the selected `plan_tool/review_persistence.py:SavedReview` for sampled stage, revision, coverage, qualification, recommendations, and annotations. The finalization freshness check can make that evidence unavailable for the current row. The current invocation’s headline still drives the outlook.
- **Finding dispositions** follow the evidence available to saved readers. `plan_tool/completeness_report.py:write_completeness_report()` leaves annotations at the default supplied by `plan_tool/review_persistence.py:save_review()` on the ordinary write path. Missing dispositions leave findings open. Use saved annotations when replaying a selected final.

## Files (creates vs edits)

- **New files**
  - None.
- **Existing files (edits only)**
  - `plan_tool/cli/completeness_cmd.py` — Carry the selected replay evidence through finalization, capture prior history before the save, and give both output paths the same trend.
  - `plan_tool/cli/completeness_phases.py` — Share final finding evidence with the existing writer and extend the result rendering.
  - `tests/cli/test_completeness_cmd.py` — Extend class-marked command coverage for finalization, replay, and report persistence.

## Implementation

An attributable row with a recorded current, confirmed final counts toward the threshold even when missing usable-sample metadata makes its severity counts unavailable. Audit-only replay remains subject to the live freshness check. Test a saved third revision with no usable-sample metadata, including audit-only replay of that final.

Partial-history recovery applies to the trend reader only. Existing failure behavior in the separate console convergence advisory, reuse lookup, and report writer remains in force. Cover a fresh text audit that saves its final before a malformed historical sidecar triggers the pre-existing advisory failure. Preserve that failure and exit status.

For threshold eligibility, use the owning final's recorded qualification. Coverage diagnostics establish whether counts can be displayed and describe incomplete results. When readable legacy metadata disagrees, do not recalculate or override an authoritative recorded final status from the diagnostic coverage fields. The existing live freshness check still applies to audit-only replay.

The normalized top-level `SavedReview.audit_stage` establishes saved stage attribution. A nested stage alone is insufficient, and a conflicting nested stage invalidates attribution. Emit the text trend once with the audit result before attempting the optional commit. Both successful and failed commits keep their existing message and status. Cover successful, no-op, and failed commits in the CLI test and assert each existing commit message follows the trend.

For an unsampled result, report history as unavailable without selecting a series. Only unparseable candidates named with `COMPLETENESS_SIDECAR_SUFFIX` can flag partial history. Readable candidates still have to pass completeness kind and final-role checks.

Check that a qualified current row with null `confirmation_kind` advances the threshold. Audit-only replay of a final with conflicting saved stage fields shows only the unavailable current row, and preserves the original reuse decision.

**Invocation boundary.** Compute and emit the trend only for a standalone `completeness-audit` invocation. The parent-owned completeness tails invoked by `detail`, `split`, and `merge` retain their existing presentation. Pass that distinction explicitly at the shared finalizer boundary.

**Smallest proof.** Through the normal command, give a fresh audit one eligible prior final for a different revision of the same stage. With a current `awaiting-human-action` headline and usable evidence for both revisions, show the prior counts followed by exactly one current row and the `too-early` outlook. Verify that the final sidecar yields the same counts as the live row.

**Foundational logic.** Project prior saved finals and one in-memory current result into a single trend at finalization.

- **Read prior history before attempting final persistence.** Use the step 1 reader from `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` before the call to `plan_tool/cli/completeness_phases.py:_persist_and_present_report()`. A post-save reload depends on a sidecar being present and can also read the current invocation as history. The existing advisory read in `plan_tool/cli/completeness_cmd.py:_emit_convergence_loop_advisories()` and the history consumer in `plan_tool/cli/convergence_cmd.py:cmd_convergence()` retain their existing behavior.
- **Use the final’s sampled evidence.** Pass the sampled revision and stage, selected coverage, revision status, final findings and dispositions, and existing headline directly to step 1. Use the new final’s qualification for iterative replay. For an unsampled result, emit only the unavailable current row and count zero revisions. An incomplete result can show counts when it has a usable sample and a current revision. When conforming and malformed passes both contribute retained findings, use the owning final’s full finding set once counts are available.
- **Carry the accepted saved report through audit-only replay.** `plan_tool/cli/completeness_cmd.py:_resolve_audit_reuse()` and `_accept_reuse()` already select the saved report and return the conceptual union. One option is to carry the selected report alongside the existing auxiliary replay evidence and retain the findings-only return contract. Use that report’s stage, full counts evidence, and qualification for the current row, even if current checks yield a different verdict. A missing saved stage yields only the unavailable current row. If the replayed revision stops matching disk during the invocation, mark its counts unavailable and exclude it from the counted window.
- **Share the evidence the writer exposes.** Use the final-sidecar selection in `plan_tool/cli/completeness_phases.py:_persist_and_present_report()` for both views. It includes the two conceptual axes, data-contract findings, concept-coverage findings, and the replayable medium granularity-split subset. Carry the matching dispositions and keep findings without a saved disposition open. A small shared projection at this boundary can supply the live result even when the write is skipped, withheld, or fails. Preserve the existing writer, filename reservation, and `plan_tool/cli/completeness_phases.py:write_pre_apply_audit_checkpoint()` behavior.
- **Keep report failure behavior at its current boundary.** The trend reader distinguishes empty, partial, and unavailable history. An existing non-directory report location is unavailable. If persistence warns and finalization still returns an audit result, show the trend with the evidence in memory. Errors that already end the command, including errors from the earlier reuse lookup, keep their existing behavior.
- **Present once at the end.** Append the counts and outlook after the existing human-readable result and guidance. Add a single `audit_trend` object to the payload in `plan_tool/cli/completeness_phases.py:_render_completeness_json()` with the ordered rows, count availability, counted-revision total, history availability, and outlook. Use the same calculated result in both modes. Keep the existing qualified result, next steps, halt and return-code decisions, and optional commit on their current paths.

## Tests

Extend the class-marked integration coverage in `tests/cli/test_completeness_cmd.py`, using `TestRunGradeReportSurfaces`, `TestRunGradeAuditPersistence`, `TestConceptualAuditReportPersistence`, and `TestConceptualAuditFailureReceipts` as orientation. Drive the command with canned backend responses and exercise the real report paths. Compare the text and parsed JSON values where both modes expose the same result.

### Tests for this step

- `test_audit_modes_present_one_final_trend_with_live_and_saved_count_parity` — Iterate and audit-only runs show the same counts and outlook in text and one JSON payload, with the current row last and live counts matching the saved final’s finding selection and dispositions.
- `test_audit_only_replay_uses_selected_final_while_current_checks_drive_verdict` — Replay an explicitly selected final with saved dispositions and differing live checks. Assert saved counts and qualification, the current headline’s outlook, and the existing reuse save skip.
- `test_audit_only_replay_requires_saved_stage_and_live_revision_match` — A missing saved stage yields only the unavailable current row. A revision that moves during replay withholds current counts even when the saved final qualified.
- `test_iterative_replay_uses_new_final_qualification_for_same_revision` — The same revision appears once with the new final’s qualification, both in live output and when the new final is read on a later run.
- `test_incomplete_and_mixed_revision_results_keep_counts_tied_to_usable_current_evidence` — Incomplete current evidence with a usable sample retains counts without advancing the window, and mixed or unconfirmed revision evidence yields unavailable current counts.
- `test_terminal_plan_quota_emits_one_current_row_before_or_after_usable_sample` — Assert unavailable counts before a usable sample and available counts after one on a current revision, with neither advancing the window. Check Markdown persistence and final sidecar withholding, including checkpoint retention when applicable.
- `test_unsampled_result_emits_only_unavailable_current_row` — Even with eligible saved history, missing sampled stage or revision yields one unavailable row and zero counted revisions.
- `test_mixed_conforming_and_malformed_passes_count_all_retained_final_findings` — A conforming sample makes counts available, and findings retained from malformed passes contribute through the final selection.
- `test_history_availability_preserves_current_result_and_readable_rows` — An absent inventory is empty, an existing non-directory report location is unavailable, and an unreadable sidecar in a readable inventory yields partial history while keeping eligible rows. Assert the current result and exit in each case.
- `test_context_only_edit_keeps_one_row_for_unchanged_audited_digests` — A new audit after a context-only edit keeps one row for the unchanged plan and detail revision.
- `test_trend_preserves_next_steps_halt_fail_on_findings_and_save_lifecycle` — Assert existing guidance, halt status, `--fail-on-findings`, report naming, and optional commit behavior while the trend appears only at finalization.
- `test_report_and_reuse_errors_keep_existing_command_behavior` — A nonfatal write failure still produces the trend. A fatal report error or earlier reuse lookup error follows its existing error and exit path.

All tests for this step must be green before the step is complete.

## Acceptance criteria

- The shared authoring tails keep their current text output without trend lines.

- Iterate and audit-only results end with a text trend or include the equivalent trend in the single JSON payload. Each trend has exactly one current row, even when no final sidecar is written.
- Fresh and iterative replay rows use the new final’s evidence. Audit-only replay rows use the selected final’s evidence and the live freshness check. The current invocation’s headline determines the outlook in every mode.
- A fresh final’s live counts agree with its saved counts. Unavailable evidence is distinguishable from zero findings, and partial history retains eligible readable rows.
- The existing verdict, next steps, halt, exit status, report artifacts, filename reservation, checkpoint lifecycle, plan edits, and optional commit behave as before.

## References

- [Shared directives](../../../../integrations/shared/DIRECTIVES.md#trajectory-stopping-and-the-three-exits) — Read “Trajectory, stopping, and the three exits” for the existing audit workflow.
- [Saved history](../../../../plan_tool/convergence_diagnosis.py) — Read `load_report_history()` for the history used by existing advisories.
- [CLI finalization](../../../../plan_tool/cli/completeness_cmd.py) — Read `finalize_completeness_run()` for qualification, report persistence, and result branching.
- [Audit guide](../../../how-to/pipeline/audit.md#reading-the-final-qualified-result) — Read “Reading the final qualified result” for the meaning of the existing headline and revision status.

## Applicable guardrails

- **Scope guardrails, model and operator interaction.** Keep the trend path read-only and preserve the reuse interaction as it stands.
- **Scope guardrails, audit decisions.** Give trend data only to the output paths. Existing checks and verdicts retain authority over continuation, next steps, and command results.
- **Audit guardrails, evidence.** Test the evidence projection and the outlook’s use of the existing headline. Use finding IDs only to associate dispositions with findings in their owning result.
- **Out of scope, loop and convergence output.** Keep the trend at finalization and preserve the existing `edit_drift` advisory and convergence command.

## Deferred

- Operator documentation and the changelog fragment — Step 3 documents the output contract that this step ships.
- Cross-revision finding matching — The plan assigns this to `iteration-05`.
