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
  description: 'Put the shared request handling in convergence.py. Prove the
    request lifecycle in a temporary directory at a simulated round boundary.
    Step 3 exercises the headless create command and its retained edits. The existing time-budget decision already
    owns the round boundary, but it cannot distinguish a stale file from a live request
    or carry a consumed request across nested loops. Give the outer command one in-memory
    stop state, clear its stale request before printing and flushing the path once to stderr
    once the checkout and canonical slug are known, and carry the
    same state through its nested work. Honor a pending request after successful
    boundary bookkeeping even when a natural stop or direct successful return
    would follow. Keep failure outcomes distinct. Use the command''s canonical plan slug as
    a safe single path segment. If a legacy slug cannot name a safe file,
    warn and continue without stop support, before any cleanup or announcement.
    Apply the same policy when distinct plans in the resolved project share
    the request filename, including case-equivalent slugs, even when selected
    by exact filename. Test both
    plans and confirm neither reads nor clears the shared path. Use the
    checkout''s standard manifest as the ownership source across discovery
    views. An alternate view participates only if its resolved plan is the
    same unique manifest owner. If ownership cannot be verified, warn and
    leave the path untouched. Delete only that plan''s request at startup or when
    honoring it, and never follow a redirected stop directory or delete another plan''s
    request. Use the standard library and the existing resume formatter. The formatter
    may print an executable continuation only after validating the original
    checkout and resolved plan, using the existing selector rules for the target command, and confirming the requested work is isolated to unfinished targets.
    Otherwise report the exact plan path and remaining work as manual guidance. Cover stale,
    fresh, repeated-boundary, and other-plan cases with unit tests. Keep existing
    callers of should_continue, including reconcile, on their current behavior.'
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
  description: Keep stop requests out of the existing clean-tree checks and plan commits,
    including when a caller creates a request during staging or after the last per-step
    commit. The current footprint includes all of .plan-tool, and its default ignore
    writer leaves existing ignore files alone, so adding an ignore pattern by itself
    cannot meet the guarantee. Use the existing commit owners to exclude the reserved
    stop directory from cleanliness, staging, commit selection, and post-commit verification
    while preserving checks for every other path. Preserve the ignore writer's create-only
    behavior, its failed-write commit rollback and unlink, and normal staging of plan-owned
    deletions. Git handling must not consume or remove a request. On participating batch
    backend calls, a request appearing during a retryable attempt is operator
    input and does not count as a backend edit. Keep the retry guard effective
    for all real edits and preserve its behavior for other callers. Test the
    stop request with and without a simultaneous partial edit. Use temporary Git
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
    prove the headless path from step 1 through that owner. Make the path available before initial authoring. When the caller omits the
    slug, let the existing suggestion finish and announce the path once the
    canonical slug and checkout are known. An explicit slug makes the path
    available before any create model call when ownership can be established.
    A new create can reserve an unused slug only when it publishes through
    the checkout standard manifest under the mutation lock. An alternate
    publication route may participate only when its planned publication
    destination is exactly the existing unique standard-manifest owner's path.
    Establish that before touching the request. If the destination is not
    known yet or can relocate, leave the request path untouched and warn.
    Verify same-path replacement, relocation, and new alternate creation. Requests after announcement are
    visible at the next supported boundary. Finish the active round and normal publication bookkeeping,
    report stop_requested, and print a continuation against the published plan, such
    as completeness-audit --iterate. The existing create collision route can archive
    and replace the plan, so a fresh create invocation is unsafe as the resume command.
    Preserve the existing initial plan and manifest writes, explicit replacement and
    archive rollback, round rewrites, protected evidence and concept-file cleanup,
    and checkpoint finalization. The stop must leave the published plan and completed
    edits in place and must not trigger replacement or another model call. Cover an
    early request with an explicit slug, announcement after automatic naming,
    and a request during classification that returns a split proposal.
    Finish the proposal and keep its normal seed-carving guidance when no
    plan is published. Use the audit continuation only for a published plan.
    Cover a request during a round. Create --no-iterate and --reprocess
    neither announce a request path nor touch request state.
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
    Carry stop_requested into normal summary and resume guidance. A sampler
    continuation, standalone or parent-owned, must preserve the effective
    settings needed to reopen a compatible checkpoint, including backend,
    model, and sampling settings. Include --no-reuse-audit to bypass final
    report reuse while keeping sampler checkpoint restoration available.
    Verify the printed headless command resumes from the saved pass with
    unchanged inputs and an older reusable final also present when sampling
    still has a pass to run. If the stopped pass naturally completes sampling,
    keep the final sample and normal terminal checkpoint cleanup. Do not
    advertise resuming a terminal sampler. Give guidance from the saved
    result for remaining audit work, or a fresh audit if the verdict needs one.
    Cover both cases for standalone and parent-owned audits. If the caller
    requested purity checks and the stop leaves them pending, retain the
    completed conceptual sample and its coverage but report the whole audit
    incomplete. Reflect that in the report, JSON and parent's resume advice.
    Preserve the requested purity option in safe continuation guidance and
    the existing budget-stop exit convention. Preserve completed
    findings and edits, and use the time-budget exit behavior, including exit 1 with
    --fail-on-findings. An unfinished sample must not qualify as a completed audit. Once a stop
    is honored, finalization uses only completed work and starts neither a
    purity scan nor fallback conceptual sampling. Test stopped standalone and
    parent-owned audits with those model paths armed.
    When a pass naturally finishes, preserve the audit verdict the completed
    evidence supports. Report stop_requested as the command termination and
    apply its budget-stop exit convention independently of the evidence
    verdict. When work remains, preserve the incomplete result and the
    appropriate continuation. Test both dispositions through standalone and
    parent-owned audits. Keep ordinary sampler checkpoint replacement and terminal deletion, pre-apply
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
  description: Make detail --iterate stop the entire authoring batch. The existing
    --detail-only mode participates because it enables an iterative tail.
    Its one-shot bodies finish at their existing body boundaries and share
    the same request with the tail. A request at
    a round or step boundary leaves the active body's durable write, pointer update,
    checkpoint bookkeeping, and eligible per-step commit intact. Adopt an
    unreferenced body and write its pointer only when its own target starts,
    after the stop check. Test that a later target's adoptable body and unset
    pointer are untouched when the batch stops after its first target.
    It skips remaining
    steps, deferred split authoring, and any automatic completeness audit that has
    yet to start. An honored detail-round stop also ends optional lesson
    capture for that invocation before it can call the model. Keep the normal
    body, references, and commit bookkeeping, and test with --lessons.
    When deferred mixed-step splits remain, report the pending step IDs in the
    stop summary for explicit split review on the saved plan. A completeness
    audit can refresh findings but does not continue an unstarted split.
    Pass the same state through replacement authoring after both deferred
    and in-round splits. Respect stops after each split publication before another split or
    replacement body starts, after a replacement round, and between
    replacement bodies. When a split is already published, resume
    only its unfinished bodies using the saved plan's current numbering.
    Test both split paths with a stop during the first replacement.
    Pass the same request into a tail audit that does start, since the
    tail's direct call to completeness otherwise loses the parent lifecycle. Keep
    the normal summary and residual commit, and print a resume command that preserves
    the written body and reaches unfinished work. Continue detail when bodies
    remain, selecting only unfinished targets and preserving any overwrite
    authorization for those targets. A forced batch must never resume already
    completed targets. For a forced batch, give one detail --step N --force
    --no-completeness continuation for each unfinished authorized replacement,
    when its selector can isolate the pending step. Preserve per-step iteration
    for an original --iterate run. For an original --detail-only run, use
    --no-iterate --no-completeness on each isolated replacement to preserve
    one-shot body authoring, then use the standalone iterative audit. If automatic regeneration would affect completed work,
    give manual guidance for the remaining targets instead. When safe, follow
    completed replacements with the whole-plan
    audit after those writes only if the original invocation enabled it.
    Preserve an original --no-completeness on all continuations. When only
    an enabled automatic audit remains and has not started, resume with
    standalone completeness-audit --iterate. If the tail has started,
    use its own saved disposition and continuation, including checkpoint
    settings and --no-reuse-audit for a resumable sampler. Preserve existing authorized overwrites,
    orphan and collision archives, split migration and rollback, and checkpoint cleanup
    for work that ran. Skip those operations for work the stop bypasses. Cover an
    in-round request, a request between steps or before the tail, a forced batch with both
    completed and pending replacements, deferred split targets after all
    bodies are saved, and a request during
    the tail. Use the existing serial path because iterative detail already excludes
    concurrent jobs.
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
  description: Carry the same request through each supported structural command and its
    authoring and audit phases. Use the existing repository mutation lock for
    split and merge when they write, including one-shot and structural-only
    --no-detail modes, so none can mutate the plan during a participating run.
    Acquire before stale cleanup or the first write and hold through exit.
    Dry-run keeps its existing logging and never writes plan or detail content
    or touches stop request state. One-shot and --no-detail writes do not own a
    stop request. Exercise an overlapping --no-detail writer. Test refusal of an overlapping command while an active request exists.
    Both commands check after validation and before their first rewrite or
    file migration. Split also checks immediately after successful split publication before the first replacement
    call, at the end of each detail round, and between replacement detail files. Merge's last pre-fold check is before the first downstream file move.
    Once that migration or the fold starts, complete the first merged detail body
    with every folded member as input, and preserve normal cleanup for completed
    work. This is one authoring unit. Check at its successful boundary before
    another detail round. At a stop before the rewrite, resume the original structural command. After
    a published split with replacement bodies still missing, continue detail
    for the resulting plan. When the structural rewrite and authoring are
    complete and only an enabled audit that has not started remains, resume
    with standalone completeness-audit --iterate. If the audit tail has
    already started, its saved disposition supplies the guidance. Never replay the structural command after
    its rewrite. Verify these continuation states, including a pre-rewrite split that
    leaves the original plan intact, and a split stopped during a detail round. Also verify continuation
    with a folded source that occupies the new body's canonical path, failure
    reporting, and headless stop behavior after a completed split or merge unit.
    Keep existing previews, confirmations, rewrites, renumbering, archive and
    rollback behavior.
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
  description: Update docs/ITERATION.md with a headless example that reads the flushed stderr announcement and touches the printed
    request path and waits for the command to exit. Use the existing headless command form, including --yes where applicable.
    Explain that structural-only --no-detail does not participate. Explain that
    explicit-slug create announces before model work and omitted-slug
    create announces after naming. Describe the supported commands, how long a stop can take, stale-file handling, what edits are kept, how to verify plan and step selection before resuming, how to act on manual
    continuation guidance, and how to resume isolated targets of a forced batch with per-step force
    and a final whole-plan audit, the warning for unsafe or shared slugs, the inherited audit opt-out, how to review deferred
    split targets and resume replacement details in the saved numbering, how
    to resume an eligible sampler checkpoint with its original settings and --no-reuse-audit,
    and the exit status including --fail-on-findings. Add a changelog fragment naming
    the feature. Verify the example and command guidance against the covered CLI behavior.
