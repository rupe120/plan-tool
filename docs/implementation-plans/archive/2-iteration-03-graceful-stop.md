> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Iteration 03 Graceful Stop
intent: The operator or a headless caller can end a running `--iterate` loop cleanly,
  keeping its edits.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/archive/iteration-03-graceful-stop.replaced.md
steps:
- id: 1
  intent: Give a headless caller a predictable way to stop a run after its current
    round finishes.
  files:
  - plan_tool/convergence.py
  - tests/test_convergence.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/01-put-shared-request-handling-convergence.md
  status: done
  description: Put the shared request handling in convergence.py, standard library
    only. A participating command, once it holds the repository mutation lock, clears
    a stale `.plan-tool/stop`, announces the path once to flushed stderr, and carries
    one in-memory stop state through its nested work. A pending request is honored
    and consumed after successful boundary bookkeeping, even when a natural stop would
    follow; failure outcomes stay distinct. A symlink or directory at the path is
    never followed or deleted; the command warns and runs without stop support. Build
    continuation output on the existing resume formatter under the continuation-safety
    rule. Prove stale, fresh, repeated-boundary and redirected-path cases in a temporary
    directory at a simulated round boundary. Existing callers of should_continue,
    including reconcile, keep their current behavior.
- id: 2
  intent: Keep a stop request from blocking or entering a commit that saves the operator's
    edits.
  files:
  - plan_tool/git_state.py
  - plan_tool/shell.py
  - tests/test_git_state.py
  - tests/test_shell.py
  - plan_tool/cli/commit_footprint.py
  - plan_tool/cli/gitcommit.py
  - tests/cli/test_commit_footprint.py
  - tests/cli/test_gitcommit.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/02-exclude-reserved-plan-tool-stop-path.md
  status: done
  description: Exclude the reserved `.plan-tool/stop` path from clean-tree checks,
    staging, commit selection and post-commit verification, including a request created
    during staging or after the last per-step commit, while keeping those checks for
    every other path. An ignore pattern alone cannot meet this, because the footprint
    covers all of `.plan-tool` and the ignore writer leaves existing ignore files
    alone; preserve its create-only behavior and failed-write rollback. Git handling
    never consumes or removes a request. On participating backend calls, a request
    appearing during a retryable attempt is not a backend edit; real partial edits
    still block retry, and other callers keep current behavior. Verify in temporary
    Git repositories with an existing ignore file, a pending request, unrelated dirt,
    and a simultaneous partial edit.
- id: 3
  intent: Let create stop with a usable published plan and a safe way to continue
    working on it.
  files:
  - plan_tool/create.py
  - tests/test_create.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/03-wire-request-iterating-create-prove.md
  status: done
  description: Wire the request into iterating create and prove the headless path
    from step 1 through it. Create announces the path once it holds the request root's
    mutation lock, which is before authoring begins. With an omitted slug the existing
    slug suggestion runs first, so a request made before the announcement is cleared
    as stale. A request during authoring or a round is honored at the next boundary;
    the active round and normal publication bookkeeping finish, the reason is stop_requested,
    and the continuation targets the published plan (completeness-audit --iterate),
    never a fresh create, whose collision route can archive and replace the plan.
    A request during classification that yields a split proposal is honored when the
    proposal completes; it is consumed, the reason is stop_requested, and the proposal
    finishes with its normal seed-carving guidance. Create --no-iterate and --reprocess
    neither announce nor touch request state.
- id: 4
  intent: Stop a completeness audit at its next boundary while keeping completed work
    and reporting its actual status.
  files:
  - plan_tool/review.py
  - plan_tool/cli/completeness_phases.py
  - plan_tool/cli/completeness_cmd.py
  - tests/test_review.py
  - tests/cli/test_completeness_cmd.py
  complexity: high
  change_type: feature
  depends_on:
  - 1
  - 2
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/04-use-one-request-whole-iterative-audit.md
  status: done
  description: Use one request for the whole iterative audit, standalone or supplied
    by a parent authoring command. The sampler checks between passes; a request finishes
    the current pass, saves it, retains a resumable checkpoint, and returns without
    another pass or the apply loop. A request during an apply round takes effect after
    that round; during a running purity scan it takes effect after the current per-step
    check. A saved sampler pass counts as resumable only after its checkpoint save
    is confirmed; a failed save reports the stop without a resume command. A sampler
    continuation keeps the backend, model and sampling settings needed to reopen the
    checkpoint, plus --no-reuse-audit so an older final does not block restoration;
    a sampler that finished naturally gets normal terminal cleanup and guidance from
    its saved result instead. An unfinished sample never qualifies as a completed
    audit; pending requested purity checks keep the conceptual sample but report the
    whole audit incomplete in text, JSON and parent advice. When all requested work
    finished, keep the evidence's verdict. Once honored, finalization starts neither
    a purity scan nor fallback sampling. One-shot audits are unchanged.
