> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Document recurring findings in the audit trend

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can read the audit trend in text or JSON and tell which findings are new, recurring, or resolved, and when the evidence leaves a count unavailable. Update the worked example, outlook table, and JSON field reference in `docs/how-to/pipeline/audit.md` against the CLI output from step 3. Create `changelog.d/completeness-audit-recurring-findings.md` for the user-visible addition. The guide must explain how a saved decline changes the trend while the current audit verdict and exit code remain independent.

## Table of Contents

- [Summary](#summary) — Operator outcome and files.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — What matching severity totals leave unclear.
- [Input](#input) — Output and evidence to verify.
- [Files (creates vs edits)](#files-creates-vs-edits) — Guide and release fragment.
- [Implementation](#implementation) — What the guide must explain.
- [Tests](#tests) — Verification against the CLI fixtures.
- [Acceptance criteria](#acceptance-criteria) — Checks for the finished artifacts.
- [References](#references) — Code and documentation anchors.
- [Applicable guardrails](#applicable-guardrails) — Scope of the explanation.
- [Deferred](#deferred) — Existing consumers outside the guide update.

## Why

The example under “Reading the audit revision trend” in `docs/how-to/pipeline/audit.md` shows two rows with the same severity total. That total alone leaves readers guessing whether the same finding stayed open. With step 3’s change counts, readers also need to know when an absent ID supports a conclusion, when history leaves the comparison unavailable, and whether a decline changes what the audit asks them to do.

## Input

- Step 3 supplies the text and JSON output. Read the landed `plan_tool/cli/completeness_phases.py` functions `_render_audit_trend` and `_render_completeness_json` alongside the output assertions in `tests/cli/test_completeness_cmd.py`’s `TestAuditTrendFinalization`. The landed labels, keys, values, and field placement take precedence over draft examples.
- Step 1 supplies exact-ID comparisons and outlook precedence. Step 2 supplies time-bounded decline handling. Check both against the landed `build_audit_trend` and `load_audit_trend_history` in `plan_tool/convergence_diagnosis.py`.
- At detail-authoring time, the checked-in renderer and CLI tests cover the severity-only trend. Use the tests after step 3 lands to verify the new output.

## Files (creates vs edits)

**New files**

- `changelog.d/completeness-audit-recurring-findings.md` — Add an operator-facing release note for the new counts and recurring outlook in text and JSON.

**Existing files (edits only)**

- `docs/how-to/pipeline/audit.md` — Update the example and count guidance under “Reading the audit revision trend,” the outlook table and operator guidance under “What to do next,” and the field tables under “Read the trend in JSON.”

## Implementation

**Foundational logic.** Interpret changes in open finding IDs across adjacent counted revisions. Use the existing trend builder and CLI renderers as the source for the guide.

**Required behavior**

- **Explain what a match means.** Compare distinct stored finding IDs within the same audit stage. With complete, usable evidence on both sides, an ID open only on the later result counts as new, an ID open on both counts as recurring, and an ID open only on the earlier result counts as resolved. An ID change can make a finding read as new. Reuse of an ID can make different findings read as recurring.
- **Explain which rows compare.** Use the first usable counted result as the baseline. A complete baseline reports its open IDs as new and zero recurring or resolved. Uncounted rows do not participate. Once there is a baseline, a counted result with unavailable findings prevents comparisons on either side of that result. The trend cannot bridge the gap.
- **Explain replays and counted eligibility.** Whether a row is counted follows its recorded qualification; coverage diagnostics only limit what it proves. An audit-only replay of an older final compares only the history through its own position and still displays last.
- **Explain untimed replays.** A replayed result with no valid creation time uses only its own saved dispositions.
- **Explain what incomplete evidence supports.** When either counted result in an adjacent comparison has incomplete evidence, both new and resolved read unavailable because an absent ID may reflect a sampling gap, whether that row is the later endpoint or the baseline. A budget-limited result is not a counted row and is skipped. When both results have usable findings, an ID observed open in both can still count as recurring. Distinguish each unavailable value from a known zero in both output formats.
- **Explain the lifetime of a decline.** The trend reads deliberate declines from saved final reports still on disk when it loads history. A decline applies to the exact ID in the same stage from the source report’s creation time, including when the decision is recorded later or the declining report supplies no displayed row. If an invocation replaces the declining report after loading history, that invocation can still use it. A later invocation needs surviving decline evidence. Explain that carried declines affect the trend’s open counts, change counts, and outlook only. The report findings, current verdict, and `--fail-on-findings` exit code follow the audit.
- **Update the outlook table in precedence order.** `converged` follows a current `clean` or `advisory-only` headline. Next, `recurring` requires the same ID to be open and blocking under the stage’s rules on each of the last three counted results. Missing findings evidence cannot establish that streak. Keep `too-early` and `open` as the remaining cases, and direct readers to the current audit verdict for next steps.
- **Document the JSON fields where they appear.** Add `recurring` to the `audit_trend.outlook` values and describe `new_count`, `recurring_count`, and `resolved_count` on entries in `audit_trend.rows`. Each field uses an integer for a known count and `null` for unavailable evidence. A row can mix known and unavailable values.

**Suggested approach**

Take one transcript from the landed CLI fixtures for the worked example and place the evidence exceptions in the existing count and saved-history sections. Check the outlook table and JSON field descriptions against the same finalization path. This needs only a focused guide edit and an `Added` fragment following `changelog.d/README.md`.

## Tests

### Verification (non-code step)

The test-authoring gate applies to `feature` and `refactor` steps. Step 4 is `non-code` and uses these existing tests and artifact checks.

1. `TestAuditTrendFinalization` in `tests/cli/test_completeness_cmd.py` — Run `uv run pytest tests/cli/test_completeness_cmd.py::TestAuditTrendFinalization -q` after step 3 lands. Compare the guide’s example with captured text for row labels, count labels and values, status markers, and the outlook line. Compare the JSON tables with the parsed payload for field placement, integer zero, `null`, and outlook spelling.
2. `test_incomplete_sample_counts_all_retained_findings_only_on_current_revision` and `test_third_revision_counts_when_saved_usable_sample_metadata_is_missing` in `tests/cli/test_completeness_cmd.py` — Check that the prose distinguishes counted revision status, usable severity counts, and evidence for change counts. Use the landed step 1 cases in `tests/test_convergence_diagnosis.py` to verify the baseline, both directions of the incomplete-evidence boundary, the skipped budget-limited row, the counted gap, and the stage-specific three-result outlook.
3. `test_finalization_reads_history_before_writing_the_final_report` and the carried-decline verdict case added by step 3 in `tests/cli/test_completeness_cmd.py` — Check the guide’s account of history timing and exit-code independence. Read the landed step 2 cases in `tests/test_convergence_diagnosis.py` for report creation time, replacement, replay, and stage isolation.
4. Guide and fragment review — Check the edited headings and links, confirm the release fragment’s category and user-facing description, and run `git diff --check`.

## Acceptance criteria

- The guide’s worked example matches the text layout and values observed in the landed CLI tests. Its JSON reference matches the parsed output, including numeric zero and `null`.
- The guide explains exact-ID matching and its two identity limits, the baseline, adjacent counted comparisons, and the difference between a counted gap and an uncounted row. It states that an incomplete counted endpoint makes new and resolved unavailable, that a budget-limited row is skipped, and that observed recurrence can still be reported.
- The outlook table reflects the current-headline precedence and the three-counted-result blocking rule. The decline explanation covers reports still on disk, report creation time, and the trend-only effect on the reported counts and outlook.
- The `TestAuditTrendFinalization` suite passes and the two declared paths contain the guide update and release fragment.

## References

- [Finding IDs](../../../plan_tool/review.py) — Read `_make_rec_id` for the stored identity used in matching.
- [Audit trend and saved history](../../../plan_tool/convergence_diagnosis.py) — Read `build_audit_trend`, `load_audit_trend_history`, and `_is_resolved_in_run` for trend-specific selection and open findings. `load_report_history` supplies the separate diagnosis history.
- [Completeness finalization](../../../plan_tool/cli/completeness_cmd.py) — Read `finalize_completeness_run` for the relationship between history loading, trend rendering, and the verdict.
- [Developer documentation style](../../reference/documentation-style.md) — Use the workflow and field-reference guidance under “Choose the structure that matches the information.”

## Applicable guardrails

- The plan’s “## Scope guardrails” and “## Expected placement” limit this step to documenting the existing completeness-audit output and adding its release note. Describe the verdict as independent of the trend.
- The plan’s “## Audit guardrails” sets the identity boundary for the explanation. Any claim about continuity must follow stored finding IDs.

## Deferred

- Existing convergence advisories and their matcher — The plan’s “## Out of scope” keeps their behavior outside this guide update.
