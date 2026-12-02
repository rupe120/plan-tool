> **Auto-archived**: this plan was swept on 2026-12-02 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Keep deferred findings visible without extending conceptual sampling

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A conceptual completeness audit can reach `confirmed-dry` when its only new findings are properly deferred, and the saved report still includes those findings. Update the conceptual parser and sampler in `plan_tool/review.py` and cover the behavior in `tests/test_review.py`. Classify each occurrence from its original bullet and use that classification only when deciding whether to sample again. Resume sampling only from a checkpoint scored under the same counting rule.

## Table of Contents

- [Summary](#summary) — Outcome and design decision.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — How deferred findings affect the current stop decision.
- [Input](#input) — Audit reply and checkpoint contracts.
- [Files (creates vs edits)](#files-creates-vs-edits) — Source and test changes.
- [Implementation](#implementation) — Parser boundaries, stop accounting, and resume behavior.
- [Tests](#tests) — Canned replies and one saved-report case.
- [Acceptance criteria](#acceptance-criteria) — Observable stop and reporting behavior.
- [References](#references) — Scope, convergence, and reply format.
- [Applicable guardrails](#applicable-guardrails) — Boundaries on parser and sampler changes.
- [Deferred](#deferred) — Adjacent behavior outside this step.

## Why

`plan_tool/review.py:audit_plan_until_stable` already retains the first occurrence of each finding ID and uses each pass’s new findings to decide when to stop. It counts properly deferred findings as growth, so a pass that only discovers adjacent work can prevent dry confirmation or invoke the low-yield minimum. The existing union and report path already give those findings a place to appear. The missing behavior is a stop decision that treats their arrival as neutral.

## Input

- **Conceptual reply.** The output contract in `plan_tool/prompts/plan-audit.md` places the topic anchor at the start of the bullet body, allows an optional `[audit-step:N]` token, and puts the triage tag after the finding prose. Optional `### Restated` and `### Fix` blocks follow the bullet, including its triage tag.
- **Parsed finding and sample evidence.** `plan_tool/review.py:Recommendation` holds the normalized report content. `_parse_plan_audit_findings_with_evidence` can default an unspecified severity to `info`, and `_split_triage_tags` can remove text needed to decide whether the marker ends the original prose. `_AuditSampleEvidence` carries per-response evidence to the sampler through `check_plan_audit`.
- **Resume boundary.** `plan_tool/review.py:_restore_sampler_checkpoint_state` restores the finding union and accumulated dry-streak state. Those counters are meaningful only under the counting rule that produced them.
- **Verification limit.** Canned replies exercise the parser, sampler, and report path under controlled inputs. They establish the behavior for those inputs.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/review.py` — Recognize conceptual finding boundaries, carry deferral evidence, apply it to stop accounting, and gate checkpoint reuse on the counting rule.
- `tests/test_review.py` — Extend the conceptual parser, sampler, and checkpoint coverage and add one saved-report integration case.

## Implementation

**Recognize deferral on the original occurrence.**

- In `plan_tool/review.py:_findings_under_heading` and `_parse_plan_audit_findings_with_evidence`, reuse the existing bullet parsing where possible. Recognize explicit `INFO` headers in the conceptual route and use `fenced_spans` to exclude fenced citation lines from section and finding boundaries. Preserve citation text in the real finding. Keep the default behavior of `plan_tool/launcher.py:parse_finding_bullets` for its other consumers.
- Require all three signals on the same bullet: an explicit `LOW` or `INFO` severity, a valid leading topic anchor, and the exact `[out-of-scope-deferred]` marker at the end of the finding prose. Reuse the leading-anchor rules in `plan_tool/review.py:_split_audit_key`. The prompt’s trailing triage tag and headed annotations may follow the marker. A marker in a quotation, inline code, fenced citation, or annotation is ineligible. Prose after the marker and before the trailing metadata also makes it ineligible.
- Inspect the original text before normalization can default the severity or hide trailing text. Use the boundaries recognized by `plan_tool/review.py:_split_audit_restated_and_fix` and the prompt’s trailing triage form to locate the prose suffix. Carry the decision through `_AuditSampleEvidence` for the occurrence it describes. A check on `Recommendation.severity` and `Recommendation.body` alone cannot establish eligibility.

**Apply the evidence only to the stop decision.**

- In `plan_tool/review.py:audit_plan_until_stable`, keep every parsed finding in the existing ID-based collection. For each new ID, use the evidence from the same occurrence that supplies the retained recommendation. A repeated ID cannot replace that occurrence’s wording or classification.
- Use eligible deferrals only to filter the new findings that feed the novelty threshold, material growth, and dry-streak decisions. A pass with only eligible new deferrals contributes zero growth to those decisions. It advances the configured dry streak without invoking the advisory-growth minimum. For all other new findings, preserve the threshold and the existing `plan_tool/convergence.py:is_blocking_impact` rule. Keep the full union and the existing materiality evidence used by the audit-shape advisory.
- Use the existing report route to prove visibility. `plan_tool/cli/completeness_phases.py:_sample_conceptual_audit` calls the sampler, and `_persist_and_present_report` uses `plan_tool/completeness_report.py:write_completeness_report`. The sampler can deliver the full union through that path without a report schema change.

**Keep checkpoint transitions intact.**

- Use `plan_tool/review.py:_sampler_resume_identity` and `_restore_sampler_checkpoint_state` to require evidence that a checkpoint used the current counting rule. A small compatibility discriminator in the existing identity is one way to make the writer and reader agree. A checkpoint with a missing or different rule must start fresh because its accumulated dry-streak state cannot establish confirmation under the current rule.
- Preserve completed-pass checkpoint writes and terminal replacement. Delete the checkpoint only after the terminal transition is published. Keep the pass recommendation compatibility fields empty.

## Tests

Use canned replies through the invoker seam in `tests/test_review.py:TestCheckPlanAudit` and `TestAuditPlanUntilStable`. Extend `TestAuditSamplerCheckpoints` for resume compatibility. Use a temporary plan and drive the normal completeness command path with canned replies for the integration case.

### Tests for this step

- `test_deferred_only_growth_confirms_dry_and_retains_findings` — Parametrize explicit `LOW` and `INFO`, including the trailing triage tag and headed annotations. Assert the configured number of dry rounds, `confirmed-dry`, retained IDs and content, and empty pass recommendation fields.
- `test_mixed_growth_applies_novelty_threshold_to_counted_findings` — With a threshold of two, compare one counted material finding plus a valid deferral against two counted findings including one material finding. Assert that only the second pass clears the threshold.
- `test_productive_in_scope_growth_resets_dry_streak` — Put a productive in-scope pass between deferred-only passes and assert that a full new streak is required.
- `test_invalid_deferral_evidence_uses_ordinary_stop_accounting` — Parametrize missing or malformed leading anchors, missing or ineligible severity, an altered marker, prose after the marker, and markers inside quotes, inline code, fences, or annotations.
- `test_conceptual_fenced_citations_keep_content_without_starting_findings` — Include heading- and severity-shaped lines in a fenced citation, followed by a real finding. Assert the real findings, their boundaries, and preserved citation text. Exercise the shared parser’s default behavior separately.
- `test_duplicate_id_uses_deferral_evidence_from_retained_occurrence` — Exercise both orderings of same-ID occurrences that disagree on deferral and assert that the first retained occurrence governs the count.
- `test_sampler_resume_requires_matching_counting_rule` — Resume a compatible checkpoint with its dry streak intact and start fresh for missing or mismatched rule evidence. Keep the existing checkpoint write, terminal replacement, and cleanup tests green.
- `test_confirmed_dry_completeness_report_saves_deferred_finding` — Run the completeness command with canned replies through its sampling and persistence phases. Assert the deferred finding’s ID and content in the saved report and sidecar, along with dry confirmation.

Every case above and the affected parser, sampler, and checkpoint regressions must pass before the step is done.

## Acceptance criteria

- A conforming deferred-only pass adds every new finding to the ID union and contributes zero novelty and zero material growth to the stop decision. Sampling reaches `confirmed-dry` when the configured dry-round requirement is met.
- Mixed passes use the existing threshold and material-growth rules over the counted findings. Productive in-scope growth resets the streak.
- Missing or invalid deferral evidence leaves a finding subject to ordinary accounting. Fenced false starts leave real findings and citations intact.
- A saved completeness report retains the deferred finding with its existing recommendation fields. The pass recommendation compatibility fields remain empty.
- Checkpoint reuse requires a matching counting rule. Completed passes still publish checkpoints, and terminal replacement precedes deletion.

## References

- [Backlog #156](../../../../BACKLOG.md) — Read the scope and rationale for neutral deferred growth.
- [Completeness audit](../../../how-to/pipeline/audit.md#severity-aware-low-yield-convergence-backlog-125) — Read the productive-pass rule, dry confirmation, and the advisory-growth minimum.
- [Conceptual audit prompt](../../../../plan_tool/prompts/plan-audit.md) — Read the finding header, deferral marker, triage tag, and annotation format.

## Applicable guardrails

- The plan’s **Scope guardrails** place the parser change on the conceptual reply route and the behavior change in the sampler’s stop decision.
- The plan’s **Audit guardrails** require proof for both neutral deferrals and ordinary findings under the existing stop rules.
- The plan’s **Expected placement** keeps production and test edits in the declared files and uses the existing parser and fence scanner.
- The plan’s **Out of scope** section sets the boundary for policy, report, and prompt changes.

## Deferred

- Shared convergence policy and reconcile behavior — `plan_tool/convergence.py:is_blocking_impact` and its other consumers retain their existing policy. Stage blocking and exit codes stay with the existing completeness command path.
- Prompt and report schema changes — The existing reply syntax, `Recommendation`, and completeness report writer already carry the content this step needs.