- id: 5
  intent: Let detail keep completed bodies and commits while leaving the remaining
    steps for a later invocation.
  files:
  - plan_tool/detail.py
  - plan_tool/cli/authoring.py
  - tests/test_detail.py
  - tests/cli/test_authoring_cmds.py
  complexity: high
  change_type: feature
  depends_on:
  - 2
  - 4
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/05-make-detail-iterate-detail-only-its.md
  status: done
  description: Make detail --iterate, and --detail-only with its iterative tail, stop
    the whole batch at a round or step boundary. The active body's write, pointer
    update, checkpoint bookkeeping and per-step commit complete; pointer adoption
    belongs to its own target, after that target's stop check. Remaining steps, deferred
    splits, unstarted lesson capture and an unstarted automatic audit are skipped;
    a started tail audit receives the same request and supplies its own saved disposition.
    Split publication is a boundary before another split or replacement body; after
    one, resume only unfinished bodies in the saved plan's numbering. Pending deferred
    splits are listed in the summary for explicit review. Continuations select only
    unfinished targets and carry forward overwrite authorization and --no-completeness,
    so the whole-plan audit waits for the remaining bodies. A forced batch never resumes
    completed targets; each pending replacement gets its own detail --step N --force
    --no-completeness continuation (with --no-iterate for an original --detail-only
    run), followed by one standalone audit only if the original run enabled it. When
    only an enabled, unstarted audit remains, resume with completeness-audit --iterate.
