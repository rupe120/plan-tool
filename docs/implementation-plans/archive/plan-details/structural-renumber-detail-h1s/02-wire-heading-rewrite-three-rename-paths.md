> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Wire heading rewrite into the three rename paths

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step calls the `rewrite_detail_h1` function (from step 1's `plan_tool/renumber_refs.py`) immediately after each file rename in the split, merge, and scope-out paths. After renaming, every migrated detail file whose numeric prefix changed gets its `# Step N — <title>` heading updated to reflect the new step id. `heading_rewrites: list[Path]` is added to `SplitResult`, `MergeResult`, and `NarrowResult` so callers know which files were rewritten. Rollback paths are left content-unaware: they reverse the rename but leave any rewritten heading in place (documented as an accepted residual). The main design question is where in each rename loop to insert the call and how to thread the collected paths out through the result types.

## Table of Contents

- [Summary](#summary) — what this step delivers
- [Why](#why) — why the rewrite belongs at the rename site
- [Input](#input) — the heading rewriter this step depends on
- [Files (creates vs edits)](#files-creates-vs-edits) — edits only
- [Implementation](#implementation) — the three call sites, result-field additions, and rollback stance
- [Tests](#tests) — test roster
- [Acceptance criteria](#acceptance-criteria) — observable checks
- [Applicable guardrails](#applicable-guardrails) — scope constraints from the plan fence
- [Deferred](#deferred) — explicitly excluded work

## Why

After `plan-tool split`, `merge`, or `scope-out`, detail files are renamed to carry a new step-id prefix. Without a matching heading rewrite, the file's first line still reads `# Step N — <title>` with the old id — a stale heading a reader or audit tool can see immediately. Step 1 provides a pure, deterministic `rewrite_detail_h1` function; this step wires it in at the three rename sites so the heading and filename stay in sync.

## Input

This step depends on step 1's `plan_tool/renumber_refs.py` module, specifically:

```python
def rewrite_detail_h1(path: Path, *, old_id: int, new_id: int) -> bool:
```

Returns `True` when the heading was rewritten, `False` when the file's first line does not match the pattern for `old_id` (heading absent, already updated, or file not heading-prefixed). The function is a stdlib-only leaf — no plan-schema imports, safe to call from both `plan_tool/detail.py` and `plan_tool/scope_out.py` without introducing a cycle.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `plan_tool/detail.py` — add `heading_rewrites: list[Path]` field to `SplitResult` and `MergeResult`; call `rewrite_detail_h1` after each rename in `_migrate_downstream_details_after_split` and `_migrate_downstream_details_after_merge`; thread the collected paths into the result
- `plan_tool/scope_out.py` — add `heading_rewrites: list[Path]` field to `NarrowResult`; call `rewrite_detail_h1` after each file rename in `apply_narrow`'s rename loop; include the collected paths in the returned `NarrowResult`

## Implementation

### Adding `heading_rewrites` to the result types

Add `heading_rewrites: list[Path] = field(default_factory=list)` to `SplitResult` and `MergeResult` in `plan_tool/detail.py`, and `heading_rewrites: list[Path] = field(default_factory=list)` to `NarrowResult` in `plan_tool/scope_out.py`. Both are frozen `dataclass`es with `field(default_factory=list)` already on other list fields — follow the same pattern. Using a default keeps callers that only read other fields source-compatible.

### detail.py — split path

`_migrate_downstream_details_after_split` builds a `_DetailMigration` journal. For each step it processes:

1. The old id is in the step's pre-update `step.detail` pointer string — specifically the numeric prefix of that filename, parseable with `_DETAIL_ID_PREFIX_RE` (`re.compile(r"^(\d+)-(.*)$")`). The `_DetailMigration` stores `previous_detail` before `step.detail` is updated, so the old id is `int(_DETAIL_ID_PREFIX_RE.match(Path(entry.previous_detail).name).group(1))`.
2. The new id is `step.id` (already renumbered when the migrate function runs).
3. After `old_path.rename(new_path)`, call `rewrite_detail_h1(new_path, old_id=old_id, new_id=step.id)` and, if it returns `True`, append `new_path` to a local `heading_rewrites` list.

The function currently returns the journal (`list[_DetailMigration]`). To carry out `heading_rewrites`, either:

- **Option A (narrower):** change the return type to a named tuple or dataclass pairing `(journal, heading_rewrites)`.
- **Option B (simpler):** pass an optional `heading_rewrites: list[Path] | None` accumulator as a parameter, the same way `journal` is passed. Callers that don't care pass nothing; callers (like `split_step`) that need the list pass in one and read it back.

Option B matches the existing `journal=` parameter pattern and avoids a return-type change. The caller `split_step` already collects the journal this way. The same applies to `_migrate_downstream_details_after_merge`.

In `split_step`, after calling `_migrate_downstream_details_after_split`, include the collected `heading_rewrites` list when constructing `SplitResult`.

### detail.py — merge path

`_migrate_downstream_details_after_merge` follows the same pattern as split. Add an optional `heading_rewrites: list[Path] | None = None` parameter, call `rewrite_detail_h1` after each rename, and collect into the accumulator. The merge caller (`merge_steps` or equivalent) threads the list through to `MergeResult`.

### scope_out.py — apply_narrow

`apply_narrow`'s rename loop iterates `preview.detail_renames` as `(src, dst)` pairs:

```python
for src, dst in preview.detail_renames:
    src.rename(dst)
    journal.append(("rename", src, dst))
    migrated.append(dst)
```

After `src.rename(dst)`, derive old and new ids from the filenames:

- Old id: `int(_DETAIL_ID_PREFIX_RE.match(src.name).group(1))` — only call this when the match succeeds; skip the rewrite if `src.name` has no numeric prefix.
- New id: `int(_DETAIL_ID_PREFIX_RE.match(dst.name).group(1))` — same guard.
- Call `rewrite_detail_h1(dst, old_id=old_id, new_id=new_id)` and collect `dst` into a local `heading_rewrites` list when it returns `True`.

`_DETAIL_ID_PREFIX_RE` is already defined in `plan_tool/detail.py` and imported by `scope_out.py` (`from plan_tool.detail import ... _DETAIL_ID_PREFIX_RE`). Confirm the import exists before adding the call; if it is not yet imported, add it.

Include `heading_rewrites` in the `NarrowResult(...)` construction at the end of `apply_narrow`.

**Import:** add `from plan_tool.renumber_refs import rewrite_detail_h1` at the top of both files. `renumber_refs` is a stdlib-only leaf — no cycle risk in either direction.

### Rollback stance

Neither `_rollback_detail_migration` (detail.py) nor `_rollback` (scope_out.py) restore file content. When rollback runs after a heading has been rewritten but before the plan file is written, the detail file returns to its original path with the updated heading. This is the accepted best-effort residual: the plan is unmodified, so the heading disagrees with the filename only until the operator re-runs the structural command. No snapshot or undo step is required. Document this in a one-line comment at the rewrite call site in each function.

### Guard on `old_id != new_id`

Call `rewrite_detail_h1` only when the old id differs from the new id. In practice, a migration that renames a file always changes the numeric prefix — but guarding prevents a spurious write (and a spurious `heading_rewrites` entry) for any edge case where a migration records src == dst.

## Tests

**File:** `tests/test_detail.py` and `tests/test_scope_out.py`

### Tests for this step

- `test_split_heading_rewritten_to_new_id` — after `split_step` on a fixture plan whose downstream detail files carry `# Step N — <title>`, every renamed file's heading matches its new step id and the rest of the file is byte-identical to the original
- `test_split_heading_rewrites_field_lists_rewritten_paths` — `SplitResult.heading_rewrites` lists exactly the paths whose headings were rewritten (not archived, not steps that didn't move)
- `test_split_heading_no_rewrite_when_id_unchanged` — a step whose id does not change after split has its file left byte-identical (no spurious heading rewrite)
- `test_split_heading_no_rewrite_when_heading_absent` — a detail file with no `# Step N — …` heading is left byte-identical; it still appears in `SplitResult.migrated` but not in `heading_rewrites`
- `test_merge_heading_rewritten_to_new_id` — same assertion for `merge_steps` path
- `test_merge_heading_rewrites_field_lists_rewritten_paths` — `MergeResult.heading_rewrites` is correct
- `test_narrow_heading_rewritten_to_new_id` — after `apply_narrow` on a scope-out preview, every renamed detail file's heading reflects its new step id
- `test_narrow_heading_rewrites_field_lists_rewritten_paths` — `NarrowResult.heading_rewrites` is correct
- `test_narrow_heading_no_rewrite_when_heading_absent` — a file with no `# Step N — …` heading is left byte-identical after rename; absent from `heading_rewrites`
- `test_split_result_heading_rewrites_defaults_empty` — constructing `SplitResult` without `heading_rewrites` gives an empty list (backward-compatible default)
- `test_merge_result_heading_rewrites_defaults_empty` — same for `MergeResult`
- `test_narrow_result_heading_rewrites_defaults_empty` — same for `NarrowResult`

## Acceptance criteria

- After `split_step` on a plan with `# Step N — <title>` headings, every renamed detail file's heading reads `# Step M — <title>` where M is the new step id, and the rest of the file is byte-identical to the original content.
- `SplitResult.heading_rewrites` is a list of `Path` objects, one per rewritten file; it is empty when no headings were rewritten.
- `MergeResult.heading_rewrites` satisfies the same contract.
- `NarrowResult.heading_rewrites` satisfies the same contract.
- A detail file whose first line is not `# Step N — …` is left byte-identical after rename; it does not appear in any `heading_rewrites` list.
- Constructing `SplitResult`, `MergeResult`, or `NarrowResult` without supplying `heading_rewrites` gives an empty list (existing callers remain source-compatible).
- `tests/test_detail.py` and `tests/test_scope_out.py` cover the cases above and all pass.

## Applicable guardrails

- The plan's "## Scope guardrails" forbid prose rewriting in this slice — only the `# Step N — <title>` heading on line 1 of migrated files changes; the rest of the file must be byte-identical.
- The plan's "## Scope guardrails" restrict surviving references to reporting only; prose in non-heading lines must not be edited here.
- The plan's "## Out of scope" excludes `depends_on` repair, archived plans, and prose reference rewriting — the heading rewrite must not touch archived files or rewrite any line other than line 1.

## Deferred

- Content restoration in rollback — accepting the best-effort residual as stated in the plan; no snapshot mechanism is added.
- Rewriting prose references to old step ids — out of scope per the plan fence; the reference scan and report belong to a later step or decision.
