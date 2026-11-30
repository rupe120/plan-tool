> **Auto-archived**: this plan was swept on 2026-11-30 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Split the saved-revision count out of `audit_round_number`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/completeness_report.py` gains a count-only helper, `saved_audit_revision_count`, that returns the number of distinct audited plan and detail revisions among a plan's saved final completeness sidecars. It takes no current-run revision. `audit_round_number` keeps its signature and its `ValueError` and delegates its counting to the helper. It does not call `list_saved_reviews` itself any more. `tests/test_completeness_report.py` gains cases that pin the helper and its relation to `audit_round_number`. The main design decision is a pure extraction of the loop with one loop kept, so `tests/test_duplication.py` stays at zero duplicate groups and the later `audit-rounds` check has a read-only count to call.

## Table of Contents

- [Why](#why) — what the later check needs and why a copy is not an option
- [Input](#input) — the existing loop and sidecar contract this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — the two files touched
- [Implementation](#implementation) — the extraction, its constraints, and the rejected alternative
- [Tests](#tests) — the new cases and the existing ones that stay untouched
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [References](#references) — docs and code to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves to other steps

## Why

The `audit-rounds` check (a later step in this plan) needs the number of saved audited revisions without a current run to add. Today the only way to get a count is `audit_round_number`, which requires an `audit_revision` and always adds it to the set. Copying its loop into the new reader module would create an exact-duplicate function body, which `tests/test_duplication.py` fails on (baseline is zero groups). Splitting the loop out gives one counting rule with two callers.

## Input

- **The loop being split:** `audit_round_number` in `plan_tool/completeness_report.py`. It iterates `list_saved_reviews(plan_slug, repo_root, plan_path=plan_path)`. It keeps a candidate only if its name ends with `COMPLETENESS_SIDECAR_SUFFIX`, `load_review` succeeds, `is_reusable_audit_sidecar(saved)` is true, and `saved.audit_revision` is truthy. Each kept sidecar adds `_audit_round_key(saved.audit_revision)`, which is the `(plan_digest, detail_bundle_digest)` pair, to a set.
- **The display contract:** `docs/how-to/pipeline/audit.md` § "Round number — display only" states what is and is not counted. The step must leave it true as written, and no edit to that doc is needed.
- **Limit on verification:** the existing tests in `tests/test_completeness_report.py` (the `test_round_number_*` group and its `_round`, `_rev`, `_save_round` helpers) plus the two tests in `tests/test_cli.py` that call the function pin the behavior. Nothing here proves the count matches any other reader, since no other reader exists yet.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/completeness_report.py`: add `saved_audit_revision_count` beside `audit_round_number`; reduce `audit_round_number` to its guard plus a call.
  - `tests/test_completeness_report.py`: add the cases listed under Tests, using the existing `_round_plan`, `_rev`, `_save_round` helpers.

## Implementation

**Required (not free to vary):**

- **One counting loop.** The loop that filters sidecars and collects revision keys exists exactly once, inside the helper. `audit_round_number` must not keep its own copy.
- **Helper contract.** `saved_audit_revision_count(plan_slug, repo_root, plan_path)` returns an `int`. Per the plan, it is count-only and takes no `audit_revision`. It must not raise on an empty plan history. It returns `0` when nothing is counted.
- **Same filtering as today.** Keep the suffix check, the `ReviewLoadError` skip, the `is_reusable_audit_sidecar` check, and the skip of a sidecar with no `audit_revision`. Unreadable sidecars, checkpoints, and sidecars with no audited revision stay uncounted.
- **`audit_round_number` is unchanged from outside.** It keeps its signature (`plan_slug, repo_root, plan_path, *, audit_revision`), its `ValueError("no audited revision to count")` on an empty revision, and the same return value for every input.
- **Read-only.** The helper writes, deletes, and truncates nothing, and makes no model call. It only calls `list_saved_reviews` and `load_review`, as the loop does now.

**Suggested approach (latitude on the how):**

- **One way:** have the helper return the set of keys, and let both callers take `len`. A private `_saved_audit_round_keys(...)` returning `set[tuple[str, str]]` is needed because `audit_round_number` must union the current key into that set before counting. A count-only helper alone cannot tell whether the current revision is already saved, so the helper's count plus one would be wrong when it is. The public count-only helper is then `len(_saved_audit_round_keys(...))`, and `audit_round_number` is `len(_saved_audit_round_keys(...) | {_audit_round_key(audit_revision)})`. The public count-only helper is a one-liner over the set helper, so there is still one loop.
- **Rejected alternative:** a count-only helper that `audit_round_number` calls and adds `1` to. This gives the wrong number when the current revision is already among the saved ones, which the existing test `test_round_number_does_not_count_a_resaved_audit_of_unchanged_input` pins.
- **Rejected alternative:** a second copy of the loop in the new reader module. `tests/test_duplication.py` would fail on it.
- Keep the docstring to a line or two and cite `docs/how-to/pipeline/audit.md` § "Round number — display only", as the current docstring does.

