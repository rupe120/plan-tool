> **Auto-archived**: this plan was swept on 2026-12-08 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Audit Revision Relative Paths
intent: A saved completeness audit with unchanged inputs (plan, detail files and the
  other files it read) reads as current in any copy of the repository, whether it
  was saved before or after this change.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/archive/audit-revision-relative-paths.replaced.md
steps:
- id: 1
  intent: Make new audit evidence portable while preserving the exact files the audit
    reads.
  files:
  - plan_tool/review_persistence.py
  - plan_tool/fingerprint.py
  - tests/test_review_persistence.py
  - tests/test_fingerprint.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/audit-revision-relative-paths/01-capture-same-plan-detail-files-two.md
  status: done
  description: Capture the same plan and detail files in two repository folders and
    require equal saved revisions and audit input fingerprints. Keep the absolute
    selected path that audit prompt rendering already uses for file access, and use
    one root-relative POSIX spelling for the revision entries and both audit input
    hashes. Resolve against the supplied repository root regardless of the working
    directory. Keep external paths absolute and apply the same spelling to present,
    missing, and unreadable entries. Keep the existing report and checkpoint writers
    and schema versions. Add unit coverage for both copies, external files, non-present
    files, and real input drift. Verify that the existing resume and audit-shape checks
    accept new fingerprints across copies, while a pre-upgrade absolute-path fingerprint
    causes the accepted one-time sampling restart or advisory omission. The existing
    sidecar save and annotation overwrite operations retain their current targets
    and timing. This needs no new package, configuration, or migration command.
- id: 2
  intent: Keep an unchanged legacy audit current wherever readers use the saved-result
    view.
  files:
  - plan_tool/review_persistence.py
  - tests/test_review_persistence.py
  - tests/cli/test_gate_status_cmd.py
  - tests/cli/test_review_cmds.py
  - tests/cli/test_data_contract_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Provides the current repository-relative revision used to match each legacy
      entry.
  detail: docs/implementation-plans/plan-details/audit-revision-relative-paths/02-save-qualified-audit-old-absolute-paths.md
  status: done
  description: Save a qualified audit with the old absolute paths in the first folder,
    copy it with the unchanged inputs, and require gate-status to report it current
    and converged in the second folder without a backend call. Put the comparison-only
    conversion beside normalize_audit_revision in review_persistence.py. The existing
    load-time normalizer verifies the original digest and preserves the paths used
    by update_annotation, so it cannot double as the converter. After integrity validation,
    convert an old absolute entry only when its path ends on a segment boundary with
    the same step's current repository-relative detail path. Recompute the comparison
    digest and keep every other revision field subject to the existing freshness comparison.
    Route the saved-result projection through this owner so gate-status, the direct
    saved-review walk, and data-contract apply inherit the fix through their existing
    calls. Unit-test suffix boundaries, external paths, content and selection changes,
    and digest rejection. Use class-level integration coverage for the copied sidecar
    through the existing command paths. Keep reads write-free and keep the existing
    annotation overwrite limited to its current behavior, including preservation of
    the saved revision paths and digest. Verify gate-status still reports the saved
    digest.
- id: 3
  intent: Let report reuse and post-authoring guidance recognize the same current
    audit as gate-status.
  files:
  - plan_tool/completeness_report.py
  - plan_tool/cli/authoring.py
  - tests/test_completeness_report.py
  - tests/cli/test_authoring_cmds.py
  complexity: low
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Provides the validated comparison shared by both routes.
  detail: docs/implementation-plans/plan-details/audit-revision-relative-paths/03-use-same-comparison-owner-resolve.md
  status: done
  description: Use the same comparison owner in resolve_reusable_audit and the post-authoring
    freshness check. These routes already have a current capture or a normalized tail
    result and compare revisions directly, so reuse those inputs and keep each route's
    existing eligibility and failure verdicts. Test a copied legacy result through
    both routes, including a genuine edit and invalid or unavailable evidence. Preserve
    the existing completeness Markdown, sidecar, and data-contract payload writes,
    the authoring path's stale plan-file deletion and note overwrite, and the existing
    reuse write rules. The new comparison itself writes nothing.
