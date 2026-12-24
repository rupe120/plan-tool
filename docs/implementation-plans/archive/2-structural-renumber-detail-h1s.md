> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Structural Renumber Detail H1S
intent: After `plan-tool split`, `merge` or `scope-out`, no renamed detail file's
  `# Step N — …` heading names a stale step number, and every surviving prose reference
  of the form `step N` or `steps A–B` to a moved or carved step id is listed in the
  command's output.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/structural-renumber-detail-h1s.md
steps:
- id: 1
  intent: Give split, merge, and scope-out a single reference scanner and heading
    rewriter they can all call after renumbering
  files:
  - plan_tool/scope_out.py
  creates:
  - plan_tool/renumber_refs.py
  complexity: medium
  change_type: refactor
  detail: docs/implementation-plans/plan-details/structural-renumber-detail-h1s/01-shared-heading-rewrite-reference-scan.md
  status: done
  description: Add a shared heading-rewrite and reference-scan helper. Extract `_STEP_REF_RE`
    from `scope_out.py` into a small shared module that (a) rewrites the `# Step N
    — <title>` heading line in a detail file to a new step id, preserving the rest
    of the file byte-for-byte, and (b) scans a list of files (detail bodies + plan
    body) for `step N` / `steps A–B` references to any id in a given old-to-new map,
    returning a list of hits classified as `shifted-id` or `carved-id`. The heading
    rewriter reads line 1 with a regex anchored to `# Step <N>`, replaces only the
    number, and writes the file back; it is a no-op when the heading does not match
    the pattern. `scope_out.py:find_scope_out_body_hits` is narrowed to call the shared
    scanner internally, preserving its existing `carved-title` logic as a scope-out-only
    extension. `BodySweepHit` stays in `scope_out.py` (it carries `carved-title`,
    which is scope-out-specific); the shared scanner returns its own minimal hit type.
- id: 2
  intent: Ensure every renamed detail file's heading agrees with its new step id immediately
    after a split, merge, or scope-out
  files:
  - plan_tool/detail.py
  - plan_tool/scope_out.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  depends_on_notes:
    1: The heading-rewrite function called at each rename site
  detail: docs/implementation-plans/plan-details/structural-renumber-detail-h1s/02-wire-heading-rewrite-three-rename-paths.md
  status: done
  description: 'Wire heading rewrite into the three rename paths. After each detail
    file is renamed in `_migrate_downstream_details_after_split` (detail.py:5922),
    `_migrate_downstream_details_after_merge` (detail.py:6478), and `apply_narrow`
    (scope_out.py:1078), call the heading rewriter from step 1 on every migrated file
    whose old id differs from its new id. In `scope_out.py:apply_narrow`, the old
    and new ids are derived directly from the rename loop''s `src` and `dst` filenames
    via `_DETAIL_ID_PREFIX_RE` (the `old_to_new` map from `compute_narrow` is not
    in scope in `apply_narrow`); in detail.py''s split and merge paths, the old id
    is derivable from the `_DetailMigration` journal entry''s `previous_detail` filename
    prefix. Each call site''s rollback path (`_rollback_detail_migration`, `scope_out._rollback`)
    reverses renames by moving files back to their original paths but does not restore
    file content. If a failure occurs after a heading rewrite has been applied to
    the renamed file but before the plan write, rollback returns the file to its original
    path with the rewritten heading still in place. This is accepted as a known best-effort
    residual: after rollback the plan is unmodified and the heading disagrees with
    the filename only until the operator re-runs the structural command, which rewrites
    it again. No content snapshot is required. Add `heading_rewrites: list[Path]`
    to `NarrowResult`, `SplitResult`, and `MergeResult` so callers know which files
    were rewritten. Test: a split on a fixture plan whose detail files carry `# Step
    N — <title>` headings asserts every renamed file''s heading matches its new step
    id and the rest of the file is byte-identical.'