## Tests

Test file: `tests/test_completeness_report.py`. The existing `test_round_number_*` cases stay unedited and keep pinning the display-only behavior.

- `test_saved_revision_count_is_zero_when_no_audit_was_saved` — the helper returns `0` with no saved sidecars and no current revision.
- `test_saved_revision_count_needs_no_current_revision` — with two saved distinct revisions, the helper returns `2` and is called without any `audit_revision` argument.
- `test_round_number_equals_saved_count_when_current_revision_is_already_saved` — with the current revision among the saved ones, `audit_round_number` equals the helper's count. This pins why the helper cannot simply be "count plus one".
- `test_round_number_is_saved_count_plus_one_when_current_revision_is_not_saved` — with a new revision, `audit_round_number` equals the helper's count plus one.
- `test_saved_revision_count_skips_checkpoints_unreadable_and_unrevised_sidecars` — the helper does not count a checkpoint, an unreadable sidecar, or a sidecar with no audited revision. This pins the "deliberately not counted" list from the audit guide on the helper itself, not only through `audit_round_number`. Reuse the existing helpers and mirror how the existing skip tests build their fixtures.
- `test_saved_revision_count_counts_a_resaved_unchanged_revision_once` — two sidecars with the same plan and detail digests give `1`.
- `test_saved_revision_count_writes_nothing` — the set of files under the plan's reports directory is identical before and after the call. This pins the read-only requirement.

### Tests for this step

Every new case above and every existing `test_round_number_*` case in `tests/test_completeness_report.py`, plus the two round-number cases in `tests/test_cli.py` (`test_round_number_is_shown_and_counts_plan_revisions_not_runs`, `test_unavailable_round_number_is_announced_and_changes_nothing_else`), must be green before this step is done. `tests/test_duplication.py` must also stay green. Verify the new cases by mutation: change the helper to count a checkpoint, and confirm the skip case goes red.

## Acceptance criteria

- `saved_audit_revision_count(plan_slug, repo_root, plan_path)` exists in `plan_tool/completeness_report.py` and returns an `int` without taking an audit revision.
- `audit_round_number` returns the same value as before for every input, and still raises `ValueError` on an empty `audit_revision`.
- `audit_round_number` equals the helper's count when the current revision is already saved, and the helper's count plus one when it is not.
- The helper skips unreadable sidecars, checkpoints, and sidecars with no audited revision.
- `list_saved_reviews` is called from one place for this count; `rg 'list_saved_reviews' plan_tool/completeness_report.py` shows no second loop over it for revision keys.
- The existing `test_round_number_*` cases in `tests/test_completeness_report.py` are unedited and green.
- `uv run pytest tests/test_completeness_report.py tests/test_cli.py tests/test_duplication.py -q` passes.
- No file outside the two in scope is edited.

## References

- `plan_tool/completeness_report.py` (`audit_round_number`, `_audit_round_key`, `is_reusable_audit_sidecar`): the code being split.
- `plan_tool/review_persistence.py` (`list_saved_reviews`, `load_review`, `COMPLETENESS_SIDECAR_SUFFIX`): what the loop reads.
- `docs/how-to/pipeline/audit.md` § "Round number — display only": the counting rules the split preserves.
- `tests/test_duplication.py`: the guard that rules out a second copy of the loop.

## Applicable guardrails

- **Writes nothing, no model call:** the plan's "## Scope guardrails" (first bullet) binds this step. The helper only reads saved sidecars. No file is written, deleted, or truncated, so there is nothing destructive to dispose of.
- **Existing exit-code convention:** the plan's "## Scope guardrails" (third bullet) binds this step by not applying to it: the step adds no command and no exit path.
- **Bounded step intent:** this step gives the `audit-rounds` check a read-only count that shares one loop with the display number. It must not change what `audit_round_number` displays or how `plan_mass` and `is_reusable_audit_sidecar` behave.

## Deferred

- **Wiring `audit-rounds` to call the helper** — owned by the later steps that add the questions reader and the checks; this step adds only the helper.
- **Any change to the displayed round number or the audit guide** — out of scope; the behavior is preserved, so the doc stays true as written.
- **Consolidating other loops over `list_saved_reviews` and `load_review`** (for example the `plan_mass` lookup just above `_audit_round_key`) — not needed for this step's outcome. File it in `BACKLOG.md` with machine-verified identity evidence if it is wanted.
