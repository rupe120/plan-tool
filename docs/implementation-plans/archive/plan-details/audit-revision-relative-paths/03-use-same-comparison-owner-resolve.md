> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Share revision matching across reuse and authoring guidance

<!-- plan-tool:detail-format-version: 1 -->

## Summary

With unchanged audit inputs, a copied legacy completeness result is fresh for report reuse and supports the same post-authoring guidance as a current-format result. Update `plan_tool/completeness_report.py` and `plan_tool/cli/authoring.py` to use step 2’s comparison owner with the evidence each route already has. Each caller keeps its eligibility rules, failure verdicts, and existing file operations. The comparison runs in memory and writes nothing.

## Table of Contents

- [Summary](#summary) — What both routes recognize after a repository copy.
- [Table of Contents](#table-of-contents) — Where to find the route and test requirements.
- [Why](#why) — How direct equality makes the routes disagree.
- [Input](#input) — The saved evidence and current capture each route uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two call sites and their test files.
- [Implementation](#implementation) — The shared decision and each route’s verdicts.
- [Tests](#tests) — Copied evidence, real edits, and failure cases.
- [Acceptance criteria](#acceptance-criteria) — Observable behavior required to finish.
- [References](#references) — The plan and saved-result contracts.
- [Applicable guardrails](#applicable-guardrails) — The boundaries on comparison and persistence.
- [Deferred](#deferred) — Related comparisons owned by other steps.

## Why

`plan_tool/completeness_report.py:resolve_reusable_audit` already resolves eligible reports and captures current inputs, and `plan_tool/cli/authoring.py:_tail_result_freshness` already normalizes the final result and captures the authored bundle. Both use direct revision equality. A copied legacy result can therefore look stale in reuse and moved in authoring guidance even when step 2’s saved-result reader recognizes the same inputs as current. The remaining change is to share the revision comparison at those two existing sites.

## Input

- Step 1 supplies portable current revisions through `plan_tool/review_persistence.py:AuditInputSnapshot.capture`. Reuse can receive that capture through `audit_input_snapshot`. Authoring captures once after it has usable run-grade revision evidence.
- Step 2 supplies comparison against validated legacy evidence. Use the landed interface in `plan_tool/review_persistence.py`, as used by `project_saved_completeness_result`.
- Reuse reads the audit revision and its rejection flag from the `SavedReview` object that `plan_tool/review_persistence.py:load_review` returns. Authoring reads the revision, headline, coverage, and revision status from `normalize_qualified_result` in the same module.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/completeness_report.py` — Use the shared comparator inside `resolve_reusable_audit`.
- `plan_tool/cli/authoring.py` — Use the shared comparator inside `_tail_result_freshness`.
- `tests/test_completeness_report.py` — Cover resolver verdicts and preservation of the saved evidence.
- `tests/cli/test_authoring_cmds.py` — Cover guidance from a copied legacy tail result and the fallback cases.

## Implementation

The foundational rule is **compare validated saved and current audit revisions through the same owner**. A direct call at each equality check is sufficient. A caller-local conversion would duplicate the path rule, and changing load-time normalization would expose converted evidence to existing writers.

**Report reuse**

- In `plan_tool/completeness_report.py:resolve_reusable_audit`, use the supplied `audit_input_snapshot` when present and keep the existing capture fallback. Use the comparison to set `audit_revision_match`, `plan_match`, and `fresh`. Keep the code fingerprint and its drift fields independent of that decision.
- Keep `is_reusable_audit_sidecar`, review ID pinning, and candidate selection in charge of eligibility. An eligible payload with a rejected revision still returns `None`. An eligible report with missing revision evidence, incompatible grade, or unavailable capture still yields a nonfresh verdict. A valid mismatch also yields a nonfresh verdict.

**Post-authoring guidance**

- In `plan_tool/cli/authoring.py:_tail_result_freshness`, pass the normalized tail revision and the existing current capture to the shared owner. Keep missing or malformed evidence, a non-run saved grade, and capture failure `unproven`. A valid revision mismatch remains `moved` and must be identified before checking the tail’s qualification.
- A match must still pass the existing headline, confirmed coverage, and current revision-status checks to return `current`. Let `_authoring_guidance` use the verdict as it does today, including fresh-audit fallback and the conditions for a stage row.

**Persistence**

- Keep comparison values in memory and preserve the saved paths and digest in the evidence passed to callers. Preserve the existing completeness Markdown, sidecar, and sibling data-contract payload writes at `plan_tool/completeness_report.py:write_completeness_report`. Keep the audit-only reuse write rule at `plan_tool/cli/completeness_cmd.py:skip_sidecar_write` and the existing iterative report path.
- Leave the authoring path’s stale plan-file deletion and note overwrite with their existing triggers. This step changes the freshness decision used for guidance, with no file operation in the comparison.

## Tests

### Tests for this step

In `tests/test_completeness_report.py`, extend the tests around `test_resolve_reusable_audit_stale_by_plan` and `test_resolve_reusable_audit_legacy_sidecar_is_stale`.

- `test_resolve_reusable_audit_matches_copied_legacy_revision_without_writing` — A valid old-form sidecar loaded from the second repository sets all three revision-match fields, uses the supplied capture without recapturing, and preserves report bytes and saved revision spelling.
- `test_resolve_reusable_audit_detects_a_real_detail_edit_after_copy` — Editing a selected detail in the second repository makes the same sidecar nonfresh without recording code drift for that edit.
- `test_resolve_reusable_audit_preserves_unusable_evidence_verdicts` — A rejected digest yields `None` even with an older eligible candidate, while missing evidence, incompatible grade, or unavailable capture yields a nonfresh result for the eligible report.

In `tests/cli/test_authoring_cmds.py`, extend `TestDetailTailAuditFollowUp`.

- `test_copied_legacy_tail_keeps_current_qualified_guidance` — A valid qualified legacy result keeps its disposition guidance in the second repository, uses one capture, and leaves the evidence unchanged.
- `test_copied_legacy_tail_with_a_real_detail_edit_routes_as_moved` — Editing the copied detail produces `moved`, routes to a fresh audit, and suppresses the stage row.
- `test_copied_legacy_tail_without_usable_qualification_stays_unproven` — A bad saved digest, missing revision, non-run grade, failed capture, or matching but unqualified result produces `unproven` and fresh-audit guidance.

Build old-form evidence with the original absolute path and a digest valid for that spelling. Exercise the real loader or tail normalizer and the real comparator. Every case above and the existing affected route tests must be green before the step is done.

## Acceptance criteria

- An intact legacy result for unchanged copied inputs sets `fresh`, `plan_match`, and `audit_revision_match` in reuse and retains qualified guidance in authoring.
- A real edit to a selected detail in the copy makes reuse nonfresh and the tail `moved`. Invalid or unavailable evidence follows the existing failure verdicts for each route.
- Reuse honors the caller’s current capture. The authoring check takes at most one capture and still requires qualification after a revision match.
- Both comparison sites call step 2’s owner. Comparing leaves saved evidence intact, and report writes, reuse write rules, stale plan-file deletion, and note overwrite keep their existing triggers.

## References

- [Audit Revision Relative Paths](../../2-audit-revision-relative-paths.md#architecture) — Read the settled legacy path equivalence and the limits on conversion.
- [Saved audit data contract](../../../../DATA_CONTRACT.md) — Read `qualified_result.audit_revision` for the evidence stored with a result.
- [Authoring follow-up after a tail audit](../../../how-to/pipeline/audit.md#authoring-follow-up-after-a-tail-audit) — Read how current, moved, and unproven evidence affect guidance.

## Applicable guardrails

- **Plan intent and step intent** — Use parity with gate status for the revision decision in reuse and authoring guidance while preserving each route’s own criteria.
- **Scope guardrails** — Apply the plan’s `Architecture` equivalence rule only at the two comparison sites. All other audited inputs still participate in the freshness decision.
- **Audit guardrails** — Verify the revision and route outcomes named by the plan’s `Architecture` and `Acceptance criteria`.
- **Expected placement** — Use step 2’s comparison owner beside revision normalization. Capture and serialization stay with their existing owners.
- **Out of scope** — The plan’s format and migration boundaries apply to both call sites. Their inputs remain the existing revision evidence and current captures.

## Deferred

- Saved-result projection for gate status, direct saved-review walks, and data-contract apply — Step 2 owns `plan_tool/review_persistence.py:project_saved_completeness_result`.
- Historical revision grouping — The history step owns `plan_tool/completeness_report.py:_audit_round_key` and `plan_tool/convergence_diagnosis.py:_audit_trend_revision`.
- Audit input fingerprint consumers — Step 1 owns the capture behavior used for resume and advisory freshness. Those consumers compare fingerprints through their existing paths.
