> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Reconcile Verbs Commit Flag
intent: '`plan-tool reconcile-plan` and `plan-tool reconcile-code` accept `--commit`
  and end on a clean working tree, with the reconcile edits and the saved audit report
  in one commit.'
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/reconcile-verbs-commit-flag.md
steps:
- id: 1
  intent: Let an operator commit reconcile-plan edits and report in one scoped commit
    without a manual git-add/commit step.
  files:
  - plan_tool/cli/review_cmd.py
  - docs/cli/reconcile-plan.md
  - tests/cli/package_surface_help.golden.txt
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/reconcile-verbs-commit-flag/01-commit-flag-reconcile-plan-argparse.md
  status: done
  description: 'Add `--commit` flag to the `reconcile-plan` argparse registration
    in `review_cmd.py` and wire the commit in two places. For the main walk path:
    after the walk completes (or after save when `--no-walk`), call `commit_all` with
    `plan_commit_footprint` inside `_cmd_review_body`. For the `--refresh` early-return
    path: `cmd_review` returns before `_cmd_review_body` is called, so the commit
    must be placed in `cmd_review` itself, immediately before `return rc` in the `--refresh`
    branch (after `_render_refresh` returns), not in `_cmd_review_body`. Gate on a
    clean tree up front in both paths (same pattern as `detail --commit`: `commit_state_ignore`
    then `working_tree_dirty`, skip under `--dry-run`). Help text states this is one
    commit for the verb''s reconcile edits and saved report, contrasting `run`''s
    per-green-step meaning. Read the flag with `getattr(args, "commit", False)` so
    hand-built test Namespaces stay compatible. Regenerate `docs/cli/reconcile-plan.md`
    and the golden help text (`tests/cli/package_surface_help.golden.txt`).'
- id: 2
  intent: Let an operator commit reconcile-code edits and report in one scoped commit,
    covering both the code changes Claude landed and the saved report.
  files:
  - plan_tool/cli/run_cmd.py
  - plan_tool/cli/reconcile.py
  - docs/cli/reconcile-code.md
  - tests/cli/package_surface_help.golden.txt
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/reconcile-verbs-commit-flag/02-commit-flag-reconcile-code-argparse.md
  status: done
  description: 'Add `--commit` flag to the `reconcile-code` argparse registration
    in `run_cmd.py` and wire the commit in `reconcile.py`. For single-step: capture
    a git-status baseline before `_run_run_reconcile_step` using `changed_paths_or_none`
    (from `git_state.py`), compute the delta after the step, and commit `plan_commit_footprint`
    plus the delta paths via `commit_all`. For `--all` sweep: commit once at sweep
    end (one commit per verb, not per step) using the same baseline/delta approach
    bracketing the whole sweep loop in `_cmd_run_reconcile_all`. Gate on a clean tree
    up front (same pattern as step 1). Help text contrasts the per-verb meaning with
    `run`''s per-step meaning. Use `getattr` for the flag read. Regenerate `docs/cli/reconcile-code.md`
    and the golden help text. The `--dry-run` path skips the commit (no files written).'
- id: 3
  intent: Pin the commit behavior so a future change cannot silently fold unrelated
    files or drop the clean-tree gate.
  files:
  - tests/cli/test_review_cmds.py
  - tests/cli/test_reconcile_engine.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: reconcile-plan --commit flag and wiring to test against
    2: reconcile-code --commit flag and wiring to test against
  detail: docs/implementation-plans/plan-details/reconcile-verbs-commit-flag/03-tests-both-verbs-commit-behavior.md
  status: done
  description: 'Add tests for both verbs'' `--commit` behavior. For `reconcile-plan`:
    test that `--commit` with a clean tree commits the plan footprint after the verb
    completes, that `--commit` on a dirty tree rejects with rc=2, that without `--commit`
    no commit is attempted, and that `--commit --dry-run` skips the commit. For `reconcile-code`:
    same clean/dirty/absent/dry-run matrix, plus verify the git-status delta captures
    code edits alongside the plan footprint. For `--all` sweep: verify one commit
    at sweep end. Tests go in existing files (`tests/cli/test_review_cmds.py` for
    reconcile-plan, `tests/cli/test_reconcile_engine.py` for reconcile-code) and use
    the invoker seam to avoid real Claude calls. Verify commit subjects distinguish
    the two verbs.'
