> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Add `--commit` flag to `reconcile-code` and wire commits in both execution paths

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds `--commit` to the `reconcile-code` argparse registration in `plan_tool/cli/run_cmd.py` and wires the commit in `plan_tool/cli/reconcile.py`. For the single-step path, a git-status baseline is captured before `_run_run_reconcile_step`, the delta is computed after, and `commit_all` is called with `plan_commit_footprint` plus the delta paths. For the `--all` sweep, a single baseline brackets the entire `_cmd_run_reconcile_all` loop and one commit lands after all steps finish — one commit per verb invocation, not per step. A clean-tree gate fires at the entry of `_cmd_run_reconcile` before any work starts, mirroring step 1's gate in `review_cmd.py`. The flag defaults to off, is read with `getattr`, and is a no-op under `--dry-run`. Regenerating `docs/cli/reconcile-code.md` and updating `tests/cli/package_surface_help.golden.txt` are the only doc/golden changes.

## Table of Contents

- [Why](#why) — what is missing today and why it matters
- [Files (creates vs edits)](#files-creates-vs-edits) — which files this step touches
- [Implementation](#implementation) — approach and design decisions
- [Tests](#tests) — test cases added by this step
- [Acceptance criteria](#acceptance-criteria) — observable outcomes a reviewer can check
- [References](#references) — relevant docs
- [Applicable guardrails](#applicable-guardrails) — scope constraints from the plan
- [Deferred](#deferred) — explicitly excluded work

## Why

`reconcile-code` leaves its Claude-authored edits and saved run-reconcile report as uncommitted working-tree changes. An operator who wants those changes in a commit must run `git add` and `git commit` by hand. Every other verb that writes durable artifacts (`detail`, `run`, `completeness-audit`, `manifest sweep`, and after step 1 `reconcile-plan`) already supports `--commit`. Adding it to `reconcile-code` closes the last gap: a scripted or unattended run can land a clean commit without a follow-up step.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `plan_tool/cli/run_cmd.py` — register `--commit` on `p_reconcile_code`
  - `plan_tool/cli/reconcile.py` — add clean-tree gate in `_cmd_run_reconcile`; add baseline/delta/commit logic in both `_cmd_run_reconcile` (single-step path) and `_cmd_run_reconcile_all` (`--all` path); add required imports
  - `docs/cli/reconcile-code.md` — regenerated; must include `--commit` in the usage line and options table
  - `tests/cli/package_surface_help.golden.txt` — updated to reflect the new flag in `reconcile-code --help` output

## Implementation

### What must be true when this step is done

- `plan-tool reconcile-code <name> --commit` commits the plan's footprint plus Claude's edits after the reconcile step finishes.
- `plan-tool reconcile-code <name> --all --commit` commits once after all steps finish — not once per step.
- Both paths refuse with `rc=2` before any work starts if the working tree is dirty and `--commit` is set, unless `--dry-run` is also set.
- Under `--dry-run`, `--commit` is accepted but the gate and the commit are both skipped (nothing is written, so nothing to commit).
- The flag defaults to off. Hand-built `Namespace` objects that omit `commit` continue to work: read the flag with `getattr(args, "commit", False)`.

### Argparse registration in `run_cmd.py`

Add one `add_argument` call on `p_reconcile_code`, after the last existing `add_argument` block (before the registration dict is returned). Model the shape on step 1's `reconcile-plan` registration and on `authoring.py`'s `--commit` text for `detail`, but state the per-verb (not per-step) semantics explicitly. Suggested help text:

> "after the reconcile finishes, commit the plan file, the plan's `plan-details/<slug>/` directory, the detail files and lessons log the plan declares, the files under `.plan-tool/` that `.gitignore` does not exclude, and any files Claude changed during the reconcile run, with subject `plan(<slug>): reconcile-code — reconcile edits and saved report`. For `--all`, one commit lands after all steps finish rather than one per step — contrast with `run --commit`, which commits after each green step. Requires a clean working tree up front; off by default; ignored under `--dry-run`."

### New imports in `reconcile.py`

`reconcile.py` does not currently import commit helpers or `changed_paths_or_none`. Add:

```python
from plan_tool.cli.commit_footprint import commit_state_ignore, plan_commit_footprint
from plan_tool.cli.gitcommit import CommitOutcome, commit_all, working_tree_dirty as _working_tree_dirty
from plan_tool.git_state import changed_paths_or_none
```

These are all leaf modules; adding them to `reconcile.py` does not create a cycle. `git_state` is already imported in `run_cmd.py`. `commit_footprint` and `gitcommit` are already imported there too — `reconcile.py` gaining them is a parallel import, not a new dependency edge.

### Clean-tree gate in `_cmd_run_reconcile`

Place the gate at the top of `_cmd_run_reconcile` before the `--all` dispatch and before any step resolution. The gate is identical in shape to the one step 1 specifies for `review_cmd.py`:

```python
if getattr(args, "commit", False) and not getattr(args, "dry_run", False):
    commit_state_ignore(ctx.repo_root)
    if _working_tree_dirty(ctx.repo_root):
        error("--commit requires a clean working tree (commit or stash your changes first).")
        return 2
```

This single gate covers both the single-step and `--all` paths without duplicating the check inside `_cmd_run_reconcile_all`.

### Baseline/delta/commit — single-step path

After the gate, still inside `_cmd_run_reconcile`, before the call to `_run_run_reconcile_step`:

1. Capture baseline: `baseline = changed_paths_or_none(ctx.repo_root)` — an empty set means clean tree; `None` means git is unreadable (treat as empty to avoid blocking the commit).
2. Call `_run_run_reconcile_step(...)` as today.
3. If `getattr(args, "commit", False)` and not `getattr(args, "dry_run", False)`:
   - Compute after: `after = changed_paths_or_none(ctx.repo_root)`.
   - Delta: `delta = (after or set()) - (baseline or set())`.
   - Build path list: `plan_commit_footprint(ctx.repo_root, plan_path)` plus `[ctx.repo_root / p for p in sorted(delta)]`.
   - Call `commit_all(ctx.repo_root, f"plan({slug}): reconcile-code — reconcile edits and saved report", paths)`.
   - The `slug` comes from `plan_path.stem` (the filename without extension), consistent with how other callers derive it.

`commit_all` returns a `CommitOutcome`; when `.committed` is False nothing changed, which is fine — no error is needed.

### Baseline/delta/commit — `--all` path in `_cmd_run_reconcile_all`

Place the baseline capture at the top of `_cmd_run_reconcile_all`, before the step loop. Place the commit after the loop, using the same delta computation:

1. `if getattr(args, "commit", False) and not getattr(args, "dry_run", False): baseline = changed_paths_or_none(ctx.repo_root)` (else `baseline = None`).
2. Run the step loop unchanged.
3. After the loop: if `commit` is on, compute delta, build path list, call `commit_all` once with subject `f"plan({slug}): reconcile-code — reconcile edits and saved report"`.

This matches the "one commit per verb invocation" requirement for `--all`. The gate already fired in `_cmd_run_reconcile`, so no second gate is needed here.

### `--no-save --commit` skips the commit

When `--no-save` is set, `_save_and_walk_run_reconcile` skips writing the saved report, so the commit cannot include "the edits and the saved report" as the plan's acceptance criterion requires. In that case, skip the `commit_all` call entirely — treat the commit as a no-op when `--no-save` is active. Do not commit code edits alone. The gate and baseline logic should still be short-circuited: if `no_save` is True, treat `commit` as False for all purposes in `_cmd_run_reconcile` and `_cmd_run_reconcile_all`.

### Why not commit per-step inside `_run_run_reconcile_step`

`run --commit` commits per-step because the test-authoring gate depends on a clean per-step baseline to detect which test files each step touched. `reconcile-code` has no equivalent gate — its `--commit` is purely for operator convenience, so one commit per verb invocation is the right granularity. This is stated in the help text.

### Generating `docs/cli/reconcile-code.md` and the golden file

After the argparse registration is in place, regenerate the reference doc with:

```
python -m plan_tool.cli_reference --write
```

Then update `tests/cli/package_surface_help.golden.txt` to match `plan-tool reconcile-code --help` output. These two are drift-guarded by `tests/cli/test_cli_reference.py`; the golden file update is required to keep the test suite green.

## Tests

This step's test footprint is limited to two argparse-registration unit tests in `tests/cli/test_run_cmd.py`. All commit-behavior integration tests (gate, delta, commit subject, `--all` sweep, dry-run) are owned by step 3, which writes them in `tests/cli/test_reconcile_engine.py::TestReconcileCodeCommitFlag` — step 3 depends on this step's argparse registration being present first.

### Tests for this step

**In `tests/cli/test_run_cmd.py`:**

- `test_reconcile_code_commit_flag_registered` — argparse parses `--commit` and sets `args.commit = True`; confirms `getattr(args, "commit", False)` is True when passed and False when omitted
- `test_reconcile_code_commit_flag_absent_defaults_false` — a hand-built `Namespace` without `commit` does not raise `AttributeError` in the handler; `getattr` returns False

Both tests must be green before this step is considered done. The full commit-behavior matrix is verified in step 3.

## Acceptance criteria

- `plan-tool reconcile-code <name> --commit` exits 0 and leaves a git commit whose message is `plan(<slug>): reconcile-code — reconcile edits and saved report` after a successful single-step reconcile.
- `plan-tool reconcile-code <name> --all --commit` exits 0 and leaves exactly one git commit after all steps finish.
- `plan-tool reconcile-code <name> --commit` on a dirty working tree exits 2 and makes no Claude call.
- `plan-tool reconcile-code <name> --commit --dry-run` exits 0 (or the dry-run rc), does not check the working tree, and does not create a commit.
- `plan-tool reconcile-code <name>` (no `--commit`) behaves identically to today — no commit, no dirty-tree check.
- `plan-tool reconcile-code <name> --no-save --commit` on a clean tree returns rc=0 and the git commit count is unchanged (the commit is skipped when the saved report is suppressed; code edits remain uncommitted).
- `python -m plan_tool.cli_reference --write` regenerates `docs/cli/reconcile-code.md` with `--commit` in the usage line and options table.
- `tests/cli/test_cli_reference.py` passes (golden file is current).
- Both argparse-registration unit tests listed above are green.
- `uv run pytest tests/ -q -n auto` passes with no regressions.

## References

- [argparse — Parser for command-line options, arguments and sub-commands](https://docs.python.org/3/library/argparse.html) — `add_argument`, `store_true`, and `BooleanOptionalAction` for the flag registration.
- [git-commit Documentation](https://git-scm.com/docs/git-commit) — pathspec-limited commits used by `commit_all`.
- [pytest Documentation — How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) — `tmp_path` and fixture composition for hermetic tests verifying commit behavior.

## Applicable guardrails

- The plan's "## Out of scope" and "## Scope guardrails" restrict this step to `reconcile-code` only; no other verb gains the flag here.
- The plan's "## Scope guardrails" preserve `run`'s per-step commit semantics and the clean-tree precondition exactly as they are; this step does not change either.
- The plan's "## Expected placement" names `commit_all` as the commit helper to use — do not introduce a second commit path.

## Deferred

- Per-step commits inside `--all` (one commit per step rather than one per verb) — the plan specifies per-verb granularity for reconcile-code; a per-step variant would need its own scope decision.
- Commit support for `create`, `split`, `merge`, `scope-out`, or `annotate` — no orphaned-file gap has been observed on those verbs; each requires its own decision about what one commit contains, per the plan's "## Out of scope" entry.
