# Bedrock model comparison for plan-tool — 2026-12-14

Account `sandbox-bedrock`, us-east-1. Costs are list-price estimates from token counts, not a bill.

## Verdict

First-round verdict; "Later results" below supersedes it where they differ.

- Claude Sonnet 4.6 and Kimi K3 are level and ahead of the rest on real repairs.
- Kimi K2.5 and GLM 5 cost more per successful repair than Sonnet 4.6, despite lower token prices.
- No Qwen model is a contender.

## Real backlog repairs (independent check + project tests + file scope)

Passes over attempts that ran. Three attempts per cell were planned; the spending cap ended the runs early.

| Model | caller-attribution | self-reference | report-deduplication | Total | $/attempt | $/pass |
|---|---|---|---|---|---|---|
| Claude Sonnet 4.6 | 2/2 | 2/2 | 0/1 (a) | 4/5 | 1.43 | 1.79 |
| Kimi K3 | 2/2 | 2/2 | 0/1 (b) | 4/5 | 1.44 | 1.81 |
| Kimi K2.5 | 0/3 | 2/3 | 0/2 (c) | 2/8 | 1.32 | 5.28 |
| GLM 5 | 0/3 | 2/3 | 0/2 (c) | 2/8 | 2.37 | 9.48 |
| gpt-oss-120b | 0/3 | 1/3 | 0/3 | 1/9 | 0.09 | 0.77 |
| MiniMax M2.5 | 0/3 | not run | not run | 0/3 | 0.30 | - |

(a) The edit passed all three checks but hit the 6M input-token limit before finishing.
(b) Behavior check passed, project tests failed.
(c) Includes attempts that passed the behavior check and tests but edited a file outside the allowed list.

The source repo's second version of report-deduplication also allows `completeness_cmd.py`. Scored that
way, K2.5 and GLM 5 are each 3/8 ($3.52 and $6.32 per pass). The prompt these runs received did not
allow that file, so the table keeps the stricter score. The ranking is the same either way.

## Later results (supersede the verdict above where they differ)

### Ergo 1.0 on the real repairs
6/6 reported bugs fixed with no side effect; 4/6 finished within limits; $0.83 per first attempt. Both
report-deduplication attempts had correct edits and hit the input-token limit; one repair pass finished
them. $1.10/$3.30 per 1M. Needs a role exempt from the region service control policy.

### Rescoring: reported bug fixed, apart from side effects

| Model | Attempts | Reported bug fixed | Also no side effect |
|---|---|---|---|
| Ergo 1.0 | 6 | 6 | 6 |
| Claude Sonnet 4.6 | 5 | 5 | 5 |
| Kimi K3 | 5 | 5 | 5 |
| Kimi K2.5 | 8 | 8 | 5 |
| GLM 5 | 8 | 7 | 4 |
| Qwen3 Coder 480B | 6 | 6 | 4 |
| gpt-oss-120b | 9 | 6 | 4 |
| MiniMax M2.5 | 3 | 3 | 0 |

### Minimal repair loop (not plan-tool's audit)
11 attempts: every hidden check passing rose from 4 to 5, 1 clean, $19.64 of loop cost against $8.08 of first attempts.
The reviewer approved candidates whose side effect the check caught.

### plan-tool flow, caller attribution
Opus 4.6 create, Sonnet 4.6 audit, detail and reconcile-code; Kimi K2.5 and Qwen3 Coder 480B implement.
In the valid run both ended with all three checks and the touched test files passing. `run` did not
mark the step done for either (test gate). Qwen left stray scratch files. One run per model.
The first run is not valid (pytest-xdist missing) and is kept in `results/flow-run1-gate-broken/`.
The test gate here runs only the two touched test files: the full suite does not finish in the sandbox.

Total estimated spend: $127.57.

### Seed to implementation replay, arm 1 (Opus plans, Sonnet audits and builds)

Replay of the real `project-model-selection` feature from its seed at the base commit, scored with 10
hidden behavior tests (0/10 on the starting code, 10/10 on the real implementation).

| Stage | Result |
|---|---|
| Plan (Opus) | 8 steps (the real feature took 4) |
| Gate 1 audit | 1 finding, applied; plan changed |
| Detail | $8.15 |
| Gate 2 audit | 13 findings, none high; applied or rejected by a Sonnet session |
| `run` | 2 steps stopped; a Sonnet session fixed each and plan-tool accepted it |
| Hidden tests after `run` | 6/10 |
| `reconcile-code` (about $8.14) | no change; 6/10 |