---
# Iteration 03 Graceful Stop

## Overview

Creating a stop-request file ends the command at the next round boundary.

This is part 3 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. Part 03 depends on the shared writer-lock prerequisite
in `docs/implementation-plans/plan-seeds/shared-plan-writer-lock.md`.
Part 04 depends on Part 03.

## Problem statement

A loop ends only on its own stop rules or a signal. Ctrl-C also reaches the
running model call, so it is not a clean way out.

## Architecture

Settled by the owner: a graceful stop is available at any time and works
headless.

- The request is `.plan-tool/stop/<plan-slug>`, a path a caller can compute; the
  command announces it once to flushed stderr when the canonical slug and
  checkout are known. With an explicit slug, create announces before model
  work. When create suggests a slug, the suggestion finishes before the
  announcement. A legacy slug that cannot name a safe request file or aliases another
  plan's stop path, including by case, in the resolved project gets a warning and retains existing command behavior without stop participation.
  The checkout's standard manifest is the ownership source across discovery
  views. An alternate view can use the request only when its resolved plan
  matches the single manifest owner. A new create may reserve a safe,
  unused slug under the checkout lock only when it will publish through the
  readable standard manifest. A new plan in an alternate publication view
  cannot reserve a path. An alternate create that replaces a plan can use
  its request only if it can commit before announcement to the same path
  already owned by the standard manifest.
  If ownership cannot be established, warn and leave the request path untouched.
  JSON stdout keeps its existing payload.
