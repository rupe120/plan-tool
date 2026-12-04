---
format_version: 1
title: Shared Plan Writer Lock
intent: Plan-tool writers that target the same plan in a Git worktree contend for
  the same mutation marker before either can change the plan or its artifacts.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/shared-plan-writer-lock.md
steps:
- id: 1
  intent: Make writers agree on which marker protects a plan regardless of how they
    discover it.
  files:
  - plan_tool/cli/app.py
  - plan_tool/locator.py
  - plan_tool/cli/review_cmd.py
  - plan_tool/cli/data_contract_cmd.py
  - plan_tool/cli/jira_cmd.py
  - plan_tool/detail.py
  - plan_tool/jira.py
  - tests/cli/test_app_lock.py
  complexity: high
  change_type: feature
  status: current
  description: Make two `detail` invocations that resolve the same plan through the
    outer Git checkout and a nested manifest contend for the checkout's existing marker.
    Reuse the Git ancestor lookup and `repo_lock.py` marker directly. Add the resolved
    plan's checkout to the CLI's existing lock lifetime because the discovery root
    and plans directory can both miss the checkout that owns the selected file. Keep
    discovery and output selection as they are, retain their current locks, and acquire
    each actual marker once. Use the same resolved-target boundary for writers that
    already call `resolve_plan_for_context`, including create reprocess, detail, split,
    merge, completeness audit, reconcile, Jira export, and scope edits. Add split
    and merge to the CLI lock dispatch because they currently have no lock callback.
    Saved review walks and data-contract apply must stop on checkout lock
    refusal and retain their existing missing-plan and saved-evidence checks.
    Test both routes with a live plan and eligible saved evidence, asserting
    refusal before any annotation or contract edit.
    Preserve the existing detail and plan rewrites, orphan archiving, split and merge
    renames and rollback, report and sidecar replacement, and PID-checked marker removal.
    Apply the write-target rule below to ordinary detail outputs, replacements
    and orphan archives, as well as both endpoints of split and merge detail
    moves. Cover nested detail and archive checkouts and keep their markers
    through nested authoring and rollback. Jira export also protects the checkouts of any permitted story
    or companion output that can replace a Git-backed plan. Keep the existing
    Jira ownership checks and take both output markers before either export
    file changes or the command saves its epic or tag assignment. Test a
    refusal that would otherwise persist a new assignment. Test held
    markers separately at the detail and Jira destinations.
    Run those writes only after the marker is held, and hold it through nested audits
    and final commits. In class-marked CLI integration tests, prove contention in
    both directions with the same plan, refusal before any plan or artifact change,
    successful writing after release, and independent linked worktrees. Cover split,
    merge, and standalone completeness at their write boundaries. Use the existing
    Python and Git support.
- id: 2
  intent: Protect writes from the interactive run picker and gate authoring as well
    as named plan commands.
  files:
  - plan_tool/cli/app.py
  - plan_tool/cli/context.py
  - plan_tool/cli/run_cmd.py
  - plan_tool/launcher.py
  - tests/cli/test_app_lock.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Provides the common marker acquisition and command lifetime.
  description: Use the same checkout lock when `run` gets its path from the interactive
    picker, which bypasses `resolve_plan_for_context`. Cover both an omitted name
    and fallback after an unmatched name, and acquire the lock before the selected
    run can write preferences, start execution, or enter the all-step sweep. Preserve
    the preferences overwrite and existing plan and artifact writes under the acquired
    lock. Also enable the shared resolved-target guard for `suggest-gates`, whose
    confirmed `write_plan` path currently has no lock callback. Preserve its confirmation
    and plan rewrite. Named and picker runs take the resolved Git-backed
    lessons file's checkout marker before any writes, in addition to the plan
    marker, and hold both through lesson append. For single-step and all-step
    run --archive, acquire the markers for both archive endpoints before
    preferences, execution, or other writes. Test refusal on a held destination
    marker in both modes. If run preflight can switch branches, named and
    picker routes hold the marker for the checkout Git will switch before
    invoking Git. Before switching, establish the incoming branch's actual
    plan checkout, lesson destination, and archive endpoints and take their
    applicable markers. Resolve the incoming plan's symlink target even when
    the selected path string stays the same.
    Refuse before switching if those destinations cannot be established or
    any required marker is held. Keep the branch, preferences and plan
    untouched on refusal. Test an incoming branch with a different lessons
    destination, one with a different archive destination, and one that
    points the same selected path at a plan in a different checkout. At completion,
    use only a destination covered by preflight and still protected by its
    marker. If the plan reread changes the lessons destination, stop completion
    before the append and done-state write. Test a changed destination with a
    held marker and verify the run records no completed step for that write.
    Apply the same destination check to both run --all halt appends. Test a
    later step failing after an earlier step changes the lessons destination.
    Run archival also protects the actual manifest it will edit. Plans in different checkouts
    that point at the same file contend on its marker. Test that a held checkout marker stops the picker and confirmed
    gate-writing routes before their writes, and that the marker stays held through
    a successful run's final write or commit.
