> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Add `--commit` flag to `reconcile-plan` and wire commits in both execution paths

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds `--commit` to the `reconcile-plan` argparse registration and wires a single post-verb commit in both of the verb's execution paths: the main walk path (inside `_cmd_review_body`) and the `--refresh` early-return path (inside `cmd_review` before `return rc`). The commit stages the plan's footprint — the same set that `detail --commit` and `run --commit` use — via `commit_all` and `plan_commit_footprint`. A clean-tree gate fires up front in both paths, skipped under `--dry-run`. Regenerating `docs/cli/reconcile-plan.md` and updating `tests/cli/package_surface_help.golden.txt` are the only doc/golden changes.

## Table of Contents

- [Why](#why) — what is missing today and why this matters
- [Files (creates vs edits)](#files-creates-vs-edits) — which files this step touches
- [Implementation](#implementation) — approach and design decisions
- [Tests](#tests) — test cases added by this step
- [Acceptance criteria](#acceptance-criteria) — observable outcomes a reviewer can check
- [References](#references) — relevant docs
- [Applicable guardrails](#applicable-guardrails) — scope constraints from the plan
- [Deferred](#deferred) — explicitly excluded work

## Why

`reconcile-plan` leaves its reconcile edits and saved report as uncommitted working-tree changes. An operator who wants those changes in a commit must run `git add` and `git commit` by hand after the verb finishes. Every other verb that writes durable artifacts (`detail`, `run`, `completeness-audit`, `manifest sweep`) already supports `--commit` to do this automatically. Adding it to `reconcile-plan` closes the gap: a scripted or unattended run can land a clean commit without a follow-up step.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `plan_tool/cli/review_cmd.py` — register `--commit`, add clean-tree gate in `cmd_review`, add commit call in `_cmd_review_body` and in `cmd_review`'s `--refresh` branch
  - `docs/cli/reconcile-plan.md` — regenerated; must include `--commit` in the usage line and options table
  - `tests/cli/package_surface_help.golden.txt` — updated to reflect the new flag in `reconcile-plan --help` output

## Implementation

### What must be true when this step is done

- `plan-tool reconcile-plan <name> --commit` commits the plan's footprint after the walk finishes (or after save when `--no-walk`).
- `plan-tool reconcile-plan <name> --refresh --commit` commits after `--refresh` completes and finds edits to save.
- Both paths refuse with an error and `rc=2` before any work starts if the working tree is dirty and `--commit` is set, unless `--dry-run` is also set.
- Under `--dry-run`, `--commit` is accepted but the gate and the commit are both skipped (nothing is written, so nothing to commit).
- The flag defaults to off. Hand-built test `Namespace` objects that omit `commit` continue to work: read the flag with `getattr(args, "commit", False)`.

### Argparse registration

Add one `add_argument` call to `p_review` in `review_cmd.py:register()`, after the last existing `p_review.add_argument` block (before the `p_review_all` parser is built). Model the help text on `detail --commit` (`authoring.py:3684`) but state the single-commit semantics: one commit for the verb's reconcile edits and saved report, not per-step. Something like:

> "after the reconcile finishes, commit only the plan file, the plan's `plan-details/<slug>/` directory, the detail files and lessons log the plan declares, and the files under `.plan-tool/` that `.gitignore` does not exclude, with subject `plan(<slug>): reconcile-plan — reconcile edits and saved report`. Requires a clean working tree up front; off by default; ignored under `--dry-run`."

### New imports in `review_cmd.py`

The file does not currently import commit helpers. Add at the import block:

```python
from plan_tool.cli.commit_footprint import commit_state_ignore, plan_commit_footprint
from plan_tool.cli.gitcommit import commit_all, working_tree_dirty as _working_tree_dirty
```

(`_working_tree_dirty` follows the naming convention used in `authoring.py` for the same alias.)

### Clean-tree gate — both paths

Gate **before** any work starts in each path, skipped under `--dry-run`. This is the same pattern as `authoring.py:cmd_detail` (lines around 1933–1940):

```python
if getattr(args, "commit", False) and not getattr(args, "dry_run", False):
    commit_state_ignore(ctx.repo_root)
    if _working_tree_dirty(ctx.repo_root):
        error("--commit requires a clean working tree (commit or stash your changes first).")
        return 2
```

**Main walk path** (`cmd_review`): place this block after `path = resolve_plan_for_context(...)` and before the `if getattr(args, "refresh", False):` branch, so it covers both sub-paths without duplicating the gate inside each.

**`--refresh` path**: because the gate fires before the refresh branch is entered (at the shared location above), no second gate is needed inside the refresh `try` block.

### Commit — main walk path (`_cmd_review_body`)

After the walk completes and just before `return 0` at the end of `_cmd_review_body` (line ~941), add a commit call. The commit must only fire when `--commit` is set, not under `--dry-run`, and only when there is something to commit (i.e. the report was saved — `saved_path is not None`). One approach:

```python
if getattr(args, "commit", False) and not result.dry_run and saved_path is not None:
    from plan_tool.detail import _plan_slug as _detail_plan_slug
    slug = _detail_plan_slug(path)
    commit_all(
        ctx.repo_root,
        f"plan({slug}): reconcile-plan — reconcile edits and saved report",
        plan_commit_footprint(ctx.repo_root, path),
    )
```

`commit_all` is a no-op when nothing in the footprint changed (it returns `committed=False` without raising), so a run with no edits that happens to pass `--commit` leaves the working tree unchanged.

The `--no-walk` case naturally falls through to this same point: `_cmd_review_body` returns `0` there too, after save, so the commit fires when the report was saved regardless of whether the walk ran.

### Commit — `--refresh` path (`cmd_review`)

Inside the `try` block of the `--refresh` branch, after `rc = _render_refresh(outcome, args.name)` and before `return rc`, add the commit. Only fire when `rc == 0` (a non-zero return means drift reconcile found issues or failed; committing on failure is wrong), when `--commit` is set, and when `--no-save` is not set (the plan acceptance criterion states that `--commit --no-save` is a no-op):

```python
rc = _render_refresh(outcome, args.name)
if (
    getattr(args, "commit", False)
    and not getattr(args, "no_save", False)
    and rc == 0
):
    from plan_tool.detail import _plan_slug as _detail_plan_slug
    slug = _detail_plan_slug(path)
    commit_all(
        ctx.repo_root,
        f"plan({slug}): reconcile-plan --refresh — reconcile edits and saved report",
        plan_commit_footprint(ctx.repo_root, path),
    )
return rc
```

The `run_logger` finalizer in the `finally` block is unaffected by the commit.

### Regenerate docs and golden file

After implementing the flag, run:

```
python -m plan_tool.cli_reference --write
```

This overwrites `docs/cli/reconcile-plan.md` with the updated flag included. For `tests/cli/package_surface_help.golden.txt`, run `plan-tool --help` and capture its output, or let the drift-guard test (`tests/cli/test_cli_reference.py`) point to the right regeneration command. The golden file must include `--commit` in the `reconcile-plan` help output.

## Tests

Add a `TestReconcilePlanCommit` class to `tests/cli/test_review_cmds.py`. The class mirrors the structure of `TestDetailCommitHelpers` in `tests/cli/test_authoring_cmds.py`. All cases use real git repos via `tmp_path`; the `review_plan_full` / `refresh_plan` backend calls are patched so no Claude subprocess fires.

### Tests for this step

- `test_commit_flag_defaults_false` — `getattr(Namespace(name="x"), "commit", False)` is `False`; confirms hand-built Namespaces with no `commit` key are compatible
- `test_commit_flag_parses_to_true` — `plan-tool reconcile-plan demo --commit` sets `args.commit = True`
- `test_dirty_tree_refused_before_review` — with `--commit` and a dirty repo, `cmd_review` returns `2` without calling `review_plan_full`
- `test_dirty_tree_accepted_under_dry_run` — `--commit --dry-run` with a dirty tree does not refuse (the gate is skipped)
- `test_commit_lands_after_walk_on_clean_tree` — `--commit` on a clean repo with a patched `review_plan_full` that writes a file; asserts HEAD moved after `cmd_review` returns `0`
- `test_commit_does_not_fire_when_no_save` — `--commit --no-save` skips the commit because there is no `saved_path`
- `test_commit_does_not_fire_under_dry_run` — `--commit --dry-run` returns without calling `commit_all` even on a clean tree
- `test_refresh_commit_lands_on_clean_tree_rc_zero` — `--refresh --commit` with a patched `refresh_plan` that writes a file; asserts HEAD moved
- `test_refresh_commit_skipped_on_nonzero_rc` — `--refresh --commit` where `refresh_plan` returns a non-zero outcome; asserts HEAD did not move
- `test_refresh_commit_skipped_when_no_save` — `--refresh --commit --no-save` on a clean repo; asserts HEAD did not move (pins the acceptance criterion that `--commit --no-save` is a no-op in both execution paths)
- `test_commit_is_noop_when_nothing_changed` — `--commit` on a clean repo where the review writes nothing new; asserts HEAD did not move (tests that `commit_all`'s no-op path is safe)

## Acceptance criteria

- `plan-tool reconcile-plan --help` includes `--commit` in its option list.
- `docs/cli/reconcile-plan.md` lists `--commit` in the options table.
- `tests/cli/package_surface_help.golden.txt` matches the updated `--help` output (the drift-guard test passes).
- With `--commit` on a clean tree and a review that saves a report, one new commit appears on `HEAD` after the verb returns.
- With `--commit` and a dirty tree, the verb exits `2` before calling `review_plan_full` or `refresh_plan`.
- With `--commit --dry-run`, the verb runs normally and no commit is created.
- With `--commit --no-save`, no commit is created (the report was not saved).
- With `--refresh --commit` and `rc == 0`, one new commit appears on `HEAD`.
- With `--refresh --commit` and `rc != 0`, no commit is created.
- With `--refresh --commit --no-save`, no commit is created (mirrors the main-path `--no-save` no-op).
- All new tests in `TestReconcilePlanCommit` are green.

## References

- [argparse — `add_argument` and `store_true` actions](https://docs.python.org/3/library/argparse.html) — for registering the new flag
- [git-commit Documentation](https://git-scm.com/docs/git-commit) — covers how `commit_all` shells out to stage and commit a footprint

## Applicable guardrails

- **Plan scope fence** (`## Scope guardrails`): only `reconcile-plan` gains `--commit` in this step. `reconcile-code`, `reconcile-plan-walk`, `verify-all`, and all other verbs are out of scope.
- **Plan out-of-scope list** (`## Out of scope`): `run`'s per-step commits are unaffected; no default is changed.

## Deferred

- `reconcile-code --commit` — the plan's scope assigns each verb to its own step; `reconcile-code` is step 2.
- `reconcile-plan-walk --commit` — walk-only commit is a separate surface and not in this plan's scope.
- Commit subject for the reuse path (where `reuse_path is not None`) — the reuse path in `_cmd_review_body` returns `0` without writing any new files, so there is nothing to commit; no commit call is needed there.
