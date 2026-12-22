# Reconcile verbs `--commit` (PR #473)

Review feedback for the session that built the change. Retire this file when the PR merges.

| Section | Opened |
| --- | --- |
| [Review feedback and ledger](#review-feedback-and-ledger) | 2026-12-22 |

## Review feedback and ledger

*Opened 2026-12-22.*

| Field | Value |
| --- | --- |
| Opened | 2026-12-22 |
| Change | `reconcile-plan` and `reconcile-code` accept `--commit`; `run --reconcile --commit` honors it (`BACKLOG.md` #89) |
| Plan | `docs/implementation-plans/2-reconcile-verbs-commit-flag.md` |
| Branch | `reconcile-verbs-commit-flag` (PR #473) |
| Review range | `origin/HEAD...832610bf0` |
| Reviewer | `/code-review high`, forked report-only |
| Head | `d80f0026d` |
| Checks | Reviewers: none, findings come from reading the code. Implementing session: each behavior fix had a new test that failed first; full suite 16,869 passed, 65 skipped. No review pass over `d80f0026d` |
| Disposition | Every row recorded. Passes 1–3 closed: all fixed except 5 and 7 (tracked) and P2-2 (declined by the owner). Review stops here by the owner's decision |

### For the implementing session

- Confirm each finding against the code and its existing tests before changing anything; a passing test that pins the disputed behavior outranks the reading here.
- Findings 1-4 leave work uncommitted while the command appears to succeed. Fix them before merge.
- Fix each as a class: check both verbs, and `run --reconcile --commit`, for the same gap.
- Record a disposition for every row (`fixed <commit>`, `refuted <evidence>`, `declined <reason>`, `tracked <backlog id>`) so the next review pass can start.

### Findings

| # | Severity | Location | Disposition |
| --- | --- | --- | --- |
| 1 | important | `plan_tool/cli/review_cmd.py:836` | fixed `5605c4689`: a reused review is committed after every successful exit of its report or walk. `test_commit_lands_after_walking_a_reused_review` |
| 2 | important | `plan_tool/cli/review_cmd.py:1030` | fixed `5605c4689`: both verbs, `--refresh`, `--all` and so `run --reconcile` print `CommitOutcome.describe` and exit 1; a commit with nothing to do says so. `test_rejected_commit_is_reported_and_fails`, `test_reconcile_code_rejected_commit_is_reported_and_fails` |
| 3 | important | `plan_tool/cli/reconcile.py:1531` | fixed `5605c4689`: `reconcile-code` takes its paths from `run_cmd._step_footprint`, which joins them to the git top level. `test_reconcile_code_commit_from_a_project_below_the_git_top_level` |
| 4 | important | `plan_tool/cli/reconcile.py:1529` | fixed `5605c4689`: through the same helper, unreadable state before or after the step commits nothing and exits 1. `test_reconcile_code_unreadable_git_state_commits_nothing` |
| 5 | pre-existing | `plan_tool/refresh.py:306` | tracked `BUG_BACKLOG.md`, "`plan-tool reconcile-plan --refresh` re-stamps grounding after a failed or unusable drift reconcile …" (existing entry, confirmed there by reproduction; `decision-needed`) |
| 6 | nit | `plan_tool/cli/review_cmd.py:730` | fixed `5605c4689`: one predicate, `_reconcile_plan_commit_active`, decides the gate and both commit sites. `test_commit_with_no_save_ignores_a_dirty_tree` |
| 7 | nit | `plan_tool/cli/reconcile.py:1532` | tracked `BUG_BACKLOG.md`, "The `reconcile-code --commit` subject keeps the plan's priority prefix" |
| 8 | nit | `integrations/shared/DIRECTIVES.md:1218` | fixed `213aa2af7`: `DIRECTIVES.md`, `run.md`, the `gitcommit.py` docstring and the three `SKILL.md` files list both reconcile verbs |
| 9 | nit | `BUG_BACKLOG.md:681` | fixed `213aa2af7`, `a068e4a6c`: the entry lists both reconcile verbs, drops the #89 ordering sentence and records the accepted gap |

#### 1. A reused saved review is never committed

`reconcile-plan --commit` commits nothing when it reuses a saved review. Every `return 0` in the `reuse_path is not None` branch of `_cmd_review_body` comes before `_commit_saved_review` is defined or called.

- **Scenario:** run `reconcile-plan demo --commit --no-walk`, then `reconcile-plan demo --commit` and accept the reuse (automatic under `--yes`). Apply a finding in the walk. The plan is edited, no commit is made, and the next `--commit` run refuses the dirty tree.
- **Suggested fix:** commit after the saved-review walk and its other successful exits; add a reuse test.

#### 2. A failed commit is silent

`_commit_reconcile_plan` discards the `CommitOutcome` from `commit_all`, which never raises. Both callers of `_commit_reconcile_code_changes` (`reconcile.py:1518` and `:1872`) discard it too. Both verbs exit 0.

- **Scenario:** a pre-commit hook rejects the commit, or git has no user identity or a stale `index.lock`. Edits and report stay uncommitted, nothing is printed, and a script sees success.
- **Suggested fix:** handle it as `completeness-audit` and `sweep` do: on `rc != 0` print `outcome.describe(...)` and return 1; say when nothing was committed.

#### 3. A project below the git top level loses code edits

`changed_paths_or_none` returns paths relative to the git top level, but they are joined to `ctx.repo_root`.

- **Scenario:** the project is at `repo/proj` and Claude edits `proj/src/a.py`. The path built is `repo/proj/proj/src/a.py`, which `commit_all` skips as nonexistent. The report is committed, the code edit stays dirty, and the exit code is 0.
- **Suggested fix:** join to `toplevel_or_none(ctx.repo_root)`, as `run_cmd._step_footprint` does; add a nested-root test.

#### 4. An unreadable git status commits without the code edits

`(after or set())` turns an unreadable tree into an empty delta. `_step_footprint` refuses to commit in that case.

- **Scenario:** `git status` fails once after the backend call. Only the plan footprint is committed, the post-commit check covers only that footprint, and the source edits are left behind.
- **Suggested fix:** when `after` or `baseline` is `None`, do not commit; print an error and return non-zero.

#### 5. `--refresh` records failed reconciles as grounded

Older than this change, but `--commit` now commits the record. `run_auto_reconcile_on_drift` skips a failed step and returns only a findings count, so zero findings re-stamps the grounding sidecar.

- **Scenario:** code has drifted and the backend exits non-zero for every step. The grounding file is re-stamped and committed, the command exits 0, and the next `--refresh` says nothing drifted.
- **Suggested fix:** return the failed steps too; neither stamp nor commit when any step failed.

#### 6. `--commit --no-save` still refuses a dirty tree

The help says `--commit` is ignored under `--no-save`, but the `reconcile-plan` gate excludes only `--dry-run`, so it exits 2 and may commit `.plan-tool/.gitignore`. `reconcile-code` excludes `--no-save` as well.

- **Suggested fix:** compute one `commit_active` value and use it for the gate and both commit sites.

#### 7. `reconcile-code` commit subjects keep the priority prefix

`_commit_reconcile_code_changes` uses `plan_path.stem`, giving `plan(1-demo):` where `reconcile-plan`, `run` and `detail` write `plan(demo):`. The step detail file asked for this on the mistaken premise that other callers do.

- **Suggested fix:** use `slug_from_filename(plan_path)` and update the test that pins `plan(1-demo)`.

#### 8. Three places still list four `--commit` surfaces

`integrations/shared/DIRECTIVES.md:1218` ("Only four surfaces accept `--commit`"), `docs/how-to/pipeline/run.md:335` and the `plan_tool/cli/gitcommit.py` module docstring.

- **Suggested fix:** add `reconcile-plan` and `reconcile-code` to all three.

#### 9. A bug-backlog entry is stale

The concurrent-writes entry says it must land before `--commit` widens to more verbs "(BACKLOG #89)", which this change deletes, and its list of committing surfaces omits `reconcile-code`.

- **Suggested fix:** add `reconcile-code` and remove or reword the #89 ordering sentence.

### Pass 2 (2026-12-22, `1b984dd34`)

`/code-review high`, forked report-only, against `origin/main`. Read from the code; no tests run.

| # | Severity | Location | Disposition |
| --- | --- | --- | --- |
| P2-1 | important | `plan_tool/cli/review_cmd.py:1054` | fixed `213aa2af7`: the walk records the seed it writes (`WalkState.written_paths`) and both the fresh and reused paths commit it. `test_commit_includes_the_reground_seed_the_walk_wrote` |
| P2-2 | important | `plan_tool/cli/reconcile.py:1534` | declined (owner, 2026-12-22: gap accepted for `reconcile-code`). Help text and the backlog entry corrected in `a068e4a6c` |
| P2-3 | nit | `changelog.d/reconcile-verbs-commit-flag.md:3` | fixed `213aa2af7`: the changelog fragment has a `Changed` entry for `run --reconcile --commit` |
| P2-4 | nit | `plan_tool/cli/review_cmd.py:1034` | fixed `213aa2af7`: both verbs warn "--commit is ignored with --no-save" and still make no commit. Neither suggested option was taken: the plan and `test_refresh_commit_skipped_when_no_save` require no commit under `--refresh --no-save`. `test_no_save_says_that_commit_is_ignored`, `test_reconcile_code_no_save_says_that_commit_is_ignored` |

Repeats of pass 1 rows: the `--refresh` re-stamp (row 5) and the commit subject prefix (row 7) are unchanged; the stale `--commit` surface lists and backlog entry (rows 8 and 9) are now fixed, as the reviewer asked.

#### P2-1. A re-ground seed is left out of the commit

With `--reground-rebaseline`, applying a re-ground finding in the walk writes a seed under `docs/implementation-plans/plan-seeds/` (`plan_tool/reground.py:272`), outside `plan_commit_footprint`.

- **Scenario:** on a terminal, run `reconcile-plan demo --commit --apply-structural --reground-rebaseline --include-info` and accept the re-ground. The mark-done edits are committed, `demo-reground-*.md` is not, nothing says so, and the next `--commit` run exits 2.
- **Suggested fix:** add the written seed path to the commit on the fresh and reused walk paths; add a test.

#### P2-2. `reconcile-code --commit` can commit someone else's edits

It takes every path that became dirty since the start (under `--all`, the whole sweep), while the help says it commits files Claude changed. `BUG_BACKLOG.md:680` says this gap is to be fixed before `--commit` widens to more verbs.

- **Scenario:** during a long `reconcile-code demo --all --commit`, an unrelated edit is saved to a clean file. It lands in the `reconcile edits and saved report` commit.
- **Owner decision (2026-12-22):** accept the gap for `reconcile-code`. Do not build a record of backend writes in this PR.
- **To do:** make the `--commit` help text say it commits every file that became changed during the run, not only Claude's; add `reconcile-code` to the `BUG_BACKLOG.md` concurrent-writes entry and remove its stale #89 ordering sentence.

#### P2-3. The release note omits a behavior change

`run --reconcile --commit` used to warn and commit nothing; it now commits the code edits and refuses a dirty tree.

- **Suggested fix:** state it in the changelog fragment as changed behavior.

#### P2-4. `--refresh --commit --no-save` makes no commit and says nothing

`--refresh` ignores `--no-save` and still writes reports and the grounding file, but the shared predicate turns `--commit` off, along with the dirty-tree check.

- **Suggested fix:** ignore `--no-save` in the predicate when `--refresh` is set, or reject the combination.

### For review pass 3

Range: `213aa2af7` and `a068e4a6c`, plus `5605c4689`, which pass 2 read but nothing has run a review against since these two landed on top of it.

**Settled, do not re-raise:**

- `reconcile-code --commit` commits every file that became changed during the run, including edits it did not make (P2-2, owner, 2026-12-22). No record of backend writes is built in this PR.
- `--commit` with `--no-save` makes no commit, under `--refresh` too, and warns (P2-4). The plan requires no commit there.
- The `--refresh` re-stamp after a failed reconcile (row 5) and the `plan(1-demo)` subject prefix (row 7) are tracked in `BUG_BACKLOG.md`, not fixed here.

**Worth checking:**

- `WalkState.written_paths` covers the re-ground seed, the one write outside the plan's own paths found among the walk actions (split, merge, detail, apply-finding, file-check create). That came from reading `review_actions.py`, not from a test per action.
- `_cmd_review_body` now creates the `WalkState` and passes it to both the fresh and reused walks.
- `reconcile-code` imports `run_cmd._step_footprint` inside the function, to avoid an import cycle.
- Under `--all --commit`, a sweep that halts on a failed step commits nothing, leaving earlier steps' edits uncommitted with a non-zero exit. Read from the code; not raised by either pass.
- No test covers `reconcile-code --all --commit` on a dirty tree. The refusal sits on the path `--step` and `--all` share.

### Pass 3 (2026-12-22, `48a30a47c`)

`/code-review high`, forked report-only, given the settled decisions above. Read from the code and existing tests; no tests run.

| # | Severity | Location | Disposition |
| --- | --- | --- | --- |
| P3-1 | important (rare) | `plan_tool/cli/review_cmd.py:1069` | fixed `d80f0026d`: `reconcile-plan` also commits the footprint read before the walk and the `archive/` beside each pre-walk detail file (a merge's copy is new, so the old footprint alone misses it). `test_commit_includes_detail_moves_outside_the_plan_directory`, which moves files the way a renumber and a fold do rather than running `split` or `merge` |
| P3-2 | nit | `plan_tool/cli/reconcile.py:1884` | fixed `d80f0026d`: a failed, halted or interrupted `reconcile-code --commit` warns that nothing was committed, for one step and `--all`, and still commits nothing. `test_reconcile_code_unfinished_run_says_nothing_was_committed` |
| P3-3 | nit | `plan_tool/cli/reconcile.py:1792` | fixed `d80f0026d`: `_cmd_run_reconcile` decides `--commit` once and commits for both scopes; the sweep no longer commits |
| P3-4 | nit | `plan_tool/cli/run_cmd.py:2101` | fixed `d80f0026d`: the help says `--dry-run` ignores `--commit` silently and review modes warn; `docs/cli/run.md` regenerated |

Checked with no problem found: `WalkState` passed to both walks, and the lazy `_step_footprint` import. The `--all --commit` dirty-tree refusal (`reconcile.py:1504`) runs before the `--all` dispatch, so it applies; it still has no test.

#### P3-1. A split or merge can leave detail-file moves uncommitted

The `reconcile-plan` footprint is built from the plan's pointers after the walk. With detail files outside `plan-details/<slug>/`, the deleted old path (and a merge's `archive/` copy) is not in it.

- **Scenario:** a step's `detail:` points outside `plan-details/demo/`; a split or merge confirmed in the walk renumbers it. The old path stays as an unstaged deletion, nothing is reported, and the next `--commit` run exits 2.
- **Suggested fix:** also pass the footprint read before the walk, as `_step_footprint` allows with `plan_footprint`, or file a backlog entry.
- **Note:** this is the third miss in what `--commit` includes (after P1-1 and P2-1).
- **Owner decision (2026-12-22):** make the small patch (include the footprint read before the walk). Do not switch `reconcile-plan` to committing every changed file.
- **To do:** fix all four pass 3 findings and record a disposition for each. Stop reviewing after that round unless it turns up an important finding.

#### P3-2. A halted `--all --commit` sweep does not say edits are left uncommitted

The same holds for a mid-sweep plan read failure (`reconcile.py:1851`), Ctrl-C, and a failed single-step audit, which prints only "plan unchanged". No test covers a halting sweep with `--commit`.

- **Suggested fix:** under `commit_active`, print that nothing was committed and edits remain in the working tree; keep not committing.

#### P3-3. The `reconcile-code` commit condition is written twice

`reconcile.py:1493-1497` and `:1792-1796`. `reconcile-plan` has one predicate (`_reconcile_plan_commit_active`).

- **Suggested fix:** use one predicate in `_cmd_run_reconcile` and `_cmd_run_reconcile_all`.

#### P3-4. `run --commit` help is wrong about `--dry-run`

The help says it warns under `--dry-run`; the code (`run_cmd.py:1150-1152`) deliberately stays silent.

- **Suggested fix:** say `--dry-run` ignores it silently and only review modes warn; regenerate `docs/cli/run.md`.