- id: 6
  intent: Let split and merge stop cleanly while preserving the new plan structure
    and the material needed to finish it.
  files:
  - plan_tool/cli/app.py
  - plan_tool/detail.py
  - plan_tool/cli/authoring.py
  - tests/test_detail.py
  - tests/cli/test_authoring_cmds.py
  complexity: high
  change_type: feature
  depends_on:
  - 5
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/06-carry-request-through-split-merge.md
  status: done
  description: Carry the request through split and merge with detail authoring enabled.
    Every split and merge write route, including one-shot and --no-detail, holds the
    mutation lock through exit (outside Git, the selected project root's lock), so
    an overlapping writer is refused during a participating run, and a stop honored
    in the automatic audit tail is the parent's result; only participating runs touch
    request state, and dry-run never does. Both commands check after validation and
    before the first rewrite or file move. Split also checks after publication, at
    each detail-round end, and between replacement bodies. Once merge's fold starts,
    the fold and the first merged body, authored with every folded member as input,
    form one unit checked at its successful end. Before the rewrite, resume the original
    command; after it, continue detail for unfinished bodies or the standalone audit
    as in step 5, and never replay the structural command.
- id: 7
  intent: Show operators how to request a stop and continue from the work the command
    saves.
  files:
  - docs/ITERATION.md
  creates:
  - changelog.d/iteration-graceful-stop.md
  complexity: low
  change_type: non-code
  depends_on:
  - 3
  - 6
  detail: docs/implementation-plans/plan-details/iteration-03-graceful-stop/07-headless-example-docs-iteration-md-that.md
  status: done
  description: Add a headless example to docs/ITERATION.md that touches `.plan-tool/stop`
    and waits for the command to exit, using the existing headless form with --yes
    where applicable. Describe the supported commands, the announcement once the lock
    is held, how long a stop can take, stale-request clearing, what edits are kept,
    how to check plan and step selection before resuming, manual continuation guidance,
    forced-batch and sampler continuations, deferred split review, and exit status
    including --fail-on-findings. Add a changelog fragment naming the feature. Verify
    the example against the covered CLI behavior.
---
# Iteration 03 Graceful Stop

## Overview

Creating `.plan-tool/stop` in a checkout ends the running iterative command at
its next round boundary.

This is part 3 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. Part 03 builds on the repository mutation lock
(`plan_tool/repo_lock.py`), which serializes participating commands per
checkout. Part 04 depends on Part 03.

## Problem statement

A loop ends only on its own stop rules or a signal. Ctrl-C also reaches the
running model call, so it is not a clean way out.

## Architecture

Settled by the owner: a graceful stop is available at any time and works
headless.

- **One request per checkout.** The request is `.plan-tool/stop`, a fixed path
  a caller computes without knowing the plan. The mutation lock admits one
  participating command per checkout, so the lock holder is the only command
  that can honor it. After acquiring the lock, the command clears a stale
  request, then announces the path once to flushed stderr, creating `.plan-tool` at the request root first when absent so a caller can touch it. Outside Git, standalone audit and detail take the selected project root's mutation lock before request handling.
  A symlink or directory at the path is never followed. The request root is the checkout that contains the selected project (the project root outside Git), and the lock that admits one command is that same root's lock for every participant, create included, which takes the checkout's marker before it announces; every participant uses that root for the request, its Git exclusion and its guidance, and create settles it when it takes its project lock. A tracked or staged `.plan-tool/stop` is not stop support: the command warns, leaves the file and index entry alone, and runs without stop support while ordinary Git checks keep applying to it. Eligibility is decided once under the lock, before stale cleanup or any request-aware Git operation, and every participant carries that decision. JSON stdout keeps its payload.
- **Honored at the next successful boundary.** The round in progress
  finishes, edits are kept, the request is consumed, and the summary explains
  how to resume. Reason `stop_requested`; exit codes follow `time_budget_exceeded`: an honored stop is not clean-eligible, so it exits 1 under `--fail-on-findings` even when the evidence is clean and 0 without it, and the evidence verdict is reported separately in text, JSON and parent guidance. A stop ends the whole command even when the round
  would finish naturally; actual failures keep their outcome. A stop during a running purity scan ends the scan after its current per-step check; completed checks and the conceptual sample are kept and the remaining checks are reported as outstanding. An inner boundary latches the stop and halts further work; the owning command consumes the request and reports `stop_requested` only after its own required bookkeeping (finalization, saves, commits, archives) succeeds, and a failure keeps its outcome and leaves the request pending. When the automatic audit tail of detail, split or merge honors the request, its stop outcome is the parent's result: reason `stop_requested`, the same exit codes and the audit's saved continuation. Remaining authoring or automatic audit belongs to a later invocation.
- **Out of Git's way.** The request stays outside commit and cleanliness checks and outside backend mutation comparisons for participating runs; participating commands pass that retry opt-in to every backend invoker they use, nested routes included.
- **Participants:** iterative `create`, `detail --iterate` and
  `detail --detail-only`, `completeness-audit --iterate`, and `split` /
  `merge` with detail authoring enabled. Create `--no-iterate` and
  `--reprocess`, one-shot and `--no-detail` writers, and dry-run do not
  participate.
- **Continuation safety.** Print a runnable continuation only when the
  existing command resolves to the same plan and checkout and selects only
  unfinished work. Otherwise give the plan path, checkout and pending targets or audit as manual guidance. A detail body saved with unfinished quality rounds is reported as such and gets manual guidance, never a `--force` continuation that would replace it, unless the operator authorized that replacement. This applies to every route: original structural commands, sampler checkpoints and forced replacements. A continuation keeps the originally requested `--purity`, and manual guidance names any purity checks still outstanding. Every targeted detail continuation carries `--no-completeness` (with `--no-iterate` for an original `--detail-only` batch, ordinary or forced, since `--detail-only` rejects `--no-completeness`; overwrite authorization is carried only for forced targets), so no whole-plan audit runs before the remaining bodies exist; when the original run enabled the audit, offer one standalone `completeness-audit --iterate` after all pending bodies succeed.

## Scope guardrails

- No model call is added.
- Requesting and honoring a stop requires no input or terminal. Existing
  confirmations stay on their interactive routes; use non-TTY input or
  `--yes` headless.
- Only a command holding the mutation lock clears or consumes the request.

## Audit guardrails

Do not ask for interrupting a model call in progress. Do not reintroduce
per-plan request paths or manifest-based request ownership (see Out of scope).

## References

- `plan_tool/convergence.py`: `should_continue`.
- `plan_tool/repo_lock.py`: the per-checkout mutation lock.
- `plan_tool/cli/commit_footprint.py`: what `--commit` includes.
- `docs/ITERATION.md`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Round caps and other stop rules (`iteration-04`).
- A symlinked `.plan-tool` directory or other redirected parent of the request path; only the request's own final entry is guarded.
- Signal handling, a new subcommand, interrupting a model call.
- The reconcile loop.
- Deliberately not per-plan request files or manifest-based ownership: the
  mutation lock already serializes participating commands per checkout, so a
  single request path is unambiguous (owner decision 2026-12-06, reopening
  the 2026-12-04 manifest-ownership decision; do not reopen without new
  evidence).

## Risks

- A round can take many minutes, so the stop is not immediate.
- A request posted after a command's last boundary check, during its final save or commit, is not honored and is cleared as stale at the next participating startup; `docs/ITERATION.md` states this timing.
- A request is not addressed to a particular run. One created with no
  participating command active, or while a non-participating command holds
  the lock, is cleared as stale at the next participating command's startup
  and never stops it.

## Testing

A headless caller stops each listed command between rounds and between
steps, keeps the edits, and no commit refuses on or includes the request.
Exercise a request during a naturally finishing round, a stale request at
startup, a redirected request path, and an overlapping invocation refused by
the lock.

## Acceptance criteria

- A request ends each listed command cleanly, without a signal or prompt,
  with reason `stop_requested` and the `time_budget_exceeded` exit codes.
- Each participating command announces the request path once it holds the
  lock; a stale request is cleared then, and an honored one is consumed.
- Ambiguous selectors and pending selections that would regenerate completed
  bodies receive manual guidance without an executable resume command.
- A stop with requested purity work outstanding keeps the conceptual sample
  and reports an incomplete whole audit in text and JSON.
- A `changelog.d` fragment names the change.

## Deferred

- A graceful first Ctrl-C.
