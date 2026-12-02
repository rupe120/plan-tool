> **Auto-archived**: this plan was swept on 2026-12-02 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Document sampler confirmation and reconcile backlog #156

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can tell why the conceptual completeness sampler stopped and where to find the deferred findings it retained. Use `docs/how-to/pipeline/audit.md` as the operator reference and update the convention-only wording in `CLAUDE.md` and `docs/TRACKING.md` to point to the verified behavior. Keep `BACKLOG.md` #156 marked as plan-authored while execution is pending. Close it and remove its active rollup references only after step 1 proves both the counting behavior and saved-report retention.

## Table of Contents

- [Summary](#summary) — Operator outcome and backlog disposition.
- [Table of Contents](#table-of-contents) — Section index.
- [Why](#why) — Why a dry verdict can coexist with new saved findings.
- [Input](#input) — Sampler, report, and backlog evidence.
- [Files (creates vs edits)](#files-creates-vs-edits) — Documentation and tracking edits.
- [Implementation](#implementation) — Eligibility, confirmation, and closeout.
- [Tests](#tests) — Verification checklist for this non-code step.
- [Acceptance criteria](#acceptance-criteria) — Observable documentation and tracking outcomes.
- [References](#references) — Audit, marker, and tracking contracts.
- [Applicable guardrails](#applicable-guardrails) — Scope limits for the documentation.

## Why

The audit guide describes `confirmed-dry` as a streak with zero new findings, while the scope guidance treats deferred findings as a prompt and operator convention. Once step 1 ships, a pass can add deferred findings to the saved report while contributing zero novelty to the stop decision. The guide needs to explain that distinction. `BACKLOG.md` already links #156 to its authored plan through the entry’s `Status` field. The generic `Which file does my entry go in?` heading describes filing rules and provides no evidence of shipment.

## Input

- **Step 1 output.** Read the landed `plan_tool/review.py:audit_plan_until_stable` and the conceptual parser it calls for the eligibility, duplicate, and stop rules. Use the landed names and behavior when they differ from the design notes. The canned histories verify the parser and sampler for the supplied inputs.
- **Saved result.** Follow `plan_tool/cli/completeness_phases.py:_persist_and_present_report` to `plan_tool/completeness_report.py:write_completeness_report`. Use the Markdown report and its `-completeness.json` sidecar from step 1’s integration case to verify finding visibility and confirmation.
- **Tracking state.** Read the `Status` field under `BACKLOG.md` #156 and the entry’s references in the `convergence` principle rollup and the `T2 — convergence & structural-remedy machinery (P1/P3)` priority band.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `docs/how-to/pipeline/audit.md` — Update the scope-fence bullet and `Severity-aware low-yield convergence (BACKLOG #125)` to explain counted novelty, confirmation, and saved findings.
- `CLAUDE.md` — Replace the convention-only clause in `Severity-aware conceptual-audit stopping rule (BACKLOG #125)` with a short reference to the verified sampler rule.
- `docs/TRACKING.md` — Update the numbered completeness-audit guidance under `Scope contract and anti-creep`.
- `BACKLOG.md` — Keep the linked plan-authored status during execution. After verification, remove #156 and its active rollup references.

## Implementation

**Document the behavior in the audit guide.**

- Explain that only eligible, newly encountered conceptual findings are excluded from novelty. Eligibility requires explicit `LOW` or `INFO`, a valid leading topic anchor, and the exact `[out-of-scope-deferred]` marker at the end of the original finding prose. Use `plan_tool/prompts/plan-audit.md` and the landed parser to describe how trailing metadata is treated. Ordinary new findings, including findings with ineligible markers, follow the existing rules. A later duplicate cannot change the retained occurrence’s eligibility.
- Describe `confirmed-dry` as a completed dry streak with zero **counted** novelty. A deferred-only pass advances the configured dry streak without invoking the advisory-growth minimum. Describe `confirmed-low-yield` as a completed non-productive streak with counted advisory growth that qualifies under the existing threshold and materiality rules. That route requires at least two consecutive non-productive passes, or more if `--audit-dry-rounds` requires it. Preserve the guide’s distinction between confirmed results, below-threshold growth, budget-limited stops, and an unconfirmed single pass.
- Tell operators where to look for both outputs. Findings remain in the conceptual groups of the saved Markdown report and the structured recommendations in its JSON sidecar. Use `coverage.confirmation_kind` for the JSON command verdict and the existing Markdown coverage summary for the human-readable result. Explain that a dry verdict can accompany a report containing deferred findings.

**Update policy references and close the backlog entry conditionally.**

- Keep the full counting explanation in `docs/how-to/pipeline/audit.md`. Use short pointers in `CLAUDE.md` and `docs/TRACKING.md` to avoid maintaining a second eligibility description. Keep the tracking guidance for routing deferred work, and carry the architect-tier review required by `CLAUDE.md` through the normal pull-request flow.
- Preserve the existing linked plan-authored status while execution or verification is pending. Remove #156 and its two active `BACKLOG.md` rollup mentions only after the sampler behavior and report-retention checks pass. Search by both `#156` and the marker wording so the cleanup catches rollup text that describes the same pending work. Keep surrounding entries readable and preserve unrelated marker references.
- If step 1 cannot match the marker safely within the conceptual sampler boundary, keep #156 open. Describe only the behavior that ships.

## Tests

### Verification (non-code step)

This step edits documentation and tracking only. The `enforce_step_tests` gate applies to `feature` and `refactor` steps. Use the following checks for this `non-code` step.

1. **Sampler eligibility and confirmation** — Run the affected cases in `tests/test_review.py` for deferred-only growth, mixed growth at the threshold, productive in-scope growth, invalid markers, and duplicate IDs. Compare the guide’s low-yield floor and unconfirmed cases with the existing sampler tests.
2. **Saved-report retention** — Run step 1’s saved-report case in `tests/test_review.py`. Verify dry confirmation and the deferred finding’s identity and content across the Markdown report and JSON sidecar.
3. **Documentation accuracy** — Check the guide against the landed sampler and report output. Resolve links and verify that `CLAUDE.md` and `docs/TRACKING.md` describe the same sampler boundary.
4. **Backlog disposition** — Verify the linked plan-authored entry remains while checks are pending or safe matching is unresolved. For verified shipment, confirm the entry and both rollup references are gone and run `tests/test_backlog_ids.py` and `tests/test_backlog_readability.py`.

## Acceptance criteria

- `docs/how-to/pipeline/audit.md` states which findings are excluded from novelty, what earns each confirmation result, and where operators can find the retained deferred findings.
- `CLAUDE.md` and `docs/TRACKING.md` describe the verified sampler behavior and direct readers to the audit guide for the counting rules.
- `BACKLOG.md` #156 remains linked as plan-authored while execution is pending and stays open if safe marker matching cannot ship within the sampler boundary.
- After the behavior and report-retention checks pass, `BACKLOG.md` contains neither the #156 entry nor its active mentions in the convergence rollup and T2 priority band.

## References

- [Audit workflow](../../../../docs/how-to/pipeline/audit.md) — Read the existing threshold, dry-streak, and coverage rules.
- [Conceptual audit prompt](../../../../plan_tool/prompts/plan-audit.md) — Check the finding and marker format.
- [Scope contract and anti-creep](../../../../docs/TRACKING.md#scope-contract-and-anti-creep) — Read the rules for routing deferred work.
- [Backlog](../../../../BACKLOG.md) — Find #156, its linked status, and its active rollup references while the work remains open.

## Applicable guardrails

- **The plan’s “Scope guardrails” and “Expected placement”** — Describe the conceptual sampler contract established by step 1. This step’s edits belong in the operator and tracking documents.
- **The plan’s “Audit guardrails”** — Ground the guide in verified stop decisions and saved output, including ordinary findings in mixed passes.
- **The plan’s “Out of scope”** — Keep claims about the marker limited to conceptual novelty accounting. Refer readers to the existing contracts for other audit decisions.
