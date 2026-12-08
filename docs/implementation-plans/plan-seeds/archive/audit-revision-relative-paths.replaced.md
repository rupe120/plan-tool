> **Replaced**: this file has been superseded by `docs/implementation-plans/2-audit-revision-relative-paths.md`.
> Preserved here for history; do not edit.

# Saved audits stay current across copies of a repository

## Outcome

A saved completeness audit with unchanged inputs (plan, detail files and the other files it read) reads as current in any copy of the repository, whether it was saved before or after this change.

## Overview

The saved audit revision (the record of what an audit looked at, compared later to decide whether the result is current) will store each detail file's repository-relative path. The audit input fingerprint, a separate hash of the same inputs, will use the same relative paths. Revisions already saved with absolute paths are converted in memory when compared.

## Problem statement

`AuditInputSnapshot.capture` records each selected detail file as an absolute path, and `audit_input_detail_revision` copies that path into the saved revision and into `detail_bundle_digest`. The whole revision is compared for equality. Identical files in a second clone, a moved folder, or by the same mechanism a worktree or CI therefore read as stale, and `gate-status` reports `converged: false`. Committed reports also publish the local folder layout of whoever ran the audit.

## In scope

- What a new saved audit revision records for a detail path.
- Which spelling of a detail path the audit input fingerprint hashes.
- How a previously saved revision is compared, at every freshness or identity comparison: the saved-result view behind `gate-status`, the direct saved-review walk and `data-contract apply`; report reuse; the post-authoring freshness check; the audit round count; and the revision identity used by the audit trend and recurring-finding output.
- `DATA_CONTRACT.md`, a changelog fragment, and the `BUG_BACKLOG.md` entry named under References.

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

## Allowed behavior changes

Unchanged files read as current across repository copies. New reports hold relative detail paths. Interrupted-audit resume and the audit-shape advisory work across copies. Once, on upgrade, an interrupted audit restarts its sampling and earlier advisories are not shown. Nothing else changes.

## Allowed reorganization

None.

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

## Stop / defer

Stop and ask the owner if an old revision cannot be converted without rewriting files. Record other discoveries in `BUG_BACKLOG.md` or `BACKLOG.md`.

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
