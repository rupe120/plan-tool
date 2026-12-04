---
format_version: 1
title: Iteration 03 Graceful Stop
intent: The operator or a headless caller can end a running `--iterate` loop cleanly,
  keeping its edits.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/iteration-03-graceful-stop.md
steps:
- id: 1
  intent: Give a headless caller a predictable way to stop a run after its current
    round finishes.
  files:
  - plan_tool/convergence.py
  - tests/test_convergence.py
  complexity: medium
  change_type: feature
  status: current
  description: 'Start with one headless proof: let a create iteration begin, touch
    the printed .plan-tool/stop/<plan-slug> path while a stubbed model call is running,
    and let the call return. The current round finishes, its edits stay on disk, and
    create consumes the request and exits before starting another round. Put the shared
    request handling in convergence.py. The existing time-budget decision already
    owns the round boundary, but it cannot distinguish a stale file from a live request
    or carry a consumed request across nested loops. Give the outer command one in-memory
    stop state, clear its stale request before printing the path once, and carry the
    same state through its nested work. Use the command''s canonical plan slug as
    a safe single path segment. Delete only that plan''s request at startup or when
    honoring it, and never follow a redirected stop directory or delete another plan''s
    request. Use the standard library and the existing resume formatter. Cover stale,
    fresh, repeated-boundary, and other-plan cases with unit tests. Keep existing
    callers of should_continue, including reconcile, on their current behavior.'
- id: 2
  intent: Keep a stop request from blocking or entering a commit that saves the operator's
    edits.
  files:
  - plan_tool/cli/commit_footprint.py
  - plan_tool/cli/gitcommit.py
  - tests/cli/test_commit_footprint.py
  - tests/cli/test_gitcommit.py
  complexity: medium
  change_type: feature
  description: Keep stop requests out of the existing clean-tree checks and plan commits,
    including when a caller creates a request during staging or after the last per-step
    commit. The current footprint includes all of .plan-tool, and its default ignore
    writer leaves existing ignore files alone, so adding an ignore pattern by itself
    cannot meet the guarantee. Use the existing commit owners to exclude the reserved
    stop directory from cleanliness, staging, commit selection, and post-commit verification
    while preserving checks for every other path. Preserve the ignore writer's create-only
    behavior, its failed-write commit rollback and unlink, and normal staging of plan-owned
    deletions. Git handling must not consume or remove a request. Use temporary Git
    repositories to verify both clean-tree and commit behavior with an existing ignore
    file, a pending request, and unrelated dirt.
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
  description: Wire the request into create's post-publication convergence loop and
    prove the headless path from step 1 through that owner. Make the path available
    before the initial authoring work so requests made then are visible at the first
    iteration boundary. Finish the active round and normal publication bookkeeping,
    report stop_requested, and print a continuation against the published plan, such
    as completeness-audit --iterate. The existing create collision route can archive
    and replace the plan, so a fresh create invocation is unsafe as the resume command.
    Preserve the existing initial plan and manifest writes, explicit replacement and
    archive rollback, round rewrites, protected evidence and concept-file cleanup,
    and checkpoint finalization. The stop must leave the published plan and completed
    edits in place and must not trigger replacement or another model call. Cover an
    early request, a request during a round, and an iteration-disabled run.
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
  description: Use one stop request for the whole iterative completeness audit. The
    initial sampler runs several independent audit passes before the deterministic
    apply loop, so checking only should_continue would let a request wait through
    more audit passes. Let the sampler finish and save its current pass, retain any
    resumable checkpoint, and return control without starting another pass or entering
    the apply loop. A request during an apply round takes effect after that round.
    Carry stop_requested into normal summary and resume guidance, preserve completed
    findings and edits, and use the time-budget exit behavior, including exit 1 with
    --fail-on-findings. An unfinished sample must not qualify as a completed audit.
    Keep ordinary sampler checkpoint replacement and terminal deletion, pre-apply
    report replacement, apply writes, and report finalization where they already belong.
    Narrow terminal sampler cleanup on a requested stop so it does not discard resumable
    work or replace qualified evidence with an unfinished sample. Test both boundaries
    and CLI report, JSON, and exit behavior with stubbed invokers. Standalone one-shot
    audits keep their current behavior. The same request can be supplied by a parent
    authoring command for its automatic audit.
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
  description: Make detail --iterate stop the entire authoring batch. A request at
    a round or step boundary leaves the active body's durable write, pointer update,
    checkpoint bookkeeping, and eligible per-step commit intact. It skips remaining
    steps, deferred split authoring, and any automatic completeness audit that has
    yet to start. Pass the same request into a tail audit that does start, since the
    tail's direct call to completeness otherwise loses the parent lifecycle. Keep
    the normal summary and residual commit, and print a resume command that preserves
    the written body and reaches unfinished work. Preserve existing authorized overwrites,
    orphan and collision archives, split migration and rollback, and checkpoint cleanup
    for work that ran. Skip those operations for work the stop bypasses. Cover an
    in-round request, a request between steps or before the tail, and a request during
    the tail. Use the existing serial path because iterative detail already excludes
    concurrent jobs.