- id: 4
  intent: Keep the audit round count tied to changes in the audited files.
  files:
  - plan_tool/completeness_report.py
  - tests/test_completeness_report.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Provides the comparison-only conversion for legacy revision keys.
  detail: docs/implementation-plans/plan-details/audit-revision-relative-paths/04-use-shared-path-conversion-audit-round.md
  status: done
  description: Use the shared path conversion in _audit_round_key so a legacy report
    and a new report of unchanged plan and detail files count as one revision. Use
    the caller's current capture when available. The saved-only questions path supplies
    a plan path and repository root but no capture, so obtain the live step paths
    only when needed for legacy keys and convert each entry on its own, so an unmatched
    entry keeps its saved spelling without blocking the others, and retain the saved
    identity when no live reference is available. Keep the existing plan-and-detail
    key, final-role filter, and read-only behavior. Cover both round counts with mixed-format
    reports, a genuine detail edit, and unavailable live input. Existing report and
    payload writes retain their targets and timing.
- id: 5
  intent: Keep duplicate copies of one audit from inflating the trend or recurring-finding
    history.
  files:
  - plan_tool/convergence_diagnosis.py
  - plan_tool/cli/completeness_cmd.py
  - tests/test_convergence_diagnosis.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  depends_on:
  - 2
  depends_on_notes:
    2: Provides the comparison-only conversion while retaining the original evidence
      for display.
  detail: docs/implementation-plans/plan-details/audit-revision-relative-paths/05-use-shared-conversion-when-audit-trend.md
  status: done
  description: Use the shared conversion when audit trend groups revisions and checks
    for recurring findings. Pass the live capture's revision from the existing completeness
    command when available, because the trend's current evidence can itself be a replayed
    legacy sidecar. Use the converted identity for grouping and keep saved digests
    for displayed labels. Preserve stage, qualification, replay order, and report
    write behavior, including reuse that skips the sidecar write. Convert each entry
    on its own, keep unmatched historical paths distinct, and preserve the existing
    outcome when no live reference is available. Test that old-form and new-form evidence
    for unchanged files occupy one revision, a real content edit remains distinct,
    and the duplicate cannot inflate the recurring-finding window. Add class-marked
    integration coverage for the replay wiring.
- id: 6
  intent: Give operators the audit compatibility contract and close the shipped backlog
    item.
  files:
  - DATA_CONTRACT.md
  - BUG_BACKLOG.md
  creates:
  - changelog.d/portable-saved-audits.md
  complexity: low
  change_type: non-code
  depends_on:
  - 3
  - 4
  - 5
  detail: docs/implementation-plans/plan-details/audit-revision-relative-paths/06-document-landed-path-spelling-integrity.md
  status: done
  description: Document the landed path spelling, integrity check, comparison-only
    compatibility, and saved-digest reporting in DATA_CONTRACT.md. Add a Fixed changelog
    fragment that explains cross-copy freshness and the accepted one-time resume and
    advisory effects. Remove only the shipped gate-status entry from BUG_BACKLOG.md
    after the copied-repository proof and all listed consumer checks pass. Verify
    the contract against the landed code and run the data-contract checks.
---
# Audit Revision Relative Paths

## Overview

The saved audit revision (the record of what an audit looked at, compared later to decide whether the result is current) will store each detail file's repository-relative path. The audit input fingerprint, a separate hash of the same inputs, will use the same relative paths. Revisions already saved with absolute paths are converted in memory when compared.

## Problem statement

`AuditInputSnapshot.capture` records each selected detail file as an absolute path, and `audit_input_detail_revision` copies that path into the saved revision and into `detail_bundle_digest`. The whole revision is compared for equality. Identical files in a second clone, a moved folder, or by the same mechanism a worktree or CI therefore read as stale, and `gate-status` reports `converged: false`. Committed reports also publish the local folder layout of whoever ran the audit.

## Architecture

Settled by the owner on 2026-12-08; do not re-open.

- A new revision records a repository-relative POSIX path. A detail file outside the repository keeps its absolute path.
- An old absolute path is converted in memory when compared. It counts as the same file only when it ends, on a path-segment boundary, with that step's current repository-relative detail path. This works whichever folder recorded it.
- Accepted limit (owner, 2026-12-08): a saved record does not say which folder recorded it, and a new record of a file outside the repository is also absolute, so it cannot be told from an old record. Any saved absolute path with extra folders ahead of the step's current relative path therefore matches when the content digests are equal, for old records and for new records of outside files. No new revision version is added to separate them.
- Conversion follows the existing integrity check of the saved entries against their saved digest, so a revision that fails that check today still fails it. The digest used for comparison is then computed from the converted entries.
- Step, resolution, state and content digests must still match. Conversion changes path spelling only, so a difference in any other audit input (source seed, confirmed project context, sibling `creates:` paths) still reads as stale.
- Each detail entry converts on its own. An entry cannot be matched when its step has no current selection, the current selection is outside the repository, or the suffix differs. Such an entry keeps its saved spelling and does not stop the others converting.
- The live plan supplies only the relative paths used for conversion. Freshness then compares the converted saved record with the live inputs. History (round count and trend) compares each report's own record with other reports', never with live content.
- Saved report files are not rewritten and no migration command is added. A loaded record keeps its saved paths and digest: `update_annotation` writes the loaded record back to its file, so converting on load would rewrite old reports. Conversion applies only to the values being compared.
- Output that reports a saved digest, such as `gate-status`, keeps reporting the saved value.
- One owner converts; every comparison uses it.