- id: 4
  intent: Keep the commit-footprint docstring and CLAUDE.md's --commit surface list
    accurate so future sessions do not omit the reconcile verbs.
  files:
  - plan_tool/cli/commit_footprint.py
  - CLAUDE.md
  complexity: low
  change_type: feature
  enforce_test_authoring: false
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: reconcile-plan --commit must exist before documenting it
    2: reconcile-code --commit must exist before documenting it
  detail: docs/implementation-plans/plan-details/reconcile-verbs-commit-flag/04-update-plan-tool-cli-commit-footprint.md
  status: done
  description: Update `plan_tool/cli/commit_footprint.py` module docstring (which
    currently names only `detail, completeness-audit and run` as consumers) to include
    the two reconcile verbs. Update `CLAUDE.md`'s statement that `--commit` is accepted
    by four surfaces (`run`, `detail`, `completeness-audit`, and `manifest sweep`/archive)
    to include `reconcile-plan` and `reconcile-code`. No production code changes.
---
# Reconcile Verbs Commit Flag

## Overview

`reconcile-plan` and `reconcile-code` gain an opt-in `--commit` flag that commits the verb's reconcile edits and saved audit report in a single scoped commit, leaving a clean working tree. Without the flag, behavior is unchanged. Each verb commits only its own footprint via the existing `commit_all` helper, so unrelated working-tree changes stay out of the commit. The help text distinguishes this per-verb meaning (one authoring-edit commit) from `run`'s per-green-step meaning.

## Problem statement

After a `reconcile-plan` or `reconcile-code` run, the reconcile edits and saved report sit in the working tree uncommitted. The operator must commit them manually or risk orphaned dirty state before the next `plan-tool` invocation, which requires a clean tree. The other authoring verb that already supports `--commit` (`detail`) solves this same problem; the two reconcile verbs lack the flag.

## Architecture

- Each verb's command handler adds a `--commit` argument (explicit opt-in; default off) with help text that states the single-commit-per-verb meaning and contrasts it with `run`'s per-step meaning.
- On completion, each verb collects its own footprint — the files it edited plus the saved report path — and passes that list to the existing scoped-commit helper (`commit_all`), which commits only those paths.
- Without `--commit`, the clean-tree precondition and all other behavior are unchanged.
- If a verb cannot enumerate its footprint without introducing new bookkeeping, that verb is deferred and the other ships alone (see Stop / defer).

## Scope guardrails

- Only `reconcile-plan` and `reconcile-code` gain the flag; no other verb changes.
- No change to `run`'s per-step commits, to the clean-tree precondition, or to any default.

## Audit guardrails

- A commit-unit decision for `create`, `split`, `merge`, `scope-out` or `annotate` is out of scope until someone observes
  one orphaning files.
- Stop if a verb cannot name its footprint without new bookkeeping: ship the other verb and file the rest.

## Expected placement

- The two reconcile verbs' command handlers and their help text.
- The existing scoped-commit helper (`commit_all`), which commits only the footprint a verb passes it.
- Tests for each verb, with and without the flag.

## References

- [argparse — Parser for command-line options, arguments and sub-commands](https://docs.python.org/3/library/argparse.html) — Covers add_argument, store_true actions, and subparser registration needed for the --commit flag.
- [subprocess — Subprocess management](https://docs.python.org/3/library/subprocess.html) — Covers subprocess.run and Popen used by the commit_all helper to shell out to git.
- [git-commit Documentation](https://git-scm.com/docs/git-commit) — Covers pathspec-limited commits (git commit -- <file>…) for committing only a verb's own footprint.
- [git-add Documentation](https://git-scm.com/docs/git-add) — Covers staging specific paths before a scoped commit, relevant to the commit_all helper's file list.
- [pytest Documentation — How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) — Covers tmp_path and fixture composition for hermetic tests verifying commit behavior.

- `BACKLOG.md` #89 — the entry this seed implements, narrowed to the two reconcile verbs.
- `docs/TRACKING.md` — the rule that a commit is made only when the user opts in.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- `create`, `split`, `merge`, `scope-out` and `annotate`: no orphaned-file gap has been observed on them, and each needs
  its own decision about what one commit contains.
- Any change to `run`'s per-step commits.

## Risks

- A commit that picks up unrelated working-tree changes would break the bounded-commits rule, so each verb commits only
  its own footprint.
- A verb that cannot enumerate its footprint without new bookkeeping would need a larger change than this effort allows.
- If `reconcile-code --all --commit` fails partway through (some steps write edits, then one step fails), no commit
  fires. The tree is left dirty with the partial edits; the command exits non-zero. No partial commit is attempted.

## Testing

A reconcile run with `--commit` leaves no untracked report and no dirty edit, and the commit holds the edits and the
report. Without the flag, behavior is unchanged.

## Acceptance criteria

- A reconcile run with `--commit` ends on a clean tree, with the edits and the saved report in one commit.
- When `--no-save` is also set, `--commit` is a no-op — no commit is created and the reconcile edits remain in the working tree.
- Without the flag, behavior is unchanged.

## Deferred

- `--commit` on `create`, `split`, `merge`, `scope-out` and `annotate`, each needing its own commit-unit decision, until
  one is observed orphaning files.