- id: 3
  intent: Prevent create from publishing or moving a plan while another writer holds
    its checkout marker.
  files:
  - plan_tool/cli/authoring.py
  - plan_tool/create.py
  - tests/cli/test_app_lock.py
  - tests/test_create.py
  complexity: high
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Provides the shared checkout marker and keeps it held for the entire CLI invocation.
  description: Lock fresh create at its actual publication targets. The early seed-selected
    root lock still protects project state, but `_publish_create_plan` is where the
    prepared output path and confirmed replacement paths meet. Pass the existing CLI
    lock lifetime to that boundary so it covers the destination and every Git-backed
    plan path the command will replace or move, including any later source-plan archive.
    Cover both ends of any detail-bundle move, including when the source plan
    remains in place. Test that a held bundle checkout marker in that case
    prevents publication. Validate targets and replacement decisions under the markers
    before the first shared write. Preserve the stub overwrite and final plan rewrite,
    concept rewrites, eligible concept-sidecar removal, and manifest rewrites
    under the actual manifest's marker, along with replacement
    archives and their source deletions and rollback, detail-bundle moves, source-chain
    archival and normalized artifact cleanup. Before the branch collision gate
    can switch branches, acquire the marker for the checkout Git will switch,
    including when the invoking project root is nested within it. Keep that
    marker through rollback and exit. Test that a held outer checkout marker
    prevents even the first switch. Resolve publication and replacement
    targets from the default-branch tree that will seed the new branch.
    Acquire every applicable marker before branch disambiguation can create
    or switch a branch or write a binding. If the incoming tree's targets
    cannot be established and locked before the switch, refuse. A held publication
    marker leaves the original checkout, branch list and bindings intact.
    Test this with a create that would otherwise disambiguate its branch
    and whose default-branch collision or output differs from the invoking
    branch.
    Keep worksheet output on its current path. Protect the split-proposal worksheet destination
    before a permitted overwrite of a Git-backed plan. Test a held archive
    destination marker before publication even for a plan with no detail bundle.
    Test a held destination marker on fresh create, a held
    replacement or source marker before any archive or publication, and reuse of the
    marker through finalization. If a supported target cannot be covered with the
    existing marker, surface that scope decision before changing the protocol.
