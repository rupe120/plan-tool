> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Add shared heading-rewrite and reference-scan helper

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step creates `plan_tool/renumber_refs.py`, a new leaf module with two functions: one that rewrites the `# Step N — <title>` heading on line 1 of a detail file to a new step id (leaving everything else byte-for-byte unchanged), and one that scans a list of files for `step N` / `steps A–B` prose references to any id in an old-to-new map, returning hits classified as `shifted-id` or `carved-id`. It also narrows `scope_out.py:find_scope_out_body_hits` to call the shared scanner internally, then layer the existing `carved-title` logic on top. `BodySweepHit` and the `carved-title` kind stay in `scope_out.py`; the new module returns its own minimal hit type. When done, `scope_out.py`'s body-sweep behavior is unchanged from the caller's perspective, and the two reusable primitives are ready for the split and merge executors to call directly.

## Table of Contents

- [Summary](#summary) — what this step delivers
- [Why](#why) — why the shared module is needed now
- [Files (creates vs edits)](#files-creates-vs-edits) — new module and edit to scope_out
- [Implementation](#implementation) — the two functions, the extraction, and design decisions
- [Tests](#tests) — test roster
- [Acceptance criteria](#acceptance-criteria) — observable checks
- [Applicable guardrails](#applicable-guardrails) — scope constraints from the plan fence
- [Deferred](#deferred) — explicitly excluded work

## Why

`scope_out.py:find_scope_out_body_hits` already knows how to find `step N` prose references to carved and shifted ids. The split and merge executors need that same scan over both the plan body and the renamed detail files, but they can't call `find_scope_out_body_hits` without picking up the `carved-title` parameter and the `carved-id`-carrying `BodySweepHit` type, both of which are scope-out-specific. Without a shared module, each executor duplicates the scan, re-defines `_STEP_REF_RE`, and the reference-detection rule forks. The heading rewriter belongs in the same module because heading repair and reference reporting are the two operations every renumber caller needs right after files are moved.

## Files (creates vs edits)

**New files:**
- `plan_tool/renumber_refs.py` — the shared leaf module

**Existing files (edits only):**
- `plan_tool/scope_out.py` — move `_STEP_REF_RE` import to `renumber_refs.py`, re-import it from there, and narrow the `shifted-id` / `carved-id` scan inside `find_scope_out_body_hits` to call `scan_step_refs` internally

## Implementation

### New module: `plan_tool/renumber_refs.py`

This module must be a **cycle-free leaf**: it may import stdlib only (no first-party imports). Both functions are pure deterministic operations over text and paths — no model calls, no plan schema, no frontmatter parsing.

#### Minimal hit type

Define a frozen dataclass `RefSweepHit` with these fields:
- `kind: str` — `"shifted-id"` or `"carved-id"`
- `old_id: int` — the step id found in the text
- `new_id: int | None` — the destination id for a shifted hit; `None` for carved
- `path: Path` — which file the hit came from
- `line_no: int` — 1-indexed
- `line: str` — the stripped line text

This is narrower than `BodySweepHit` (no `detail` narrative string, no title match). Keeping them separate avoids widening `BodySweepHit`'s contract with fields that scope-out doesn't use, and avoids scope-out depending on the new module's type.

#### `scan_step_refs`

```python
def scan_step_refs(
    files: Sequence[Path],
    *,
    old_to_new: Mapping[int, int | None],
) -> list[RefSweepHit]:
```

- `old_to_new` maps every old step id of interest to its new id (`None` for carved).
- For each file, read as UTF-8. For each line, run `_STEP_REF_RE.finditer(line)` and check `int(m.group(1))` against `old_to_new`. Classify as `shifted-id` when the value is a non-None int, `carved-id` when it is `None`.
- Use a `seen: set[tuple[Path, str, str, int]]` keyed on `(path, kind, str(old_id), line_no)` to skip duplicate matches on the same line (the `finditer` loop can match multiple occurrences of the same id on one line).
- Return the hits in file-then-line order. Files that don't exist are silently skipped (a split caller may pass a not-yet-renamed path; absence means no references).

Move `_STEP_REF_RE = re.compile(r"(?i)\bsteps?\s+(\d+)\b")` from `scope_out.py` into this module. After moving, re-import it in `scope_out.py` with `from plan_tool.renumber_refs import _STEP_REF_RE` — the leading underscore signals internal use but preserves the existing reference in scope_out without touching all its call sites.

#### `rewrite_detail_h1`

```python
def rewrite_detail_h1(path: Path, *, old_id: int, new_id: int) -> bool:
```

- Read the file as UTF-8 bytes (preserve the original line endings).
- Check whether line 1 matches `^# Step (\d+)\b` and the captured number equals `old_id`. If not, return `False` without writing.
- Replace only the matched digit span with `str(new_id)` and write the file back in-place with the same bytes except that replacement. Use `path.write_bytes(...)` or `path.write_text(..., encoding="utf-8")` — the bytes beyond line 1 are untouched.
- Return `True` on a successful rewrite.

The regex must be anchored to the start of line 1 (not `findall` on the whole file). One way to handle line endings robustly: read the raw text, split on the first newline only (`text.split("\n", 1)`), apply the regex to the first part, and rejoin — this works for both LF and CRLF files. The rewrite is a no-op if the heading already has the target id.

### Narrowing `find_scope_out_body_hits` in `scope_out.py`

Change the `shifted-id` / `carved-id` scan inside `find_scope_out_body_hits` to delegate to `scan_step_refs`:

1. Build `old_to_new` from the function's existing `carved_ids` and `renumber` parameters: `{sid: None for sid in carved_ids} | {old: new for old, new in renumber}`.
2. Call `scan_step_refs([plan_body_as_a_tmp_path_or_inline], old_to_new=old_to_new)` — but the function today receives a `body: str`, not a `Path`. One way: factor the text-scan loop out of `scan_step_refs` into a private `_scan_text` helper that both callers use, so `find_scope_out_body_hits` can call `_scan_text(body, old_to_new)` on the in-memory string and `scan_step_refs` reads files and calls the same helper. This avoids writing a tempfile.
3. Convert the returned `RefSweepHit` objects to `BodySweepHit` objects (mapping `kind`, populating `detail` from the existing format strings, copying `line_no` and `line`).
4. Append the `carved-title` hits exactly as before (the title-regex loop is scope-out-specific and stays).

The external behavior of `find_scope_out_body_hits` — including the `detail` narrative strings like `"step N (carved out)"` and `"step N (now step M after renumber)"` — must be identical after the narrowing. Existing tests for this function serve as the regression guard.

## Tests

Test file: `tests/test_renumber_refs.py` (new).

### Tests for `rewrite_detail_h1`

- `test_rewrite_detail_h1_replaces_number_on_matching_heading` — heading `# Step 3 — Foo` with `old_id=3, new_id=5` becomes `# Step 5 — Foo`; body below line 1 is unchanged byte-for-byte
- `test_rewrite_detail_h1_no_op_when_heading_does_not_match_pattern` — file beginning with `## Step 3 — Foo` (wrong prefix) returns `False` and file is unchanged
- `test_rewrite_detail_h1_no_op_when_old_id_does_not_match` — heading is `# Step 4 — Foo` but `old_id=3`; returns `False` and file is unchanged
- `test_rewrite_detail_h1_preserves_rest_of_file_byte_for_byte` — file has 20 lines of mixed content; only line 1's number changes
- `test_rewrite_detail_h1_already_at_new_id_is_no_op` — `old_id == new_id`; file not written (returns `False` or `True` with identical content — either is fine, but no write should corrupt the file)

### Tests for `scan_step_refs`

- `test_scan_step_refs_flags_shifted_id` — a file with `"see step 3"` and `old_to_new={3: 5}` returns a `shifted-id` hit with `old_id=3, new_id=5`
- `test_scan_step_refs_flags_carved_id` — `old_to_new={3: None}` returns a `carved-id` hit with `new_id=None`
- `test_scan_step_refs_ignores_unrelated_ids` — id `7` not in `old_to_new` produces no hit
- `test_scan_step_refs_plural_form_steps_N_matches` — `"steps 2–3"` matches `steps 2` as a single hit for id 2 (re-uses `_STEP_REF_RE`'s plural form)
- `test_scan_step_refs_deduplicates_same_id_same_line` — two occurrences of `step 3` on one line produce one hit
- `test_scan_step_refs_missing_file_is_skipped` — a path that does not exist on disk produces no hit and no exception
- `test_scan_step_refs_multiple_files` — hits from two separate files both appear in the result, ordered file-then-line

### Tests for the narrowed `find_scope_out_body_hits`

The existing tests in `tests/test_scope_out.py` for `find_scope_out_body_hits` (`test_find_scope_out_body_hits_flags_carved_shifted_and_title`, `test_find_scope_out_body_hits_title_is_word_boundary`, `test_find_scope_out_body_hits_ignores_unrelated_step_refs`) must remain green without modification — they are the regression guard that the narrowing preserved behavior.

## Acceptance criteria

- `plan_tool/renumber_refs.py` exists on disk with `rewrite_detail_h1` and `scan_step_refs` as public symbols, `RefSweepHit` as a public frozen dataclass, and no first-party imports.
- `_STEP_REF_RE` is defined in `renumber_refs.py` and re-imported in `scope_out.py`; the regex value is unchanged.
- `rewrite_detail_h1(path, old_id=N, new_id=M)` rewrites only the leading `# Step N` number and returns `True`; a file whose line 1 does not match the pattern is left untouched and returns `False`.
- `scan_step_refs(files, old_to_new={3: 5, 7: None})` returns `shifted-id` hits for id 3 and `carved-id` hits for id 7, and no hits for unrelated ids.
- All three existing `find_scope_out_body_hits` tests in `tests/test_scope_out.py` pass without modification.
- All new tests in `tests/test_renumber_refs.py` are green.
- `uv run pytest tests/test_renumber_refs.py tests/test_scope_out.py -q` passes.

## Applicable guardrails

- **Plan "## Scope guardrails" — no prose rewriting**: `scan_step_refs` reports hits; it must not modify any file. `rewrite_detail_h1` rewrites only the `# Step N` number on line 1 of a detail file, never `step N` references in the prose body.
- **Plan "## Audit guardrails" — stop if classification requires a model call**: both functions are deterministic regex scans. If a reference can't be classified from the old-to-new map alone, `scan_step_refs` must skip it, never call a model.
- **Plan "## Out of scope"**: `scan_step_refs` must not rewrite `depends_on` values, execution-order strings, or Deferred/Input ownership bullets. No archived plan files are touched. References by step title are not in scope (title matching stays in `find_scope_out_body_hits` only).
- **Architecture — cycle-free leaf**: `renumber_refs.py` must not import any first-party `plan_tool` module.

## Deferred

- Prose rewriting of `step N` references in detail bodies — the plan scope fence explicitly excludes this; the ambiguity policy (a reference may mean either half of a split step) is undecided.
- References by step title in multi-file scans — `carved-title` logic stays in `find_scope_out_body_hits` only; a shared title scanner is not needed until the split executor is built.
- `steps A–B` range parsing (e.g. `steps 2–4` flagging ids 2, 3, 4) — `_STEP_REF_RE` captures only the first number in a range; this is existing behavior and is not changed here.
