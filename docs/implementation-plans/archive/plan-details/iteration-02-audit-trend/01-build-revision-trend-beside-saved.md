> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Calculate the audit trend by revision

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Produce an ordered series of open-finding counts by severity, ending with the current audit, and an outlook based on the current headline and the number of qualified revisions. Add the calculation and history reader in `plan_tool/convergence_diagnosis.py` and cover them in `tests/test_convergence_diagnosis.py`. Read saved finals before the current report save and add the current result from memory so replay and runs without a sidecar use the same calculation. Use the sampled stage and audited plan and detail digests to decide which results belong to the same revision.

## Table of Contents

- [Summary](#summary) — The result this step provides.
- [Table of Contents](#table-of-contents) — Where to find each part of the detail.
- [Why](#why) — Why the existing history cannot supply this result.
- [Input](#input) — Evidence required for saved and current rows.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two files this step changes.
- [Implementation](#implementation) — How to select, count, and order revisions.
- [Tests](#tests) — Unit cases for the trend and its evidence boundaries.
- [Acceptance criteria](#acceptance-criteria) — Observable results that close this step.
- [References](#references) — Existing history, finalization, and audit contracts.
- [Applicable guardrails](#applicable-guardrails) — Boundaries on the calculation and its consumers.
- [Deferred](#deferred) — Follow-on wiring and documentation.

## Why

`plan_tool/convergence_diagnosis.py:load_report_history()` projects saved reports into `RunSnapshot`, which retains the stage and detail grade but drops coverage, final qualification, and the audited digest pair. `build_collapsed_completeness_passes()` combines findings by ID for existing convergence advisories. A revision trend needs each final’s own findings and qualification so equal counts across distinct revisions remain visible and a repeat of unchanged text does not inflate the series.

## Input

- **Saved evidence.** Read `plan_tool/review_persistence.py:SavedReview` for `created_at`, `audit_stage`, `audit_revision`, `audit_coverage`, `qualified_result`, recommendations, and annotations. Use the normalized audit revision and coverage metadata. Record whether findings evidence exists independently of whether the finding list is empty.
- **Current evidence.** Accept the sampled stage and revision, coverage, final findings and dispositions, and qualification from the caller. `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` owns the live qualification and freshness check. Require the sampled stage even when the caller can supply a live bundle stage.
- **Replay evidence.** A replay that writes no final supplies the selected saved final’s stage, full findings, dispositions, and qualification, plus the live freshness check. A replay that produces a new final supplies that final’s evidence. The current invocation’s own headline determines the outlook in either case.

## Files (creates vs edits)

- **New files**
  - None.
- **Existing files (edits only)**
  - `plan_tool/convergence_diagnosis.py` — Read prior finals and calculate revision rows, count availability, the counted-revision total, and the outlook.
  - `tests/test_convergence_diagnosis.py` — Cover result selection and counting with saved sidecars and in-memory current results.

## Implementation

An attributable row with a recorded current, confirmed final counts toward the threshold even when missing usable-sample metadata makes its severity counts unavailable. Audit-only replay remains subject to the live freshness check. Test a saved third revision with no usable-sample metadata, including audit-only replay of that final.

Partial-history recovery applies to the trend reader only. Existing failure behavior in the separate console convergence advisory, reuse lookup, and report writer remains in force.

For threshold eligibility, use the owning final's recorded qualification. Coverage diagnostics establish whether counts can be displayed and describe incomplete results. When readable legacy metadata disagrees, do not recalculate or override an authoritative recorded final status from the diagnostic coverage fields. The existing live freshness check still applies to audit-only replay.

A readable final completeness sidecar can supply a historical row without a Markdown companion when its recorded evidence qualifies. The Markdown file supplies no trend inputs, consistent with the existing distinct-revision counter. Test a qualifying sidecar without a Markdown companion.

For equal recorded report times, use the sidecar filename in ascending lexical order as the secondary key. Use the same ordering to choose the latest final and to order the retained historical rows. Test that equal times with different filenames and findings select the same final regardless of inventory order.

The normalized top-level `SavedReview.audit_stage` establishes saved stage attribution. A nested stage alone is insufficient, and a conflicting nested stage invalidates attribution.

For an unsampled result, report history as unavailable without selecting a series. Only unparseable candidates named with `COMPLETENESS_SIDECAR_SUFFIX` can flag partial history. Readable candidates still have to pass completeness kind and final-role checks.

A row that otherwise qualifies under its owning final's existing qualification can count with a null `confirmation_kind`. If a saved final's recorded stage fields disagree, it is unattributable and stays outside historical rows.

**Smallest proof.** Model one ordinary `completeness-audit` finalization with a saved final for revision A and a current result for revision B in the same stage. Give each usable, confirmed evidence and make the current headline `awaiting-human-action`. The calculation must return both severity counts in A, B order, count two revisions, and return `too-early`. Prove this at the saved-reader and calculation boundary in this step. Step 2 drives the command end to end.

**Foundational logic.** Select one final result per audited text revision and count its open findings by severity. One way is to project loaded finals and the current result into a small common row input, then calculate the series and outlook in one pass over those inputs. Using `ReportHistory` and its collapsed passes would discard evidence the calculation needs. Keep the result in memory.

- **Read one prior inventory.** Use `plan_tool/review_persistence.py:plan_reports_dir()` to enumerate the pre-save inventory once. Load each completeness sidecar with the existing `plan_tool/review_persistence.py:load_review()` decoder, isolating failures per file. Treat malformed metadata that raises a decoding or type error as a partial-history entry and continue with the readable sidecars. Reuse `_is_final_report_role()` and require a completeness report with an attributable stage and revision. Checkpoints, unknown roles, other report kinds, and Markdown-only history stay outside the series.
- **Preserve history availability.** The trend reader must distinguish an absent directory from a reports location that cannot be enumerated, including a location occupied by a file. The former yields empty history. The latter yields unavailable history and the current result. If an enumerated historical completeness sidecar fails to load, mark history partial and retain eligible readable rows. A readable inventory with no eligible rows and no read failures yields empty history. Keep this handling local because `plan_tool/review_persistence.py:list_report_artifacts()` treats a non-directory location as empty for existing callers.
- **Retain and order by report time.** Filter to the sampled stage, then key rows by `plan_digest` and `detail_bundle_digest`, following `plan_tool/completeness_report.py:_audit_round_key()`. Context-only changes can trigger a new audit and still share the key. Exclude historical finals with unparseable report timestamps before selecting the latest result per key. Apply that exclusion only to trend history. Keep the latest dated report per key and order the retained historical reports by their own `created_at`, oldest first. Reuse the reader’s report-time ordering convention at `plan_tool/convergence_diagnosis.py:_created_at_sort_key()`. Replace any saved row for the current key with the in-memory result, always last. If the current stage or key is unavailable, return only the current unavailable row and count zero revisions.
- **Count the owning final’s open findings.** Reuse `plan_tool/convergence_diagnosis.py:_is_resolved_in_run()` for each finding’s disposition. Applied findings and deliberate decline-close dispositions are closed. Missing annotations and drift skips leave findings open. The live input must represent the same full finding set and dispositions as the final sidecar, even when writing is skipped or withheld. The finding selection lives in `plan_tool/cli/completeness_phases.py:_persist_and_present_report()`, with persistence through `plan_tool/completeness_report.py:write_completeness_report()`. Step 2 supplies that projection and passes through the selected saved final on audit-only replay.
- **Keep count availability distinct from threshold eligibility.** Show counts only when the owning final confirms the audited revision was current at finalization and there is usable findings evidence from at least one conforming conceptual sample. For historical rows, use the recorded status at that finalization. An audit-only replay also needs the live freshness check to pass. A usable empty findings set yields zero. An incomplete or budget-limited result with usable evidence still shows counts from the full final finding set, including retained findings from malformed passes, with eligibility determined by the owning final's recorded qualification. A terminal plan-quota run can appear from memory. Before a usable sample it has unavailable counts, and after one it can show counts if the revision is confirmed current. It is excluded from the threshold in both cases.
- **Use the existing headline for the outlook.** Return `converged` for the current run’s `clean` or `advisory-only` headline. Otherwise return `too-early` below three counted revisions and `open` at three or more. The existing audit verdict supplies the next action for `too-early` and `open`.

## Tests

### Tests for this step

Add these cases in `tests/test_convergence_diagnosis.py`. Every case must be green before the step is finished.

- `test_prior_final_and_current_show_severity_counts_and_too_early` — One saved revision and one current revision with an awaiting-human-action headline yield two counted rows in order and `too-early`.
- `test_outlook_uses_current_headline_before_revision_threshold` — Clean and advisory-only each yield `converged`, even below three. An awaiting-human-action headline yields `open` at three and `too-early` below three. Zero counts alone never certify a stop.
- `test_latest_retained_report_time_orders_repeated_revisions` — Saved A, B, A plus current C yields B, A, C using the second A’s evidence, including when its coverage excludes it from the threshold.
- `test_current_replaces_saved_revision_after_context_only_change` — Identical plan and detail digests keep one row despite changed context. The current result wins and appears last.
- `test_equal_counts_on_distinct_revisions_keep_separate_rows` — A change to either digest creates a distinct revision within the sampled stage, even with identical counts.
- `test_only_attributable_same_stage_completeness_finals_enter_history` — Other stages, checkpoints, unknown roles, other review kinds, and Markdown-only artifacts add no rows.
- `test_live_and_saved_final_count_the_same_findings_and_dispositions` — The same final evidence yields the same counts from memory and from a sidecar. Applied and deliberately closed findings are excluded, while drift-skipped and unannotated findings remain open.
- `test_audit_only_replay_uses_selected_final_and_live_freshness` — Replay uses the selected final’s full findings, saved dispositions, and qualification. A failed live freshness check makes its counts unavailable and removes its threshold contribution.
- `test_iterative_replay_uses_new_final_qualification` — The new final replaces the selected saved revision and supplies the counts and qualification used for the row.
- `test_unconfirmed_saved_and_mixed_live_revisions_have_unavailable_counts` — Known revisions with stale or unconfirmed finalization status have unavailable counts and add nothing to the threshold.
- `test_incomplete_counts_require_usable_findings_evidence` — A usable empty result shows zero. Missing coverage evidence and a quota stop before any usable sample show unavailable counts. Mixed conforming and malformed passes, budget-limited coverage, and quota after a usable sample can show the full counts while their unconfirmed final status keeps them outside the threshold.
- `test_missing_sampled_stage_or_revision_suppresses_history` — Either missing input yields only the current unavailable row and zero counted revisions, including a replay whose saved final has no stage.
- `test_history_availability_preserves_current_and_readable_prior_results` — A missing directory or readable inventory without eligible rows gives empty history. Enumeration failure or a file at the reports location gives unavailable history. An unreadable historical completeness sidecar gives partial history and preserves eligible readable rows.

## Acceptance criteria

- A third eligible revision with confirmed recorded qualification and current status counts even if its saved diagnostic coverage claims a budget limit.

- A malformed sidecar with a list-valued sampler lifecycle leaves readable rows intact and marks history partial. The existing batch loader catches only ReviewLoadError, which does not cover that TypeError.

- A final with an invalid timestamp cannot replace a dated historical final for the same revision.

- The saved-final plus current-result proof returns both severity counts, ends with the current revision, counts two qualified revisions, and reports `too-early` for an awaiting-human-action headline.
- Each revision appears at most once in the sampled stage. Historical rows follow the retained reports’ timestamps and the current result always appears last.
- Saved, live, and replayed rows use the owning final’s findings and dispositions and show unavailable counts when usable evidence or finalization freshness is missing. An unconfirmed owning final contributes zero to the counted-revision total.
- The history reader distinguishes empty, unavailable, and partial history. An unidentified current stage or revision produces one unavailable current row and zero counted revisions.
- The outlook follows the current headline first and then the three-revision threshold. The focused suite passes with `uv run pytest tests/test_convergence_diagnosis.py -q`.

## References

- [Saved history reader](../../../plan_tool/convergence_diagnosis.py) — Read `load_saved_reviews()`, `load_report_history()`, and `_is_resolved_in_run()` for the reusable reader and disposition rules.
- [Completeness finalization](../../../plan_tool/cli/completeness_cmd.py) — Read `finalize_completeness_run()` for the sampled evidence and live qualification.
- [Reading the final qualified result](../../how-to/pipeline/audit.md#reading-the-final-qualified-result) — Use the existing headline, coverage, and revision status meanings.
- [Round number](../../how-to/pipeline/audit.md#round-number--display-only) — See how the audit identifies plan and detail text revisions.
- [Trajectory, stopping, and the three exits](../../../integrations/shared/DIRECTIVES.md#trajectory-stopping-and-the-three-exits) — Read the operator guidance that the outlook accompanies.

## Applicable guardrails

- The plan’s **Scope guardrails**, audit execution — Keep the reader and calculation read-only and deterministic. Consume replay evidence supplied by the caller and preserve replay interaction.
- The plan’s **Scope guardrails**, advisory output — Expose the trend as presentation data. Keep it outside blocking, continuation, and exit decisions.
- The plan’s **Audit guardrails**, evidence — Test revision selection and the outlook’s precedence using explicit inputs. Use finding IDs only to look up dispositions within their owning report.
- The plan’s **Out of scope**, existing convergence surfaces — Keep this result specific to final completeness output. Preserve existing convergence diagnosis and advisories.

## Deferred

- Finalization wiring and text and JSON output — Step 2 owns pre-save capture and passes fresh, replayed, and sidecar-withheld current evidence into this calculation. The ordinary command proof crosses those boundaries there.
- Operator guide and changelog — Step 3 documents the landed output and qualification rules.
