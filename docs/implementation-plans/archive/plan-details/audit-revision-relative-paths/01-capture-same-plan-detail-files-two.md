> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Make captured audit inputs portable across repository copies

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Two repository copies with identical audit inputs produce equal saved revisions and audit input fingerprints. `plan_tool/review_persistence.py` captures the selected file and its repository-relative identity, and `plan_tool/fingerprint.py` uses that identity when building the saved revision and compatibility detail map. Audit prompt rendering keeps the absolute selected path, and external files keep their absolute identity.

## Table of Contents

- [Summary](#summary) — What becomes portable across repository copies.
- [Table of Contents](#table-of-contents) — Where to find each part of the step.
- [Why](#why) — How the checkout location affects audit freshness today.
- [Input](#input) — The capture and saved evidence contracts this step uses.
- [Files (creates vs edits)](#files-creates-vs-edits) — The implementation and test files to edit.
- [Implementation](#implementation) — Where to choose the path spelling and how consumers use it.
- [Tests](#tests) — Coverage for portability, drift, resume, and advisory display.
- [Acceptance criteria](#acceptance-criteria) — Observable results required before completion.
- [References](#references) — The plan and saved audit contracts.
- [Applicable guardrails](#applicable-guardrails) — The plan boundaries that apply to capture and hashing.
- [Deferred](#deferred) — Legacy saved-revision comparisons owned by later steps.

## Why

`plan_tool/review_persistence.py` already captures the selected detail path, state, and bytes in `AuditInputSnapshot.capture`. Its `_audit_input_fingerprint` hashes the absolute selected path, and `plan_tool/fingerprint.py` includes that same path in the entries hashed by `audit_input_revision`. Moving identical files to another checkout therefore changes both hashes. The existing capture and artifact selection already provide the evidence needed to fix this. The remaining work is to give that evidence a path spelling that survives a move.

## Input

- `plan_tool/review_persistence.py` defines `AuditInputDetail`. Each ordered capture entry carries a step ID, pointer or canonical selection, absolute selected path, and state. Present entries also carry bytes.
- `plan_tool/fingerprint.py` defines `audit_input_revision`. Its `detail_bundle_digest` covers the ordered detail entries. The full revision also covers plan bytes and optional source seed, confirmed project context, and sibling `creates:` paths.
- `plan_tool/review.py` checks exact sampler identity and the code fingerprint in `_restore_sampler_checkpoint_state`. An equal audit input fingerprint satisfies the audit-input part of that check. Resume still depends on matching sampler settings, backend and model, and code evidence.

## Files (creates vs edits)

**New files**

- None.

**Existing files (edits only)**

- `plan_tool/review_persistence.py` — Capture a stable identity for each selected detail and use it in the framed audit input hash.
- `plan_tool/fingerprint.py` — Use the captured identity in revision entries, the bundle digest, and the compatibility detail map.
- `tests/test_review_persistence.py` — Cover capture across repository copies, saved evidence, resume, and advisory display.
- `tests/test_fingerprint.py` — Cover revision serialization, compatibility map keys, and input drift.

## Implementation

The core rule is to **give each selected detail one identity relative to the supplied repository root**, with an absolute identity for files outside it.

**Requirements**

- Reuse `plan_tool/detail_artifacts.py:resolve_detail_artifact` for pointer and canonical selection. A missing declared pointer must still identify the declared file. Resolve repository-relative inputs against the supplied root even when the process runs elsewhere.
- Keep `AuditInputDetail.selected_path` absolute for `plan_tool/review.py:_format_audit_detail_bundle`. Choose the identity from the resolved selection using path-component containment under the resolved repository root. Use the same relative POSIX spelling, or the same absolute spelling for an external file, for `present`, `missing`, and `unreadable` entries.
- Use that identity in `plan_tool/review_persistence.py:_audit_input_fingerprint` and `plan_tool/fingerprint.py:audit_input_detail_revision`. The latter supplies the ordered entries hashed by `audit_input_revision`. Preserve step ID, resolution, state, content, and optional prompt inputs as comparison evidence.
- Have `plan_tool/fingerprint.py:audit_input_detail_fingerprint` use the same identity for its keys and for the entry it hashes when content is absent. Preserve present content digests and existing duplicate-key handling. Keep the optional `repo_root` call shape used by `plan_tool/cli/completeness_phases.py` and ensure calls with and without it agree for a captured snapshot.
- Keep `plan_tool/review_persistence.py:normalize_audit_revision` validating the digest against the entries as stored. Preserve the versions, write targets, and write timing of `plan_tool/completeness_report.py:write_completeness_report` and `plan_tool/review_persistence.py:save_review`, `save_sampler_checkpoint`, and `update_annotation`.
- Verify the existing consumers using the new capture. `plan_tool/review.py:_restore_sampler_checkpoint_state` resumes on matching identity and starts fresh at pass 1 on an old absolute-path fingerprint mismatch. `plan_tool/completeness_report.py:prepare_audit_shape_advisory_display` uses `plan_tool/review_persistence.py:audit_input_fingerprint_matches_disk` and omits an advisory with that old fingerprint.

**Suggested approach**

- Calculate the identity once in `AuditInputSnapshot.capture`, alongside `selected_path` and before branching on file state. Carry both values in the immutable capture. Serializing the captured identity avoids a second path resolution during report writing, which could use the working directory or observe a different filesystem state. The existing resume and display checks can then use the new hash through their current calls.

## Tests

### Tests for this step

- `test_capture_and_saved_revision_match_across_repository_copies` — In `tests/test_review_persistence.py`, capture identical plan and detail files in two roots while running from a third directory. Exercise pointer and canonical selection, assert equal revisions and audit input fingerprints, and round-trip the revision through the existing sidecar writer. Assert each capture keeps its own absolute selected paths.
- `test_grade_aware_capture_keeps_missing_and_unreadable_details` — Extend the existing case in `tests/test_review_persistence.py` to assert stable paths and distinct states across copies. Force a read error deterministically and assert that a missing pointer stays selected even when a canonical file exists.
- `test_audit_detail_serializers_share_the_captured_path_spelling` — In `tests/test_fingerprint.py`, assert matching revision paths and compatibility keys for relative and external selections, including missing and unreadable entries. Exercise the map with and without `repo_root` from an unrelated working directory and check that present values are content digests.
- `test_audit_revision_and_fingerprint_change_when_audit_inputs_drift` — In `tests/test_fingerprint.py`, change detail bytes at the same path, change availability, or move a canonical detail to a different selected path with identical bytes. Assert that the revision and audit input fingerprint distinguish each change. Keep the existing optional-input drift cases green.
- `test_sampler_resumes_across_copies_with_the_portable_fingerprint` — In `tests/test_review_persistence.py`, move a valid pre-cap checkpoint between the copies with matching code and sampler settings. Check the restored pass count through the existing restore check, then use a fixture with a pre-upgrade absolute-path fingerprint and assert the identity mismatch that starts sampling at pass 1.
- `test_audit_shape_display_accepts_copied_inputs_and_omits_old_fingerprints` — In `tests/test_review_persistence.py`, pass a well-formed advisory from the first copy through the existing display check in the second. Assert display with the portable fingerprint and omission with an independently constructed pre-upgrade fingerprint.

All listed cases must be green before the step is done. Run the existing report, sampler, and annotation round-trip tests alongside the new cases.

## Acceptance criteria

- Identical captures in different repository folders produce equal revisions, equal audit input fingerprints, and equal compatibility detail maps, including when the working directory is elsewhere.
- Saved detail entries use repository-relative POSIX paths for all three states and absolute paths for external selections. Prompt rendering still receives each capture’s absolute selected paths and captured bytes.
- Changes to detail selection, availability, or bytes change the revision and audit input fingerprint. Existing plan and optional-input drift checks continue to pass.
- A valid copied checkpoint with matching inputs resumes at the next unrun pass. A pre-upgrade absolute-path fingerprint takes the existing fresh-start path. A copied advisory displays with a matching portable fingerprint and is omitted with the old fingerprint.
- The existing writers round-trip the new revision at the current schema versions. Existing sidecar save and annotation overwrite behavior retains its targets and timing.

## References

- [Audit Revision Relative Paths](docs/implementation-plans/2-audit-revision-relative-paths.md#architecture) — Read the settled path spelling and one-time upgrade behavior.
- [Saved audit revision contract](DATA_CONTRACT.md) — Read the `qualified_result.audit_revision` description for the inputs covered by the revision.
- [Existing revision round-trip test](tests/test_review_persistence.py) — See `test_audit_revision_round_trips_and_legacy_stays_unknown` for the save and load seam.
- [Completeness audit workflow](docs/how-to/pipeline/audit.md) — Read the sampler checkpoint flow for exact-match resume and fresh-start behavior.

## Applicable guardrails

- **The plan’s “Scope guardrails”, audit input identity** — Limit production changes to detail path spelling during capture and serialization. Preserve evidence of real input drift.
- **The plan’s “Audit guardrails”, review boundary** — Judge the new path spelling where the revision and audit input hashes consume it. Other path-bearing outputs are outside this step.
- **The plan’s “Expected placement”, ownership** — Keep capture and serialization with their current owners. Step 2 owns legacy comparison beside the existing normalizer.
- **The plan’s “Out of scope”, saved artifacts and fingerprints** — Use the existing formats and write paths. Let old sampler and advisory fingerprints follow the existing mismatch behavior.

## Deferred

- Legacy saved-revision freshness — Step 2 owns comparison-only compatibility for loaded revisions with absolute entries.
- Legacy report reuse, round counts, and trend comparisons — Steps 3–5 apply the comparison to those consumers. Step 6 owns the operator documentation and backlog closure.