Stage cost about $34 of a $50 cap. The model's own suite passed at every stage.

The 4 failing functions (5 of 25 parametrized cases) are edge cases the loops did not catch:
a null `default_backend` accepted instead of a usage error; a preflight that fires where the real
feature stays lazy; mixed-case or padded `default_backend` raising a spurious `--model` hint; and
catalog discovery still running for a configured model. The audits compare the plan with itself, so
only the hidden tests compared the result with the real behavior.

Limits: one plan, one run. The seed had two sections appended (audit guardrails, expected placement)
because current `create` rejects the original seed. `/code-review` was not part of the arm. A first
attempt (0/10, then 6/10) is void: harness faults, kept in `results/replay/arm1/first-attempt-run-stages/`.
Arm 2 (cheap builder on the same plan) has not been run.

### Arm 2 (same plan, Ergo builds)

Arm 1's workspace reset to its `gate 2 applied` commit, so the Opus plan, both audits and the detail pass
are shared. Ergo 1.0 ran `run --all` (no Bash in the build, as in arm 1). No `reconcile-code`.

- All 8 steps passed in plan-tool with 0 fix sessions (arm 1 needed 2, by Sonnet).
- Hidden tests: 6/10, the same score as arm 1. Own tests pass. Same 9 files changed.
- Build cost $4.42, against $14.24 for arm 1's build and fixes. Plan and audits are not included in either figure.
- Same misses in both arms: Ergo failed the same 4 test functions (5 parametrized cases) as Sonnet, checked by
  diffing the two failure lists. The code differs between arms (`backend.py`, `backend_config.py`, `cli/app.py`).
  Read: the plan and audits did not pin these edge cases, so two different builders missed them alike. The
  leverage for passing more hidden tests looks to be at the plan stage, not the build model.
- Limits: one run per arm, and the builds share a plan, so they are not independent. Ergo needs the
  `myisb_IsbAdminsPS` role.

### Arms 2b and 2c (Qwen and Kimi K3 build the same plan)

Same setup as arm 2: arm 1's workspace at `gate 2 applied`, builder swapped, no `reconcile-code`.

| Builder | Steps done | Fix sessions | Hidden tests | Build cost |
|---|---|---|---|---|
| Qwen3 Coder 480B | 3 of 8 | 4 | 6/10 | $5.22 |
| Kimi K3 | 8 of 8 | 0 | 6/10 | $10.92 |

- Qwen: steps 1 to 3 each failed in plan-tool and were fixed by a Qwen session, then accepted. Step 4 stopped with
  "context window exceeded", and the run ended unfinished after four fix sessions. Its 6/10 comes from steps 1 to 3
  alone, so the hidden tests exercise the early steps and do not show the rest was built.
- A first Qwen run (0/10, "stopped on step 2") is void: after one failed accept my loop read the step number from the accept log,
  missed the pattern and told fix sessions 2 to 4 to fix step 1. Fixed in `replay/replay.py`; the run is kept in
  `results/replay/arm2b-qwen-invalid-harness-step-bug/`.
- Kimi K3 and Qwen failed the same 4 test functions as arms 1 and 2 (diffed failure lists). Four different builders, one
  shared set of misses, so the plan sets the ceiling here.
- Kimi K3 cost about 2.5 times Ergo for the same score. Its list price ($3.30 / $16.50 per million tokens) is above
  Sonnet's.
- Arm 3 (Sonnet 4.6 as planner) failed twice at plan-tool's first call. Cause: Sonnet wrote analysis before its JSON
  answer (`{"outcome":"single"}`, correct), and plan-tool parses the whole reply with a strict `json.loads`, so `create`
  refused. Raw reply: `results/replay/arm3-dump/`. Not tested: whether Claude Code's Sonnet does the same.
- Limits: one run per builder, one shared plan.

### Cheap auditors (gate-1 completeness audit, three plans, clean and flawed)

Can a cheaper model run plan-tool's bare-plan `completeness-audit`? Three saved plans (caller-attribution,
self-reference, report-deduplication), each audited once as it was and once with two flaws injected by hand: an
invented identifier, and either a test file dropped from a step's file list or a pointer text that disagrees with the
step that tests it. Single pass, no `--iterate`, detail files removed. Script: `audit_test.py`; results in
`results/audit-test/`.