No new hash takes an absolute path for a detail file inside the repository. The audit input fingerprint, used for mid-run drift detection, interrupted-audit resume and the audit-shape advisory, hashes the relative path. A fingerprint is a one-way hash and cannot be converted, so on upgrade an audit interrupted before it restarts its sampling and an advisory saved before it is no longer shown. Both costs are accepted once; no second, old-form fingerprint is computed. A plan whose detail files are all outside the repository hashes the same paths as before, so neither effect applies to it.

## Scope guardrails

Change only how detail paths are recorded in, and read from, the saved audit revision, and how the audit input fingerprint spells them. Preserve the staleness result for any real content change, and for any selection change outside the accepted old-path limit in Architecture. Do not rewrite saved reports.

## Audit guardrails

Judge the commitments in Architecture and Acceptance criteria. Other path-bearing outputs are outside the audit.

## Expected placement

Conversion lives beside the existing revision normalization in `plan_tool/review_persistence.py`, as a separate comparison step rather than inside load-time normalization; capture and serialization stay in their current modules.

## References

- `BUG_BACKLOG.md`: "`gate-status` reports a converged audit as stale in any other copy of the repository…" (filed by pull request #368). The shipping plan removes this entry.
- `plan_tool/review_persistence.py`: `AuditInputSnapshot.capture`, `normalize_audit_revision`, `project_saved_completeness_result`, `_audit_input_fingerprint`.
- `plan_tool/fingerprint.py`: `audit_input_detail_revision`, `audit_input_detail_fingerprint`, `audit_input_revision`.
- `plan_tool/completeness_report.py`: the report-reuse comparison against `saved.audit_revision`.
- `plan_tool/cli/authoring.py`: the freshness check comparing `AuditInputSnapshot.capture(...).revision`.
- `plan_tool/convergence_diagnosis.py`: `_audit_trend_revision`.
- `plan_tool/completeness_report.py`: `_audit_round_key` (round count, also read by `plan_tool/questions.py`).
- `plan_tool/gate_status.py`, `plan_tool/cli/review_cmd.py`, `plan_tool/cli/data_contract_cmd.py`: callers of `project_saved_completeness_result`.
- `plan_tool/review_persistence.py`: `update_annotation`.
- `DATA_CONTRACT.md`: the `qualified_result.audit_revision` description.
- `tests/test_review_persistence.py`: `test_audit_revision_round_trips_and_legacy_stays_unknown`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Rewriting committed reports or git history.
- Accepting a fingerprint saved in the old absolute-path form.
- Converting old records saved on Windows, whose paths use `\` (owner, 2026-12-08). POSIX is the supported runtime; such a record stays stale, as it does today.
- A new audit-revision or sidecar version, unless the detail stage shows the converted form cannot be read without one.
- Absolute paths in any other saved field or output.

## Risks

- A suffix match could pair a saved path with the wrong file. The match uses the step's own current relative path, and content digests must also match.
- A relative path resolved against the process working directory would give wrong keys. `audit_input_detail_fingerprint` resolves the revision's paths today, so it must resolve them against the repository root.
- An older `plan-tool` reading a new report compares it as stale. This is accepted.

## Testing

Capture one fixture in two directories and expect equal revisions and fingerprints. Save a revision in the old absolute form under one directory and read it from another: unchanged files read as current, and a changed detail file, a changed step selection a changed optional audit input and a saved entry list that disagrees with its digest do not. A bundle with one detail inside the repository and one outside counts once in the round count and the trend. After a content edit at the same path, the earlier old-form and new-form pair still counts once and the edited revision counts separately.

## Acceptance criteria

- The same files captured in two directories give equal revisions and equal fingerprints.
- A report saved in the old form reads as current from any copy with unchanged audit inputs, in `gate-status`, the saved-review walk, `data-contract apply`, report reuse and the post-authoring check.
- The audit trend and the round count treat an old-form and a new-form audit of unchanged files as one revision while the plan still selects those detail files. After a step selects a different file, an older pair may count twice (accepted by the owner, 2026-12-08).
- A new report contains no absolute path for a detail file inside the repository.
- Changed content still reads as stale.
- Neither reading nor annotating an old report changes its saved paths or digest.

## Deferred

None.
