# Iterating to convergence (`--iterate`)

*Back to [iteration guidance in the README](../README.md#iterating-to-convergence---iterate).*

`--iterate` turns a one-shot write into a loop: write → audit →
`apply-finding` (the step that edits the plan to close a finding) →
re-audit — and it keeps going until no open findings remain or a stop
condition fires (see [How the loop terminates](#how-the-loop-terminates)).

**Why convergence matters.** Convergence isn't just a loop mode — it's
the plan's correctness signal. A plan that converges under audit →
apply is sound: the loop ran out of things to fix because there was
genuinely nothing left to fix.

A plan that *won't* converge is telling you something different. Watch
for these signs:

- the same region gets re-flagged every pass
- the finding count stops shrinking
- the body just keeps growing

That means the plan is the wrong **shape** — an over-packed step, two
concerns merged into one, a branch with no live scenario. `apply_finding`
only edits prose. It can fix under-specification, but it can never fix
over-complexity or a bad decomposition, so patching it again just grows
the plan and hands the next audit more surface to flag.

The fix is to **re-decompose** — re-split the step, or re-seed the plan
— not to patch it a fourth time. One gotcha to know about:
`no_blocking_findings` means "nothing at `medium` or above remains," not
"sound." A plan whose remaining problems are all structural reports
converged prematurely.

See [RUNBOOK.md → When repeated audit/apply doesn't converge](../RUNBOOK.md#when-repeated-auditapply-doesnt-converge--re-decompose-dont-keep-patching).

## Choose an iteration route

| If you need to… | First command or action | Then read |
| --- | --- | --- |
| Let a supported authoring route converge | Add `--iterate` | [When to use `--iterate`](#when-to-use-iterate) |
| Check why a plan's structure is under pressure | `plan-tool split-criteria <name>` | [See a plan's split criteria](#see-a-plans-split-criteria-plan-tool-split-criteria) |
| Carve an over-packed step into follow-up work | `plan-tool scope-out <name> --step N` | [Carve an over-packed step out](#carve-an-over-packed-step-out-plan-tool-scope-out) |
| Understand why a loop stopped | Read the saved report and its terminal state | [How the loop terminates](#how-the-loop-terminates) |
| Run unattended within a bounded budget | Set the iteration flags deliberately | [Headless](#headless) |

## Carve an over-packed step out (`plan-tool scope-out`)

A step (or a contiguous band of steps) can keep re-flagging at high
severity and refuse to shrink under audit/apply. At that point,
re-splitting it a third time only backfires — carve it out of the plan
instead of patching again:

- `plan-tool scope-out <name> --step N` lifts the over-packed step into
  a `create --from-existing` forward-seed and narrows the plan, so the
  rest of the plan converges and the carved-out work gets re-planned on
  its own.
- **Recommend-only by default**: nothing changes until you pass
  `--apply` plus confirm at a TTY prompt (an interactive terminal — `-y`
  is the deliberate non-interactive opt-in for scripts). It is also
  **seed-first** — the forward-seed lands in `plan-seeds/` before the
  plan is narrowed — and it spends no claude.
- `plan-tool convergence <name>` won't recommend or trigger this carve
  for you. It's a read-only loop/structure signal — you pick the step
  (or range) yourself.

See [RUNBOOK.md → Carve an over-packed step out of a plan](../RUNBOOK.md#carve-an-over-packed-step-out-of-a-plan-plan-tool-scope-out)
for the full gate: the four refusal blockers, the seed-first ordering,
and the post-carve history caveat.

## See a plan's split criteria (`plan-tool split-criteria`)

`plan-tool split-criteria [<name>]` answers "why is this plan shaped
this way?" It shows the structural-split axis the tool reasons over —
the read-only companion to `plan-tool convergence`. It has two modes:

- **No argument** → the plan-independent **legend**: every split
  criterion the tool applies, across all three altitudes, plus the
  remedy vocabulary (re-split / scope-out / merge / re-seed).
- **A plan argument** → the per-plan **breakdown**: which criteria fire
  for that plan, on which steps, each with a one-line reason.

Like `plan-tool convergence` and `plan-tool status`, this is a
read-only "tell me the state" diagnostic. It spends no claude, mutates
nothing, writes no run-log entry, and always exits 0.

## Defaults

These defaults apply to enabled repair loops in `create`, `detail --iterate`,
`completeness-audit --iterate`, `split`, and `merge`.

| Flag | Default | Source | Effect |
| --- | --- | --- | --- |
| `--iterate` / `--no-iterate` | `create`, `split`, `merge`: `--iterate` (on). `detail`, `completeness-audit`: `--no-iterate` (off). | `BooleanOptionalAction` + per-subparser `default=True` on `create`, `default=False` on `detail` | Master switch. Off ⇒ `IterativeBudget(enabled=False)` ⇒ `should_continue` short-circuits with `"disabled"` on the first call. |
| `--max-iterations N` | No round cap | `_resolve_iterative_budget` | Set a positive cap on completed rounds per repair loop after its initial scan. |
| `--iteration-budget SECONDS` | `1800` | `convergence.DEFAULT_ITERATION_BUDGET_SECONDS` | Debounced no-progress deadline: fires only after SECONDS pass with zero forward progress. It resets on every round and every `apply_finding` call, so a single 15-20+ minute claude call never trips it — this is not a cap on total loop wall-clock (see `--time-budget` for that). |
| `--time-budget SECONDS` | Off (`0`) unless set through `PLAN_TOOL_TIME_BUDGET` | `convergence.IterativeBudget.hard_budget_seconds` | Stop at a round boundary once elapsed time reaches SECONDS, even if the count is improving. An in-flight model call can finish after the requested time. See [Headless](#headless) for budget scope. |
| `--max-stall-rounds N` | `2` | `convergence.DEFAULT_MAX_STALL_ROUNDS` | Stop after N consecutive completed rounds without a strict new low in the tracked finding count. Pass `0` to disable this safeguard. |

- **On by default:** `create`, `split`, and `merge`. For `split` and
  `merge`, the loop runs when detail authoring is enabled. Pass
  `--no-iterate` to skip iteration.
- **Off by default:** `detail` and `completeness-audit`. Pass `--iterate`
  explicitly for completeness audits. Keep detail authoring one-shot unless
  the user explicitly requests its quality loop.
- **Reconciliation:** neither `detail --reconcile` nor `run --reconcile`
  supports `--iterate`; both reject it with exit 2. Detail reconciliation
  also rejects `--no-iterate`. Standalone `reconcile-plan` and `reconcile-code`
  do not accept iteration flags. Use saved reports and session-directed
  corrections followed by a new invocation. Plan-side reconciliation is
  pre-execution only; after execution, keep the plan canonical with
  `reconcile-code`. The internal reconcile loop keeps its default cap of
  three rounds and measures stalls against the previous round.
- **Other unsupported routes:** `annotate`, `verify-all`.
  `annotate --iterate` exits 2 before writing anything, because
  `annotate` is a single classification pass plus deterministic
  renderers, not a loop. The convergence step happens on the next run:
  `create --from-existing <seed> --iterate`.

## When to use `--iterate`

### Reach for `--iterate` when

- You're authoring a brand-new plan with `create` and want the
  deterministic completeness primitives (body sections, detail
  coverage, references) to drive repair and re-audit before
  you hand it to a developer.
- You explicitly request iterative detail authoring with `detail` and want the
  `detail-quality.md` review to drive quality revisions on the
  just-written body — citations tightened, vague prose pinned to real
  line ranges, generic bullets replaced with code-checkable ones.
- You want supported deterministic authoring fixes to run headlessly
  (`-y < /dev/null`). Conceptual audit gaps still need session-directed
  judgment; headless mode does not turn them into automatic applies.

### Skip `--iterate` when

- You only want a report: use `verify-all`, or pre-execution
  `reconcile-plan --no-walk` to save findings without applying them.
  (`completeness-audit --iterate` converges only its deterministic findings
  and leaves conceptual gaps for session-directed edits.)
- You're debugging a claude regression and need iteration-1 state to
  inspect before iteration 2 overwrites it. Pass `--no-iterate`
  explicitly for `create`, where omitting the flag opts you INTO the
  loop. `detail` already writes once unless you pass `--iterate`.
- You're in CI with a hard wall-clock cap and one extra claude call per
  iteration is too expensive (or pass `--max-iterations 1` for exactly
  one pass — see tiebreakers below).
- You want a single authoring pass: use `create --no-iterate` or plain
  `detail`. Do not add iteration flags to reconciliation commands.

**Tiebreakers:**

- **One repair round or one authoring pass.** `--max-iterations 1` allows
  up to one scan/apply/re-scan round after the initial scan.
  `--no-iterate` skips the repair loop.
- **Round cap scope.** A supplied cap applies per repair loop. Each detailed
  step gets its own round allowance and no-progress deadline. `create` runs
  one repair loop per plan.

## How the loop terminates

Each `should_continue` stop is named by the code in the loop's stop banner.

- **Converged** (`converged`). After at least one round, no open findings
  remain; `detail` counts only apply-eligible findings.
- **No blocking findings** (`no_blocking_findings`). Only
  `completeness-audit --iterate` stops on it: after at least one round, no
  remaining finding is `medium` or above. `create` and `detail` never stop on
  it, and the reconcile commands expose no iteration loop.
- **Budget exhausted.** The iteration count hit `--max-iterations`
  (`max_iterations`), no forward progress was made for `--iteration-budget`
  seconds (`deadline_exceeded`; a debounced no-progress deadline, not a cap on
  total time; `--time-budget` is the total cap), or `--time-budget` was reached
  (`time_budget_exceeded`).
- **Marginal stagnation** (`marginal`). At least half of iteration N's open
  findings were already open in iteration N-1, so the round is mostly
  re-finding the same set: little further progress, though the open set may
  even have grown.
- **No progress** (`no_progress`). The initial scan sets the starting low.
  Each completed repair round must beat the lowest tracked count so far to
  reset the stall streak. By default, two consecutive rounds without a strict
  new low trigger this stop if no earlier stop applies. For `3 → 4 → 3`,
  neither repair round beats the initial three.
- **Disabled.** `--no-iterate` skips the loop and performs one pass, so no stop
  line prints (`disabled`).

The tracked count is a nonnegative integer, so it can reach a strict new low
only finitely many times. The default stall rule therefore bounds completed
repair rounds with or without an explicit round cap, even when graceful stop
is unavailable. Passing `--max-stall-rounds 0` removes that guarantee.

A banner's open total can include findings outside the stall count. `create`
tracks deterministic findings before apply triage. Per-step detail tracks
apply-eligible findings, while its banner can include deferred findings.
Completeness repair tracks deterministic and self-consistency findings.
Its repair stop banner counts that tracked set. Combined audit output can
also include conceptual findings.

`completeness-audit` can also stop on `all_auto_apply_findings_deferred` or
`manual_fix_blocking_findings`, and it reports `converged`,
`no_blocking_findings` or `all_auto_apply_findings_deferred` as
`terminal_hand_apply` while stage-bar blockers remain;
see [`how-to/pipeline/audit.md`](how-to/pipeline/audit.md).

**Exit codes.** Every `should_continue` stop exits 0: the loop completed, and any findings still
open are in the report (and, for `completeness-audit --json`, the
`has_blocking_findings` flag), which CI / aggregation scripts inspect instead of
the exit code. The exception is `completeness-audit --fail-on-findings`, which
exits 1 unless the audit is complete, no blocking findings remain, and the stop
is `converged`, `no_blocking_findings` or `all_auto_apply_findings_deferred`; a
`marginal`, `no_progress` or budget stop therefore fails a CI step that passes
the flag. A loop-internal halt (for example pre-apply drift) exits 2 and wins
over the flag, and a failed `--commit` exits 1; see
[`how-to/pipeline/audit.md`](how-to/pipeline/audit.md).

## Checkpoint interaction

`create` includes the iteration index in
`_initial_steps_input_hash` / `_references_input_hash` — so iteration
N+1's claude call is **not** served the cached body from iteration N
when you resume. Each completed iteration's payload caches at its own
slot, and a resumed run replays them in order.

`detail` does *not* extend its hash keys. `detail` relies on `apply_finding` mutating the file
in place between iterations, and `run` doesn't go through the
checkpoint module at all. When you resume an interrupted `create
--iterate` run, the cache replays each completed iteration; only the
in-flight iteration re-invokes claude.

## Headless

See [Iterating headlessly](OPERATIONS.md#iterating-headlessly) for the
full `-y` × `--iterate` interaction: the `apply-all` default, and how a
completed loop exits 0 with any open findings still carried in the
report for CI gates to inspect.

### Set an unattended budget

Use a positive `--max-iterations N` to cap rounds per repair loop, or
`--time-budget SECONDS` to limit elapsed time cooperatively.

```bash
plan-tool completeness-audit my-plan --iterate --yes --max-iterations 3 < /dev/null
plan-tool completeness-audit my-plan --iterate --yes --time-budget 900 < /dev/null
```

The time budget is checked at round boundaries. An in-flight model call can
finish after the requested time. Detail authoring shares its elapsed-time
budget across steps. A completeness tail started by `detail`, `split`, or
`merge` gets its own round allowance and starts a fresh elapsed-time budget.
`--iteration-budget` sets the debounced no-progress deadline.

### Request a graceful stop

1. Start the command in the background from the intended checkout, leaving
   stderr visible. Save its process ID.

   ```bash
   plan-tool completeness-audit my-plan --iterate --yes < /dev/null &
   audit_pid=$!
   ```

2. Wait for `Graceful stop request path: …` on stderr. Then touch the exact
   path it prints. The path can point to a different checkout from your
   current directory.

   ```bash
   touch "/path/to/selected-checkout/.plan-tool/stop"
   ```

3. Wait in the launching shell and check the exit status. The active unit,
   including any model call in progress and its required saves, can take
   several minutes to finish.

   ```bash
   audit_status=0
   wait "$audit_pid" || audit_status=$?
   printf 'Audit exit status: %s\n' "$audit_status"
   ```

The command acquires the selected checkout's mutation lock (the project-root
lock outside Git), clears any stale request, then announces the path once.
Only the lock holder consumes the request at a successful boundary. A
symlink, directory, tracked entry, staged entry, or filesystem error can
disable graceful stop. The default stall rule still bounds completed repair
rounds. A request posted after the last boundary
check, including during a final save or commit after that check, is too late
for that run. The next participating startup clears it as stale.

| Command | Modes that accept a stop |
| --- | --- |
| `create` | Iteration is on by default. `--no-iterate` and `--reprocess` leave requests alone. |
| `detail` | Opt in with `--iterate` or use `--detail-only`. |
| `completeness-audit` | Opt in with `--iterate`. |
| `split`, `merge` | Iteration and detail authoring are on by default. Keep both enabled. |

The request itself needs no terminal or input. `--yes` retains its normal
headless behavior for the command's confirmations.

### Check the saved work and continue

At a successful stop boundary, completed publications and applied edits stay
saved, along with the boundary's required writes, pointers, checkpoints, and
requested commits. A merge whose fold is in progress finishes the first
merged body. Authoring can leave later bodies, quality work on a saved body,
or the automatic completeness audit pending. An audit can save evidence
while still owing sampler passes or requested purity checks; a purity check
counts as owed when it did not run in that process, even if a cached verdict
would let the next run finish it without a model call.

Read the stop summary and the saved plan. Run `plan-tool status my-plan` from
the intended checkout with the same plan discovery settings. Verify the plan
filename and current step IDs, then use the summary and saved bodies to
identify unfinished work and confirm any intended replacements. Use a printed
continuation only if it selects that plan and exactly the intended work. If
selection is ambiguous or would replace a body without authorization, use the
manual guidance for the named checkout, plan path, pending targets, and
outstanding audit work.

| Saved state | How to continue |
| --- | --- |
| `create` publishes a plan | Continue with the appropriate completeness audit on the saved plan. |
| `create` stops with an unpublished split proposal | Follow the seed-carving guidance in the summary. |
| `split` or `merge` stops before the rewrite | Replay the original operation after confirming its targets. |
| `split` or `merge` publishes the rewrite | Use the saved numbering for unfinished bodies, or continue with the pending audit. |
| A detail batch leaves bodies pending | Use the targeted detail procedure below. |

For an iterating detail batch, use `detail my-plan --step N --iterate
--no-completeness --no-split` for the verified targets. For a forced batch,
add `--force` and verify that each command replaces just one unfinished body.
Use `--no-iterate` in place of `--iterate` for every per-body continuation of
a `--detail-only` run, including ordinary targeted continuations. Once the
bodies succeed, run one standalone iterative completeness audit if the
original run enabled it.

Review any deferred split candidates listed in the stop summary explicitly
before acting on them.

Resume a confirmed sampler checkpoint with the same audit inputs, backend,
resolved model, and sampling settings (pass cap, dry-round count, and novelty
threshold). Keep `--no-reuse-audit` on the continuation so a saved final audit
cannot bypass the checkpoint, and preserve `--purity` if requested. If the
sampler finishes naturally, use its saved result. If saving the checkpoint
fails or the command cannot safely select it, follow the manual guidance and
account for outstanding passes or purity checks before running another audit.

### Read the result

An honored request reports `stop_requested` and follows the
`time_budget_exceeded` exit convention. The ordinary exit status is `0`.
`completeness-audit --fail-on-findings` exits `1` on an honored stop, even
with clean evidence. Read the audit result separately from the exit status.
Outstanding requested audit work makes the result incomplete, and finished
audit work retains its evidence verdict. A stop in an automatic audit carries
that disposition back through the authoring command. Failures retain their
own status.

## Operational recipes

See [RUNBOOK.md → Workflow: drive an authoring task to convergence](../RUNBOOK.md#workflow-drive-an-authoring-task-to-convergence---iterate)
for end-to-end recipes against each subcommand.