| Auditor | Injected flaws found (of 6) | Findings on unflawed plans (avg, high) | Cost per audit | Total |
|---|---|---|---|---|
| Ergo 1.0 | 5 | 3.3 (1.7) | $1.13 | $6.75 |
| Claude Sonnet 4.6 (control) | 4 | 1.0 (0.0) | $0.90 | $5.40 |
| Qwen3 Coder 480B | 3 | 3.3 (2.3) | $0.28 | $1.69 |

- Sonnet caught the invented identifier and the pointer mismatch every time and missed the dropped test file both times.
  Ergo missed only the dropped test file on self-reference. Qwen returned one off-target finding on report-deduplication
  and caught neither flaw there; on self-reference it missed the invented function.
- Ergo's findings on unflawed plans read as real plan gaps (a step that cannot pass under its own design, a pointer with no
  target when there are no findings). Qwen's 7 findings (5 high) on the unflawed self-reference plan include near-duplicates.
- Read: Ergo is a reasonable cheap auditor on AWS, matching or beating Sonnet at a similar cost. Qwen is a third of
  the price but inconsistent, so not a sole gate.
- Limits: three plans, one pass each, flaws chosen by hand. Detection is a keyword rubric, so a miss can be a differently
  worded finding; the findings behind each miss were read, not every finding. Findings were counted, not graded, and
  there is no downstream build, so this does not show the audit improves a build. 18 audits, $13.84; about $15.7 of the
  $30 cap including interrupted runs.
- Harness notes: three setup attempts on report-deduplication failed because git's background maintenance
  (`gc --auto`, `maintenance --auto`) deleted loose objects while the workspace was being copied; `audit_test.py` now
  turns both off. One run stopped when the SSO login expired, with no charge after the expiry; the finished audits were
  rerun for comparability. Partial files: `results/audit-test/report-deduplication-partial/`.

### Audit, then build (report-deduplication, one run per arm, inconclusive)

Each arm starts from the report-deduplication plan, clean or with the two injected flaws. Audited arms get one
audit pass, a Sonnet 4.6 session applies the findings, plan-tool writes detail, and Ergo builds. Script:
`audit_build.py`; results in `results/audit-build/`.

| Arm | Injected flaws left | Build | Independent check | Project tests | In file scope |
|---|---|---|---|---|---|
| Clean plan, no audit | none injected | halted at step 2 (input-token limit) | fail | pass | no |
| Flawed plan, no audit | both | all 3 steps | fail | pass | no |
| Flawed, Sonnet 4.6 audit | invented function | halted at step 1 (test-authoring gate) | fail | pass | yes |
| Flawed, Ergo audit | none | halted at step 1 (input-token limit) | pass | pass | yes |
| Flawed, Qwen3 Coder 480B audit | invented function | halted at step 2 (input-token limit) | fail | pass | no |

Only the Ergo-audited arm fixed the bug. The clean-plan control failed too, four of the five builds did not
finish, and there is one run per arm, so this does not show that the auditor's model changes what gets built.

### Plan-stage edge-case review (one run per reviewer and prompt)

Each reviewer reads the replay's plan (after both audits and detail), the seed and the code, and lists up to 12
behaviors the plan leaves out. Prompt A is generic. Prompt B adds topic hints written after the four misses were
known, so its results are an upper bound. Script: `edge_review.py`; replies in `results/edge-review/`.

- The keyword rubric in `summary.json` overcounts and is not a score.
- Reading the replies, about one of the four shared misses is named clearly: Ergo, generic prompt, on the preflight.
- The hinted prompt did not help.
- Ergo's hinted reply was empty.

### Detail written by cheaper models (incomplete)

Arm 1's plan at `gate 1 applied`, `detail --no-completeness` by the cheaper model, then an Ergo build. No gate 2
audit, so this differs from arm 2 in more than the detail model. Script: `replay/arm_detail.py`.

- Qwen3 Coder 480B wrote 6 of 8 detail files; steps 1 and 5 were unparseable after 2 attempts. No build.
- Ergo wrote all 8. The build was stopped during step 7 and has no hidden-test score. About $12.6 spent.

The replay workspaces lived in macOS temporary storage and no longer exist. The logs and results under
`results/replay/` remain, but further arms cannot reuse arm 1's plan.

### Were the four shared misses knowable? (2026-12-16, no model runs)

Each failed behavior compared with the seed (`2ab152336`) and the code before the feature (`d858703b1`).

| Missed behavior | Knowable | Evidence |
|---|---|---|
| `null` `default_backend` is an error | stated | The seed says it "must be a non-empty string when present"; review replies show the replay plan said so too |
| A project default does not force a preflight when `--model` selects Claude | implied | The seed keeps preflight behavior; the code comments that a model-only Claude selection stays lazy |
| A configured model skips catalog discovery | inferred | The code fetches the catalog only when no model is supplied |
| `Codex` or ` codex ` raises no `--model` hint | partly | Backend lookup ignores case and spaces, but the existing hint comparison does not |

