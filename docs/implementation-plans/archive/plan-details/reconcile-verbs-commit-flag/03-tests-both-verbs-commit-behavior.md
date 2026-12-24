> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Add tests for `--commit` behavior in `reconcile-plan` and `reconcile-code`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds ~18 test cases across two existing test files that pin the `--commit` behavior added by steps 1 and 2. `tests/cli/test_review_cmds.py` gets a `TestReconcilePlanCommitFlag` class covering the clean-tree commit, dirty-tree rejection, absent-flag no-op, and dry-run skip paths for `reconcile-plan` (including the `--refresh` variant). `tests/cli/test_reconcile_engine.py` gets a `TestReconcileCodeCommitFlag` class with the same four-way matrix for `reconcile-code`, plus an `--all` sweep case that verifies exactly one commit lands at sweep end and that the commit subject includes code-edited paths alongside the plan footprint. Both classes use a real (not fake) git repo and stub out Claude calls through the existing invoker seams to avoid backend spawns.

## Table of Contents

- [Why](#why) — what these tests pin and why the gap matters
- [Input](#input) — what steps 1 and 2 produce that these tests verify
- [Files (creates vs edits)](#files-creates-vs-edits) — which files this step touches
- [Implementation](#implementation) — approach and design decisions
- [Tests](#tests) — test cases added by this step
- [Acceptance criteria](#acceptance-criteria) — observable outcomes a reviewer can check
- [References](#references) — relevant docs
- [Applicable guardrails](#applicable-guardrails) — scope constraints from the plan
- [Deferred](#deferred) — explicitly excluded work

## Why

Steps 1 and 2 add `--commit` to `reconcile-plan` and `reconcile-code`. Without tests, a future change to either verb's commit logic — a wrong subject string, a missing dirty-tree gate, an accidental per-step commit in the `--all` path — has no early-warning trip wire. The tests also pin the invariant that the two verbs produce different commit subjects, so a copy-paste that forgets to update the verb name stays caught.

## Input

- **Step 1** adds the `--commit` flag and commit wiring in `plan_tool/cli/review_cmd.py:cmd_review` and `plan_tool/cli/review_cmd.py:_cmd_review_body`. The commit subject for the main path is `f"plan({slug}): reconcile-plan — reconcile edits and saved report"` and for the `--refresh` path is `f"plan({slug}): reconcile-plan --refresh — reconcile edits and saved report"`. The clean-tree gate (via `plan_tool/cli/gitcommit.py:working_tree_dirty`) fires before any work in both paths.
- **Step 2** adds the `--commit` flag and commit wiring in `plan_tool/cli/reconcile.py:_cmd_run_reconcile`. The subject is `f"plan({slug}): reconcile-code — reconcile edits and saved report"`. The delta (new/modified paths from Claude's edits during the run) is computed as a diff of `git status` before and after `_run_run_reconcile_step`, then merged with `plan_commit_footprint` before the `commit_all` call. For `--all`, a single baseline is captured before `_cmd_run_reconcile_all`'s loop and one commit lands after all steps finish.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `tests/cli/test_review_cmds.py` — add `TestReconcilePlanCommitFlag` class (approx. 8–10 test methods plus a `_setup_git_plan` helper)
  - `tests/cli/test_reconcile_engine.py` — add `TestReconcileCodeCommitFlag` class (approx. 8–10 test methods plus a `_setup_git_plan` helper)

## Implementation

### Core behavior being pinned

The `--commit` gate has four observable states for each verb: (a) clean tree → commit lands with the right subject; (b) dirty tree → rc=2 before any work; (c) flag absent → no commit; (d) dry-run + flag → gate and commit are both skipped. Both verbs share a fifth case: (g) `--no-save --commit` skips the commit entirely (no saved report means the "edits and report together" invariant cannot be satisfied — the commit is treated as a no-op; reconcile edits remain uncommitted). `reconcile-code` has two more beyond these five: (e) the commit includes code paths Claude edited, not only the plan footprint; (f) `--all` produces exactly one commit, not one per step.

### Real git repo setup

Both `registered_plan` and `tmp_repo` fixtures create a fake `.git` directory with `(tmp_path / ".git").mkdir()`, which is enough for most tests but cannot support real `git commit` calls. Each new test class must initialize a real git repository in a `_setup_git_plan(self, tmp_repo)` helper, following the pattern in `tests/cli/test_authoring_cmds.py:TestDetailCommitHelpers._setup_git_plan`:

1. Remove the fake `.git` with `shutil.rmtree(tmp_repo.root / ".git")`.
2. Initialize a real repo: `git init -q`, `git config user.email`, `git config user.name`.
3. Add the plan via `tmp_repo.add_plan("1-demo", title="Demo")` and write the manifest.
4. Call `ensure_state_ignore(tmp_repo.root)` from `plan_tool.cli.commit_footprint` so `.plan-tool/.gitignore` exists before the initial commit (matches step 1's commit path assumption).
5. Stage and commit everything (`git add -A && git commit -q -m "init"`).

Reuse the module-level `_init_git_repo` and `_git_commit_all` helpers from `tests/cli/test_authoring_cmds.py` as a model, but define local equivalents inside each new test class (or as file-level helpers alongside the new class) since those helpers are not importable from a sibling test file — do not reach across test files for them. `test_reconcile_engine.py` has no git helpers today; add them as module-level functions.

### Stubbing Claude calls

**For `reconcile-plan` tests:** use `_bind_shell_review_invoker_stub` and `_tuple_invoker` (already defined in `tests/cli/test_review_cmds.py`). Pass a minimal valid response — rc=0 and a response string that the reconcile parser will accept (e.g. the `_SEMANTIC_FINDING_STDOUT` constant already in the file, or a simple `"## Findings\n\nNo findings.\n"` body). The invoker stub avoids a real Claude call without changing the file-writing path: the sidecar save still runs, so the working tree is dirty after the verb and the commit has something to include.

Do not pass `--no-save` for the "commit lands" test cases; the commit needs a file to stage. `--no-walk` is fine — it skips the interactive walk but allows the sidecar to be written.

**For `reconcile-code` tests:** use `monkeypatch.setattr("plan_tool.cli.reconcile.run_step", ...)` with a `functools.partial(launcher.run_step, invoker=stub)`, following the pattern in `test_detail_reconcile_unusable_reply_leaves_one_receipt_and_keeps_report_and_exit_code` at line 1286 of `test_reconcile_engine.py`. The stub must write a file that lands outside the plan footprint but inside the working tree (simulating a code edit) so the delta-capture test can confirm it appears in the commit.

### Verifying commit subjects

After a successful commit, run `git log --oneline` via `subprocess.run` and assert the expected subject string appears. This directly verifies the subject rather than calling the commit helper directly. Use `subprocess.run(["git", "status", "--porcelain"], ...).stdout` to assert the working tree is clean after the commit.

For the dirty-tree tests, write a file (e.g. `(tmp_repo.root / "stray.txt").write_text("x\n", ...)`) after the initial commit and before running the verb.

### Commit count as absence proof

For "no commit when flag absent" and "no commit under dry-run": capture the git commit count before (`git rev-list --count HEAD`) and after running the verb, and assert the count is unchanged. This is simpler and more direct than asserting on git log contents.

### `--all` sweep produces one commit

For the `--all` case in `TestReconcileCodeCommitFlag`, stub two steps (each with a step-id-keyed result), run `reconcile-code demo --all --commit`, and check that `git rev-list --count HEAD` increased by exactly 1, not 2. The commit subject must contain `"reconcile-code"` (not `"reconcile-plan"`).

### `getattr` compatibility

The handlers read the flag with `getattr(args, "commit", False)`. Verify this with a parser test: `build_parser().parse_args(["reconcile-plan", "demo", "--commit"]).commit is True` and that a hand-built `argparse.Namespace()` without `commit` does not raise. These are low-cost and already belong in this test class (steps 1 and 2 each listed a `test_commit_flag_parses` and `test_commit_flag_absent_defaults_false` test; those belong here since this step owns all commit behavior tests).

## Tests

### `TestReconcilePlanCommitFlag` (in `tests/cli/test_review_cmds.py`)

- `test_reconcile_plan_commit_flag_parses_to_true` — `build_parser().parse_args(["reconcile-plan", "demo", "--commit"]).commit` is `True`
- `test_reconcile_plan_commit_flag_absent_defaults_false` — a hand-built `Namespace()` without `commit` does not raise `AttributeError` when handled via `getattr`
- `test_reconcile_plan_commit_clean_tree_commits_footprint` — after `reconcile-plan demo --no-walk --commit` on a clean tree with a stubbed invoker, `git log --oneline` contains `"reconcile-plan — reconcile edits and saved report"` and `git status --porcelain` is empty
- `test_reconcile_plan_commit_dirty_tree_refuses_rc2` — writing a stray file before running `reconcile-plan demo --commit` returns rc=2 and stderr contains `"clean working tree"`; `git log --oneline` does not change
- `test_reconcile_plan_no_commit_flag_does_not_commit` — running `reconcile-plan demo --no-walk` without `--commit` leaves the git commit count unchanged
- `test_reconcile_plan_commit_dry_run_skips_gate_and_commit` — `reconcile-plan demo --no-walk --commit --dry-run` returns rc=0, the commit count is unchanged (no commit despite `--commit`), and no dirty-tree rejection occurs even with a stray file present
- `test_reconcile_plan_refresh_commit_commits_footprint` — after `reconcile-plan demo --refresh --commit` with a grounded plan and drift, `git log --oneline` contains `"reconcile-plan --refresh — reconcile edits and saved report"` and working tree is clean
- `test_reconcile_plan_no_save_commit_skips_commit` — `reconcile-plan demo --no-save --commit` on a clean tree returns rc=0 and the git commit count is unchanged (mirrors case (g) for `reconcile-code`; covers both the main walk path and is consistent with the `--refresh` path where `saved_path` would also be `None`)
- `test_reconcile_plan_commit_subject_does_not_contain_reconcile_code` — the commit subject from `reconcile-plan` does not contain the string `"reconcile-code"` (distinguishes the two verbs)

### `TestReconcileCodeCommitFlag` (in `tests/cli/test_reconcile_engine.py`)

- `test_reconcile_code_commit_flag_parses_to_true` — `build_parser().parse_args(["reconcile-code", "demo", "--commit"]).commit` is `True`
- `test_reconcile_code_commit_flag_absent_defaults_false` — a hand-built `Namespace()` without `commit` does not raise via `getattr`
- `test_reconcile_code_commit_clean_tree_commits_footprint_and_code_edits` — after `reconcile-code demo --step 1 --commit` with a stub that writes a file (`src/foo.py`), `git log --oneline` contains `"reconcile-code — reconcile edits and saved report"` and both the plan footprint path and `src/foo.py` are absent from `git status --porcelain`
- `test_reconcile_code_commit_dirty_tree_refuses_rc2` — writing a stray file before `reconcile-code demo --step 1 --commit` returns rc=2 and no invocations are made
- `test_reconcile_code_no_commit_flag_does_not_commit` — running `reconcile-code demo --step 1` without `--commit` leaves the git commit count unchanged
- `test_reconcile_code_commit_dry_run_skips_gate_and_commit` — `reconcile-code demo --step 1 --commit --dry-run` returns rc=0, commit count unchanged, no dirty-tree rejection with a stray file present
- `test_reconcile_code_no_save_commit_skips_commit` — `reconcile-code demo --step 1 --no-save --commit` on a clean tree returns rc=0 (or the no-save rc) and the git commit count is unchanged; no commit is attempted when the saved report is suppressed
- `test_reconcile_code_all_produces_one_commit_not_per_step` — running `reconcile-code demo --all --commit` with a two-step plan and two stubs increments commit count by exactly 1; `git log -1 --format=%s` contains `"reconcile-code"`
- `test_reconcile_code_commit_subject_does_not_contain_reconcile_plan` — the commit subject from `reconcile-code` does not contain the string `"reconcile-plan"` (distinguishes the two verbs)

## Acceptance criteria

- All ~19 test cases added by this step pass with `uv run pytest tests/cli/test_review_cmds.py::TestReconcilePlanCommitFlag tests/cli/test_reconcile_engine.py::TestReconcileCodeCommitFlag -q`.
- No test in this step spawns the real Claude binary (the autouse `_no_real_claude_subprocess` gate does not fire).
- `test_reconcile_plan_commit_dirty_tree_refuses_rc2` asserts rc=2 and "clean working tree" in stderr.
- `test_reconcile_code_commit_dirty_tree_refuses_rc2` asserts rc=2 with no invocations made.
- `test_reconcile_code_all_produces_one_commit_not_per_step` asserts the commit count delta is exactly 1 (not 2).
- Both verb-distinguishing tests assert that the subject from each verb does not contain the other verb's name.
- The full suite remains green: `uv run pytest -m "not integration" tests/ -q -n auto`.

## References

- [pytest Documentation — How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) — covers `tmp_path`, `monkeypatch`, and `capsys` for the test setup patterns used here.
- `docs/how-to/pipeline/run.md` § "Commit footprint" — the authoritative description of what `plan_commit_footprint` includes (plan file, `plan-details/<slug>/`, declared detail files, lessons log, `.plan-tool/`).

## Applicable guardrails

- **Plan scope fence, `## Scope guardrails`**: only `reconcile-plan` and `reconcile-code` are under test; `reconcile-plan-walk`, `verify-all`, and all other verbs are not tested here.
- **Plan scope fence, `## Expected placement`**: tests belong in the existing files the plan names; this step must not create new test files.

## Deferred

- Parser-only tests for `--commit` on `reconcile-plan` and `reconcile-code` (flag parses / absent-flag `getattr` safety) — steps 1 and 2 each listed one test for these in their own Tests section. This step absorbs those tests since it owns all commit behavior coverage; steps 1 and 2 have no test footprint to ship separately.
- End-to-end reconcile tests that drive `main()` through a fully real Claude call — out of scope; the invoker seam provides the coverage boundary.
