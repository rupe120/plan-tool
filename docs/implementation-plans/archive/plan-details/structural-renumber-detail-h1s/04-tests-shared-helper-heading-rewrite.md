> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Tests for the shared helper, heading rewrite integration, and reference scan integration

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step creates `tests/test_renumber_refs.py` with unit tests for both functions in `plan_tool/renumber_refs.py`, and adds `@pytest.mark.integration` classes to `tests/test_scope_out.py` and `tests/test_detail.py` for end-to-end heading-rewrite and reference-scan coverage across the three verbs. The unit tests pin heading rewrite on a match, no-op on a non-match, byte-preservation of non-heading content, and reference scanning for shifted and carved ids with correct hit kinds and line numbers. Each integration test builds a fixture plan with real detail files carrying `# Step N — <title>` headings and `step N` prose cross-references, runs the verb, and asserts that migrated headings match the new ids, that all stale references appear in `ref_scan_hits`, and that file prose outside the renamed headings is byte-unchanged. The key design decision is building minimal fixture plans that provoke both a heading rewrite and at least one reference hit, without duplicating the verb's existing fixture helpers unnecessarily.

## Table of Contents

- [Summary](#summary) — what this step delivers
- [Why](#why) — why pinning these contracts now matters
- [Input](#input) — contracts from steps 1–3 this step pins
- [Files (creates vs edits)](#files-creates-vs-edits) — new test file and two additions
- [Implementation](#implementation) — fixture design and test-roster rationale
- [Tests](#tests) — test roster
- [Acceptance criteria](#acceptance-criteria) — observable checks
- [Applicable guardrails](#applicable-guardrails) — scope constraints
- [Deferred](#deferred) — explicitly excluded work

## Why

Steps 1–3 add three new contracts: `rewrite_detail_h1` and `scan_step_refs` in `plan_tool/renumber_refs.py`, `heading_rewrites` fields on the three result types, and `ref_scan_hits` fields on those same types. Without tests pinning these contracts, a future change can silently break the heading-rewrite id match, the byte-preservation invariant, the scanner's hit classification or line-number accounting, or the wiring that propagates hits into the result. Integration tests are also the only way to confirm that the full verb path — rename, rewrite, scan, populate result — stays connected after any internal refactor to the migrate helpers.

## Input

This step depends on the following contracts delivered by steps 1–3.

**Step 1 — `plan_tool/renumber_refs.py`**
- `rewrite_detail_h1(path: Path, *, old_id: int, new_id: int) -> bool` — rewrites `# Step N — <title>` on line 1 when N equals `old_id`; returns `True` on a match, `False` otherwise.
- `scan_step_refs(files: Sequence[Path], *, old_to_new: Mapping[int, int | None]) -> list[RefSweepHit]` — scans each file for `step N` / `steps A–B` patterns where N (or A or B) is a key in `old_to_new`.
- `RefSweepHit` frozen dataclass: `kind` (`"shifted-id"` or `"carved-id"`), `old_id: int`, `new_id: int | None` (`None` for carved), `path: Path`, `line_no: int`, `line: str`.
- Step 1 also narrows `plan_tool/scope_out.py:find_scope_out_body_hits` to call `scan_step_refs` internally; the existing `body_sweep_hits` on `ScopeOutResult` now includes `shifted-id` and `carved-id` hits alongside `carved-title` hits.

**Step 2 — `plan_tool/detail.py` and `plan_tool/scope_out.py`**
- `SplitResult.heading_rewrites: list[Path]` — paths of detail files whose headings were rewritten.
- `MergeResult.heading_rewrites: list[Path]`.
- `NarrowResult.heading_rewrites: list[Path]`.

**Step 3 — `plan_tool/detail.py` and `plan_tool/scope_out.py`**
- `SplitResult.ref_scan_hits: list[RefSweepHit]`.
- `MergeResult.ref_scan_hits: list[RefSweepHit]`.
- `NarrowResult.ref_scan_hits: list[RefSweepHit]`.

Verify that `plan_tool/renumber_refs.py` exists and exports all three names before writing any tests that import them.

## Files (creates vs edits)

**New files:**
- `tests/test_renumber_refs.py` — unit tests for `plan_tool/renumber_refs.py`

**Existing files (edits only):**
- `tests/test_scope_out.py` — add one `@pytest.mark.integration` class for the scope-out end-to-end heading and ref-scan test.
- `tests/test_detail.py` — add two `@pytest.mark.integration` classes for split and merge end-to-end heading and ref-scan tests. **This file is not in the declared `files:` list; it is added here because split and merge tests live there and the step description requires coverage of all three verbs.**

## Implementation

### Unit tests — `tests/test_renumber_refs.py`

Import directly from `plan_tool.renumber_refs`. All tests are plain (unmarked), fast, and free of plan-schema or detail-module imports.

**Class `TestRewriteDetailH1`**

The function rewrites only the first line and must leave every other byte unchanged. Three behaviors to pin:

- **Match and rewrite.** Write a file whose first line is `# Step 2 — Build core\n` followed by arbitrary prose. Call `rewrite_detail_h1(path, old_id=2, new_id=5)`. Assert the return is `True`. Assert the file's new first line is `# Step 5 — Build core`. The title token ` — Build core` must be preserved exactly.
- **No-op on id mismatch.** Write the same file. Call with `old_id=3` (not matching the actual id 2). Assert the return is `False` and the file is unchanged.
- **Byte-preservation.** Write a multi-line file (heading + at least three lines of prose). After a successful rewrite, assert that every byte from the first newline to the end of the file is byte-identical to the original content from the first newline onward. This pins the invariant explicitly — the test name should state it (`test_rewrite_preserves_all_bytes_after_the_heading_line`).

**Class `TestScanStepRefs`**

The function must classify hits correctly and report accurate 1-based line numbers.

- **Shifted-id hit.** Write a file containing `step 3` on line 2. Call with `old_to_new={3: 5}`. Assert the result contains one `RefSweepHit(kind="shifted-id", old_id=3, new_id=5, line_no=2)`. Check `path` and `line` as well.
- **Carved-id hit.** Write a file containing `step 2` on line 1. Call with `old_to_new={2: None}`. Assert `kind="carved-id"` and `new_id is None`.
- **Id not in map produces no hit.** Write a file containing `step 7`. Call with `old_to_new={3: 5}`. Assert the result is empty.
- **Line number is 1-indexed.** Write a three-line file where the match appears on line 3. Assert `line_no=3`.

### Integration tests — scope-out (`tests/test_scope_out.py`)

Add a class `TestScopeOutHeadingAndRefScan` marked `@pytest.mark.integration`.

**Fixture design.** Use the existing module-level helpers `_mk_step`, `_mk_plan`, `_write_plan_file`. Build a 3-step plan. Give step 2 a title that also appears as a prose reference in the plan body (this exercises the `carved-title` path). Write a detail file for step 3 at `<tmp_path>/plan-details/<slug>/03-after.md` whose first line is `# Step 3 — After` and whose body contains the text `step 2` (a carved-id reference). The plan body must also mention step 2's title verbatim so a `carved-title` hit fires.

**Call.** `scope_out_step(plan_path, carved_id=2, repo_root=tmp_path, allow_scope_out=True, yes=True)`.

**Assertions:**
- `result.outcome` is `"applied"`.
- `result.narrow.heading_rewrites` contains the path of the renamed detail file (what was `03-after.md` is now `02-after.md`).
- Reading the renamed file's first line yields `# Step 2 — After`.
- `result.narrow.ref_scan_hits` contains a hit with `kind="carved-id"` and `old_id=2` (from `03-after.md`'s body, which said `step 2`).
- `result.body_sweep_hits` contains at least one hit with `kind="carved-title"` (from the plan body's mention of step 2's title).
- The content of the renamed file after line 1 is byte-identical to the original `03-after.md` content after line 1.

The fixture plan body is the natural place for the `carved-title` prose. `_write_plan_file` accepts a `body=` argument; pass a body that contains step 2's title.

### Integration tests — split (`tests/test_detail.py`)

Add a class `TestSplitHeadingAndRefScan` marked `@pytest.mark.integration`.

**Fixture design.** Build a 3-step plan. Give step 2 a detail file at `plan-details/<slug>/02-build.md` whose first line is `# Step 2 — Build` and whose body contains `step 3`. Give step 3 a detail file at `plan-details/<slug>/03-wire.md` whose first line is `# Step 3 — Wire` and a minimal body. Write these files directly with `path.write_text(...)` after constructing the plan. Create a git-init-free `tmp_path`-based `repo_root` as the existing split tests do.

**Call.** `split_step(plan_path, target_id=2, new_titles=["Build A", "Build B"], repo_root=tmp_path, author_details=False)`.

**Assertions:**
- After the split, what was step 3 is renumbered to step 4. The file `03-wire.md` becomes `04-wire.md`.
- `result.heading_rewrites` contains the path of `04-wire.md`.
- Reading `04-wire.md`'s first line yields `# Step 4 — Wire`.
- `result.ref_scan_hits` contains a hit with `kind="shifted-id"`, `old_id=3`, `new_id=4`, sourced from `02-build.md` (which still contains `step 3`).
- The content of `04-wire.md` after line 1 is byte-identical to the original `03-wire.md` content after line 1.

One way to locate the detail directory slug: derive it from the plan filename with the same logic `detail.py` uses (the `_plan_slug` function), or write the fixture files at the path you know the verb will look for them (matching the slug derived from the plan filename you chose).

### Integration tests — merge (`tests/test_detail.py`)

Add a class `TestMergeHeadingAndRefScan` marked `@pytest.mark.integration`.

**Fixture design.** Build a 4-step plan. Merge steps 2 and 3 into step 2 (`merge_ids=[2, 3]`). After the merge, the folded step 3 is gone and former step 4 becomes step 3. Give step 4 a detail file at `plan-details/<slug>/04-post.md` whose first line is `# Step 4 — Post` and whose body contains `step 2` (not stale — step 2 still exists). Put both `step 3` and `step 4` in the plan body so the ref scan has something to find.

**Call.** `merge_steps(plan_path, merge_ids=[2, 3], repo_root=tmp_path, author_details=False)`.

**Assertions:**
- `result.heading_rewrites` contains the path of the renamed file (what was `04-post.md` is now `03-post.md`).
- Reading `03-post.md`'s first line yields `# Step 3 — Post`.
- `result.ref_scan_hits` contains a hit with `kind="carved-id"` and `old_id=3` (the folded step, now gone) sourced from the plan body.
- `result.ref_scan_hits` contains a hit with `kind="shifted-id"`, `old_id=4`, `new_id=3` sourced from the plan body.
- The content of `03-post.md` after line 1 is byte-identical to the original `04-post.md` content after line 1.

## Tests

### Tests for this step

**`tests/test_renumber_refs.py`** (unmarked):

- `TestRewriteDetailH1::test_matching_h1_is_rewritten_and_returns_true` — heading with old_id is updated to new_id, function returns True
- `TestRewriteDetailH1::test_non_matching_h1_is_a_noop_and_returns_false` — heading with a different step number is left unchanged, function returns False
- `TestRewriteDetailH1::test_rewrite_preserves_all_bytes_after_the_heading_line` — every byte following the first newline is byte-identical before and after the rewrite; pins the byte-preservation invariant explicitly
- `TestScanStepRefs::test_shifted_id_hit_has_correct_kind_old_id_new_id_and_line_no` — a file containing `step 3` with `old_to_new={3: 5}` produces a hit with `kind="shifted-id"`, `old_id=3`, `new_id=5`, correct `line_no`
- `TestScanStepRefs::test_carved_id_hit_has_kind_carved_id_and_new_id_none` — a file containing `step 2` with `old_to_new={2: None}` produces a hit with `kind="carved-id"` and `new_id is None`
- `TestScanStepRefs::test_id_not_in_map_produces_no_hit` — an id absent from `old_to_new` does not appear in results
- `TestScanStepRefs::test_line_no_is_one_indexed` — a match on the third line of the file reports `line_no=3`

**`tests/test_scope_out.py`** (`@pytest.mark.integration`):

- `TestScopeOutHeadingAndRefScan::test_carved_step_detail_heading_is_updated_to_new_id` — after scope-out, the surviving detail file's first line names the new id
- `TestScopeOutHeadingAndRefScan::test_narrow_heading_rewrites_contains_renamed_file` — `result.narrow.heading_rewrites` lists the renamed path
- `TestScopeOutHeadingAndRefScan::test_carved_id_ref_in_detail_body_appears_in_ref_scan_hits` — a `step N` reference to the carved id in the surviving detail file is in `result.narrow.ref_scan_hits` with `kind="carved-id"`
- `TestScopeOutHeadingAndRefScan::test_carved_title_hit_still_appears_in_body_sweep_hits` — the plan body's prose mention of the carved step's title produces a `carved-title` hit in `result.body_sweep_hits`
- `TestScopeOutHeadingAndRefScan::test_prose_after_heading_is_byte_unchanged` — content following line 1 of the renamed detail file is byte-identical to the original

**`tests/test_detail.py`** (`@pytest.mark.integration`):

- `TestSplitHeadingAndRefScan::test_downstream_detail_heading_is_renumbered_after_split` — after splitting, a downstream detail file's first line names its new step id
- `TestSplitHeadingAndRefScan::test_heading_rewrites_contains_the_renamed_downstream_file` — `result.heading_rewrites` lists the renamed path
- `TestSplitHeadingAndRefScan::test_ref_to_downstream_step_in_target_detail_body_appears_in_ref_scan_hits` — a `step N` reference in the split target's detail body pointing to the now-shifted downstream step is in `result.ref_scan_hits`
- `TestSplitHeadingAndRefScan::test_prose_after_heading_is_byte_unchanged_in_downstream_file` — content following line 1 of the renamed file is byte-identical to the original
- `TestMergeHeadingAndRefScan::test_downstream_detail_heading_is_renumbered_after_merge` — after merging, a downstream detail file's first line names its new step id
- `TestMergeHeadingAndRefScan::test_heading_rewrites_contains_the_renamed_downstream_file` — `result.heading_rewrites` lists the renamed path
- `TestMergeHeadingAndRefScan::test_folded_step_ref_in_plan_body_appears_as_carved_id_hit` — a plan-body `step N` reference to the folded step is in `result.ref_scan_hits` with `kind="carved-id"`
- `TestMergeHeadingAndRefScan::test_shifted_step_ref_in_plan_body_appears_as_shifted_id_hit` — a plan-body `step N` reference to a downstream step that shifted is in `result.ref_scan_hits` with `kind="shifted-id"` and correct `new_id`
- `TestMergeHeadingAndRefScan::test_prose_after_heading_is_byte_unchanged_in_downstream_file` — content following line 1 of the renamed file is byte-identical to the original

All tests in the step must pass before the step is complete.

## Acceptance criteria

- `tests/test_renumber_refs.py` exists and all seven tests in it pass.
- `uv run pytest tests/test_renumber_refs.py -q` exits zero.
- `uv run pytest tests/test_scope_out.py -m integration -q` exits zero and includes the new `TestScopeOutHeadingAndRefScan` class.
- `uv run pytest tests/test_detail.py -m integration -k "HeadingAndRefScan" -q` exits zero and covers both new classes.
- Importing `plan_tool.renumber_refs` does not trigger any first-party imports (verify with a `sys.modules` check or by inspection; the module is a stdlib-only leaf per step 1's design).
- After a fixture split, merge, or scope-out, every detail file that was not renamed reads identically to what was written (no accidental mutation of unrelated files).

## Applicable guardrails

- **No prose rewriting** — the plan's scope fence prohibits any change to `step N` references, execution-order strings, or prose in surviving files. These tests cover only reporting of hits, not editing them. No test may assert that file prose was rewritten; it must assert prose was preserved.
- **Deterministic text scanning only** — the plan's audit guardrails prohibit anything requiring a model call to classify a reference. All tests must be fully deterministic; no `allow_real_claude` markers.
- **Files scope** — `tests/test_detail.py` is not in the declared `files:` list (see § Files). The step's outcome requires coverage of split and merge, so it is added. If the declared list is authoritative, file a plan amendment; do not silently skip the split and merge integration tests.

## Deferred

- Coverage of `steps A–B` range patterns in `scan_step_refs` — the unit tests cover `step N` only; range patterns are tested here if they already exist in the step 1 implementation, but adding range-pattern-specific tests is deferred to reconcile if the step 1 implementation does not include them.
- Tests for `scan_step_refs` deduplication logic (`seen` set) — the dedup behavior belongs in the unit tests for step 1's helper; if `tests/test_renumber_refs.py` does not already exist with those cases, file a reconcile finding rather than adding a new test class here.
- Integration tests for `dry_run=True` paths — `SplitResult.ref_scan_hits` on a dry-run call; deferred because the ref scan on dry-run paths is an extension of step 3's wiring and belongs in step 3's own test surface.