- It is honored at the next round boundary: the round in progress finishes, edits
  are kept, and the summary explains how to resume. Reason `stop_requested`; exit
  codes follow `time_budget_exceeded`. A successful audit that naturally
  finishes at the stop boundary keeps the verdict established by its
  completed evidence when all requested audit work is complete. If requested
  purity work remains, preserve the conceptual evidence and report an
  incomplete whole audit.
- A stop ends the whole command at that successful boundary, even when the
  round would finish naturally. Actual failures retain their existing outcome.
  A merge fold and its first merged detail body form one unit once the fold starts.
  Successful split publication is a boundary before any later split or body
  authoring, including splits published by detail. Pointer adoption belongs
  to its detail target, after the target's stop check.
  When the request is honored, any remaining authoring or automatic audit belongs
  to a later invocation. Before a structural rewrite, continue with the
  original command. A create that produces only a split proposal keeps its
  seed-carving guidance. After publication, continue the resulting plan's
  unfinished detail bodies using only the pending targets and their existing
  overwrite authorization. For pending forced replacements, use the existing
  one-step selector with authorized force and defer the whole-plan audit
  until those replacements are complete. Carry forward an original audit
  opt-out, and offer a standalone audit only if it was enabled.
  If only the enabled completeness audit remains,
  run the standalone iterative audit. Report pending deferred splits in
  the stop summary so the operator can review the target steps in the
  saved plan without re-authoring completed bodies. When detail has already
  published a split, resume unfinished replacement bodies with the saved
  plan's current step IDs. A stopped sampler's printed continuation retains
  the settings needed to use its checkpoint with unchanged inputs.
  If sampling remains pending, use `--no-reuse-audit` on its continuation
  so a previous final does not prevent checkpoint restoration. If the last
  pass naturally completes sampling, retain the final sample and follow its
  verdict for any remaining work after normal terminal checkpoint cleanup.