- id: 6
  intent: Let split and merge stop cleanly while preserving the new plan structure
    and the material needed to finish it.
  files:
  - plan_tool/detail.py
  - plan_tool/cli/authoring.py
  - tests/test_detail.py
  - tests/cli/test_authoring_cmds.py
  complexity: high
  change_type: feature
  depends_on:
  - 5
  description: Carry one stop request through split and merge, reusing the detail
    and audit boundaries. Split currently calls generate_detail once per replacement,
    so stop before the next replacement and skip any follow-on audit after a request
    is honored. Merge currently re-authors one merged body from folded bodies and
    then archives the old files. Preserve the plan rewrite, renumbering, downstream
    renames, collision archives, and split rollback for structural work already performed.
    Preserve normal re-authoring overwrites and archive cleanup for completed work.
    If a stop skips merged-body authoring, retain its folded source bodies and skip
    their archival so the operator can still use them to finish the merged detail.
    If the merged body was written, preserve normal archive cleanup and keep the guard
    that protects the current merged file. Print continuation commands against the
    resulting step IDs or existing plan audit, since replaying split or merge would
    restructure the plan again. Test both commands headlessly, including a request
    between split replacements, a merge stopped around detail authoring, and suppression
    of the automatic audit. Keep the existing previews and confirmation rules.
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
  description: Update docs/ITERATION.md with a headless example that touches the printed
    request path and waits for the command to exit. Describe the supported commands,
    how long a stop can take, stale-file handling, what edits are kept, how to resume,
    and the exit status including --fail-on-findings. Add a changelog fragment naming
    the feature. Verify the example and command guidance against the covered CLI behavior.
---
# Iteration 03 Graceful Stop

## Overview

Creating a stop-request file ends the command at the next round boundary.

This is part 3 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It depends on nothing; 04 depends on it.

## Problem statement

A loop ends only on its own stop rules or a signal. Ctrl-C also reaches the
running model call, so it is not a clean way out.

## Architecture

Settled by the owner: a graceful stop is available at any time and works
headless.

- The request is `.plan-tool/stop/<plan-slug>`, a path a caller can compute; the
  command also prints it.
- It is honored at the next round boundary: the round in progress finishes, edits
  are kept, the summary and resume command print. Reason `stop_requested`; exit
  codes follow `time_budget_exceeded`.
- It ends the whole command, including remaining `detail` steps and follow-on
  audits.
- A request made at any time after the path is printed is honored. One left over
  from an earlier command is not.
- A request is consumed when honored, and never blocks or enters a commit.
- Applies to `create`, `detail --iterate`, `completeness-audit --iterate`,
  `split` and `merge`.

## Scope guardrails

- No model call is added.
- No command waits for input, and nothing needs a terminal.
- Only the request file for the command's own plan is ever deleted.

## Audit guardrails

Do not ask for interrupting a model call in progress.

## Expected placement

`plan_tool/convergence.py`, `create.py`, `detail.py`,
`cli/completeness_phases.py`, `cli/commit_footprint.py`, `docs/ITERATION.md`.

## References

- `plan_tool/convergence.py`: `should_continue`.
- `plan_tool/cli/commit_footprint.py`: what `--commit` includes.
- `docs/ITERATION.md`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Round caps and other stop rules (`iteration-04`).
- Signal handling, a new subcommand, interrupting a model call.
- The reconcile loop.

## Risks

- A round can take many minutes, so the stop is not immediate.

## Testing

A headless caller stops each listed command between rounds and between steps,
keeps the edits, and no commit refuses on or includes the request.

## Acceptance criteria

- A request ends each listed command cleanly, without a signal or prompt.
- A `changelog.d` fragment names the change.

## Deferred

- A graceful first Ctrl-C.
