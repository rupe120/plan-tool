> **Auto-archived**: this plan was swept on 2026-12-07 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Honor graceful stop in iterating create

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Iterating create announces a checkout-scoped stop request path before authoring and honors a fresh request at the next successful boundary. It keeps the published plan and points the caller to `completeness-audit --iterate` when that command can safely select the saved plan. A completed split proposal keeps its seed-carving guidance. Wire the shared request lifecycle into `plan_tool/create.py` and prove it without a terminal or a real model call in `tests/test_create.py`.

## Table of Contents

- [Summary](#summary) — What create delivers when a caller requests a stop.
- [Table of Contents](#table-of-contents) — Find the contract, implementation, and checks.
- [Why](#why) — Where create needs a stop boundary and a safe continuation.
- [Input](#input) — The shared request lifecycle, create mode, and plan identity.
- [Files (creates vs edits)](#files-creates-vs-edits) — The production and test files.
- [Implementation](#implementation) — Lock ownership, successful boundaries, and continuation.
- [Tests](#tests) — Headless proof through the create entry point.
- [Acceptance criteria](#acceptance-criteria) — Observable stop and publication outcomes.
- [References](#references) — The plan and existing code contracts.
- [Applicable guardrails](#applicable-guardrails) — Limits on stop handling in create.
- [Deferred](#deferred) — Shared work owned elsewhere in the plan.

## Why

`plan_tool/create.py:create_plan()` starts preparation before the fallback publication lock, and a split proposal returns before that lock or the convergence loop. A stop check confined to `plan_tool/create.py:_converge_create_plan()` therefore misses successful routes and cannot announce before authoring. The loop also has existing restart hints that invoke create again. `plan_tool/create.py:_publish_create_plan()` can archive and replace a plan on the collision route, so an operator who asks to keep the current work needs a continuation that selects the published artifact.

## Input

- **Step 1 outcome.** Use the shared request lifecycle and continuation formatting delivered by step 1. Read the landed API in `plan_tool/convergence.py` before wiring it. Create supplies the lock root, the successful boundary, and the context needed to identify a safe continuation.
- **Mode and lock context.** `plan_tool/create.py:create_plan()` receives the resolved slug, `budget`, `repo_root`, and optional `lock_repo_root` callback. `plan_tool/cli/authoring.py:cmd_create()` routes `--reprocess` separately and runs `resolve_create_slug()` before calling the orchestrator.
- **Result identity.** `plan_tool/create.py:_PublishedCreatePlan` supplies the actual plan path. The early `plan_tool/create.py:CreateResult` for a split carries a `split_proposal` and has no published plan path.

## Files (creates vs edits)

- **New files** — None.
- **Existing files (edits only)**
  - `plan_tool/create.py` — Start the request lifecycle under the lock, honor it at successful create boundaries, and report the appropriate continuation.
  - `tests/test_create.py` — Exercise the shared request lifecycle through headless create, including split and nonparticipating modes.

## Implementation

**Foundational logic** — Honor one checkout-scoped stop after create completes and saves the work already in progress.

### Required behavior

- **Announce before authoring.** For an enabled iteration budget, `plan_tool/create.py:create_plan()` must hold the mutation lock for the checkout containing the selected project, or for the project root outside Git, before starting step 1’s request lifecycle and before calling `_prepare_create_plan()`. Use the same root for the lock and the request, including when the project sits below the checkout root. A request posted during omitted-slug suggestion is stale at startup. Keep one request state through publication, convergence, and finalization so entering a later phase cannot clear a fresh request or announce again.
- **Finish publication and the active round.** A request during authoring must let the plan reach its normal published state and prevent the first additional convergence round. A request during a round must let that round finish and save its work before another round can start. In `plan_tool/create.py:_converge_create_plan()`, check the successful boundary before accepting a natural `should_continue()` result or starting more work. Carry `stop_requested` through the normal `_finalize_create_plan()` path, including concept and checkpoint bookkeeping. The direct-source publication path bypasses `_converge_create_plan()` and must also honor a request at its successful boundary. Actual failures retain their existing outcomes.
- **Finish a successful split proposal.** Both split results from `plan_tool/create.py:_prepare_create_plan()` return before publication. Honor a fresh request after the proposal and its normal checkpoint bookkeeping succeed. Report `stop_requested` and return the proposal through the existing `plan_tool/cli/authoring.py:_emit_split_proposal()` route, which gives the caller seed-carving guidance. No plan audit continuation is available on this route.
- **Continue on the published artifact.** Report `stop_requested` on the successful publication route and offer `plan-tool completeness-audit <selector> --iterate` only where the selector and invocation context point to the same saved plan and checkout. Check the lookup rules in `plan_tool/locator.py:resolve_plan_for_context()` with the actual publication path and applicable directory or manifest. If the target cannot be established unambiguously, give manual guidance naming the saved path, checkout, and pending audit. A fresh `create` command is unsafe guidance because it can enter replacement.
- **Keep excluded modes outside the lifecycle.** `create --no-iterate` and `create --reprocess` must leave request state untouched and emit no announcement.

### Suggested approach

Keep ownership in `plan_tool/create.py:create_plan()`. Its existing `_controlling_git_repo()` lookup, `lock_repo_root` callback, and `repo_mutation_lock()` fallback give it the pieces to hold the request root across preparation and the terminal result. Preserve `_check_fresh_publication()` and its destination rechecks. A publication-only lock starts too late for authoring and cannot cover a split. The `iteration_session()` inside `_converge_create_plan()` also starts after publication. Pass the invocation’s shared state to the existing convergence boundary and check the successful routes that bypass it. Use step 1’s filesystem handling and formatter directly. The filesystem request and existing invoker seams suffice for the proof.

## Tests

Extend `tests/test_create.py` using `TestCreatePlanIterationLoop` and `TestCreatePlanPublication` as starting points. Use non-terminal input or `--yes` and stub model calls. Post real request files at controlled call boundaries and keep the shared lifecycle, lock, and publication paths real.

### Tests for this step

Every test below must be green before the step is complete.

- `test_headless_create_announces_under_checkout_lock_and_keeps_published_plan` — Starts from a nested project, verifies the checkout lock and single announcement before authoring, posts a request during authoring, and checks consumption, normal publication and finalization, no additional round, and an audit continuation that selects the saved plan.
- `test_omitted_slug_request_before_announcement_is_stale` — Posts the request during the slug suggestion and verifies startup clears it before the announcement without stopping create.
- `test_create_stop_keeps_completed_round_and_takes_precedence_over_natural_stop` — Posts during a round, verifies the request survives through the round’s saves, and checks `stop_requested`, consumption, and no further round even when the round naturally finishes the loop.
- `test_direct_source_create_honors_stop_without_entering_convergence` — Posts during direct-source authoring and verifies successful publication and finalization, consumption, and guidance for the published plan.
- `test_create_stop_after_classification_keeps_split_guidance` — Covers the direct assessment and distillation split routes, checking that each consumes the request on success, reports `stop_requested`, and exits successfully with seed-carving guidance and no published plan.
- `test_create_stop_with_ambiguous_audit_target_gives_manual_guidance` — Checks that guidance names the published path, checkout, and pending audit without offering an executable continuation.
- `test_create_failure_with_pending_request_keeps_failure_outcome` — Makes a round or required save fail with a pending request and verifies the existing failure result and an unconsumed request.
- `test_nonparticipating_create_modes_leave_stop_request_untouched` — Drives `--no-iterate` and `--reprocess` with a pre-existing request and checks that neither announces, clears, nor consumes it.

## Acceptance criteria

- Iterating create announces the request path once on flushed stderr under the request root’s lock before authoring. An omitted-slug suggestion finishes first, and a request left by that point is cleared as stale.
- A fresh request ends successful create work with `stop_requested` after the active work and required bookkeeping finish. The request is consumed and completed edits remain in the published plan.
- Published-plan guidance offers an iterative completeness audit when the same plan and checkout can be selected safely, and manual guidance otherwise. It never offers a fresh create as the stop continuation.
- A stopped split proposal completes successfully with normal seed-carving guidance. Failed work keeps its existing failure outcome. Both excluded modes leave the request untouched and produce no announcement.

## References

- [Graceful-stop plan](../../2-iteration-03-graceful-stop.md#architecture) — Read the request ownership, successful-boundary, and continuation rules.
- [Repository mutation lock](../../../../plan_tool/repo_lock.py) — Read `repo_mutation_lock()` for the lock lifetime.
- [Iteration guide](../../../../docs/ITERATION.md#how-the-loop-terminates) — Read the existing loop termination behavior and operator guidance.

## Applicable guardrails

- The plan’s **Scope guardrails**, model calls and headless operation — Use the existing create calls and confirmations. Request startup and boundary checks must work without terminal input.
- The plan’s **Scope guardrails**, mutation-lock ownership — Only the holder of the request root’s mutation lock may clear or consume the request.
- The plan’s **Audit guardrails** and **Out of scope**, stop timing and ownership — Apply the request at create’s successful boundaries and use the shared checkout-scoped request from step 1.

## Deferred

- Git commit and retry exclusions — Step 2 owns the shared Git behavior.
- Request handling in other commands and operator documentation — The plan’s later steps own those routes.