- A request made after the path is printed is honored at the next successful
  boundary. The active command holds exclusive ownership before it clears a
  stale request, while it runs, and through exit. Reuse the repository mutation
  lock for participating command routes. All split and merge writers honor
  that lock, including one-shot and structural-only writers. Dry-run
  retains existing runtime logging, leaves plan and detail files untouched,
  and has no request ownership. Nonparticipating writers do not own a request.
- A request is consumed when honored and stays outside commit and cleanliness
  checks. It also stays outside backend mutation comparisons for participating
  runs so recoverable retries can reach the stop boundary. Actual partial
  backend writes still block retry.
- Applies to iterative `create` authoring, `detail --iterate` and
  `detail --detail-only`, `completeness-audit --iterate`, and iterative
  `split` and `merge` with detail authoring enabled. Create `--no-iterate`
  and `--reprocess` neither announce nor touch stop state.

- **Continuation safety.** Print a runnable continuation only when the
  existing command resolves to the same plan and checkout and selects only
  unfinished work. Otherwise identify the resolved path, checkout and
  pending targets or audit in manual guidance. This applies to every
  continuation route, including original structural commands, saved
  sampler settings and authorized forced replacements. Preserve current
  selector and automatic regeneration behavior.

## Scope guardrails

- No model call is added.
- Requesting and honoring a stop requires no input or terminal. Existing
  confirmations remain available on their current interactive routes. Use
  non-TTY input or `--yes` for headless execution.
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

Step 7 covers the targeted one-shot continuation for forced detail-only
authoring and the precedence of an already-started audit tail's guidance.

## Testing

A headless caller stops each listed command between rounds and between steps,
keeps the edits, and no commit refuses on or includes the request. Exercise
a request during a naturally finishing round, an overlapping invocation, and
a merge whose folded member occupies the merged body's canonical path.

## Acceptance criteria

- A request ends each listed command cleanly, without a signal or prompt.
- Ambiguous plan selectors and pending step selections that would regenerate
  completed bodies receive manual guidance without an executable resume command.
- Case-equivalent stop paths are not cleared or consumed by either plan.
  Disjoint discovery views cannot claim the same path for different plans.
  A new or relocating alternate-manifest create does not claim a path.
  A same-path alternate replacement must prove the owner before announcement.
- A stop with requested purity work outstanding keeps the conceptual sample
  and reports an incomplete whole audit in text and JSON.
- A `changelog.d` fragment names the change.

## Deferred

- A graceful first Ctrl-C.