The hidden tests are a fair measure. For preflight, the review replies quote detail files prescribing
`or project_default_backend is not None`, which forces the preflight even when `--model` overrides the project
default, so that error was in the detail files and the audits passed it. "The plan sets the ceiling" above means
the planning artifacts, detail included, not the seed.

Candidate next test (not run): detail checks each piece of code it prescribes against the seed's "preserve" and
validation rules, with a test case for each.

Limits: one feature and one plan. The replay plan and code no longer exist, so this rests on the recorded failure
descriptions and on quotes in `results/edge-review/`. For the `null` case it cannot be told whether detail or
the builders dropped the rule.

## Qwen

| Model | Real repairs passed | Screen |
|---|---|---|
| Qwen3 Coder 30B | 1/6 | 0.50 |
| Qwen3 Coder 480B (us-west-2) | 0/6 | 0.91 |
| Qwen3 235B (us-west-2) | 0/6 | 0.32 |
| Qwen3 Coder Next | 0/3, three more not run (login expired) | 0.80 |

## Screen (4 synthetic tasks, 2 trials, 32 models)

| Model | Score | $/run | $/1M in, out |
|---|---|---|---|
| Ergo 1.0 | 1.00 | 0.027 | 1.10, 3.30 |
| Kimi K3.1 | 1.00 | 0.065 | price assumed equal to K3 |
| Kimi K3 | 1.00 | 0.083 | 3.30, 16.50 |
| Kimi K2.5 | 0.99 | 0.0076 | 0.60, 3.00 |
| Claude Sonnet 4.6 | 0.99 | 0.049 | 3.30, 16.50 |
| Claude Opus 4.6 | 0.99 | 0.135 | 5.50, 27.50 |
| GLM 5 | 0.99 | 0.0105 | 1.00, 3.20 |
| MiniMax M2.5 | 0.96 | 0.0085 | 0.30, 1.20 |
| Claude Haiku 4.5 | 0.96 | 0.040 | 1.10, 5.50 |

gpt-oss-120b scores 0.75 after the tool-name fix and fails the false-premise case in both trials.
Full rows: `results/screen.jsonl`. These tasks do not separate the strong models.

## plan-tool bench

Run `python3 report.py`. Detail and apply are near 1.00 for almost every model, so it mainly rules
models out. Three defects in the benchmark itself limit it:

1. The installed plan-tool interpreter has no pytest, so implementation hidden tests silently score
   0 of 0. `run_bench.py` works around this.
2. Each implementation cell implements one step but runs both steps' tests: 50% is the maximum.
3. Reconcile precision counts plan-tool's own missing-section findings against the model.

## Limits

- Samples are 1-3 attempts. Differences of one pass are not meaningful.
- All models ran through a minimal runner, not Claude Code. Claude scores are not Claude Code scores.
- Non-Claude runs used no prompt caching; Claude runs did. This narrows the real-task price gap.
- Claude Opus 4.7 and later, Sonnet 5.x, Haiku 5.5, GPT-5.4 to 6.3, Grok and GLM 5.3/5.4 are refused on
  this account. Sonnet 5.5 and Haiku 5.5 list below Sonnet 4.6 and are untested.
- Estimated spend was $85.13 in total. The first $40 cap was exceeded by $2.77 because cost was logged
  only when an invocation ended; it is now logged per call.

## Using these models with plan-tool

Not possible with the existing backends. Claude Code drives only Claude on Bedrock, and Codex needs the
Responses API, which Bedrock refused for K2.5, GLM 5 and Qwen Coder Next. `agent.py` is a test runner,
not a production backend.

## Rerun

- Screen: `~/.cache/bedrock-model-bench/bin/python screen.py --trials 2`
- Bench: `sh stage2.sh`
- Three attempts per repair for the leading four: `sh balance.sh` (adds up to $29)
- Real repairs: `sh stage3.sh` (skips finished cases; needs the task definitions from `cases/` in https://bitbucket.org/protagona/model-benchmarking (`BENCH_CASES` overrides the path))
- Cap: `BENCH_BUDGET_USD` (default 40, counted over the whole `results/ledger.jsonl`); `results/budget_override.txt`, if present, replaces it with an absolute cap on the ledger total (currently 327.93)
