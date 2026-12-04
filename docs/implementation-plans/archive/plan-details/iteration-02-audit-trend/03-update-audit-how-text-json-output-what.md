> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Document how to read the audit revision trend

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Update `docs/how-to/pipeline/audit.md` so operators can read the final text trend, find the equivalent fields in `--json`, and tell when the evidence supports a count. Explain how revision identity, incomplete evidence, and replay affect the rows. Keep the existing audit verdict and next-step guidance authoritative. Add `changelog.d/completeness-audit-trend.md` to announce the feature.

## Table of Contents

- [Summary](#summary) — What the guide and release note deliver.
- [Table of Contents](#table-of-contents) — Where to find each part of this detail.
- [Why](#why) — Why readers need evidence and action rules alongside the counts.
- [Input](#input) — Which output and audit contracts the guide uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two files this step changes.
- [Implementation](#implementation) — What the guide must explain and where it fits.
- [Tests](#tests) — How to check the guide against command output.
- [Acceptance criteria](#acceptance-criteria) — What reviewers can verify in the finished files.
- [References](#references) — Where to find the existing workflow and output.
- [Applicable guardrails](#applicable-guardrails) — What stays outside the documentation step.

## Why

The audit guide explains final qualification and saved reports. A revision trend adds counts that readers could mistake for complete evidence or a reason to rerun. For example, two audits of the same text can produce different counts while still occupying one revision row. Readers need to know what each row represents, why counts can be unavailable, and which existing guidance tells them when to act.

## Input

- **Step 1** supplies the revision and evidence rules in `plan_tool/convergence_diagnosis.py`, alongside `load_report_history()`. Read the landed trend reader and calculation. `load_report_history()` supplies orientation for existing history consumers.
- **Step 2**, this step’s direct dependency, supplies the final text and JSON output. Read `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` and `plan_tool/cli/completeness_phases.py:_render_completeness_json()` and follow their landed rendering and serialization calls. Use the labels, keys, values, and missing-count representation emitted by the command. The landed output wins over proposed names and examples in the plan details.
- **Existing verdict and recovery rules** come from `plan_tool/cli/completeness_cmd.py:classify_qualified_audit_result()` and `_HAND_APPLY_STOP_REASONS`, and the guide’s “Reading the final qualified result” section. Use those rules to explain the next action when the trend is `too-early` or `open`.

## Files (creates vs edits)

- **New files**
  - `changelog.d/completeness-audit-trend.md` — Add a user-facing release note for the text and JSON trend.
- **Existing files (edits only)**
  - `docs/how-to/pipeline/audit.md` — Explain the trend, revision and evidence rules, replay, and how to use the outlook alongside the verdict. Update the nearby statement that the JSON payload is unchanged.

## Implementation

An attributable row with a recorded current, confirmed final counts toward the threshold even when missing usable-sample metadata makes its severity counts unavailable. Audit-only replay remains subject to the live freshness check.

Partial-history recovery applies to the trend reader only. Existing failure behavior in the separate console convergence advisory, reuse lookup, and report writer remains in force.

For threshold eligibility, use the owning final's recorded qualification. Coverage diagnostics establish whether counts can be displayed and describe incomplete results. When readable legacy metadata disagrees, do not recalculate or override an authoritative recorded final status from the diagnostic coverage fields. The existing live freshness check still applies to audit-only replay.

A readable final completeness sidecar can supply a historical row without a Markdown companion when its recorded evidence qualifies. The Markdown file supplies no trend inputs, consistent with the existing distinct-revision counter.

Define counts as the owning final's sidecar finding set. Verify an example with zero trend findings and a deterministic dependency correction still required by the audit verdict.

For equal recorded report times, use the sidecar filename in ascending lexical order as the secondary key. Use the same ordering to choose the latest final and to order the retained historical rows.

The normalized top-level `SavedReview.audit_stage` establishes saved stage attribution. A nested stage alone is insufficient, and a conflicting nested stage invalidates attribution.

For an unsampled result, report history as unavailable without selecting a series. Only unparseable candidates named with `COMPLETENESS_SIDECAR_SUFFIX` can flag partial history. Readable candidates still have to pass completeness kind and final-role checks.

Explain that the owning final's existing qualification determines threshold eligibility, including otherwise qualified rows with null `confirmation_kind`. Conflicting saved stage fields make a final unattributable, so history omits it and audit-only replay shows the unavailable current row.

**Smallest proof.** Use the landed command test or its fixture with one eligible earlier revision and one distinct current revision in the same stage. Confirm that text and JSON show the same severity counts in order, with the current row last and an outlook of `too-early` when the current headline still calls for action. Use that result to ground the guide’s first example.

**Foundational logic.** Explain how to read revision evidence and use the existing verdict to decide what to do next. Reuse the guide’s qualified-result instructions. One way is to place a short trend section after “Reading the final qualified result,” with a normal example first and a table for evidence exceptions.

- **Output and revision identity.** Show that the trend follows the standalone audit result and precedes any optional commit message and document the exact keys and values inside `audit_trend` in the single JSON payload. Explain the ordered rows, open finding counts by severity, counted revision total, history status, and outlook. Within the sampled stage, the audited plan and detail digests identify a revision. Context-only changes and repeat audits of unchanged text do not add rows. The latest historical final represents each revision, retained historical rows appear oldest first by report time, finals with invalid report times stay outside the series, and the current result replaces any matching saved row and appears last. The current row can appear even when a final sidecar is skipped, withheld, or fails to write without ending the audit.
- **Row evidence.** Explain that an incomplete or budget-limited result can show counts when a conforming conceptual sample supplies findings evidence and the audited revision is confirmed current. A conforming sample can yield zero findings. When counts are available, they cover the owning final’s full open finding set, including retained findings from malformed passes. The owning final's recorded qualification determines whether a row advances the outlook threshold, even if saved coverage diagnostics disagree. A stale or unconfirmed revision, or the absence of a usable sample, makes counts unavailable. An invocation without an attributable sampled stage and revision shows only the unavailable current row and counts zero revisions.
- **Saved history.** Explain that a missing reports directory or a readable inventory with no eligible rows yields empty history. An unreadable completeness sidecar in an otherwise readable inventory yields partial history and keeps eligible readable rows. An existing reports location that cannot be enumerated, including a file at that path, yields unavailable history and leaves the current result to display. A historical report without a trusted sampled stage and revision has no attributable row. A Markdown-only historical report is one example. These fallbacks apply to the trend’s history read. Describe earlier reuse lookup errors and report errors that already end the command using their existing behavior.
- **Replay.** Explain which final owns the row. An audit-only replay that writes no final uses the selected saved final’s recorded stage, full finding set, dispositions, and qualification. A legacy final without a recorded stage cannot identify the series, so replay shows only the unavailable current row. If the live freshness check cannot confirm the sampled revision, the current replay row shows unavailable counts and does not advance the threshold, even when the selected final qualified when saved. An iterative replay that produces a final uses the new final’s qualification, both in the live row and when that final represents the revision in later history. The current invocation’s verdict still drives the outlook.
- **Outlook and action.** Explain that the current `clean` or `advisory-only` headline yields `converged`. Otherwise, fewer than three counted revisions yields `too-early`, and three or more yields `open`. For `too-early` and `open`, direct readers to the current verdict and next-step guidance. Preserve the distinction between a retry when the verdict calls for fresh evidence and a hand-apply or manual-fix stop that requires a correction before re-auditing. Equal counts can represent different findings. Use stable finding identities and the saved reports to assess recurrence.
- **Release note.** Follow `changelog.d/README.md:Name and format`. Use `### Added` and describe the final trend in human-readable output and JSON.

## Tests

### Verification (non-code step)

The test-authoring gate applies to `feature` and `refactor` steps. Use existing tests and output fixtures for this `non-code` step.

1. **Text and JSON parity** — Run the landed trend cases in `tests/cli/test_completeness_cmd.py`. Compare the guide’s example with captured final text and parsed JSON. Verify key names, nesting, outlook values, row order, and how available zero and unavailable counts differ.
2. **Revision and evidence cases** — Check the guide against `tests/test_convergence_diagnosis.py` and the command fixtures for repeat and context-only audits, incomplete results before and after a usable sample, stale evidence, unsampled invocations, and historical reports without attributable evidence.
3. **History and error boundaries** — Compare the guide with the empty, partial, and unavailable history cases in the landed tests. Check that the guide limits fallback to the trend history read and preserves the existing earlier reuse and fatal report error paths.
4. **Replay and action guidance** — Check audit-only and iterative replay against the landed command cases, including missing saved stage and freshness failure. Trace the guide’s retry and correction-first examples to the existing verdict and next-step branches.
5. **Documentation and fragment** — Resolve new links and symbolic references, check the fragment against `changelog.d/README.md`, and confirm the implementation diff contains only the guide and fragment.

## Acceptance criteria

- The guide’s text example and JSON field descriptions match the final command output from step 2.
- The guide explains distinct revisions, ordering, count availability, qualification, and the counted-revision threshold. It covers empty, partial, and unavailable history, the trend-specific fallback, and the single unavailable row when the invocation lacks attributable sampled evidence.
- The guide identifies the owning final for each replay mode and explains the effects of a missing saved stage and failed live freshness.
- The guide directs readers with `too-early` or `open` to the existing verdict, distinguishes retries from correction-first stops, and explains why severity counts alone cannot identify recurring findings.
- `changelog.d/completeness-audit-trend.md` announces the trend in text and JSON under `### Added`.

## References

- [Audit workflow](../../../how-to/pipeline/audit.md#reading-the-final-qualified-result) — Read the verdict before following the suggested next step.
- [Shared directives](../../../../integrations/shared/DIRECTIVES.md#trajectory-stopping-and-the-three-exits) — Read “Trajectory, stopping, and the three exits” for how operators use finding identities and material severity.
- [Completeness command](../../../../plan_tool/cli/completeness_cmd.py) — Follow `finalize_completeness_run()` for replay evidence and the current verdict.
- [Completeness phases](../../../../plan_tool/cli/completeness_phases.py) — Follow `_render_completeness_json()` to verify the emitted JSON contract.
- [Convergence diagnosis](../../../../plan_tool/convergence_diagnosis.py) — Start at `load_report_history()` to locate the history readers and verify the trend’s evidence boundaries.

## Applicable guardrails

- **Scope guardrails, model and operator interaction** — Describe the output and replay flow supplied by step 2 within the two declared documentation files.
- **Scope guardrails, audit decisions** — Treat the trend as context for the current verdict. Keep the guide’s existing instructions for gates, exit behavior, and next actions authoritative.
- **Audit guardrails, verification boundary** — Verify emitted fields and documented evidence rules against fixtures. Leave judgments about the outlook’s accuracy and finding identity to the existing audit workflow.
- **Expected placement and Out of scope, final output** — Anchor the new guidance in the audit how-to and keep the coverage at finalization. Use the plan’s scope list for adjacent convergence and recurrence work.