- id: 3
  intent: Give operators a list of every stale step-number reference they need to
    sweep after a structural change, instead of making them find each one by hand
  files:
  - plan_tool/scope_out.py
  - plan_tool/cli/authoring.py
  - plan_tool/detail.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: The shared reference scanner function
    2: The result types already carry renumber maps and heading_rewrites; this step
      adds ref_scan_hits alongside them
  detail: docs/implementation-plans/plan-details/structural-renumber-detail-h1s/03-wire-reference-scan-three-commands.md
  status: done
  description: 'Wire reference scan into the three commands'' summary output. After
    a successful (non-dry-run) split, merge, or scope-out, call the shared reference
    scanner from step 1 on every surviving detail file and the plan body, using the
    old-to-new id map each verb already computes. For scope-out, replace the existing
    plan-body-only `find_scope_out_body_hits` call with the shared scanner covering
    both plan body and detail files, preserving the existing `carved-title` hits as
    a scope-out-only extension. For split and merge, the reference scan is computed
    inside `split_step`/`merge_steps` (where the old-to-new map exists) and stored
    in `SplitResult.ref_scan_hits`/`MergeResult.ref_scan_hits`; `cmd_split`/`cmd_merge`
    in `authoring.py` then renders the stored hits after the success message. `SplitResult.renumber`
    and `MergeResult.renumber` are populated only on dry-run previews and are empty
    on real runs, so the CLI handler cannot reconstruct the map — the scan must happen
    inside the orchestrator where the map is live. Add `ref_scan_hits` to `NarrowResult`,
    `SplitResult`, and `MergeResult`. Render hits in the same format scope-out already
    uses: `L<line> [<kind>] <detail>: <line text>`. Each verb''s dry-run path also
    runs the scan against the preview plan to show what references would be flagged.
    No file content is modified — the report is stderr-only.'
- id: 4
  intent: Pin the heading-rewrite and reference-scan contracts so a future change
    cannot silently break them
  files:
  - tests/test_scope_out.py
  creates:
  - tests/test_renumber_refs.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  - 2
  - 3
  depends_on_notes:
    1: The shared helper module to unit-test
    2: The heading-rewrite integration to test at verb level
    3: The reference-scan integration to test at verb level
  detail: docs/implementation-plans/plan-details/structural-renumber-detail-h1s/04-tests-shared-helper-heading-rewrite.md
  status: done
  description: 'Tests for the shared helper, heading rewrite integration, and reference
    scan integration. Unit tests for `renumber_refs.py`: heading rewrite on a matching
    H1, no-op on a non-matching H1, byte-preservation of the rest of the file, and
    reference scanning returning correct hit kinds and line numbers for shifted and
    carved ids. Integration tests for the three verbs: (a) split a fixture plan whose
    detail files carry headings and cross-references, assert every heading matches
    its new step id, every surviving reference to a moved id is reported, and files''
    prose is byte-unchanged; (b) scope-out a fixture plan carrying a carved step,
    assert references to the carved id are reported and the existing `carved-title`
    hits still appear; (c) merge a fixture plan, assert the merged step''s heading
    and downstream headings are correct and stale references are reported. Mark the
    verb-level tests `@pytest.mark.integration`.'
- id: 5
  intent: Keep the backlog and project docs honest about the work this plan covers
  files:
  - BACKLOG.md
  - CLAUDE.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  - 2
  - 3
  - 4
  depends_on_notes:
    4: All code and tests are landed before the bookkeeping step marks the entry
  detail: docs/implementation-plans/plan-details/structural-renumber-detail-h1s/05-update-backlog-md-mark-180-plan.md
  status: done
  description: 'Update BACKLOG.md to mark #180 as plan-authored, and add a CLAUDE.md
    reference-docs bullet for `plan_tool/renumber_refs.py` if its contract is load-bearing
    for future structural commands. The scope-out body-sweep comment update in `scope_out.py`
    is part of step 3, which already owns that file.'
---
# Structural Renumber Detail H1S

