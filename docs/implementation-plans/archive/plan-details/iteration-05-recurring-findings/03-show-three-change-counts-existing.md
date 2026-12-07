> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Show finding changes in the completeness-audit trend

<!-- plan-tool:detail-format-version: 1 -->

## Summary

The existing completeness-audit trend shows how many findings are new, recurring, and resolved on each row. Text and `--json` report the same counts and outlook, with an explicit distinction between zero and unavailable. Extend the text renderer in `plan_tool/cli/completeness_phases.py` and use its existing dataclass serialization for JSON. Extend `tests/cli/test_completeness_cmd.py` to prove that a carried decline can close a finding in the trend while `--fail-on-findings` still returns the audit verdict.

## Table of Contents

- [Summary](#summary) — CLI output and its relationship to the verdict.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — What the existing severity totals leave unclear.
- [Input](#input) — Computed row counts and outlook.
- [Files (creates vs edits)](#files-creates-vs-edits) — Renderer and integration suite.
- [Implementation](#implementation) — Output contract and existing finalization path.
- [Tests](#tests) — Three-revision proof and regression cases.
- [Acceptance criteria](#acceptance-criteria) — Observable results.
- [References](#references) — Existing trend and report contracts.
- [Applicable guardrails](#applicable-guardrails) — Limits on display behavior.
- [Deferred](#deferred) — Operator documentation and changelog.

## Why

`_render_audit_trend` in `plan_tool/cli/completeness_phases.py` shows severity totals, but equal totals can hide a change in which findings are open. The existing parity test in `tests/cli/test_completeness_cmd.py` checks severity counts across live and saved results. Showing the computed change counts in both formats lets readers see whether findings persist, arrive, or close even when severity totals tell only part of the story.

## Input

- Step 1 supplies the three optional row counts and the `recurring` outlook through `AuditTrendRow` and `build_audit_trend` in `plan_tool/convergence_diagnosis.py`. Step 2 supplies the trend with carried declines already reflected. Use the landed dataclass as the source for field names and values.
- `finalize_completeness_run` in `plan_tool/cli/completeness_cmd.py` supplies the computed trend to both output paths and supplies the audit verdict independently. A row can contain both known and unavailable change counts.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/cli/completeness_phases.py` — Extend the existing trend rows in text and use the existing JSON serialization path.
- `tests/cli/test_completeness_cmd.py` — Extend the marked `TestAuditTrendFinalization` suite.

## Implementation

**Required behavior**

- **Show the three computed values on each existing trend row.** In `plan_tool/cli/completeness_phases.py`, `_render_audit_trend` must show new, recurring, and resolved counts alongside the existing severity summary and row status. Render a missing count explicitly as unavailable and a known zero as `0`. Render each field independently so an unavailable new or resolved count can appear beside a known recurring count.
- **Expose additive JSON row fields.** `_render_completeness_json` already serializes the trend with `dc.asdict`. Keep `new_count`, `recurring_count`, and `resolved_count` under `audit_trend.rows` through that path. An unavailable field must appear as `null` and a known zero as the number `0`. Both formats must use the computed outlook.
- **Keep the verdict and writes on their existing paths.** `plan_tool/cli/completeness_cmd.py`’s `finalize_completeness_run` captures prior history before `_persist_and_present_report` writes the final, then builds the trend from the captured history and current evidence. Preserve that order, normal report and sidecar writes, and existing replacement behavior. The trend display must be read-only. `--fail-on-findings` must follow the existing finalization verdict even when the trend shows a blocking ID as closed.

**Suggested approach**

Append labeled counts to the current text row and let dataclass serialization expose the new fields in JSON. A second calculation in either renderer would duplicate the evidence and decline rules from the trend builder and could produce different results for the same audit. The existing finalizer already sends the same computed result to both formats, so no caller change or extra history read is needed.

## Tests

### Tests for this step

Add or extend these cases in `tests/cli/test_completeness_cmd.py` under `TestAuditTrendFinalization`. Reuse its `audit` fixture, which stubs `audit_plan_until_stable` and drives the real CLI, trend builder, and report writer. Keep the sampled stage fixed and change the plan body between revisions. For parity, give both output modes equivalent findings and history at the same audited revision.

- `test_three_revision_trend_shows_same_counts_and_recurring_outlook_in_text_and_json` — Keep blocking ID A open throughout, add ID B on the middle revision, and close B on the third. Assert the `(new, recurring, resolved)` counts are `(1, 0, 0)`, `(1, 1, 0)`, and `(0, 1, 1)` in both formats, with three counted revisions and a `recurring` outlook.
- `test_trend_distinguishes_unavailable_counts_from_zero_in_text_and_json` — Exercise a comparison with usable shared findings but unavailable new and resolved counts. Check the individual text labels and JSON keys, including `null` for unavailable counts and integer zero on a row with a known zero.
- `test_carried_decline_closes_trend_id_without_clearing_audit_verdict` — Save a deliberate decline for a high-severity correctness ID, then return that ID in a fresh same-stage audit. Assert it is closed in the current trend, the verdict still reports it as blocking, and both modes return `1` with `--fail-on-findings`. Check that the normal report and sidecar are written and the fresh sidecar retains the finding without copying the carried annotation into it.
- `test_third_revision_counts_when_saved_usable_sample_metadata_is_missing` — Update the qualified three-revision assertion for persistent recurrence. Keep the replay checks for unavailable evidence and the existing counted total.
- `test_finalization_reads_history_before_writing_the_final_report` — Keep the existing ordering regression green so the invocation can use evidence from a report its normal write replaces.

Every case above must pass before the step is complete. Run the marked suite with `uv run pytest tests/cli/test_completeness_cmd.py::TestAuditTrendFinalization -q`.

## Acceptance criteria

- The three-revision CLI proof produces the same row counts and `recurring` outlook in text and JSON.
- Unavailable fields appear explicitly in text and as present keys with `null` values in JSON. Known zeros appear as `0` in both formats.
- A carried decline can close an ID in the trend while the same blocking audit verdict returns exit code `1` with `--fail-on-findings`.
- Report and sidecar writes, including replacement where applicable, follow the existing finalization path. Rendering adds no history write or annotation update.

## References

- [Trend builder and saved dispositions](../../../plan_tool/convergence_diagnosis.py) — See `build_audit_trend` and `_is_resolved_in_run` for the computed result and report-local dispositions.
- [Audit finalization](../../../plan_tool/cli/completeness_cmd.py) — See `finalize_completeness_run` for history capture, report persistence, and output dispatch.

## Applicable guardrails

- The plan’s **Scope guardrails**, model calls and verdicts — The renderers consume the existing result and the integration proof uses the stubbed sampler. Verdicts and exit codes stay with audit finalization.
- The plan’s **Audit guardrails** and **Out of scope**, matching and advisories — The display uses the upstream exact-ID result. Existing advisory renderers and matching stay outside this edit.
- The plan’s **Expected placement**, audit output — Extend the current completeness-audit trend in place.

## Deferred

- Operator examples, outlook and JSON field documentation, and the changelog — Step 4 uses the shipped CLI output.
