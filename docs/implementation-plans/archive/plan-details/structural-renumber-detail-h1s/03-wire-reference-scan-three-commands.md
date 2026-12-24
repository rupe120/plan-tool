> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Wire reference scan into the three commands' summary output

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step calls `scan_step_refs` from `plan_tool/renumber_refs.py` (created in step 1) inside each verb's orchestrator, stores the hits in new `ref_scan_hits` fields on `NarrowResult`, `SplitResult`, and `MergeResult`, and renders them in each verb's CLI output. For scope-out, the existing body-only id-reference scan inside `scope_out_step` is replaced with the shared scanner covering both the plan body and surviving detail files; the carved-title extension stays. For split and merge, the scan happens inside `split_step` and `merge_steps` where the old-to-new id map is computed, then `cmd_split` and `cmd_merge` in `plan_tool/cli/authoring.py` render the stored hits. All three verbs also run the scan on their dry-run / recommend paths so operators can preview what references will need sweeping. No file content is rewritten — the output is stderr-only.

## Table of Contents

- [Summary](#summary) — what this step delivers
- [Why](#why) — why the scan must be wired in the orchestrators, not the CLI
- [Input](#input) — contracts from steps 1 and 2 this step builds on
- [Files (creates vs edits)](#files-creates-vs-edits) — edits only
- [Implementation](#implementation) — the three call sites, frozen-dataclass constraint, and rendering
- [Tests](#tests) — test roster
- [Acceptance criteria](#acceptance-criteria) — observable checks
- [Applicable guardrails](#applicable-guardrails) — scope constraints
- [Deferred](#deferred) — explicitly excluded work

## Why

After `plan-tool scope-out`, `split`, or `merge`, any surviving file that contains `step N` prose where N was carved or shifted is a stale reference. Step 1 added `scan_step_refs` to find these automatically; without wiring it into the verb output, operators must find each one by hand. The wiring must happen inside the orchestrators (`scope_out_step`, `split_step`, `merge_steps`) rather than in the CLI handlers because the old-to-new id map is built in those orchestrators and is gone by the time the handler receives a result. For split and merge, `SplitResult.renumber` and `MergeResult.renumber` are populated only on dry-run previews, so the CLI handlers cannot reconstruct the map for real runs.

## Input

This step depends on two contracts from earlier steps:

**Step 1 — `plan_tool/renumber_refs.py`**
- `scan_step_refs(files: Sequence[Path], *, old_to_new: Mapping[int, int | None]) -> list[RefSweepHit]`
- `RefSweepHit`: frozen dataclass with fields `kind: str` (`"shifted-id"` or `"carved-id"`), `old_id: int`, `new_id: int | None`, `path: Path`, `line_no: int`, `line: str`

**Step 2 — `plan_tool/detail.py` and `plan_tool/scope_out.py`**
- `SplitResult.heading_rewrites: list[Path]`, `MergeResult.heading_rewrites: list[Path]`, `NarrowResult.heading_rewrites: list[Path]` — these fields already exist after step 2
- Rename loops in `_migrate_downstream_details_after_split`, `_migrate_downstream_details_after_merge`, and `apply_narrow` already collect migrated file paths

Verify that `plan_tool/renumber_refs.py` exists and exports `scan_step_refs` and `RefSweepHit` before starting implementation.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `plan_tool/scope_out.py`
  - Add `ref_scan_hits: list[RefSweepHit] = field(default_factory=list)` to `NarrowResult` (frozen — must be passed at construction)
  - In `apply_narrow`, build the old-to-new map from `preview.renumber` and `preview.carved_ids`, collect all surviving detail paths from `preview.new_steps` (each step's `.detail` pointer, resolved against `repo_root` — the same approach used on the recommend path), call `scan_step_refs([plan_path] + surviving_detail_paths, old_to_new=...)`, pass result to `NarrowResult(..., ref_scan_hits=hits)` at line ~1131
  - In `scope_out_step`, replace the `find_scope_out_body_hits(body, carved_ids=..., carved_titles=..., renumber=narrow.renumber)` call on the apply path with a combined sweep: convert `narrow.ref_scan_hits` to `BodySweepHit` and merge with carved-title hits from the plan body
  - On the recommend path in `scope_out_step`, run `scan_step_refs` directly (using `NarrowPreview` info) and add carved-title hits to `ScopeOutResult.body_sweep_hits`

- `plan_tool/detail.py`
  - Add `ref_scan_hits: list[RefSweepHit] = field(default_factory=list)` to `SplitResult` and `MergeResult` (both frozen — must be passed at construction)
  - In `split_step` real-run path: before returning `SplitResult`, call `_split_renumber_map` to get the renumber map (it is already called on the dry-run path), re-read the plan from disk to collect surviving detail paths, call `scan_step_refs([plan_path] + surviving_detail_paths, old_to_new=...)`, pass result as `ref_scan_hits=hits`
  - In `split_step` dry-run path: use `result.renumber` from the already-computed dry-run map; collect existing detail paths (pre-rename, since dry-run writes nothing); call `scan_step_refs` and store in `SplitResult.ref_scan_hits`
  - In `merge_steps` real-run path: similarly build the merge renumber map, re-read the plan to collect surviving detail paths, call `scan_step_refs`, store in `MergeResult.ref_scan_hits`
  - In `merge_steps` dry-run path: same approach as split

- `plan_tool/cli/authoring.py`
  - In `cmd_split`, after the existing success rendering (the new-step-ids/titles block), render `result.ref_scan_hits` using the same format as scope-out
  - In `cmd_merge`, same

## Implementation

### Frozen dataclass constraint

`NarrowResult`, `SplitResult`, and `MergeResult` are all `@dataclass(frozen=True)`. This means `ref_scan_hits` must be computed before the dataclass is constructed — it cannot be set afterward. The practical consequence:
- For `NarrowResult`: compute the scan inside `apply_narrow` just before `return NarrowResult(...)` at line ~1131
- For `SplitResult` / `MergeResult`: compute the scan inside `split_step` / `merge_steps` just before `return SplitResult(...)` / `return MergeResult(...)`

### Building the old-to-new map

One way: `{old: new for old, new in preview.renumber} | {cid: None for cid in preview.carved_ids}`. For split, `_split_renumber_map(plan.steps, target_id, len(replacements))` returns `list[tuple[int, int]]` for all steps; carved steps (the target) shift to a new id — there are no carved-id entries in a split (every step survives). For merge, the folded steps (`members`) map to `None` (carved), and the remaining steps map according to the merge renumber arithmetic (subtract the number of eliminated steps for ids above the merge point).

### Surviving detail files

For real runs, the simplest approach: after the plan write, call `parse_plan(plan_path)` and collect `[repo_root / s.detail for s in saved.steps if s.detail]`. Pass `[plan_path] + surviving_detail_paths` to `scan_step_refs`. For dry-run paths (no writes), use existing detail paths from the plan on disk — same `parse_plan` before any mutation.

For the scope-out apply path, collect surviving detail file paths from `preview.new_steps` (each step's `.detail` pointer, resolved against `repo_root`) — not just `migrated` (which contains only renamed files). `migrated` excludes surviving detail files for steps that come before the carved step, which are never renamed. Using `preview.new_steps` covers all surviving steps, consistent with the recommend path and the step 3 acceptance criterion ("surviving detail files"). Add `plan_path` to scan the plan body too.

### Scope-out carved-title extension

The existing `find_scope_out_body_hits` produces three kinds of hits: `shifted-id`, `carved-id`, and `carved-title`. After this step, the `shifted-id` and `carved-id` kinds come from `scan_step_refs` (which covers both plan body and detail files); the `carved-title` kind covers only the plan body and stays scope-out-specific. 

Use the cleaner approach: narrow `find_scope_out_body_hits` itself to only emit `carved-title` hits by stripping its id-reference loop, since the id scan is now fully owned by `scan_step_refs`. After this step, `find_scope_out_body_hits` exists solely for carved-title matching and no longer contains a `scan_step_refs` (or equivalent) call. This avoids any risk of double-counting plan-body id hits. The implementer must not leave dead id-scan logic inside `find_scope_out_body_hits` after step 3 lands.

### Converting `RefSweepHit` to `BodySweepHit`

`BodySweepHit` has a `detail` narrative string field that `find_scope_out_body_hits` builds today. When converting `RefSweepHit` hits:
- `kind="shifted-id"` → `detail=f"step {hit.old_id} (now step {hit.new_id} after renumber)"`
- `kind="carved-id"` → `detail=f"step {hit.old_id} (carved out)"`

This matches the strings `find_scope_out_body_hits` currently builds. Keeping the same strings preserves the existing scope-out test cases.

`BodySweepHit` has no `path` field, so the per-file provenance of a detail-file hit is lost in the conversion. This is an accepted limitation for scope-out: the warning line does not name the source file. For split and merge, `cmd_split`/`cmd_merge` render `RefSweepHit` directly (not through `BodySweepHit`), so they retain the `path` field and may show it.

Because `ScopeOutResult.body_sweep_hits` now includes hits from both the plan body and surviving detail files, update the warning prefix in `scope_out_cmd.py` from `"plan body still references"` (or equivalent) to `"plan body or detail files still reference"` so the message is not misleading when a hit comes from a detail file.

### Recommend-path scan for scope-out

On the non-apply path, `scope_out_step` has `preview: NarrowPreview` with `carved_ids`, `renumber`, and `new_steps`. Build `old_to_new` from `{old: new for old, new in preview.renumber} | {cid: None for cid in preview.carved_ids}`. Collect surviving detail file paths from `preview.new_steps` (each step's `.detail` pointer, resolved against `repo_root`). Call `scan_step_refs([plan_path] + surviving_detail_paths, old_to_new=old_to_new)`. Convert hits to `BodySweepHit` and merge with carved-title hits → store in `ScopeOutResult.body_sweep_hits`. Since `ScopeOutResult` is `@dataclass(frozen=True)`, pass `body_sweep_hits=...` at construction.

### Rendering in `cmd_split` and `cmd_merge`

After the existing success lines, add:

```python
for hit in result.ref_scan_hits:
    detail = (
        f"step {hit.old_id} (now step {hit.new_id} after renumber)"
        if hit.new_id is not None
        else f"step {hit.old_id} (carved out)"
    )
    warn(f"  L{hit.line_no} [{hit.kind}] {detail}: {hit.line}")
```

`RefSweepHit.path` is available if the implementer wants to prefix the filename (e.g. `plan_path.name` vs a detail file name) when hits come from multiple files. The step specifies the same format as scope-out (`L<line> [<kind>] <detail>: <line text>`), but scope-out scans only the plan body. For split/merge scanning multiple files, including the filename prefix is a usability improvement — the implementer may add it.

Add the render call for split's dry-run block too: when `result.dry_run` and `result.ref_scan_hits`, print the hits after the renumber/new-plan preview.

### Dry-run paths

For split dry-run, the scan uses the renumber map from `_split_renumber_map` (already computed at that point) and the existing plan's detail paths (plan not yet written). Pass these to `scan_step_refs` and store in `SplitResult.ref_scan_hits`. The existing dry-run preview rendering in `cmd_split` should print the hits after the step-plan summary.

For merge dry-run, same pattern.

## Tests

The test files are `tests/test_scope_out.py`, `tests/test_detail.py`, and `tests/cli/test_authoring_cmds.py`.

### Tests for this step

**`tests/test_scope_out.py`**

- `test_narrow_result_ref_scan_hits_includes_detail_file_hits` — after apply_narrow with a plan whose surviving detail file contains `step N` where N shifted, `NarrowResult.ref_scan_hits` has that hit with the correct path and line
- `test_narrow_result_ref_scan_hits_carved_id_in_detail_file` — a detail file containing `step N` for a carved id produces a `carved-id` hit in `NarrowResult.ref_scan_hits`
- `test_scope_out_step_body_sweep_hits_includes_id_hits_from_detail_files` — after `scope_out_step` applies, hits from renamed detail files appear in `ScopeOutResult.body_sweep_hits`
- `test_scope_out_step_body_sweep_hits_includes_carved_title_hits` — carved-title hits from plan body still appear in `ScopeOutResult.body_sweep_hits` after the id scan is replaced
- `test_scope_out_step_recommend_body_sweep_hits_scans_detail_files` — recommend path (non-apply) also populates `ScopeOutResult.body_sweep_hits` with detail-file hits
- `test_scope_out_no_ref_scan_hits_when_no_stale_references` — clean plan + clean detail files produce empty `body_sweep_hits`

**`tests/test_detail.py`**

- `test_split_step_ref_scan_hits_populated_on_real_run` — after `split_step` on a plan whose surviving steps have a detail file containing `step N` for a shifted id, `SplitResult.ref_scan_hits` has that hit
- `test_split_step_ref_scan_hits_populated_on_dry_run` — dry-run split populates `ref_scan_hits` from existing files without writing anything
- `test_split_step_ref_scan_hits_empty_when_no_stale_references` — clean plan produces empty `ref_scan_hits` and no warning
- `test_merge_steps_ref_scan_hits_populated_on_real_run` — same for merge; a surviving detail containing `step N` for a folded (carved) or shifted id appears in `MergeResult.ref_scan_hits`
- `test_merge_steps_ref_scan_hits_populated_on_dry_run`
- `test_merge_steps_ref_scan_hits_empty_when_no_stale_references`

**`tests/cli/test_authoring_cmds.py`**

- `test_cmd_split_renders_ref_scan_hits_to_stderr` — when `SplitResult.ref_scan_hits` is non-empty, `cmd_split` prints each hit in `L<line> [<kind>] <detail>: <line>` format to stderr
- `test_cmd_split_no_ref_scan_output_when_hits_empty` — empty `ref_scan_hits` produces no warn output
- `test_cmd_merge_renders_ref_scan_hits_to_stderr` — same for merge
- `test_cmd_split_dry_run_renders_ref_scan_hits` — dry-run path also renders hits

## Acceptance criteria

- `NarrowResult`, `SplitResult`, and `MergeResult` each have a `ref_scan_hits: list[RefSweepHit]` field with `field(default_factory=list)`
- After `scope_out_step` applies, `ScopeOutResult.body_sweep_hits` includes hits from both the plan body and surviving detail files (not plan body only)
- After `scope_out_step` applies, carved-title hits from the plan body still appear in `ScopeOutResult.body_sweep_hits`
- After `scope_out_step` on the recommend (non-apply) path, `ScopeOutResult.body_sweep_hits` is populated with id-reference hits from surviving detail files and the plan body
- After `split_step` real run, `SplitResult.ref_scan_hits` contains entries for `step N` references in surviving detail files or plan body where N shifted
- After `split_step` dry-run, same, with no disk mutations
- After `merge_steps` real run, `MergeResult.ref_scan_hits` contains entries for folded or shifted id references in surviving detail files or plan body
- `cmd_split` and `cmd_merge` print each `RefSweepHit` to stderr in `L<line> [<kind>] <detail>: <line>` format after the success message, and produce no output when `ref_scan_hits` is empty
- `cmd_split` also renders hits on the dry-run path, after the step-plan preview
- No file content is modified; the scan is read-only and the report is stderr-only
- All tests in `tests/test_scope_out.py`, `tests/test_detail.py`, and `tests/cli/test_authoring_cmds.py` added by this step are green

## Applicable guardrails

- The plan's "## Out of scope" and scope guardrails prohibit prose rewriting. The scan calls here are read-only; nothing in this step edits any file's content (plan body, detail files, or seed files). `scan_step_refs` returns hits; no rewrite logic is added.
- The plan's scope fence restricts this to the surviving-reference report, not the detail-file heading rewrite (that is step 2). Do not expand the scan to also modify file content.
- The plan's audit guardrails require purely deterministic text scanning — no model calls. `scan_step_refs` is a stdlib-only leaf. This step adds no backend invocations.

## Deferred

- Rendering `RefSweepHit.path` as a filename prefix in `cmd_split`/`cmd_merge` output — the split/merge scan covers multiple files so a path prefix aids navigation; the step specifies the existing scope-out format without it, so this is a follow-up usability improvement, not part of this step
- Narrowing `find_scope_out_body_hits` to title-only as a cleanup — the function may still be called in a reduced form after this step; a full cleanup that removes the id-scanning loop is a separate consolidation (routes to `BACKLOG.md`)
- Prose rewriting for `step N` references — the ambiguity policy (a reference may mean either half of a split) is unresolved; the report from this step informs whether a rewriter is needed
