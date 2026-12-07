> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 7 — Document how to stop and resume a headless iteration

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Operators can follow a worked example in `docs/ITERATION.md` to request a graceful stop, wait for the command to exit, and continue from the work it saves. Extend the existing `## Headless` section and use the request-path announcement to tell the caller when to create `.plan-tool/stop`. Explain how to verify the saved plan and pending work before using any continuation. Add `changelog.d/iteration-graceful-stop.md` to announce the feature.

## Table of Contents

- [Summary](#summary) — What the operator can do with the new guidance.
- [Table of Contents](#table-of-contents) — Find the procedure, contracts, and checks.
- [Why](#why) — What the existing headless guidance leaves open.
- [Input](#input) — The command behavior and saved results the guide describes.
- [Files (creates vs edits)](#files-creates-vs-edits) — The guide and release fragment.
- [Implementation](#implementation) — The stop procedure and continuation choices.
- [Tests](#tests) — How to verify the example and prose against the CLI.
- [Acceptance criteria](#acceptance-criteria) — What a reviewer can check in the deliverables.
- [References](#references) — The existing operator and code contracts.
- [Applicable guardrails](#applicable-guardrails) — The plan limits that apply to the guide.

## Why

`docs/ITERATION.md` already has a `## Headless` section, but it links to `docs/OPERATIONS.md#iterating-headlessly` for automatic application and exit behavior without explaining how to stop an active command. An operator needs to know when the request can take effect and which work remains. That matters especially after a forced batch or structural edit, where replaying the original command can replace saved bodies or act on different step IDs.

## Input

- **Request and saved edits.** Step 1 supplies the announcement and stop disposition. Step 2 keeps eligible requests out of Git bookkeeping. Step 3 supplies the published-plan or seed-carving guidance for iterating `create`.
- **Pending work.** Step 4 supplies the sampler, purity, and audit completion results. Step 5 supplies saved detail targets and deferred split summaries. Step 6 supplies the pre-rewrite and post-publication outcomes for `split` and `merge`. Read the landed command output and tests for exact names and behavior.
- **Existing headless syntax and selection.** Use `docs/OPERATIONS.md#iterating-headlessly` for the `--yes` and closed-stdin form. `plan_tool/cli/inspect.py:cmd_status()` reads the saved plan and shows its filename and current step IDs. The stopped command’s summary and the saved plan supply authoring progress and overwrite intent, which step status alone cannot establish.

## Files (creates vs edits)

- **New files**
  - `changelog.d/iteration-graceful-stop.md` — Add a user-facing `### Added` entry naming graceful stop and the ability to keep completed work.
- **Existing files (edits only)**
  - `docs/ITERATION.md` — Add the example and operator guidance under `## Headless`. Preserve the heading and existing link to the headless options.

## Implementation

**Foundational logic** — Request the stop after the lock holder announces the path, then continue from the saved result.

One way to present the normal path is a short shell example based on `plan-tool completeness-audit my-plan --iterate --yes < /dev/null`. Run it in the background, retain its process ID, and keep stderr visible. Show the caller waiting for the announcement, touching `.plan-tool/stop` from the announced root, then running `wait` for that process in the launching shell and checking its status. Make the announcement an explicit prerequisite for `touch`. The announced path handles checkouts selected from a different working directory. A fixed delay cannot establish that the lock holder has cleared an earlier request.

- **Identify participating modes.** Cover iterating `create`, `detail --iterate`, `detail --detail-only`, `completeness-audit --iterate`, and iterating `split` and `merge` with detail authoring enabled. Make default iteration and explicit opt-ins clear where they affect participation. Check the registrations in `plan_tool/cli/authoring.py:register()` and `plan_tool/cli/completeness_cmd.py:register()` and the landed routing in those handlers. Keep the existing meaning of `--yes`.
- **State the last accepting point and the exit status.** A request posted after a command's last boundary check, during its final save or commit, is not honored and is cleared as stale at the next participating startup. An honored stop exits 1 under `--fail-on-findings` even when the evidence is clean, and 0 without it; the evidence verdict is reported separately.
- **Explain when the request takes effect.** The command clears stale requests after acquiring the selected checkout’s mutation lock, or the project-root lock outside Git, before announcing the path once on stderr. Only the lock holder consumes the request at a successful boundary. Explain that the active unit and its required saves can take several minutes, including any model call already in progress. Mention the warning and disabled stop support for a symlink, directory, or tracked or staged entry at the request path.
- **Describe what stays saved.** Cover completed publication, applied edits, and any required writes, pointers, checkpoints, or requested commits at the boundary. For `merge`, explain that a fold already in progress finishes with its first merged body. For an audit, distinguish saved evidence from pending passes or purity checks. Explain that a stopped authoring command can leave later bodies and its automatic audit pending.
- **Verify the target before continuing.** Use the stopped summary, the saved plan, and `plan-tool status` from the intended checkout and discovery context to check the plan and current step IDs. Check which bodies are unfinished, including a saved body with quality work pending. Use a printed command only when it selects that plan and only the intended work. If selection is ambiguous or would replace a body without authorization, follow the manual guidance for the named checkout, plan path, pending targets, and any outstanding audit work. Continue published `create` work with the appropriate audit and follow seed-carving guidance for an unpublished split proposal. Replay `split` or `merge` only when the stop precedes the rewrite. After publication, use the saved numbering for unfinished bodies or continue with the audit.
- **Show how targeted continuations fit together.** A forced batch continues one unfinished replacement at a time with `detail --step N --force --no-completeness`. Use `--no-iterate` for per-body continuations of an original `--detail-only` run, including ordinary targeted continuations. Keep `--no-completeness` on targeted detail runs and run one standalone iterative audit after the pending bodies succeed if the original run enabled it. Review any deferred splits listed in the summary explicitly before acting on them.
- **Distinguish sampler continuation from a fresh audit.** A confirmed sampler checkpoint can resume with matching inputs, backend, model, and sampling settings, plus `--no-reuse-audit`. Preserve requested `--purity` and identify outstanding checks in manual guidance. Use the saved result for a sampler that finishes naturally. Follow manual guidance when the checkpoint save fails or the command cannot safely select it. Check `plan_tool/review.py:_sampler_resume_identity()` for what must still match.
- **Explain status and report meaning.** A stop that reaches its successful boundary reports `stop_requested` and follows the `time_budget_exceeded` exit convention. The ordinary exit is `0`, and `completeness-audit --fail-on-findings` exits `1` on a graceful stop. Explain that unfinished requested audit work produces an incomplete result, that finished work retains its evidence verdict, and that failures keep their own status. Match the landed behavior of standalone audits and propagated audit-tail stops through `plan_tool/cli/completeness_cmd.py:finalize_completeness_run()` and the parent handlers in `plan_tool/cli/authoring.py`.

## Tests

### Verification (non-code step)

The test-authoring gate in `plan_tool/launcher.py:_step_requires_test_authoring()` applies to code changes classified as feature or refactor. Verify this non-code step with the existing CLI coverage and a headless example check.

1. **Example matches the public CLI** — Check the exact invocation and any continuation examples against the parser. Exercise the example’s start, announcement, `touch`, and `wait` sequence in a temporary checkout with non-terminal input and a stubbed backend held at a covered boundary. Confirm that the shell receives the command’s exit status and the request is consumed.
2. **Participation and saved work match the guide** — Run the stop cases in `tests/test_convergence.py`, `tests/test_create.py`, `tests/test_detail.py`, `tests/cli/test_authoring_cmds.py`, and `tests/cli/test_gitcommit.py`. Check stale clearing, disabled request paths, announced roots, kept artifacts and commits, current step selection, forced continuations, and deferred split review against the prose.
3. **Audit continuation and exit status match the guide** — Run the landed stop cases in `tests/test_review.py` and `tests/cli/test_completeness_cmd.py`. Check confirmed and failed checkpoint saves, partial purity, natural completion, text and JSON reporting, and exit status with and without `--fail-on-findings`. Confirm parent reporting against the tail cases in `tests/cli/test_authoring_cmds.py`.
4. **Document and fragment checks** — Confirm that the `#headless` link still lands, the new example uses the same flag form as the existing headless guidance, and the fragment follows `changelog.d/README.md`.

## Acceptance criteria

- The example gives an unattended caller the correct order for launch, announcement, request, and wait. The same sequence passes with a stubbed backend.
- The guide names the participating modes, explains stale clearing and stop latency, and identifies which work survives at a successful boundary.
- The guide tells operators how to check the saved checkout, plan, step IDs, and pending work before resuming. It covers manual guidance, forced batches, sampler checkpoints, and explicit review of deferred splits.
- The documented stop reason, audit completion state, and process status agree with the covered CLI outcomes, including `--fail-on-findings`.
- The changelog fragment names graceful stop under `### Added`.

## References

- [Iteration guide](docs/ITERATION.md#headless) — The existing section and its link to headless options.
- [Headless operations](docs/OPERATIONS.md#iterating-headlessly) — The closed-stdin command form and what `--yes` authorizes.
- [Loop policy and continuation formatting](plan_tool/convergence.py) — See `should_continue()` for existing stop rules and `loop_resume_command()` for continuation formatting.
- [Mutation lock](plan_tool/repo_lock.py) — See `mutation_lock_path()` for how the checkout owns the lock.
- [Commit selection](plan_tool/cli/commit_footprint.py) — See `plan_commit_footprint()` for the plan’s saved artifacts.
- [Changelog fragments](changelog.d/README.md) — The release fragment format.

## Applicable guardrails

- **The plan’s `## Scope guardrails`, headless operation and request ownership** — Keep the example on the existing unattended route and tie stale clearing and consumption to the lock holder.
- **The plan’s `## Scope guardrails`, model calls** — Verify the example through existing stubbed backend seams.
- **The plan’s `## Audit guardrails`, interruption and request identity** — Explain the wait for a successful boundary and use the announced checkout-scoped path.
- **The plan’s `## Out of scope`, neighboring stop behavior** — Bound the guide to the participating routes and the request-path behavior the plan owns.