- id: 4
  intent: Keep plan archives, annotation reports, and per-plan lessons from racing with other plan writers.
  files:
  - plan_tool/cli/app.py
  - plan_tool/cli/manifest.py
  - plan_tool/cli/annotate_cmd.py
  - plan_tool/cli/lessons_cmd.py
  - plan_tool/cli/roadmap_cmd.py
  - tests/cli/test_app_lock.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: Provides the shared checkout marker for the archive commands' resolved paths.
  description: Apply the same guard to withdraw, sweep and annotate, which
    select paths outside the common resolver. Apply the checkout-switch rule
    to attach-branch re-home before a switch or binding write, keeping the
    marker through rollback. Test refusal before the first switch or binding
    change. Sweep, withdraw, register, and deregister protect the actual
    manifest they edit as well as their other applicable targets. Test
    contention when different projects and plans use the same explicit
    Git-backed manifest. Cover both ends of each archive,
    including a destination in a different checkout. Protect every Git checkout whose
    plan or plan artifacts the invocation can write, before its first write.
    For sweep, take the project marker for modes that can write project state,
    and the checkout markers for all selected plans eligible for archival by
    mode, including optional duplicates, regardless of their initial status.
    After acquisition, reload ordinary archive candidates and classify their
    current completion and manifest membership. In either mode that archives
    duplicates, recheck duplicate eligibility from the current manifests and
    plan paths that establish it, including evidence in other candidate roots.
    Hold the applicable existing project and Git checkout markers for that
    evidence through the rename. Refuse the affected move before writing if
    eligibility changed or the required evidence cannot be held stable. Test
    deregistration and a change in another root that alters duplicate eligibility. A reopened plan stays in place, and a newly
    completed plan can move only under its held checkout marker. Complete
    acquisition before commit preparation, manifest pruning, or any archive
    move. Make CLI lock dispatch treat report-only with duplicate archival
    as a writer and supply its lock callback before duplicate moves. Keep
    dry runs and report-only without duplicate archival read-only. For manifest
    pruning, protect initially missing plan paths with their applicable
    markers and recheck absence under those markers. Retain entries for paths
    that reappear before acquisition.
    For annotate, protect Git-backed plan sources and any report or seed
    destination that can overwrite a Git-backed plan, including destinations
    in a different checkout. Cover the entire batch before the first output
    or archive write. Preserve output and overwrite rules, archive moves and
    manifest changes. For lessons consolidate --apply, acquire the owning plan
    checkout markers for all selected per-plan lessons and the same resolved
    Git-backed lessons file checkout markers as run. Base duplicate analysis
    and rewrite preparation on the same source contents, then check that
    snapshot against the file under the held markers before any rewrite.
    Refuse the batch before any rewrite if any selected file changed during
    preparation. Treat a selected file that is also a plan's lessons
    destination as a shared target even when discovery labels it project or
    general. Test refusal for a project-file alias. Preserve selection, labels
    and diff-only behavior. Test that a
    held marker on a later target prevents all rewrites, different plan
    checkouts contend on a shared lessons file, and an intervening append
    survives a refused consolidation, including edits between duplicate
    analysis and rewrite preparation. Apply the same overwrite guard to
    roadmap HTML exports whose explicit destination can replace a Git-backed
    plan. Preserve stdout and destination selection, and test that a held
    destination marker leaves the existing plan untouched. Test held archive destination
    markers on each archive route, including archives without details. Test held markers on each route, including report-only
    with duplicate archival, annotate with a later source or output destination
    locked, and sweep when a candidate completes or reopens before acquisition.
    Include manifest pruning without archives and verify that a held target
    marker prevents commit preparation as well as archival. Refusal leaves
    earlier sources, destinations and project state untouched.
- id: 5
  intent: Help operators understand cross-view refusals and close the tracked bug
    once the fix ships.
  files:
  - docs/OPERATIONS.md
  - BUG_BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 2
  - 3
  - 4
  description: Update the repository mutation lock guidance to explain why a writer
    can be refused through a different discovery view, how independent linked worktrees
    remain separate, and when a separate project marker still applies. Keep the current
    retry and manual recovery procedure. After the writer coverage passes, remove
    the originating bug entry and verify the guidance against the CLI refusal and
    marker paths.
---
# Shared Plan Writer Lock

## Overview

Part 03 graceful stop depends on this prerequisite. The plan's containing Git
worktree supplies a lock identity shared by writers running through different
discovery views.

## Problem statement

`locator.py:build_plan_tool_context` can select different manifest roots for the
same plan file. The CLI acquires the selected root's marker, and
`repo_lock.py:mutation_lock_path` gives a Git checkout and a nested
manifest-only project different marker paths. A scratch checkout confirms the
gap: the same plan resolves through both roots, both locks can be held
simultaneously, and an outer lock blocks a direct `detail --dry-run` but
allows the nested-root invocation through.

