> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Keep copied legacy audits current in saved-result readers

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A qualified completeness audit saved with absolute detail paths reads as current and converged in a second repository folder when the audited inputs are unchanged. `plan_tool/review_persistence.py` compares a temporary revision that uses the current path spelling for matching legacy entries. Gate status still displays the saved digest, and the direct saved-review walk and data-contract apply use the same freshness decision through their existing calls.

## Table of Contents

- [Summary](#summary) — What readers report for a copied audit.
- [Table of Contents](#table-of-contents) — Where to find the requirements and tests.
- [Why](#why) — How a folder move makes valid evidence look stale.
- [Input](#input) — Which parts of the saved and current revisions the comparison uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files to edit.
- [Implementation](#implementation) — When a legacy path can change spelling for comparison.
- [Tests](#tests) — How to prove portability, drift detection, and preservation of saved evidence.
- [Acceptance criteria](#acceptance-criteria) — What must be observable before the step is done.
- [References](#references) — The plan decision and saved-result contract.
- [Applicable guardrails](#applicable-guardrails) — The plan boundaries that apply to this step.
- [Deferred](#deferred) — The other comparison routes and their owning steps.

## Why

`plan_tool/review_persistence.py:project_saved_completeness_result` compares the current capture with the saved revision by full equality. Step 1 makes new captures portable, but an intact saved revision can still contain absolute detail paths and a bundle digest that includes those paths. That difference alone makes unchanged inputs look stale. `normalize_audit_revision` already validates the saved revision and retains its path spelling. The missing behavior is a comparison that recognizes the same selected detail across repository folders.

## Input

- Step 1 supplies the current repository-relative detail identities through `plan_tool/review_persistence.py:AuditInputSnapshot.capture`. External details retain absolute identities.
- `plan_tool/review_persistence.py:normalize_audit_revision` verifies the saved `detail_bundle_digest` against the ordered `details` entries. Each entry supplies `step_id`, `resolution`, `path`, `state`, and `digest`.
- The saved revision has no field identifying the original repository root. The plan’s **Architecture** section defines the accepted suffix match, including its limit when extra directories precede the matching relative path.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/review_persistence.py` — Add the comparison-only conversion beside `normalize_audit_revision` and use it in `project_saved_completeness_result`.
- `tests/test_review_persistence.py` — Cover path matching, freshness, digest rejection, and preservation through annotation overwrite.
- `tests/cli/test_gate_status_cmd.py` — Check the verdict, saved digest, and read-only behavior for a copied sidecar.
- `tests/cli/test_review_cmds.py` — Exercise direct saved-review eligibility with copied legacy evidence.
- `tests/cli/test_data_contract_cmd.py` — Exercise data-contract apply with copied legacy evidence and its sibling payload.

## Implementation

The core rule is **match each saved absolute detail path against the same step’s current repository-relative path before comparing full revisions**.

**Requirements**

- **Validate the saved evidence first.** Keep `plan_tool/review_persistence.py:normalize_audit_revision` responsible for checking the original digest. A failed check must retain the existing unavailable verdict. Putting conversion in the load-time normalizer would change the evidence that `plan_tool/review_persistence.py:update_annotation` writes back.
- **Match whole path segments for the same step.** A saved absolute path may take the current relative spelling only when its trailing components match that step’s complete relative path. An entry with no matching step, a partial component match, or an absolute current identity keeps its saved spelling. Evaluate each entry independently so an external or unmatched entry does not stop another entry from converting.
- **Keep full revision equality.** Recompute the comparison bundle digest from the resulting ordered entries using the digest convention in `plan_tool/fingerprint.py:audit_input_revision`. The temporary revision must carry forward all other validated saved values, including step IDs, resolution, state, content digests, plan digest, and optional input digests. The current capture supplies the path spellings only.
- **Use the existing saved-result view.** Route comparison through `plan_tool/review_persistence.py:project_saved_completeness_result` and return the original qualified result with the computed freshness status. `plan_tool/gate_status.py:build_gate_status` reads that status and displays the digest from the saved result. `plan_tool/cli/review_cmd.py:_direct_walk_ineligibility` and `plan_tool/cli/data_contract_cmd.py:cmd_data_contract_apply` already use the view, as does automatic selection in `plan_tool/cli/data_contract_cmd.py:_newest_saved_completeness_with_contract_payload`.
- **Keep reads write-free.** Conversion must leave the loaded revision and files intact. A command that already records an annotation may still do so through `plan_tool/review_persistence.py:update_annotation`, preserving the saved revision’s paths and digest.

**Suggested approach**

- Build a lookup of eligible current relative paths by step ID and walk the validated saved entries in their original order. A component comparison and an in-memory revision are enough. The three readers already share the projection, so their production call sites need no changes.

## Tests

Save the fixture in the first temporary repository with absolute detail paths and a valid digest over exactly those entries. Construct the legacy entries independently of the new comparison code so the fixture still represents old evidence after step 1 lands. Copy the unchanged inputs and sidecar to a second repository at the same repository-relative locations. Place the CLI cases in classes marked `pytest.mark.integration` and keep the backend-spawn guard active.

### Tests for this step

- `tests/test_review_persistence.py:test_legacy_path_conversion_matches_whole_segments_for_the_same_step` — Accepts extra leading directories before a full component match and rejects a partial component match or a match belonging to another step.
- `tests/test_review_persistence.py:test_external_and_unmatched_entries_keep_their_saved_paths` — Converts a matching internal entry in a mixed bundle and requires exact identity for entries whose current selection is outside the repository, even when two absolute paths share a suffix.
- `tests/test_review_persistence.py:test_outside_record_matches_an_inside_selection_as_the_accepted_limit` — Capture through a symlinked detail whose target is outside the repository, with a path ending in the step's repository-relative path. Retarget the unchanged plan's selection to an inside file with the same bytes and require the saved result to read as current. This pins the owner-accepted limit (2026-12-08), so tightening it is a deliberate change.
- `tests/test_review_persistence.py:test_legacy_path_conversion_preserves_freshness_checks_for_other_fields` — Reports stale for detail content, state, selection path or resolution changes and for a changed plan or optional input digest.
- `tests/test_review_persistence.py:test_bad_saved_bundle_digest_is_unavailable_before_legacy_conversion` — Rejects tampered absolute entries even when converting them would produce the current paths.
- `tests/test_review_persistence.py:test_legacy_revision_survives_projection_and_annotation_overwrite` — Compares read-only bytes before and after projection, then records an annotation and verifies that the saved absolute paths and original digest survive the overwrite.
- `tests/cli/test_gate_status_cmd.py:test_copied_legacy_audit_is_current_and_converged_with_saved_digest` — Runs `gate-status --json` in the second repository and checks `view_revision_status`, `converged`, the original absolute-path `detail_bundle_digest`, and unchanged files.
- `tests/cli/test_review_cmds.py:test_direct_walk_accepts_copied_legacy_qualified_audit` — Runs `review-walk` for the copied final sidecar and reaches its saved finding through the existing walk, with any annotation preserving the saved revision.
- `tests/cli/test_data_contract_cmd.py:test_data_contract_apply_accepts_copied_legacy_qualified_audit` — Uses copied final evidence and a valid sibling payload through `data-contract-apply`, covering automatic selection and explicit `--id` while keeping the existing payload freshness checks.

Every test listed for this step must be green before the step is done.

## Acceptance criteria

- `gate-status --json` in the second repository reports `view_revision_status: "current"` and `converged: true` for the copied clean, confirmed audit. It reports the original saved `detail_bundle_digest`, leaves files byte-identical, and makes no backend call.
- The direct saved-review walk and data-contract apply accept copied, otherwise eligible evidence through their existing command paths.
- A nonmatching selection or a change to any other compared audit input still yields stale evidence. An invalid saved bundle digest still makes the evidence unavailable.
- An existing annotation overwrite preserves the saved revision paths and digest.

## References

- [Audit Revision Relative Paths — See Architecture for the accepted path match and its limits.](../../2-audit-revision-relative-paths.md#architecture)
- [Qualified audit result — See the accepted sidecar fields and their meanings.](../../../../DATA_CONTRACT.md#qualified-audit-result-qualified_result)

## Applicable guardrails

- **Plan intent and step intent** — Apply portability to the saved-result readers while keeping their existing qualification requirements.
- **Scope guardrails and Architecture** — Limit the compatibility change to the detail path spellings used for comparison. Preserve the saved evidence and the existing drift checks.
- **Audit guardrails** — Verify the named readers and displayed digest against the plan’s acceptance criteria.
- **Expected placement** — Keep the comparison owner beside revision validation in `plan_tool/review_persistence.py` and use the existing capture and digest conventions.
- **Out of scope** — Keep the existing persisted formats and leave compatibility for other stored hashes and path-bearing outputs outside this step.

## Deferred

- Report reuse in `plan_tool/completeness_report.py:resolve_reusable_audit` and post-authoring guidance in `plan_tool/cli/authoring.py:_tail_result_freshness` — Step 3 adopts the comparison for these direct freshness checks.
- Saved round counting in `plan_tool/completeness_report.py:_audit_round_key`, including the questions route in `plan_tool/questions.py` — Step 4 adopts the conversion for revision keys.
- Trend grouping in `plan_tool/convergence_diagnosis.py:_audit_trend_revision` — Step 5 adopts the conversion for trend and recurring-finding evidence.