## Overview

After `plan-tool split`, `merge`, or `scope-out`, renamed detail files still carry stale `# Step N — …` headings that name the old step number. This plan rewrites each renamed detail file's heading to match its new step id and adds a read-only reference report to each command's summary listing every surviving `step N` or `steps A–B` reference to a moved or carved id. The heading rewrite reuses the old-to-new id map the renumber path already computes; the reference scan is a small shared helper used by all three verbs. No prose is edited — references are reported, never rewritten.

## Problem statement

When `split`, `merge`, or `scope-out` renumbers steps and renames detail files, the `# Step N — …` heading inside each renamed file still names the old step number. Operators reading a detail file after a structural change see a heading that disagrees with the file's actual step id, and surviving `step N` cross-references in detail prose and the plan body silently point at moved or wrong steps — especially after `scope-out`, where a carved step's id is inherited by a different step. There is no warning or report today; the operator must find and assess every stale reference by hand.

## Architecture

The shared renumber path (`apply_narrow` in `plan_tool/scope_out.py` and the split executor's migrate-and-renumber) already computes an old-to-new step id map and repairs `depends_on`. This plan reuses that map for two additions:

1. **Heading rewrite** — deterministic: each renamed detail file gets the heading line rewritten to its new step id. No other content in the file changes.

2. **Reference scan** — a small shared helper, used by `split`, `merge`, and `scope-out`, that scans surviving detail files and the plan body for `step N` / `steps A–B` references to moved or carved ids. For a carved step whose id is now inherited by a different step, the report flags the reference as pointing at the carved step rather than attempting to renumber it. The scan is deterministic text matching — no model calls.

Both additions plug into the existing renumber path and surface their results in each command's summary output.

## Scope guardrails

- No prose rewriting in this slice: no change to `step N` references, execution-order strings, or Deferred and Input
  ownership bullets in any file.
- No change to `depends_on` repair, archived plans, or references by step title.
- Surviving references are reported, never edited; the files' prose stays byte-unchanged apart from the renamed files'
  headings.

## Audit guardrails

- A prose rewriter and its ambiguity policy are out of scope; the report decides later whether one is needed.
- Stop if a reference cannot be classified without a model call: this is deterministic text scanning.

## Expected placement

- The shared renumber path (`apply_narrow` in `plan_tool/scope_out.py` and the split executor's migrate-and-renumber).
- A small shared helper for the reference scan, and tests using a fixture plan.

## References

- `BACKLOG.md` #180 — the entry this seed implements, narrowed to the heading rewrite and the read-only report.
- `plan_tool/scope_out.py` (`apply_narrow`) — the renumber path that already builds the old-to-new id map.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Rewriting prose references, execution-order strings, or Deferred and Input ownership bullets. The ambiguity policy
  (a reference may mean either half of a split step) is undecided, and the report may show rewriting is unnecessary.
- References by step title, archived plans, and test or code symbols that embed a step number.
- Any change to `depends_on` repair, which works.

## Risks

- After a `scope-out`, the carved step's id is inherited by a different step, so a surviving `step N` reference points at
  a real but wrong step. This misleads silently, which is why the report flags such references and does not renumber them.
- A reference to a split step may mean either half of it, so a prose rewrite needs an ambiguity policy that does not exist
  yet.

## Testing

A test splits a fixture plan whose detail files carry headings and cross-references, and asserts that every heading
matches its step id, every surviving reference to a moved id is reported, and the files' prose is byte-unchanged. A
second case carves a step and asserts that references to the carved id are reported.

## Acceptance criteria

- After a `split`, `merge` or `scope-out`, every renamed detail file's heading matches its new step id.
- Every surviving `step N` reference and the first id in any `steps A–B` range that refers to a moved or carved id is
  listed in the command's output, and the files' prose is byte-unchanged.

## Deferred

- A prose rewriter for `step N` references and its ambiguity policy, until the report shows how often operators still
  hand-rewrite the listed references.