Source bug: **Different discovery roots can hold separate locks while targeting
the same plan** in `BUG_BACKLOG.md`. Remove its entry when the fix ships.

## Architecture

- Before the first write, each mutating route identifies its plan, separate
  project state, actual file targets and any checkout it will switch. Acquire
  the existing marker for the selected plan's Git worktree, the applicable
  project markers and the existing marker for each Git worktree containing a
  write target, including the actual Git-backed manifest used for project
  edits even if an explicit path lies outside the discovery root. For a rename or archive, include both endpoints. For a switch,
  include the checkout Git changes and resolve any branch-dependent targets
  before switching. Deduplicate markers and hold them through final writes,
  commits and rollback.
- Initial discovery identifies potential targets. At each state-dependent
  write, confirm the decision and destination under the held markers before
  writing. Refuse the write when a changed target falls outside the held
  markers or a decision no longer matches current state. A refusal before
  execution leaves files and branches untouched. If execution has already
  changed files, refusal at completion leaves the new target untouched and
  does not mark the step complete.
- Steps 1–4 apply this boundary to the supported write paths in scope.

  | Step | Write paths |
  | --- | --- |
  | 1 | Resolved-plan writers, detail output and moves, saved evidence, and Jira exports |
  | 2 | Named and picker runs, branch preflight, lessons, run archives, and gate writes |
  | 3 | Create branch changes, worksheet output, publication, and archives |
  | 4 | Withdraw, sweep, annotate, lessons consolidation, roadmap HTML exports, manifest registration changes, and attach-branch re-home |

- Git worktree identity is per checkout, including linked worktrees. Keep the
  settled marker format and manual recovery procedure.

## Scope guardrails

- Keep the selected manifest and discovery root authoritative for their
  existing discovery and output responsibilities.
- Reuse the existing marker and refusal. No waiting, stale-marker reclaim,
  or persistent ownership record.
- Apply the common lock only to Git-backed plan write targets. Keep existing
  detection and lock behavior for other destinations.

## Audit guardrails

Judge whether overlapping supported CLI writers reach the same marker before
mutating the shared plan or its artifacts. Preserve independent worktrees and
the existing discovery-root protection.

## Expected placement

CLI mutation lock orchestration and the existing plan target resolution seam,
with the marker mechanism owned by `plan_tool/repo_lock.py`. Document the
operator-visible refusal in `docs/OPERATIONS.md`.

## References

- `plan_tool/locator.py:build_plan_tool_context` and `resolve_plan_for_context`.
- `plan_tool/cli/app.py` repository lock lifetime.
- `plan_tool/repo_lock.py:mutation_lock_path`.
- `docs/OPERATIONS.md` and `docs/history/backlog-decisions.md`, repository mutation locking.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

Stop files and continuation guidance, plan discovery and selector precedence, lock recovery and cleanup policy, new lock types, non-Git-only cross-root locking, and writers outside plan-tool.

## Risks

A write route that locks only its discovery root can bypass a writer holding
the shared marker. The smallest proof must cross those two entry routes and
test refusal before any shared write.

## Testing

A locked outer checkout blocks a nested-view writer of the same plan, and the reverse direction also holds. Refusal occurs before any plan or artifact mutation. After release the writer proceeds. Independent worktrees still proceed separately.

## Acceptance criteria

- Both discovery views contend for the same existing marker when they resolve
  the same Git-backed plan, and the refused invocation leaves its artifacts
  untouched.
- Sweep checks completion and current manifest membership, duplicate
  eligibility, and prune-candidate absence under the applicable markers.
  Duplicate evidence stays protected through the move.
  It acquires those markers before touching plans, the manifest, or commit
  preparation files. Dry runs and report-only without duplicate
  archival remain read-only.
- The current discovery-root lock and manual recovery contract still apply.
- The originating bug entry is reconciled when the fix ships.

## Deferred

Part 03 consumes the shared writer guarantee after this prerequisite ships.
