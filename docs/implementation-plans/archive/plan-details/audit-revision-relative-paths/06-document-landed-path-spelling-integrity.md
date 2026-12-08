> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Document portable saved audits and close the gate-status bug

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can read the saved-audit compatibility rules in `DATA_CONTRACT.md` and find the upgrade effects in `changelog.d/portable-saved-audits.md`. The contract explains which paths new audits record, how readers validate and compare older evidence, and which digest they display. Remove the shipped `gate-status` entry from `BUG_BACKLOG.md` after the copied-repository proof and consumer checks pass.

## Table of Contents

- [Summary](#summary) — What this step delivers.
- [Table of Contents](#table-of-contents) — Where to find the contract and verification.
- [Why](#why) — What operators need to know about saved evidence.
- [Input](#input) — The code and dependency outcomes that govern the wording.
- [Files (creates vs edits)](#files-creates-vs-edits) — The three documentation changes.
- [Implementation](#implementation) — What to document and when to close the bug.
- [Tests](#tests) — The copied-repository proof and consumer checks.
- [Acceptance criteria](#acceptance-criteria) — Evidence required for completion.
- [References](#references) — The plan and documentation conventions.
- [Applicable guardrails](#applicable-guardrails) — The boundaries on documentation and verification.

## Why

`DATA_CONTRACT.md` already describes the inputs identified by `qualified_result.audit_revision`, including the optional digests, but leaves the detail path spelling and cross-copy comparison unspecified. Operators need to know why a copied report can read as current while still displaying its original digest, and why an interrupted audit or stored advisory can behave differently after upgrade. The `gate-status` reproduction in `BUG_BACKLOG.md` supplies the scenario to verify before closing the entry.

## Input

- Read the landed code before choosing field or helper names. The landed names and behavior govern the reference wording. If the implementation differs from the plan’s **Architecture** or **Acceptance criteria**, resolve the discrepancy before closing the bug.
- Steps 1 and 2 supply portable capture and compatibility for saved results. Start with `plan_tool/review_persistence.py:AuditInputSnapshot.capture`, `normalize_audit_revision`, and `project_saved_completeness_result`, then trace `plan_tool/fingerprint.py:audit_input_detail_revision`, `audit_input_detail_fingerprint`, and `audit_input_revision`.
- Step 3 supplies reusable-report and post-authoring freshness. Step 4 supplies audit-round and saved-only questions counts. Step 5 supplies trend grouping and replay behavior.
- Use a qualified, converged run-grade audit with intact saved evidence for the copy proof. Keep repository inputs, including applicable optional inputs, identical for the positive case.

## Files (creates vs edits)

**New files**

- `changelog.d/portable-saved-audits.md` — Add a `### Fixed` fragment covering cross-copy freshness and the one-time upgrade effects.

**Existing files (edits only)**

- `DATA_CONTRACT.md` — Extend the `qualified_result.audit_revision` description and check the audit trend digest description for consistent wording.
- `BUG_BACKLOG.md` — Remove the single entry beginning “`gate-status` reports a converged audit as stale in any other copy of the repository” after verification passes.

## Implementation

The core rule is **compare compatible path spellings while preserving the recorded evidence**. Use the existing contract section and the outputs of steps 1–5. A short addition there and one release note cover the operator-facing change.

**Required contract**

- **New evidence.** In `DATA_CONTRACT.md`, describe repository-relative POSIX spelling for selected details inside the repository and absolute spelling for selected details outside it. The audit input fingerprint uses the same portable spelling for in-repository details. Check the wording against `plan_tool/review_persistence.py:AuditInputSnapshot.capture` and `_audit_input_fingerprint` and `plan_tool/fingerprint.py:audit_input_detail_revision`.
- **Integrity first.** Explain that `plan_tool/review_persistence.py:normalize_audit_revision` checks `detail_bundle_digest` against the ordered recorded entries before the comparison can use them. A mismatch leaves the revision unavailable as freshness evidence.
- **Comparison only.** Explain the same-step, whole-path-segment suffix match against the current relative selection. Include the accepted limit from the plan’s **Architecture**. The saved record carries no original repository root, so extra leading directories can still match when the remaining revision evidence agrees. That includes a new record of a file outside the repository, which cannot be told from an old record. Unmatched entries retain their recorded spelling, and each entry can match independently. Content, selection outside that limit, and other audited inputs still affect freshness.
- **Recorded digests.** Explain that readers derive a digest in memory for comparison and retain the recorded paths and digest in the saved revision. Loading and annotating preserve that evidence. Check `plan_tool/review_persistence.py:update_annotation` for the write-back path and `plan_tool/gate_status.py:build_gate_status` for the displayed digest. For trend and round counts, live selections supply path references and each report supplies its own content evidence. State that trend rows display the selected report’s recorded digests. A later selection change can leave an older pair counted separately.

Load-time conversion is the rejected placement because `update_annotation` writes the loaded evidence back. Document the comparison where it happens and use the landed comparison owner to check the wording across consumers.

**Release note and bug closure**

- Explain that unchanged eligible audits stay current across repository copies, including audits recorded with legacy absolute detail paths. Call out that interrupted sampling tied to an old absolute-path fingerprint restarts once and advisories tied to that fingerprint stop displaying; a plan whose detail files are all outside the repository is unaffected. Verify the distinction between saved revisions and fingerprints against `plan_tool/review.py:_restore_sampler_checkpoint_state` and the advisory display call in `plan_tool/cli/completeness_cmd.py:finalize_completeness_run`.
- Use the `gate-status` reproduction in `BUG_BACKLOG.md` as the release check. Once the copied-repository proof and every consumer check below pass, remove only that heading and its entry body. Review the resulting diff to confirm that both neighboring entries are intact.

## Tests

### Verification (non-code step)

The test-authoring gate applies to feature and refactor steps. Step 6 is `non-code` and uses the preceding steps’ coverage plus these checks.

1. **Copied-repository proof** — Follow the backlog reproduction in two distinct repository directories using the same qualified legacy sidecar written with paths from the first directory. In the copy, verify `view_revision_status: current`, `converged: true`, and the original saved `detail_bundle_digest` in `gate-status`. Compare sidecar bytes before and after reading. After an annotation update, compare the recorded paths and digest. Confirm a new capture in each directory yields equal revisions and fingerprints and records relative paths for in-repository details. Use `tests/cli/test_gate_status_cmd.py`, `tests/test_review_persistence.py`, and `tests/test_fingerprint.py` for the corresponding regression coverage.
2. **Freshness and integrity controls** — Verify that changed detail content, a changed selection outside the accepted suffix limit, and changed optional audit inputs still read as stale. Verify that recorded entries that disagree with the saved digest leave the revision unavailable. Use `tests/test_review_persistence.py` and `tests/test_fingerprint.py`.
3. **Saved-result consumers** — Run the copied-legacy cases in `tests/cli/test_review_cmds.py`, `tests/cli/test_data_contract_cmd.py`, `tests/test_completeness_report.py`, and `tests/cli/test_authoring_cmds.py`. Check that the saved-review walk, data-contract apply, reusable-report selection, and post-authoring guidance recognize unchanged copied evidence while retaining their existing eligibility checks. For apply, use a matching structured payload so the audit freshness check is exercised.
4. **History consumers** — Run the round-count and saved-only questions coverage for `plan_tool/completeness_report.py:audit_round_number`, `saved_audit_revision_count`, and `plan_tool/questions.py:_audit_rounds_row`. Run the trend and replay cases in `tests/test_completeness_report.py`, `tests/test_questions.py`, `tests/test_convergence_diagnosis.py`, and `tests/cli/test_completeness_cmd.py`. Check that equivalent legacy and current evidence counts once, including a bundle with an external detail, that a real content edit counts separately, and that duplicate spellings cannot fill the recurrence window. Verify the trend displays the selected evidence’s saved digests.
5. **Upgrade behavior** — Run the step 1 resume and advisory coverage. Confirm that an old fingerprint causes a sampling restart or hides the saved advisory as applicable, and that matching current fingerprints remain eligible.
6. **Documentation checks** — Run `uv run pytest tests/test_data_contract.py tests/cli/test_data_contract_cmd.py -q`. Check the new prose against the landed symbols, including the digest fields and their display callers. Inspect the fragment’s `### Fixed` heading and the final three-file diff.

## Acceptance criteria

- `DATA_CONTRACT.md` describes the landed path spelling, original-digest validation, comparison-only legacy matching and its accepted limit, and reporting of recorded digests.
- `changelog.d/portable-saved-audits.md` explains cross-copy freshness and both accepted one-time upgrade effects under `### Fixed`.
- The copied-repository proof, consumer checks, and data-contract checks pass before the backlog entry is removed.
- The `BUG_BACKLOG.md` diff removes exactly the shipped `gate-status` entry.

## References

- [Audit Revision Relative Paths — See Architecture, Testing, and Acceptance criteria for the settled comparison and proof.](../../2-audit-revision-relative-paths.md)
- [DATA_CONTRACT.md — See the qualified result and audit trend descriptions for the persisted and displayed evidence.](../../../../DATA_CONTRACT.md)
- [Changelog fragments — See Name and format for the release-note convention.](../../../../changelog.d/README.md)

## Applicable guardrails

- **Plan intent and step intent** — Use the copied-repository result as the proof for the documentation and bug closure.
- **Scope guardrails and Out of scope** — Keep the diff to the three declared files. Use isolated copies for verification and preserve the saved evidence under test.
- **Audit guardrails** — Check the plan’s **Architecture** and **Acceptance criteria** when reviewing contract claims.
- **Expected placement** — Trace capture, serialization, and comparison to their landed owners when documenting the contract.
