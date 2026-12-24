# plan-tool directives (shared across coding assistants)

**Canonical source for how to *drive* `plan-tool` from an AI coding assistant.**
Repo-agnostic: everything here applies when authoring, auditing, or executing a
plan in **any** consuming repository. Rules specific to developing `plan-tool`
itself stay in this repo's `CLAUDE.md`.

**Who reads this, and how it is wired.** This file is tracked in the `plan-tool`
repo, so it reaches every clone and contributor. Three distribution paths:

- **`plan-tool install-skill`** — the primary way most consuming repos get
  this file. It installs this exact file as a literal sibling of the chosen
  backend's `SKILL.md` router at the resolved destination (`<root>/skills/
  plan-tool/`, or the `--user`/`--root .agents` variants), for `--integration
  claude`, `codex`, or `cursor` alike — reaching a Claude Code, Codex, or
  Cursor session directly, with no dependency on either path below.
- **The machine-local symlink** — on a workstation this repo's own clone is
  also exposed at a stable path so assistants that do not auto-load a
  user-level config can be pointed at it:

  ```
  ~/.claude/directives/plan-tool.md   ->  <plan-tool repo>/integrations/shared/DIRECTIVES.md
  ```

  - **Claude Code** — `~/.claude/CLAUDE.md` references it; project `CLAUDE.md`
    files reference it too.
  - **Codex / Cursor** — no user-level auto-load. When a project `CLAUDE.md` is
    supplied as the directive file, that file must carry an explicit pointer here
    so these assistants read it as well. Each consuming repo's `CLAUDE.md` is
    responsible for carrying that pointer.
- **A project `CLAUDE.md` pointer** — covers a session working in this repo
  before `install-skill` has been run.

If the symlink is missing (fresh clone, other machine), read this file directly
from the repo — the repo copy is canonical and the symlink is a convenience.

---

## Optional companion skills

Use companion skills for expertise the consuming project needs: its language
and framework, testing, root-cause debugging, code review, security,
documentation, release preparation, or handoffs. Choose a focused skill for a
recurring task; these recommendations add no package prerequisite or audit
gate. Keep plan-tool's workflow and the repository's contracts authoritative
under the session's instruction hierarchy.

Read a candidate's instructions, scripts, dependencies, and supported tools
before installing. Prefer skills that complement the workflow rather than
introducing a second planner, execution loop, or automatic parallelism. Check
conflicting advice against the repository's scope, test, and review rules.

Verify discovery in the current Claude Code, Codex, or Cursor Agent CLI.
Availability in an editor or parent session does not prove availability in a
fresh plan-tool backend subprocess. Keep required project contracts in tracked
guidance and plan artifacts; an optional personal skill is not their only home.
The source repository's `docs/how-to/companion-skills.md` has the selection
guide; `plan-tool install-skill` installs only the bundled integration.

## Invocation and discovery

`plan-tool` is a global CLI (`uv tool install --editable .`). Invoke directly:

```bash
plan-tool <subcommand> [args]
```

**Repo root** is auto-discovered by walking up to `.git` / `.plan-tool`; nested
checkouts are scored by manifest resolution. `--repo-root` is only for
overriding a wrong auto-selection. **Plans** are discovered per project via
`<repo-root>/.plan-tool/plans.json`.

**Artifact layout in a consuming repo:**

| What | Where |
| --- | --- |
| Plans | `docs/implementation-plans/<N>-<slug>.md` |
| Per-step detail | `docs/implementation-plans/plan-details/<slug>/NN-*.md` |
| Seeds | `docs/implementation-plans/plan-seeds/` (where `SEED_FORMAT.md` and `roadmap --apply` write them) |
| Tool state | `<repo>/.plan-tool/` (`plans.json`, `runs/<slug>/`, `checkpoints/<slug>/`) |

The `<N>-` tier prefix on the plan filename is **added by the tool** — pass a
bare slug to `create`, or you get `2-2-<slug>.md` and a detail directory whose
name breaks the convention every other plan follows.

## Setting up a repository: the project profile

`plan-tool init` writes `.plan-tool/project.json`, the tracked profile whose
intent, non-goals and decisions reach the scope-bearing prompts in `create`,
`detail` and `completeness-audit`. Its content is operator-confirmed by
contract: `init` rejects blank values and never infers them. A session sets it
up through conversation:

1. **Offer it** when the user asks to set up plan-tool in a repository, or
   before the first `create` in a repository with no `.plan-tool/project.json`.
   Offer, don't require: authoring works without a profile.
2. **Ask for the content.** Ask for the project's intent in a sentence or two,
   then for any non-goals and settled decisions. Ask; don't draft the intent
   from the code. Tightening the user's own wording is fine.
3. **Confirm the exact text.** Read back each value as it will be written and
   wait for the user to confirm it. Pass only confirmed values.
4. **Run it.** `plan-tool init --intent='…' [--non-goal='…']… [--decision='…']…`.
   Join each flag to its value with `=` so a value starting with `-` is not
   read as an option, and single-quote the value, writing a single quote
   inside it as `'\''`, so the shell cannot expand `$`, backticks or `!`.
   Then parse `.plan-tool/project.json` as JSON and check each value against
   the confirmed text after normalizing it as `init` does: trim the ends and
   collapse each run of whitespace to one space.
   `init` refuses an existing profile (revise that file and commit the change
   instead) and a gitignored one.
5. **Commit it.** The profile is meant to be committed; commit it under the
   repository's commit rules or tell the user to.

## Running from chat / automation (no TTY)

Treat every assistant-driven run as **headless**: close stdin and pass `-y`.
These independent syntax examples use an approved, committed seed for
`create`. Follow [Authoring hygiene](#authoring-hygiene) for that handoff,
then Gate 1 and Gate 2 for sequential authoring.

```bash
plan-tool create <slug> --from-existing <seed> --output-dir docs/implementation-plans -y < /dev/null
plan-tool detail <slug> -y < /dev/null
```

**Never** pipe an infinite empty-line source (`yes "" |`) — the input loop spins
against it. Closed stdin (`< /dev/null`) is the only safe choice.

**Every `create` / `detail` / `run` / audit call is long-running.** Run it in the
background, tee to a durable named log, and prefix any pipeline with
`set -o pipefail` — without it a failing command reports the exit status of
`tee` and a failure is read as success. Announce at launch what is running and
where to watch it.

### Monitor command liveness and recover safely

**Track the command, not only its output.** Retain the terminal session handle
and parent `plan-tool` process id from launch, and poll that same execution
until the shell reports its exit status. A yielded terminal cell, quiet log,
checkpoint, published artifact, or completed wrapper is not an exit signal
while an underlying command session or process remains live. Match
`.plan-tool/runs/<slug>/in-flight.json` to its `run_id` and inspect the
corresponding JSONL run log. `backend_terminated` with
`termination_reason: completed` means only that the backend call ended;
`plan-tool` can still publish, iterate, or finalize. Report completion only
after the original shell has exited and that run records `run_end`.

**Keep one active invocation per plan.** While the original parent process is
live or its exit remains unconfirmed, continue monitoring it. Do not start a
second `create`, attempt a checkpoint resume, or advance to `detail` or an
audit based only on a backend result. An interruption of a later attempted
resume says nothing about the original process; inspect the original process
and run id separately. After a confirmed exit, use its recorded outcome and
published artifacts to choose the next command.

**Diagnose a post-backend stall before intervening.** Take at least two
separated read-only observations of the original process, the matching run-log
tail, and the in-flight snapshot. Record the elapsed time since the last event
and distinguish an `awaiting_retry` phase from an idle post-backend phase.
Continue monitoring and report that evidence; ask the user before stopping or
killing a live `plan-tool` process. Consider recovery or resume only after the
original command has definitely exited.

**Classify preflight refusals accurately.** After confirmed exit, read the
reason. For an unmatched fence, unusable References, or a missing, duplicate,
empty, or placeholder guardrail section, fix the seed, get the user's approval
of the revised file, and commit it before retrying. These preflight checks
stop before routing and leave no run record. A `route: refused — file-backed
source: …` message reports a decision after preflight. When preparation
reports unsupported evidence, look through the approved seed for evidence
that supports the named section. If it is missing, add it under that heading,
get the user's approval of the corrected seed, and commit it before retrying.
If the evidence is present, follow the emitted instruction to retry unchanged.
For other route refusals, follow the printed reason and next action.

**A run another session launched is not yours to poll.** Watching a
`plan-tool` command you did not start — reading its `in-flight.json` or run log
until it disappears — is not an endorsed procedure. Ask the user how they want
to follow it (wait for its own exit, or have the launching session report).

## Creating several plans in one session

**The batch is a set the user names; never infer it from what exists.** Accept
specific plan rows or seed files, or a roadmap, which names all of that
roadmap's plan rows. Never default to every file in `plan-seeds/`, every seed
`roadmap --apply` promoted, or every row of a roadmap the user did not name.
Asked to create plans with neither a selection nor a roadmap named, ask which
ones.

- **Order.** For roadmap-derived plans, order the named rows by the roadmap's
  `ordering`; for seeds not tied to a roadmap, use the order the user gave.
- **A dependency outside the batch stops it.** A named plan that depends on an
  unnamed roadmap row with no plan yet stops the batch with a question; do not
  pull the row in.
- **Resume, don't restart.** Each plan resumes at its first incomplete stage of
  `create` → bare audit → `detail` → detail-grounded audit. A completed stage is
  skipped and reported. A plan whose latest audit has not converged on its
  current committed snapshot finishes that convergence before the next plan.
- **Sequential, stop at the first refusal.** Each `create` writes
  `.plan-tool/plans.json`, so plans are handled one at a time, and the batch
  stops at the first refusal (see "Classify preflight refusals accurately").

## Subcommands by intent

- **Roadmap** (project-altitude, above the pipeline): `roadmap <slug>` — see
  [Roadmap](#roadmap) below.
- **Discovery** (read-only, never calls the model): `list`, `status <name>`,
  `validate <name>`, `runs`, `checkpoint`, `convergence <name>`,
  `gate-status <name> --json` (saved final audit verdicts), `split-criteria`.
- **Authoring**: `create [slug]`, `detail <name>`, `split`, `merge`,
  `scope-out`, `scope-review`, `annotate <plan-file>`.
- **Audit — completeness** (judges the plan's own design): `completeness-audit`
  → `convergence` (loop trend). `gate-status <name> --json` reads the latest
  saved final verdict per stage; it runs no audit. It cannot report an
  invocation that writes no final sidecar, including
  terminal plan-quota stops.
- **Audit — reconcile/verify** (plan vs. code): `reconcile-plan`
  (**pre-execution only**), `reconcile-code` (**post-execution**),
  `verify-all --rollup`, `run --mode <review>`.
- **Execution**: `run <name>`, `run <name> --all`.
- **Integration**: `jira <name>`.

`validate` checks **format, not design** — it is never a substitute for an audit.

## Versioned persisted contracts

When a plan introduces, changes, defaults, or retires a persisted schema,
identity, or protocol version, treat existing projects and their stored data as
first-class scope. Before authoring detail or implementation, put one explicit
transition in the plan and its acceptance tests:

- compatible read plus safe rewrite;
- a bounded migration with its eligibility, interruption/recovery, and
  rollback or repair behavior; or
- a user-approved retirement after every known consumer and live record has
  migrated or been deliberately archived.

Name the legacy reader/CLI outcome and test both a successful transition and
an unsupported or unsafe legacy record. A new default writer version is not an
upgrade path, and a reader must never infer or silently upgrade an ambiguous
record. If any existing project or data cannot safely follow the selected path,
stop and surface that decision rather than shipping a compatibility break by
assumption.

## When a chat concludes a plan is mis-decomposed, audit the instruments before moving on

**Trigger:** you decide outside a `plan-tool` surface — in conversation, from reading code, from a
measurement — that a plan should be split, carved, re-cut, or withdrawn, and no
`plan-tool` surface told you so. That is a detector miss, and the only moment the
evidence is cheap to collect is right then.

**Do this before you act on the decision** (read-only, no model calls):

1. Read what telemetry recorded for that plan:
   `plan-tool telemetry`, or filter `.plan-tool/telemetry/decisions.jsonl` on the
   plan slug for kinds `granularity` (both `create-review` and `assessed`),
   `escalate-split`, and `step-provenance`.
2. Classify the miss into exactly one of three, because the fix differs:
   - **(a) It fired and nobody read it** — the signal is in the log with a
     non-zero `split`. The gap is surfacing/routing, not detection.
   - **(b) It ran and concluded otherwise** — assessments exist with `split=0`.
     The detector had inputs and was wrong, *or* was answering a different
     question than the one that mattered. Note which.
   - **(c) It never ran, or ran with no inputs** — an instrumentation gap.
3. **Record the case** with the plan slug, the conclusion, and which of
   (a)/(b)/(c) it was. Follow [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry)
   to find the tracker that owns it. A decision that leaves no trace
   teaches the tool nothing; the instruments cannot learn from a decision they
   do not record.

**Worked example, 2026-08-08 — and it landed on (b), with a twist worth
expecting.** `audit-trajectory-instrumentation` was withdrawn in a session
after its premise was disproved. Telemetry showed **17** granularity assessments across the
plan's life — one `create-review` plus 16 completeness-stage — reporting
**`split=0` every single time**, and `merge=1` on most of them: the instrument
pointed the *opposite* direction from the truth, consistently, and nothing
recorded the withdrawal. The twist is that the detector was not simply wrong: all
17 are **step-altitude** questions ("is any step over-packed?"), and the defect
was **plan-altitude** ("is this one effort or two?"). That question is asked
exactly **once**, at `create`'s distill pass, and never revisited — so the
altitude that mattered got one look and the altitude that didn't got seventeen.
Expect to find an altitude mismatch, not only a wrong answer.

## Which model to run a subcommand with

The driving assistant reads this skill and manages review checkpoints. The
execution backend is the CLI that plan-tool starts for model-backed work. The
model is the provider identifier sent to that CLI. A Codex driving session,
for example, can request the Claude backend if the Claude CLI is installed
and authenticated.

**Pass `--backend` or `--model` only when the user or the project's
instructions name one. Otherwise omit both, so plan-tool's defaults apply:
`.plan-tool/backends.json` where the repo has one, otherwise the built-in
defaults (`PLAN_TOOL_BACKEND`, else `claude`, on that backend's own default
model).** The file can select `default_backend` and
`backends.<name>.commands.<command>.model`; a backend's `model` supplies its
general default. The host assistant integration does not choose the execution
backend. `--backend` selects the backend while retaining its configured model
defaults; `--model` overrides model defaults, including every configured
command model. Only an explicit `--model` can infer a backend from its model
family; configured models never change the backend. Where no configured model
covers `create`/`roadmap`, those commands run on the backend's own default
model; to get the strongest tier there, set it in `backends.json` or have the
user name it.

See `docs/BACKENDS.md` in the plan-tool repository for configuration, command
aliases, and separate precedence tables.

The recommendations below are the values to configure in `backends.json`, or to
offer when the user asks which model to use. For Codex, `gpt-6.2-sol`. For
Claude, Opus for roadmap, seed and plan creation and Sonnet for subsequent work.
For Cursor, Auto with no model set.
Deterministic commands (`list`, `root`, `status`, `validate`) need neither
flag: an explicit `--backend` runs the eager executable preflight and can
fail on a machine without that CLI.

| Backend | Roadmap, seed, and plan creation | Subsequent model-backed work |
| --- | --- | --- |
| Codex | Sol `gpt-6.2-sol` | Sol `gpt-6.2-sol` |
| Claude Code | Opus: `claude-opus-5-5` | Sonnet: `claude-sonnet-5-5` |
| Cursor | no `--model`; Cursor's Auto | no `--model`; Cursor's Auto |

These are workflow recommendations. The benchmark records results on its
own fixtures and task families. See `docs/evidence/backend-recommendations.md`
in the plan-tool repository for the measured comparison.

Check model availability with `codex debug models` or `agent models` for the
installed backend.

- **Creation tier — roadmap, seeds, and `create`.** These establish scope and constrain
  everything downstream: the seed scope, step list, `depends_on` graph, and file
  footprints that every later `detail`, `run`, and audit round inherits. A wrong
  decomposition compounds because every step that follows elaborates it.
  File-backed `create` decides whether the seed supports one plan through
  direct assessment or preparation. When it needs a step proposal, that
  proposal authors the dependency graph.
- **Working tier — subsequent work,** including `detail`, `run`, both reconcile
  verbs, `verify-all`, `jira`, and the completeness audit. These scale with
  steps and iterations, and a weaker call surfaces as a failing test or a
  refuted claim rather than compounding.

**Why the completeness audit stays on the working tier, despite looking like
the conceptual surface.** Its *frame* is the limit, not its model: it is handed the
plan and asked whether the plan's ideas are sound, so it structurally cannot ask
whether the plan should exist. Measured 2026-08-08 — eight bare-plan rounds on
one plan, every finding real and correctly applied, none able to notice that the
plan's motivating symptom did not reproduce; a single conceptual question and a
throwaway replay script settled it in ~15 minutes. A stronger model there buys
sharper findings inside the frame that was already the problem. Spend it at
`create`, where the frame is still being chosen.

### Reasoning effort and billing

Reasoning effort controls how much work a supported model can spend on a
response. Higher effort can use more tokens and take longer. Set it through
the selected backend's settings or supported CLI arguments. `--model`
selects the model identifier. [Codex configuration](https://learn.chatgpt.com/docs/config-file/config-reference) ·
[Claude Code costs and effort](https://code.claude.com/docs/en/costs)

Billing follows the account and authentication mode of the subprocess.
API-key usage follows the provider's API billing. Signed-in CLI usage
follows the account's plan, allowances, and any enabled extra usage. Check
the current terms with the provider. [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) ·
[Codex plan limits](https://learn.chatgpt.com/docs/pricing) ·
[Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing) ·
[Cursor models and pricing](https://cursor.com/docs/models-and-pricing)

---

# Roadmap

`plan-tool roadmap <slug> --from-existing <concept.md>` turns a project-sized
concept brief into four gated artifacts — `01-domain.md` (entities, business
rules, workflows), `02-constraints.md` (each quality attribute with exactly
one disposition, plus the constraints discharging them), `03-components.md`
(logical components and pattern discharge), and `04-roadmap.md` (plan
mapping, ordering, assumptions) — plus draft seeds, all written under
`docs/implementation-plans/roadmaps/<slug>/`. The stage run is first-run only:
it holds each gate-clean stage in the resume directory
(`.plan-tool/runs/<slug>/roadmap-stage-resume/`), and publishes one immutable
version, a ledger-native feedback ledger, and the accepted head only after all
four stages pass. A failed run leaves only the resume directory and the next
run resumes from the first stage that is missing or fails its re-gate; a
changed brief refuses with a remedy (restore the brief, delete the named
resume directory by hand, or start a successor slug). Once an accepted head
exists, a stage run refuses: a roadmap with a head changes through ledger
feedback and candidate review (`docs/how-to/roadmap.md` § 6). The backend runs
only inside a stage; deterministic gates between stages retry a stage with
its violations quoted back, and stage runs are non-interactive (no prompt or
`-y`). Two non-zero exits: `1` when a stage spends its retry budget (backend
failure, unparseable reply, or gate rejection), `2` for a pre-flight failure
before any stage runs (for example an unreadable brief). Every command that reads the roadmap
reads the accepted version; a folder with no accepted head refuses with
`no published version`, and `docs/how-to/roadmap.md` § 1 owns the hand
conversion of an older folder (no tool migrates one).
Settle a `pending` decision with `roadmap <slug>
--settle-decision <artifact>:<decision-id> --settlement-evidence
<artifact>:<feedback-id> --confirm-decision-settlement`, citing an open
ledger item that approves it — never by hand-editing `status` in the
artifact (see `docs/how-to/roadmap.md` § 5); to ask for a change instead of
making it, submit a ledger item (`--submit-feedback`) and propose a candidate
(`--propose-candidate`); `--reopen-ledger-feedback ITEM_ID` reopens a
retained ledger item. `roadmap <slug> --apply` (plus a TTY
confirm, or `-y` under `--apply`) promotes draft seeds into `docs/implementation-plans/plan-seeds/`;
writes no plan and no manifest entry, and prints `create --from-existing`
lines on stage-4 completion. Feedback invalidates existing seeds without
replacing them; use `roadmap <slug> --refresh-seeds` to regenerate them
from current code, restoring archived sources and saving a diff report.
Until refresh, `create --from-existing` asks for stale-seed confirmation.
`roadmap <slug> --view {walk,ledger,index} [--mode {current,review}] [--id
ROW_ID]` is the read-only third mode: renders the traceability walk,
decision ledger, or reverse citation index over the accepted version — no
backend call, no stage run, no mutation. `roadmap <slug> --compare`
compares the accepted head with the active candidate (an omitted
`--comparison-target` means the active candidate and refuses when none is
active). `INDEX.md` in the roadmap folder is generated for people, rewritten
after every version-store change, and read by no command.

---

# The two audit gates

**A plan is audited twice: once bare, before any detail exists, and again once
the detail bundle is complete.** They catch different classes of defect, and the
early one is the cheaper of the two by a wide margin — a missing plan-level
contract, ordering rule, risk, or acceptance criterion caught before detail
authoring is one fix, not one fix multiplied across every detail file that
elaborated the gap.

**Parse every plan's YAML frontmatter before an audit or a commit.** A hand edit
that puts `: ` inside a plain scalar (an unquoted `title:` or step field) breaks
the YAML, and the audit then exits 2 without judging anything. Load each edited
plan's frontmatter with a YAML parser and fix the error first. Treat an audit
exit code 2 as a failed run, not a clean one: read its log.

## Gate 1 — the bare-plan audit (before `detail`)

**Run `plan-tool completeness-audit <slug> --iterate` on the plan as soon as
`create` lands, and again after any material change to the plan body — before
authoring detail.**

A plan is **bare** when one or more steps have no detail file.
`completeness-audit --iterate` supports that state deliberately: it judges the
plan body and the code at HEAD at the **plan/concept level**, labels the report
with exact `N of M` detail coverage, and does **not** treat a missing detail
file as a defect or claim its conceptual calls were detail-grounded.

**Read a bare-plan result by axis:**

- **`plan-correctness`** findings are actionable plan-body defects. Fix them.
- **`plan-completeness`** findings are recorded; medium findings on this axis
  do not block at bare stage. Detail-level remedies belong in `detail`.

The bare-stage bar does not put an explicit plan-level contract, ordering rule,
risk, acceptance criterion, or reader-selection decision out of reach.
**When the suggested fix changes the plan body, step graph, or acceptance criteria, apply the compatible findings by
hand as one bounded batch, commit, then re-audit.**

Leave a finding for `detail` only when its remedy genuinely specifies
implementation mechanics, a per-step detail contract, or fixture-level coverage.
Never copy those mechanics into the plan just to satisfy the early audit — and
never use a missing detail file as licence to invent detail content in the plan.

**Triage each bare finding before editing anything.** Label it: **R** (conflicts
with an accepted roadmap artifact), **B** (a plan contract), **P** (an owner's
product decision), **D** (a detail mechanism), **I** (settled by code or a
platform spike), or **T** (a tool artifact). Edit the plan body only for B.
Route R to roadmap feedback, P to the owner, D to `detail`, I to a step's test
or spike, and T to the bug backlog. Fix from the finding's plan-altitude
restatement, not from its `Fix` line, which often names a mechanism. The
labels exist because the default reading of a bare report — every finding is
a plan-body edit — is what pulls detail into plans.

- **R — a conflict with an accepted roadmap is not a plan-body fix.** Either
  align the plan to the roadmap, or record the departure as roadmap feedback
  with the owner's decision (`roadmap <slug> --submit-feedback`) and cite that
  record in the plan, so re-audits stop re-flagging it.
- **T — tool artifacts.** A finding that cites a stale roadmap or seed path is
  a known false positive: verify it once, file or cite the bug entry, and leave
  the plan alone. The same holds for a finding that reports as missing a path
  another plan in the same roadmap declares in `creates:`: the audit is shown
  those paths and told not to report them, but that is an instruction to the
  model, not a filter, and the rendered prompt is not saved. Check the cited path
  against the `creates:` of the other plans in the same roadmap; if one declares
  it, it is T. A path no plan in
  the roadmap declares is an ordinary finding.

**Diff a bare-round fix before committing it.** If it adds a table, algorithm,
schema constraint, state machine, file layout, or platform-specific behavior,
cut it to the one-sentence property and move the rest to the step's detail
hint. If a plan body grows by more than about a quarter across bare rounds,
stop and re-check altitude before the next audit: growth is the visible sign
that mechanism is landing in the body.

**Choose the artifact by the contract, not by the proposed implementation.** If
the plan names a safety, ordering, ownership, compatibility, bypass, or
acceptance property and a route does not uphold it, make a session-directed
plan-body correction that names the property and uncovered route. Leave a delivery choice
to `detail` when the finding only selects a mechanism. The narrow exception is
plan text that explicitly makes that mechanism the observable contract for a
named property; do not infer it from a plausible implementation choice.

This is the same altitude discipline as the plan-vs-step mismatch above: a
bare-stage finding stays at **plan altitude** (the contract) and never
descends into **detail altitude** (the mechanism) unless the plan text itself
made the mechanism the contract. A fix authored at the wrong altitude either
invents detail-level content the bare gate cannot yet ground, or leaves a
plan-level contract gap standing because its remedy was mistaken for
detail's job.

**Altitude also governs the language itself, not only which stage owns a
decision.** When several sections restate what is really one underlying claim
in slightly different words — the same condition list copied near-verbatim
into Architecture, Risks, Testing, and Acceptance criteria — that repetition
is itself a tell: the prose sits one altitude too low, each restatement is a
separate place to drift out of sync, and a reader has to reconcile N
phrasings to find the one rule that actually governs. State the shared shape
once — "these N items reduce to M independently-checkable ones; the rest are
consequences of them" — and have every other section refer back to it, rather
than repeating each instance mechanically.

**Keep the work proportional to the chosen intent.** A plan, detail, or audit
fix does not absorb a broader abstraction, adjacent workflow, or future
capability merely because it would be useful. Before adding it, name the
current outcome, acceptance property, authority boundary, safety invariant, or
ordering rule that cannot hold without it. If none exists, retain the fence and
follow [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry) for the deferred concern.
Use the smallest proof that satisfies the named property today.

**Every correction is true and proportional to the intent at its current
altitude.** At bare-plan altitude, state and prove the smallest plan-level
property that completes the intent; leave delivery mechanics to `detail`.
Before editing, sweep both the cited identifier and the concept's vocabulary,
then judge the proposed remedy against the goal and the bug's shape. Do not
mistake replaying one mechanism at every matched site for proof that the
mechanism produces the intended property.

The run-grade bare-mechanism / same-finding `edit_drift` advisory helps an
operator reconsider a likely detail-owned request. It is recommend-only, not
causal proof or an automatic deferral, and it changes no gate, continuation,
failure, or exit behavior. The
detail-grounded audit remains the stage that judges the selected mechanism.

**Proceed to `detail` when** a re-audit is confirmed-dry (or confirmed-low-yield
per the stopping rule below) against a fresh unchanged snapshot. Record the
report path, the `N of M` detail coverage, the audit-coverage verdict
(including a budget-limited result), and which remedies remain detail-owned. **After three
bare rounds, proceed to `detail` when the remaining findings are D, I, or about
text the previous round added**, and carry them as detail inputs; a fourth bare
round on them audits your own edits (the second of the three exits below), not the plan.

## Explicit overengineering checkpoints

Ask **“Are we overengineering this?”** at each transition below, even when
the audits find no defects. Correctness alone does not justify the design's
size or complexity.

| When | Compare |
| --- | --- |
| Before `create` (seed review), then before `detail` (bare-plan review) | The stated outcome against the proposed scope and step graph. Can a smaller effort deliver the same outcome? |
| After detail authoring, before `run` or Jira export | The selected mechanisms against the simplest workable implementation. Which current requirement needs each added abstraction, configuration option, state, or workflow? |
| Before applying each audit/review correction batch | The remedy against the defect. Does it close the invariant, or add a capability the outcome does not require? |
| During final code review, before requesting pull-request review | The whole change against the original outcome. What can be removed while preserving the acceptance properties? |

For direct changes, make the same comparison before implementation, before
each correction batch, and during final review. State the answer briefly in
the session: the required outcome, the simpler alternative, and the concrete
requirement that rules it out—or what you will simplify. Record the final
decision in the existing handoff or review ledger; no separate report is
needed. “More flexible” or “we may need it later” is not a current requirement.

Remove unnecessary machinery within the settled scope. If simplification
would change a settled contract or scope, surface the choice to the user
before proceeding; apply the existing audit-shape override rule when a shape
fires. This is an explicit session judgment, not a new automated check,
blocking predicate, or exit-code rule.

The prompts that invoke a model carry the same question: the `create`
step-proposal and plan-body prompts, `detail`, `completeness-audit`'s plan
audit, and `run`, each inside its existing smallest-proof block. None adds a
response field, section, or artifact, and a prompt contract test pins each.
The roadmap prompts (`roadmap-seed.md`, `roadmap-smallest-proof-boundary-header.md`),
`apply-finding.md`, and the reconcile prompts deliberately do not carry it:
the roadmap blocks keep the brief's stated requirements, a different directive,
and adding the question to the others would add a directive rather than extend
one. The apply pass is the first candidate if the set is widened.

## Gate 2 — the detail-grounded audit (after `detail`)

By default, a successful `detail` authoring run ends with a completeness
audit. The console prints the saved report path under
`plan-details/<plan>/reports/` beside the plan. Use `--no-completeness` to
skip this automatic audit.

Once every step has a detail file, run the **same iterative audit again** before
implementation. This is the final, detail-grounded gate. Correct its conceptual
findings through the same judged hand-edit loop below.

## Infrastructure plans: claim scope only for resources the plan creates

**An infrastructure plan makes scoping, isolation, and least-privilege claims
only for resources whose creation pattern it defines.** Resources the toolchain
or the platform creates and needs to operate (a deployment tool's bootstrap
roles, account-level services, managed roles) are out of scope, because the plan
cannot change them: a fix that wraps one in a mechanism the plan does not own,
or claims isolation over it, is false. List them in the plan as named
exceptions, one reason each, as a closed list. Judge findings against a listed
exception as informational; a finding against any resource not on the list,
including a toolchain resource the plan forgot to list, still stands. An
exception never covers a resource the plan's own code creates.

**Both gates use the same session-directed convergence loop and the same
judgment, but different conceptual blocking bars** (see below). The bare-plan
gate is an early design gate, not a lighter one.

**Bundle coverage vs audit stage.** `DetailBundleStatus.is_bare` describes
missing detail files; the **audit stage** selects the conceptual bar. Stage is
derived once per invocation by `derive_audit_stage`: `total == 0 → bare` even
when `is_bare` is false.

## Stage-differentiated conceptual bar (`completeness-audit`)

Closed stage vocabulary: `bare` | `detail`, hoisted once per
`completeness-audit` invocation (`derive_audit_stage` in
`plan_tool/cli/completeness_phases.py`).

| Stage | Conceptual bar (`is_blocking_finding`) | Notes |
| --- | --- | --- |
| **bare** (Gate 1) | `plan-correctness` medium demotes only on `classify_domain` → `docs`; `plan-completeness` blocks only at high/critical (medium never blocks, any domain); nit/info never | `classify_domain=classify_finding_domain` at both stages now |
| **detail** (Gate 2) | `is_blocking_finding(..., stage="detail", classify_domain=classify_finding_domain)` | Medium demotes only on **docs**; **code-logic**, **unit-test**, and unknown domain all stay blocking |

Non-conceptual findings (deterministic layer, self-consistency, etc.) always use
`is_blocking(severity)` — the stage bar applies only to `plan-correctness` and
`plan-completeness` conceptual recs.

**Mid-run steering.** When deterministic convergence finishes but conceptual bar
blockers remain, the iterate loop stop kind becomes **`terminal_hand_apply`**
(not `converged`). Close those gaps through judged hand-edits, commit, and
re-audit the changed snapshot. The iterate loop does not auto-apply conceptual gaps.

**Finalize / CI.** Clean eligibility requires a qualifying pass-conformance
sample that is **not** `budget_limited` ∧ bar-aware `has_blocking_findings` ∧
an eligible `outcome.stop_reason`. `audit_incomplete` is true when either
axis fails — pass-conformance (a malformed/failed pass) or `budget_limited`
(a well-formed sample that is still discovering at the pass cap) — and means
re-run with a live sample, not "raise `--audit-passes` first." Inspect
`--json` fields `stage`, `conceptual_bar_blocking_ids`, `audit_incomplete`,
and bar-aware `has_blocking_findings`.

**Three predicates — do not conflate:**

- `is_blocking(severity)` — pure severity floor; unchanged callers.
- `is_blocking_finding(rec, *, stage, classify_domain=...)` — **completeness-audit**
  conceptual bar only (bare vs detail above).
- `is_blocking_impact(rec)` — reconcile-loop blocking refresh and conceptual
  `material_new` only; **not** the completeness stage bar. `material_new` also
  takes `classify_domain` for the same docs-only demotion (stage-agnostic);
  reconcile-loop calls deliberately omit it.

The severity-aware **stopping rule** (BACKLOG #125) governs audit pass budget
and low-yield convergence — it is orthogonal to the stage bar.

**Deferred reporting polish** (full stop-reason vocabulary, set-aside handoff,
gate-2 tail copy): discarded (#260, `docs/history/backlog-decisions.md`). BACKLOG **#261** settled (2026-08-11,
closed) that create/detail/reconcile deliberately stay on their own
predicates — not a pending unification.

---

# The session-directed convergence loop

This governs **both** audit gates above.

<a id="who-is-driving-decides-how-conceptual-gaps-get-closed"></a>

## Close conceptual gaps through judged hand-edits

`completeness-audit --iterate` converges only its **deterministic
well-formedness** findings. The conceptual `plan-correctness` /
`plan-completeness` gaps are persisted **unapplied**. Human operators and
assistant sessions use the same workflow: read the saved report, verify and judge its findings, edit
the files directly, commit, and re-audit the changed snapshot. Hand-editing
includes assistant edits; it does not require a human to type the correction.

Interpret a completed audit report as a working hypothesis before treating its
findings as a plan-gap decision surface: verify cited code claims, group related
in-scope gaps, and apply bounded corrections that serve the stated plan intent.
An ordinary final with confirmed, current evidence is required to certify
convergence or to support a scope-changing disposition; it is not required to
begin the session-directed edit → commit → re-audit loop. If
`no-qualified-current-evidence` applies, do not re-run unchanged plan text
merely to obtain qualified evidence. First triage and correct through the session the
actionable in-scope plan gaps from the completed report, then run a fresh
grade-matched audit against the changed committed snapshot to measure the
effect. A budget-limited report alone cannot justify expanding, splitting, or
withdrawing a plan; those scope decisions remain user-owned.

Run `completeness-audit --iterate --commit` to converge deterministic findings,
then read every completed saved report. Map related in-scope plan-level gaps
as below, verify their code claims, and make bounded corrections that serve
the plan intent. Commit the correction batch and re-audit the changed snapshot.
Pause on genuine product questions rather than blind-applying — see “Pause on
a product question — ask, don't infer” below.

**Surviving interactive routes retain their own workflow.** For review/reconcile
walks and structural-escalation confirmations, a human uses the walk; an
orchestrating session supplies judgment wherever the interactive path would
skip or blind-apply.

## A plan's target (`run` vs `jira`) changes the remedy, not the audit bar

`completeness-audit`'s blocking bar is identical whether a plan will execute
through `plan-tool run` or ship as Jira stories for a human developer. Do not
invent a leniency mode — relaxed `is_blocking_finding`, a skipped ambiguity
check, "a human will read it so this can stay unresolved" — keyed on the
downstream consumer. Run-grade detail stays the one canonical, fully-audited
artifact regardless of who or what consumes it next.

Two settled decisions establish this rather than leaving it to instinct.
`detail --grade jira` (the compact Jira-grade detail lane) was disabled
2026-08-24 because that contract sheds the implementation facts — call sites,
exact edits, test rosters — that ground confident findings; a thinner artifact
audits worse, it does not audit more leniently on purpose. BACKLOG #169–171
(withdrawn 2026-08-21) rejected letting a Jira-facing artifact carry
implementation-planning confidence before a grounded implementation route
exists. A target-aware leniency mode reopens the same gap through a different
door: relaxing the check instead of shrinking the artifact still loses the
class of finding that matters most — a missing shared function, a wrong claim
about what a queried call actually does, anything a human implementer needs
exactly as much as an unattended one.

**What legitimately differs by target is the remedy you pick once a finding is
confirmed real, not whether it is raised or how severely:**

- An **ambiguity finding** — a genuinely unselected mechanism, not a
  factual or structural defect — on a `run`-targeted plan usually needs a
  deterministic guard in code: an unattended worker cannot ask a human.
- The same class of finding on a plan whose output is a Jira handoff can
  instead be closed by narrowing scope plus an explicit, documented
  Risk/Deferred note — a human implementer reads it and applies judgment. This
  is exactly what `jira --developer-handoff` already renders as suggested
  guidance rather than a binding requirement (`JIRA_FORMAT.md`'s
  "Developer-handoff companion" section).
- Findings about **factual accuracy, missing shared functions or call-site
  consistency, or architectural soundness are never eligible for the lenient
  remedy** — they are implementation facts, not ambiguity, and need the same
  fix regardless of target.

**State the target once, explicitly, when it is `jira`.** Add a line to the
plan's Overview/Outcome or scope fence — e.g. "this plan targets Jira handoff;
a human implements from the resulting stories, not `plan-tool run`" — so
whoever applies a confirmed finding later picks the right remedy shape without
re-deriving the distinction from scratch. This is guidance for the applier,
not a new audit input: it changes no gate, prompt, or blocking predicate.

## Before applying anything: audit the why, not the what

Every expensive audit mistake has one shape: **the mechanism stays correct while
the purpose goes unserved** — findings get *applied* instead of *interpreted*.
It recurs structurally, not through carelessness: **validity is local, necessity
is global, and only validity is visible from inside the loop.** A finding is
judged against the artifact in front of it, so it can be entirely right about a
thing that should not exist. No lens asks whether the step it names belongs. If
the session does not ask, nothing does.

**This is one half of a two-sided test.** *True to intent* — this section's
subject — means the mechanism actually makes the plan's stated intent hold; a
finding can be applied everywhere and still leave the purpose unserved.
*Proportional to intent* is the other bound (`Keep the work proportional to
the chosen intent`, Gate 1 above): the mechanism is no bigger, no more
general, and no more configurable than that same intent requires. A
correct-but-disproportionate mechanism is scope creep with a clean audit
trail; a proportionate-but-untrue one is exactly the failure this section
names. Check both, not whichever one the finding in front of you happens to
raise.

**The six named tells:** `arm-clustering` (material conceptual findings form a
strict-majority, contiguous proper arm of committed plan steps),
`check-saturation` (every part is correct but no producer delivers the intended
value), `measurement-instrument-adequacy` (a measurement instrument can't see
the data a decision relies on), `self-seeded-finding` (findings describe the
prior audit edit rather than the artifact), `remedy-proportionality` (the
proposed remedy outgrows the defect), `premise-conditioned-design` (a step's
design differs by the outcome of an investigation the same plan contains).

**The override rule.** When one of the registry's shapes fires it is a **scope
decision**, and the standing rule for scope decisions applies: **surface it to
the user rather than self-adjudicating.** You may not proceed to apply findings
until you have, *in the user-facing response*, (1) named which arm/step the
findings cluster in, with the count; (2) stated why that arm belongs — or
proposed carving it; (3) said plainly that you are overriding the signal, if you
are. A silent override is the defect.

**Count the clusters explicitly.** The one shipped detector cannot see most
real cases: `--audit-passes 1` disables it outright (no consensus target from a
single sample), a one-step concentration can never fire it (the arm must also be
a step majority), and a `detail` completeness tail computes none at all. Silence
from the detector is not evidence the tell is absent, and a single over-packed
step is the *common* shape.

**Present plan gaps before making a scope decision.** When current qualified
evidence leaves in-scope, plan-level gaps — findings whose remedy could change
the plan body, step graph, acceptance criteria, or stated contract — use this
format. The raw audit list is ordered by source and severity, which can hide
that several plan gaps describe one contract or one contiguous arm. Before
applying those gaps or asking the user to override a shape signal, group them by
the responsibility they describe. Start with `Plan intent:` and one short,
faithful restatement of the plan's stated intent. Then present a compact map
with these columns:

| Related findings | Relevant steps and intent | What happened | Possible next step |
| --- | --- | --- | --- |
| source, severity, stable anchors, and a short neutral finding label | named step ids/titles plus each step's intended outcome in short plain language | a direct conversational summary of the relationship between the findings and the plan | a suggestion to review, clarify, apply, defer, carve, or otherwise investigate — not a decision for the user |

- **Keep non-plan output separate.** Do not force deterministic diagnostics,
  detail-only implementation mechanics, out-of-scope suggestions, or audit
  telemetry into the plan-gap map. Present them separately when they matter,
  with the context needed to understand them. For discoveries outside the
  agreed scope, follow [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry).
- **Group by responsibility, not phrasing.** Findings with different anchors or
  sources can still describe one shared result contract; conversely, repeated
  wording can name independent responsibilities. State that connection plainly.
- **Attribute plan-level findings explicitly.** Saved recommendations can have no
  `step_id`; map them from their cited step title, file, acceptance criterion, or
  architecture concept. Mark an uncertain target rather than silently assigning
  it.
- **Restate intent as a scope anchor.** Quote or faithfully summarize the plan
  intent before the map, then state the intended outcome of every step named in a
  row. This gives the reader enough context to see whether a finding serves the
  plan or has drifted into adjacent work. Do not infer an intent the plan does not
  state; say that it is not stated. This is presentation and scope context, not
  permission to re-audit or weaken the plan's settled intent.
- **Add an arm assessment under the table.** Give the contiguous affected steps
  as `N of M`, the material findings in that arm as `N of K`, and say whether the
  group is one coherent contract with its consumers or an accidental feature arm
  that should be carved.
- **Explain what happened, not what it means.** Preserve the auditor's source,
  severity, and anchors, but do not add role labels, status labels, blocking
  declarations, or a verdict such as “ready” or “not ready.” Explain the facts
  in short conversational language, then offer a possible next step.
  The user decides its priority, meaning, and disposition.
- **Keep this advisory.** The map improves the human scope discussion; it is not
  a new gate, does not force a split, and does not choose an apply target. If it
  reveals a credible arm, use the override rule above and surface the choice to
  the user even when the shipped detector was silent.
- **Keep decisions human-owned.** Preserve source, severity, and stable anchors
  so the user can assess the evidence, but do not label the plan ready, choose
  apply/defer/carve, or turn the map into a verdict. Deterministic diagnostics,
  implementation mechanics, out-of-scope suggestions, and telemetry remain
  separate from this advisory plan-gap map.

> The authoritative shape registry is the marked table in the `plan-tool` repo's
> `CLAUDE.md` (`<!-- plan-tool:audit-shapes -->`) — it is tool-owned and
> drift-checked by `plan_tool/cli/inspect.py`, so it lives there, not here.

## Pause on a product question — ask, don't infer

Some findings the audit loop surfaces are not correctness bugs a session can
resolve by reading more carefully — they are **product/design questions**: the
plan (often the Architecture section itself, or Architecture against a step)
states two mutually exclusive behaviors, each written with real deliberateness
— its own prose, its own test names, its own acceptance criteria — and no
other passage in the plan, detail bundle, or code already picks a side.
Closing that finding is not *discovering* which statement was already
authoritative; it is *choosing* one, and the choice has downstream behavioral
consequences (what the code does, not just what the prose says). The session
has no standing to make that choice alone.

**Test it before applying anything.** For every conceptual finding that names
a contradiction, ask: does an already-written passage elsewhere in the plan —
a more specific Architecture clause, a Testing/Acceptance criterion, a
sibling step's established pattern, or a hard constraint like execution order
— already settle which side wins? If yes, this is an ordinary correctness fix:
apply it through the session-directed loop above, citing the passage that
settles it. If no tie-breaker exists and both sides are independently
deliberate (not a stray or clearly-stale line), it is a product question.

Two findings that look identical on the surface — "step X contradicts
Architecture" — can resolve differently under this test. A step that merely
drifted from an unambiguous, singular Architecture statement (nothing else in
the plan disagrees, and the drifting step shows no sign of a considered
alternative) is a correctness fix: align the step to the stated intent. A step
that contradicts Architecture with its own dedicated test name, its own
acceptance criterion, and its own implementation rationale is a fork between
two considered designs — the volume and specificity of the disagreeing text is
itself evidence of deliberateness, not proof that either side is "right."

**When a genuine product question fires, stop and ask — do not narrate and
proceed.** This is stricter than the override rule above: narrating a scope
decision and proceeding under your own judgment is what the six named shapes
allow, because those are signals about the artifact's *shape* (does this arm
belong), not its *substance* (what should this mechanism do). A product
question is about the substance itself. Before writing any plan/detail edit
for that finding:

1. State the contradiction in plain terms — what the plan currently says on
   each side, quoting both, and why they cannot both be true.
2. Give the concrete resolutions actually available (not just "please
   clarify") — including what each one costs or changes elsewhere in the plan
   (a test that needs renaming, a dependency that needs adding, a mechanism
   that needs specifying on the other side of the fork).
3. Ask the user directly and wait for the answer before touching the plan or
   detail bundle for that finding. Use the interactive-question tool your
   environment provides; a question buried in a longer status update that the
   session then proceeds past is not a pause.

The same holds when a finding has no contradiction but its only remedy is
choosing between valid product behaviors (single or parallel runs, cookie or
token, block on stale or warn): ask; never invent the choice to clear the
finding. **Record the answer as one decision line in the plan, with its date
and the audit report id**, so the next audit reads it as settled. A choice the
owner explicitly deferred stays deferred: state the property every option must
meet, not a pick.

**Only the product-question subset blocks.** Every other finding in the same
report — the ordinary correctness fixes the test above already resolved —
keeps flowing through the session-directed loop in the same round: apply,
commit, and re-audit. Do not let one open question stall the rest of the
report, and do not widen it into a reason to delay applying findings that the
test already settled.

## Fix the class, not the cited spot

A finding names **one instance** of a defect that usually has siblings. Run all
five checks — they are mechanical and none needs another model call. **Check 0
runs *before* you edit; 1–4 before you call the gap closed.**

0. **Enumerate the sites before editing any of them — an explicit step with a
   written-down result, not an instinct.** Name the defect as a *class* in one
   sentence, then run two searches and record what they return: **by identifier**
   (the symbol, id, path, flag, predicate the finding names) and **by
   vocabulary** (the concept's *words*, in other phrasings). Apply at every site
   returned, or state per site why it stays. Use
   [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry) for any
   out-of-scope sibling. Doing the enumeration up front makes the edit
   class-wide and saves rechecking after a partial sweep ships.
1. **Read `suggested_action`, not just the body.** The auditor already computes
   the remedy's scope and renders it as a `- Fix:` sub-bullet.
2. **Restatement: grep the changed *phrase*, not the changed identifier.** The
   same contract is restated in the plan body, the format doc, and every
   consuming step; an identifier sweep misses prose saying the same thing in
   other words. This is the vocabulary half of check 0, run as a post-hoc audit.
3. **Set completeness and implication.** If the change touches one member of a
   set, do all N; and if it adds a rule, add what the rule obliges — a test, an
   acceptance criterion, a result field, an error message. A rule with no test
   is the single most common re-seed.
4. **Check the remedy against the *goal*, not just against the finding.** Checks
   0–3 all ask "did I apply this everywhere?" and none asks "does what I applied
   actually work?" Write down the property the fix is supposed to produce, then
   trace the mechanic against it on the **common** input, not the edge case.

**When a remedy's justification is a claim about the code, verify it against the
code before applying.** A one-command `grep` for the call sites routinely
invalidates the stated reason, and the false half is usually load-bearing for
the placement.

**A green test suite is not evidence the sweep was complete.** Each un-swept
site carries tests pinning *its* current behavior, so a one-site fix stays green
**because** the class is incomplete. Green is evidence about the site you
changed and **no evidence at all** about the ones you didn't. **A red sibling
test during a class sweep is the expected outcome, not a reason to narrow the
fix** — read each one to decide whether the site is a genuine carve-out (assert
it as one) or a missed instance (update it). Prefer one parametrized test over
the whole consumer set so the next site added fails loudly instead of silently
inheriting the old behavior.

**Check 0's sweep and check 4's goal-check are not sequential stages — replaying
the same remedy at every matched site is not the same as checking that remedy's
*shape* against the goal.** Enumerating sites, applying the cited finding's
specific mechanism symmetrically to each one, then checking once at the end
can pass every step and still be wrong: a remedy that only ever *grows* (an
exclusion naming one more bad case each round) can satisfy every site it is
swept onto and still never satisfy the goal, because the goal was never
restated as a positive property to test the mechanism's shape against — only
as "does this cover the sites found so far." Before sweeping a remedy across
sites, write the goal as what must be **true** (a positive property), not only
what must be **excluded**; when the remedy itself is exclusion-shaped (a
blocklist, a `!=`, a "not X"), that shape is a tell to ask whether an
inclusion-shaped remedy (an allowlist, a `==`, an "is X") states the same
property more simply and more completely, before propagating the exclusion
shape to every site the sweep finds.

**Measured 2026-09-18 in `plan-tool` on `roadmap-revision-rollback`'s
checkpoint-reconciliation mechanism (steps 2 and 3).** Four consecutive
detail-grounded audit rounds found a real, code-verified defect at the
identical two sites (a continuing stage run, and restore), each self-seeded by
the previous round's own fix. Three of the four rounds were closed by
*sweeping* — correctly, by check 0's own rule, applying the same fix
symmetrically to both sites — while the remedy's shape stayed an exclusion
list (first excluding one other writer's journal kind, then adding a
members-must-be-tracked check beside it), which is provably incomplete against
a journal shared by eight legitimate writers, no enumeration of which the
audit (or the session re-deriving it) got complete on the first two tries.
Round four replaced the exclusion list with a one-line allowlist — the single
kind the site's own code can ever produce — collapsing an open-ended
enumeration into an equality check correct regardless of how many other
writers exist, known or not yet written. The first three rounds were not
failures of check 0 (the sweep was genuinely complete each time, for the
remedy as stated) or of check 4 as normally applied (each fix was verified
against its own cited finding); they were a failure to ask, before sweeping,
whether the remedy's *shape* — not just its coverage — could ever be complete.

### A finding that names another plan is fixed in every plan at once

When a finding names another plan's section, the class spans plans. Write the
shared contract once (owning plan, operation, invariant), apply it to every
named plan in one batch, and re-audit them together. Before closing a class
such as owner-only access, list every operation in every plan it governs.
Fixing one plan per round re-seeds the finding in its sibling.

## Filing a backlog or bug entry

Record actionable discoveries outside the plan's intent or agreed scope
where the responsible team can pick them up. This applies to
`[out-of-scope-deferred]` findings, broader fixes you defer, out-of-scope
sibling sites, reverted scope-guard work, and separate work exposed by a
stalled review.
Keep in-scope advisory findings in their saved report. Ask the user before
deferring material work that may belong inside the plan. A scope expansion
that already landed needs review.

### Find the tracker and file the discovery

1. **Find the owner.** For host-project work, check its instructions or
   contributing and tracking docs for the stated convention. If none is
   stated, use an existing tracker pair such as `BACKLOG.md` for future
   work and `BUG_BACKLOG.md` for defects. A plan's own `## Deferred` section
   can hold a later step or a decision that belongs to that plan. File
   defects in plan-tool itself in plan-tool's tracker. If its checkout is
   unavailable or unwritable, report the evidence to the user.
2. **Ask once if the destination is unclear.** A similarly named file may
   serve another purpose. Create a tracker only with the user's approval.
   External tracker writes require authorization. If there is no answer,
   list the pending item and its evidence under **Not filed — no tracker
   identified** in the final report. If the tracker is known but a write
   is unavailable or unauthorized, name the destination and the blocker.
3. **Search for the existing record.** Search by identifier and by the
   words people use for the behavior. Add new evidence to a matching entry.
   Use the host's entry format when filing a new one. A standalone
   `steps: []` findings stub falls outside plan discovery.
4. **Keep the tracker update reviewable.** Commit local tracker edits on
   their own before the next plan-tool invocation, separate from any plan
   correction. Report each entry with its location. When a write is
   blocked, use scratch notes or chat to preserve evidence until filing.

### Update an entry you find already addressed

Apply these rules to entries encountered during the assigned work or its
searches. The plan's own source entry follows its delivery instructions.

1. **Verify the entry against HEAD.** Check the stated outcome and its
   verification, or check whether the reported bug still occurs. Cite the
   satisfying commit, test, or code location. If closure requires a new
   run, measurement, or model call, add a dated evidence note.
2. **Check whether you can update the entry.** Surface parked entries,
   items awaiting a decision, and settled decisions with a reopening
   condition the evidence does not meet. External closures require
   separate authorization. A more specific rule in the entry or its plan
   takes precedence. Close a verified, fully addressed
   item using the host's convention. Narrow a partly addressed item to what
   remains and cite what shipped. Close a superseded or refuted item with
   the date and reason. Add a dated evidence note when the outcome or
   convention is unclear.
3. **Check references and report the change.** Before closing, find
   references by ID and title wording in the board, guides, arcs, seeds,
   and plans. Update stale references to avoid leaving an active route to
   a closed item. Keep the tracker change in its own local commit and
   report each disposition with its supporting evidence.

### Write the entry

**Write every entry, ticket, and heading for a person who has not seen the
code.** Plain words and full detail go together: keep the precision in the body
and say it simply.

- The heading is one plain sentence naming what goes wrong (or what is wanted),
  when it happens, and the visible effect. Name the command a user runs, not
  only the internal module; put file paths and function names in the body.
- Say what fails: an error, a wrong result, or a lost record, and what triggers
  it. A verb such as "raises", "trips", "discards", or "leaks" on its own does
  not say what happened.
- Expand abbreviations, terms of art, lint or error codes, and review shorthand
  ("the same shape as a sibling fix") on first use.
- Keep every fact. Plain is not shorter: keep the numbers, ids, paths, line
  references, and reproduction steps.

Before: "`manifest sweep` can raise while printing an archive target reached
through a symlinked repository path". After: "`plan-tool sweep` fails with an
error while printing its report when the repository path goes through a
symlink".

Follow the repository's own entry format when it has one. In the plan-tool
repository that is `docs/TRACKING.md` § "Adding a new entry".

## Relay round summaries and handle stop requests

1. **Relay summaries live.** Keep stderr observable while driving `create`,
   `detail`, `split`, `merge`, or `completeness-audit`. Relay each completed
   repair-round summary as it arrives, including any summary explaining why an
   enabled loop applied nothing. Relay the closing summary when emitted. Include
   the findings, advisories, and stop availability the command reports. Under
   `--json`, read the audit's human summary from stderr.
2. **Use the active command's path.** On a user stop request, touch the exact
   path printed on stderr as `Graceful stop request path: …`, even when it
   points to another checkout. If an eligible invocation is still starting,
   watch for its announcement or for it to finish. If the mode accepts no
   request or the command reports that graceful stop is unavailable, tell the
   user immediately and leave the command running.

   | Command | Modes that accept a stop |
   | --- | --- |
   | `create` | Iteration is on by default. `--no-iterate` and `--reprocess` do not accept requests. |
   | `detail` | With `--iterate` or `--detail-only`. |
   | `completeness-audit` | With `--iterate`. A one-shot audit cannot accept a request. |
   | `split`, `merge` | With both iteration and detail authoring enabled, as they are by default. |

3. **Wait and report the outcome.** Let the command reach its safe boundary,
   finish the in-flight work and required saves, and exit. Check the final
   output for explicit stop evidence such as `stop_requested`, and tell the
   user whether the command reported the stop as honored. Report save or
   commit failures separately. If the command ends without confirmation, say
   the stop was unconfirmed. Creating the file or seeing an exit status cannot
   establish that the request was honored. Check the saved plan and report
   before considering any continuation.

See `docs/ITERATION.md` in the plan-tool source for “Request a graceful stop”
and “Check the saved work and continue.”

## Trajectory, stopping, and the three exits

**Pause for review when the user asks for a cadence.** Count completed audit
runs, including a re-audit of the same plan version. Neither number the tool
prints is this count: `Repair round` counts rounds inside one command, and
`Plan versions audited` counts distinct versions. Sampler passes do not count
either. After N completed audits, review the summaries
with the user and wait for explicit direction before starting another audit
or advancing the workflow. Start a fresh count on continuation. Apply the
usual convergence rules at each checkpoint and when no cadence is requested.

**Use three completed audit snapshots as the minimum trajectory window.** One
establishes a baseline; the second shows whether the correction moved the
finding set; the third distinguishes a real trend from reviewer variation.
Compare stable finding identities and material severities, not raw counts. A
falling count is evidence to continue only when the remaining findings are
becoming less material or narrower.

**Severity-aware stopping rule.** Treat **two consecutive diminishing-return
passes** as operational convergence when each adds at most one new
`low`/`info`/`nit` finding, or only advisory-severity findings. Report that as
**low-yield convergence**, not a clean audit, and retain the advisory findings.
Any new material correctness/completeness finding resets the streak;
deterministic/data-integrity failures never qualify. `[out-of-scope-deferred]`
findings must not reset the streak nor justify raising the pass cap. A singleton
tail is **not** converged merely because its count is one — severity is
load-bearing.

**Before spending a `plan-tool split`, `plan-tool scope-out`, or a re-seed on a
recurring finding, trace its provenance first.** A finding that recurs because *your own
last edit was wrong* is not evidence of mis-decomposition. Compare retained reports (or
their retained conclusion summaries), documented decisions, current code and existing
tests to distinguish an original defect from an incorrect prior fix. Use `git log -S` on
the finding's subject when relevant revisions are available. If retained evidence cannot establish why the finding recurs, report that
uncertainty to the user before proposing structural rework; do not infer a structural
defect or invent provenance. (The retired region-trending `spinning`/`FORK_*` layer —
BACKLOG #251 — once mistook that pattern for a mis-decomposition; the layer is gone, the
judgment rule remains.)

**Keep driving rounds until one of exactly three exits fires — a falling count
is not one of them.**

1. **Converged** — a clean audit, or the low-yield condition above. Go execute.
2. **The loop is auditing your own edits** — new findings predominantly describe
   your last round's applications rather than the plan. Do **not** stop
   applying; finish the application completely, then go execute, where a
   mismatch becomes a failing test instead of a finding.
3. **Non-converging** — the same finding or region resurfaces across rounds, or
   a fix needs structural rework you cannot land inline. Stop. Surface it to
   the user or file a separate issue through
   [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry).

Distinguishing 2 from 3 is **per finding, not per round**: classify each new
finding as plan-defect or self-seeded before reading the round. A round that is
mostly self-seeded still contains real gaps worth applying.

---

# Execution and the post-run tail

## `--iterate`

**Use `--iterate` on every command that supports it except `detail`; never pass
`--no-iterate` by default.** Availability and defaults differ: `create` defaults it
**ON**; `completeness-audit` defaults it **OFF**, so pass it there explicitly; `detail` defaults it **OFF** (a one-shot write
— don't opt back in unless asked). Neither `detail --reconcile` nor
`run --reconcile` accepts `--iterate`; standalone reconcile verbs do not
accept iteration flags. Read saved reports and drive judged corrections
through separate committed invocations instead.
Don't tack it onto commands where it is a no-op (`run`,
`review`, `verify`, `jira`) — it warns or errors.

**"Make the plan as complete as possible" is not a request for `detail
--iterate`.** `detail` stays one-shot unless the user explicitly asks for its
loop. That request means: `create` (which iterates by default), then `detail`,
then the detail-grounded `completeness-audit <name> --iterate` (Gate 2).

## `--commit`

**Commit before every `plan-tool` invocation, and prefer `--commit` where the
verb accepts it.** Before launching `create`, `detail`, `completeness-audit`,
`run`, or any other long-running plan-tool command, land a git commit of the
working tree so the pre-call baseline is clean and the next call has a durable
checkpoint. Session-directed audit fixes use the same rhythm: apply batch → commit
→ re-audit (never audit against an uncommitted apply). Prefer the tool’s
`--commit` flag on every surface that supports it rather than relying only on
separate mid-command commits.

Only six surfaces accept `--commit` — `run`, `detail`, `completeness-audit`,
`manifest sweep`/archive, `reconcile-plan` and `reconcile-code`; don't tack it
onto one that doesn't. Pass it by default on those six when you drive the
pipeline.

On `run` specifically, `--commit` commits each **green step**. This is
load-bearing for the **test-authoring gate**, which isolates a step's coverage
as the post-call git-changed delta against a pre-call baseline. Run steps
back-to-back **without** committing and an earlier step's files stay dirty, so
a later step's edits to an already-dirty shared file fall inside the baseline,
get masked out, and the gate **wrongly blocks advancement** even though the
step did author a test. This standing mandate authorizes those commits while
you drive the pipeline. Withholding commits to inspect first means advancing
**one step at a time**, committing separately between steps or audits.

`detail --commit` is also per-step — it commits each converged step as it lands,
keeping an interrupted batch's completed steps durable.

**A worktree that is dirty on purpose.** When the tree holds changes the user
means to keep out of the plan's history, do not `git add -A` or sweep them into a
commit. Commit by explicit path (`git commit <paths>`), so the baseline holds
only your edits and theirs stay untouched; `--commit` on a verb that refuses a
dirty tree cannot be used there, so land the commits by path and run without it,
one step at a time.

### When a `run` step's own tests fail

**Fix the defect by hand, commit it, and accept the step with `run --accept`.** A
step that clears its claude call but fails a gate stays `current` with a
`status_note`, and the tree keeps its edits. When the failing test is the step's
own defect (a wrong assertion, an invalid fixture, a missed case), the tool's
re-run path cannot land it: it does not tell the model which tests failed, so the
re-run changes no test file and the test-authoring gate blocks the step even though
its tests exist. `--commit` also refuses to start over a dirty tree. `--accept`
is the route that lands it. Recover in this order:

1. **Inspect.** Read `git diff` and the failing test. Confirm the implementation
   delivers the step's stated outcome; a failure that shows missing or wrong
   behavior is not covered here (revert and re-run, per `RUNBOOK.md` § "Step failed
   with uncommitted edits left in the tree, or unreadable git state").
2. **Fix the smallest defect by hand** in the step's own files, then sweep the
   step's other new tests for the same defect before re-running anything.
3. **Run the full suite to green** (`uv run pytest tests/ -q -n auto`). A hand-fixed
   step is certified by the whole suite, not by the one test that failed.
4. **Commit the step's code and tests as one bounded commit**, leaving the plan
   file out. The failed gate left a `status_note` in the plan, so the plan being
   dirty is expected; `--accept` tolerates the plan file and its lessons log and
   refuses any other uncommitted change.
5. **Accept the step through the tool:** `plan-tool run <slug> --step N --accept
   --commit`. It runs the plan's `test_command` and the step's `gate`, and only
   when they pass marks the step `done`, clears its `status_note`, promotes the
   next runnable step (or completes the plan), appends the lessons entry, and
   commits the plan and lessons files only. On a red gate it writes nothing. It
   accepts only a step a failed gate left behind (`current`, or `pending` with a
   failed-gate `status_note`), so a mistyped id is refused. Build output the suite
   left untracked is not committed: ignore or remove it before step 6.
   It refuses a plan with neither a `test_command` nor a step `gate`; there, hand
   the decision to the user rather than editing `status:` yourself.
6. **Continue with `run --commit`** from the clean tree for the remaining steps.

Never hand-fix and then bare re-run: the re-run re-drives the model over the dirty
tree and trips the test-authoring gate. Never mark a step `done` by hand-editing
`status:` (it skips promoting the next step and can leave a step runnable), and
never use `--skip-merge-check` or a plan-wide `enforce_step_tests` change to get
past a test failure. Record the failing test, the hand fix, and the
suite result in the handoff. Redoing the step from a clean tree is the alternative
when the implementation itself is wrong; it costs a model pass and can reproduce the
same test defect.

## Feature-branch durability and merge order

Read the consuming repository's contributor instructions for branch names,
review roles, and publication rules. Commit bounded work locally. Push,
publish, or merge only with the user's authorization for that action.

When the merged-plan check is enabled (the default in a repository with an
`origin`), `run` requires an implementation branch and the plan plus every
committed step's detail on `origin/<default>`. Fetch `origin` and verify the
approved bundle there before branching for `run --commit`. If the bundle is
missing, follow the repository's review process. Do not use
`--skip-merge-check` to bypass a pending review.

Keep the plan review distinct from implementation review. Review the final
implemented steps, reconciliation, tests, and tracking before merging the
implementation branch. Use authorized pushes to preserve completed checkpoints
when the repository's workflow calls for them.

### Select the pull-request system before use

Read the remote URL for the selected repository, using `origin` when the user
does not name another remote. Check the current branch and the intended target
branch.

```bash
git remote get-url <remote>
git branch --show-current
```

| Remote host | CLI | Verify the target |
| --- | --- | --- |
| `bitbucket.org` or `ssh.bitbucket.org` | `bkt` | Check `bkt context list` and `bkt repo view` for the selected host, workspace, and repository. |
| `github.com` or `ssh.github.com` | `gh` | Check `gh repo view <repo> --json url,nameWithOwner,defaultBranchRef` against the confirmed repository URL and base branch. |

These host rules cover HTTPS and SSH Git URLs. For a custom host, an
ambiguous remote, or a mismatched CLI context, ask the user to confirm the
provider and target. Check the chosen tool's command help before using it.
Use the confirmed repository and branches when opening the pull request.
For GitHub, use `HOST/OWNER/REPO` in both commands. Use `github.com` as
`HOST` for GitHub.com SSH URLs on either recognized hostname.

### Opening Bitbucket pull requests with `bkt`

Use the Bitbucket CLI for a verified Bitbucket target. Authenticate and select
the context for that repository before opening or inspecting a request. Read
the body from a file to preserve line breaks, quotes, and backticks.

```bash
bkt pr create --source <branch> --target <target-branch> \
  --title "<one concern>" --description "$(cat .tmp/<slug>.pr-body.md)"
```

Include the scope, review range, verification, and known gaps. Follow the
repository's conventions for titles, reviewers, and tracking links. Open a
draft while work is still in progress. Use `bkt pr view`, `bkt pr checks`, and
`bkt pr comments` to inspect state. If `bkt` is unavailable, report the blocker
and use the compare link from an authorized push.

### Opening GitHub pull requests with `gh`

For a verified GitHub target, pass the description file directly.

```bash
gh pr create --repo <repo> --head <branch> --base <target-branch> \
  --title "<one concern>" --body-file .tmp/<slug>.pr-body.md
```

If the source branch lives in a user fork, qualify `--head` as `USER:BRANCH`.
Use the same `--repo` with `gh pr view`, `gh pr checks`, and `gh pr comment`.
Publication and merge each need their own authorization.

## The two reconcile verbs are not interchangeable

They differ in **which side is canonical**, which makes each correct in exactly
one direction of time.

- **`reconcile-plan` — code is canonical, mutates the plan.** Legitimate use is
  **before** execution: re-grounding a plan whose codebase moved on since
  authoring. `--refresh` is its cheap fingerprint-gated form.
- **`reconcile-code` — plan is canonical, mutates the code.** This is the
  **post-execution** direction.

**Never run `reconcile-plan` against work a `run` or `jira` execution already
produced.** After a step runs, the code exists *because of* the plan; pointing a
code-canonical audit at it hands the implementation authority over the intent
that produced it, so under-delivery reads as an over-promising plan. The
prompt's refusals (no scope-narrowing, no criterion-softening, flip `status`
instead) are a guardrail on a verb pointed the wrong way, not permission to
point it that way — and the `status` flip does nothing for a step a green run
already marked `done`. On an executed plan use `annotate` (never mutates its
source) to judge it and seed the next iteration.

**The sharp case:** a plan/detail claim that is *false about the code* is **not**
a reason to run `reconcile-plan` post-execution, despite superficially matching
its direction. Correct it through a session-directed edit, and state which way the discrepancy resolved — a
code-canonical audit pointed at the same discrepancy would just as readily
propose the inverse.

## After `run` finishes a plan

Green steps are not the finish line. Drive two more loops:

1. **Plan-canonical code reconciliation** — `reconcile-code <name> --all`.
   It has no built-in `--iterate`. Run a complete sweep, save every per-step
   report, and use its real audits as the drift signal; `--dry-run` only
   *renders the prompts*. A complete sweep is the whole eligible step set, not
   one clean step or a partially interrupted run.
2. **Code review** — a `/code-review` pass, fixing confirmed logic defects and
   re-reviewing to convergence. The convergence question is whether the plan's
   behavioral properties, authority boundaries, ordering rules, error paths,
   callers, and regression coverage are true in the shipped code — not whether
   a reviewer has exhausted wording or future-maintenance suggestions. Triage
   each finding against code and tests; keep documentation accuracy and
   speculative refactors separate from a logic verdict. Use
   [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry) for
   discoveries outside the plan's scope. Against the latest logic-changing
   commit, require two independent consecutive clean or
   explicitly low-yield passes that record their reviewed range, method, and
   finding verdicts. A documentation-only correction must be tested and
   reviewed for accuracy, but does not reset that logic-convergence window.

For a Claude Code CLI review, commit the reviewed snapshot first and name a
findings file under the project's `.tmp/` directory. Prompt the Claude instance
to run `/code-review` in report-only mode and **write its consolidated findings
to that exact file before returning**. The file must identify the reviewed
commit or range, method, and each finding with its failure scenario, or state
an explicit clean verdict. A subagent note or terminal-only summary is not the
review artifact. Permit the findings-file write, but forbid code edits in the
review prompt. Use `claude -p --output-format stream-json --verbose` to observe
progress — or `claude-personal -p …` on a machine where plain `claude` is not
the launcher, where it is an alias that only prints a reminder and starts no
session, so a review launched through it never runs. Give each launch a fresh
`--session-id`: a stopped or failed launch has already registered its id, and
reusing it exits immediately with "already in use". Retain the session ID for
`--resume` if the file is missing, and read
the saved file before triage. A quiet review remains running until it exits or
the operator explicitly authorizes stopping it.

Do **not** insert `completeness-audit` into this tail —
it audits the plan's own design and detail bundle, not the implementation.
Both loops exit by the three exits above.

### Post-run reconcile-tail stop rule

After **three completed full sweeps**, do not launch a fourth merely because a
report still contains model-suggested work. First record a short handoff triage
for every remaining finding: the governing plan property, the existing test or
reproduction checked, its direct code sites, and the next bounded action.
Treat the report as a lead, not a classification oracle: its source, impact,
severity, wording, and named file never by themselves decide whether the loop
continues or blocks.

Continue with a focused action when the triage proves one of these cases:

- A plan acceptance property, authority boundary, safety invariant, ordering
  rule, or contradiction in the shipped implementation is false. Apply the
  class-wide code correction, add the focused regression test, and re-run the
  affected tests.
- The implementation is correct but a concrete test or test fixture is absent.
  Add that focused coverage and validate it; do not use another model sweep to
  discover adjacent coverage ideas.
- The outstanding item depends on an unavailable external runtime,
  configuration, credential, or capability contract. Preserve the fail-closed
  behavior and record what evidence would unblock it. Follow
  [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry) for the deferred item.

A further **full** `reconcile-code --all` sweep is warranted only after a
verified class-wide implementation correction, a newly reproduced
safety/authority failure, or a material code change that can invalidate the
previous sweep. Otherwise move to code review. Reports persist per-step
results rather than a sweep boundary, so the handoff must name each completed
sweep and its report range. This is a judgment-only policy guard: it does not alter
blocking predicates, exit codes, prompts, or model-generated finding labels.

## Direct changes get the same loop

A change implemented directly (Edit/Write, outside `create` / `detail` / `run`)
gets no automatic convergence loop unless you drive one through the session: audit the change
for correctness *and* completeness, fix what surfaces, re-audit until it
converges, re-running affected tests and a review pass each round. A one-shot
direct edit is the same unconverged hazard `--no-iterate` is. Close the finding
with the smallest change that makes it true, not the most general, complete, or
reusable version of the fix — a fixed check over a rule engine, one direct call
over a pluggable interface, a literal over a config knob. Broaden it only when
the finding itself cannot be closed without the broader change. Use
[Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry) for a
broader correction that falls outside the agreed scope.

---

# Smallest proof first

Before a seed or plan is decomposed, identify one concrete end-to-end proof of the
user's requested result using existing code, commands and platform behavior.
Require a current requirement and concrete code or platform evidence before
adding an abstraction, process boundary, persisted record, lifecycle or
configuration surface that unchanged reuse or a direct call could avoid. Future
reuse, symmetry, generic robustness and a clean completeness audit are not proof
that the machinery is needed.

Carry that burden through detail and execution. Audit unnecessary expansion as
well as missing behavior. Preserve required safety, compatibility, authority and
audit properties and explicit owner decisions; an approved overlarge contract
needs a surfaced scope decision, never silent weakening. Unknown evidence stays
unknown rather than authorizing both speculative designs. Explain the selected
path and necessary departures in existing artifacts and review output. Do not
add a size heuristic, semantic minimality gate, extra model pass or proof ledger.
Prompt delivery and contract tests establish that the instruction reaches the
model; they do not certify the semantic quality of a generated design.

# Expect validation to cost more than development

Testing and reviewing code takes far more effort than writing it, often by
orders of magnitude, and that includes tokens. Code of even moderate
complexity is expected to carry a substantial token spend on validation
(owner decision, 2026-12-23).

- **A high validation cost alone is not a problem to fix.** Do not shorten a
  required audit or review, skip a confirming pass or a full test run, or
  propose weakening a validation rule only because it used many tokens.
- **What still counts as waste:** validating something that should not have
  been built, resampling unchanged work to get a different answer, and running
  checks on top of each other until load causes false failures.
- **Budgets and stop rules still apply.** They bound scope and convergence:
  validate what is in scope as thoroughly as the rules require, and do not
  widen it to whatever the process turns up.

# Defend every artifact

Every artifact this tooling produces will be questioned by a reviewer or the
owner: a seed, a plan, a detail file, a backlog or bug entry, an audit
disposition, a hand edit, a commit, a pull-request description, a document.
Create each one knowing that. Someone will ask why it exists, what it claims,
how each claim was checked, and what was left out. The answer belongs in the
artifact, or in the review output that carries it, written when the artifact is
made rather than reconstructed when it is challenged.

**While creating any artifact:**

- **Give the reason in the artifact's own terms:** the outcome, the finding, the
  decision. Do not give the path the session took to reach it.
- **Say how each checkable claim was verified, and name what was searched.** Cite
  the anchor (`file:symbol`), the command or the test, so a reader can see the
  scope of the check. "Verified" with no scope cannot be defended, and a check
  that covered only part of the code a claim concerns is wrong about the rest.
  Measured 2026-12-01: a seed said a producer "writes no sidecar" after a search
  that covered only that producer's own module. The module called a helper in
  another file that did write one, so the claim was false, and it survived seed
  review, plan creation and three bare-plan audits until a reader followed the
  helper's call site. Writing down what was searched would have shown the gap.
- **List the alternatives considered and the options deliberately not taken,
  each with its reason** ("deliberately not X, because Y"). A choice with no
  recorded alternatives reads as an omission.
- **Keep unknowns visible.** Mark an unverified claim as unverified, never as
  settled, and name an unknown that a fence leaves out.
- **Date an owner's decision and cite its record**, so "why was it done this
  way" does not depend on anyone's memory.

**Before handing an artifact over, read it as a skeptical reviewer would.** For
each claim, what is the evidence; for each decision, what was the alternative;
for each omission, why is it absent. Cut a claim you cannot support, or mark it
unverified. This is a self-check of the artifact, not a gate: it adds no model
pass, ledger, checklist file or exit-code change. The defense lives in the
sections the artifact already has (Outcome, Out of scope, Risks, References,
Testing, the pull-request text). It applies the burden
[Smallest proof first](#smallest-proof-first) puts on mechanisms to every
artifact, and [Fix the class, not the cited spot](#fix-the-class-not-the-cited-spot)
is how a challenge that lands gets closed.

**When an artifact is challenged**, answer from the evidence recorded in it. If
the challenge is right, correct the artifact and every other place the same claim
appears, and say plainly what was wrong, including when the miss was an earlier
verification of your own. Do not answer a challenge by restating confidence.

# Authoring hygiene

Use this section from the installed router to turn one request, a selected
backlog entry, or one effort from a larger document into a reviewed input for
`create --from-existing`. `SEED_FORMAT.md` in the plan-tool repository remains
the authoritative seed format.

Suppose a user asks, “Make CSV export honor the status I selected. Keep the
same output columns.” Confirm what happens when no status is selected, then
put that decision and the checks in a seed for the user to approve. The
[worked seed](#request-example) keeps the existing all-rows default.
For a selected backlog entry, follow the [backlog example](#backlog-derived-variation).
Use the [file-backed intake rules](#file-backed-intake) to check either seed.

## From a request to an approved seed

1. **Check the request and the live code.** Start with the requested result and
   its limits. Open the current entry point and relevant tests at HEAD. Use
   repo-relative paths and symbols or test names to record what each source
   establishes. Ask the user to settle a product choice before writing it as
   a commitment.
2. **Write one standalone brief** (after asking
   [whether the request holds more than one effort](#one-effort-or-two)) at
   `docs/implementation-plans/plan-seeds/<slug>.md`. Put one measurable result
   in the first non-empty paragraph of `## Outcome`. `create` reads it from the
   raw selected source before routing, ignores standalone `---`, `***`, and
   `___` thematic breaks, and collapses whitespace for the plan's `intent`.
   Cite the original request, backlog entry, or larger document in
   `## References` alongside the code and tests you opened. Leave out legacy
   YAML provenance that can select a different input file.
3. **State the full scope contract and carry its binding limits forward.**
   Use the fields below. Name the smallest end-to-end proof and the existing
   behavior it must preserve. State guarantees, their owners, and any
   required ordering. When the brief names a closed set of states, describe
   each state's contract or assign that work to `create`.
4. **Check and review the file.** Check each claim against the request or
   backlog entry and live code, trace the boundaries into the guardrails, and
   check the [file-backed intake rules](#file-backed-intake). Fix material
   correctness gaps and any omission that contradicts the Outcome or scope,
   leaves a settled decision incomplete, or prevents a coherent plan. Leave
   per-step mechanics to the pipeline. Show the user the seed and its evidence
   and ask them to review it. Apply requested edits and repeat these checks.
5. **Commit the approved file and use that exact path.** All three installed
   routers hand the approved standalone seed to
   `plan-tool create <slug> --from-existing <path>`. Apply the
   [model-selection rules](#which-model-to-run-a-subcommand-with) and
   [headless rules](#running-from-chat--automation-no-tty). For the example
   below, the invocation before any required backend or model flags is

   ```bash
   plan-tool create report-status-export --from-existing docs/implementation-plans/plan-seeds/report-status-export.md --output-dir docs/implementation-plans --iterate -y < /dev/null
   ```

The full scope contract describes the effort.

| Field | What to write |
| --- | --- |
| Outcome | The measurable user result that supplies plan intent. |
| In scope | The surfaces and seams the effort touches. |
| Out of scope / Non-goals | The work the plan excludes. Use `## Out of scope` to also supply the canonical body section. |
| Allowed behavior changes | The permitted changes and the behavior to preserve. |
| Allowed reorganization | Any permitted move and the ownership blocker that requires it, or state that no moves are needed. |
| Verification | Under `## Testing`, name the proof and the preserved behavior it checks. Under `## Acceptance criteria`, state the observable results. |
| Stop / defer | When to stop and where to record work outside the fence. |

Use the exact guardrail H2s for limits that must bind the plan and downstream
prompts. `create` carries these bodies forward from the selected raw source.

| Heading | Binding limit |
| --- | --- |
| `## Scope guardrails` | Which changes are permitted and what must be preserved. |
| `## Audit guardrails` | Which commitments the audit evaluates and where its scope ends. |
| `## Expected placement` | The required home for the work. |

Use `None` only when no boundary of that kind applies. Check the meaning of
each limit during seed review. Intake checks section structure and presence.

### One effort or two

**Could either part ship and be useful without the other?** If so, recommend
two efforts, say which goes first and why (usually the part the owner will use
soonest), and let the owner decide. Record the dependency when one part builds
on the other; a one-way dependency does not make them one effort.

Ask at three points:

- **Drafting the seed**, before showing it for approval.
- **After `create`**, before the bare-plan audit: look for a group of steps that
  neither needs nor is needed by the rest. `depends_on` is a starting clue, not
  the answer.
- **When the owner adds asks one at a time.** A request that grows this way is
  easy to fold into one seed. Ask again at each addition. A constraint on all of
  the work, such as running headless, is not a second effort.

This is a judgment to put to the owner, not a check or a gate. `create` proposing
no split does not answer it.

### Request example

In this sample repository, `reports/cli.py:export_report` receives the
selected status and passes all rows to the writer. The assistant checks
the CSV header and unfiltered rows in `tests/test_reports.py:test_export_csv`.
The user confirms the all-rows default should stay. The paths and symbols
illustrate what to verify in a consuming repo. This seed has the canonical
body needed for direct assessment.

```markdown
# Filter report CSV export by selected status

## Outcome

Export only rows matching the selected status in the report CSV, with the existing columns in their current order.

## Overview

Apply the selected status to the existing report export.

## Problem statement

The export handler receives the selected status and sends all rows to the CSV writer.

## In scope

The report CSV export and its command-level regression coverage.

## Architecture

Apply the selection in the existing export handler before calling the CSV writer.

## Out of scope

Changes to status selection, other export formats, and the CSV schema.

## Allowed behavior changes

Only row inclusion changes when a status is selected. Keep the all-rows default.

## Allowed reorganization

Keep the existing handler and writer in their current modules.

## Risks

Applying a status predicate when no status is selected could drop rows from the default export.

## Testing

Run the export command against a fixture with open and closed rows, once with open selected and once without a selection. Check the header in both outputs.

## Acceptance criteria

- Selecting open exports only open rows.
- With no selection, the CSV contains all fixture rows.
- Both exports retain the existing header and column order.

## Stop / defer

Stop if delivery requires changing the CSV schema or other formats. Record that work separately in the backlog.

## Deferred

Other export formats stay outside this effort.

## Scope guardrails

Change row inclusion for selected statuses only. Preserve the no-selection default, CSV header and column order, status selection behavior, and other export formats. Keep the existing handler and writer in place.

## Audit guardrails

Judge selected-status CSV export and preservation of the existing CSV contract. Leave other export formats outside the audit.

## Expected placement

Keep selection handling in the existing report export handler and command coverage with the report export tests.

## References

- User request and follow-up in this conversation — change selected-status row inclusion, preserve the columns, and keep the all-rows default.
- `reports/cli.py:export_report` — receives the selected status and passes all rows to the writer.
- `tests/test_reports.py:test_export_csv` — pins the existing CSV header, column order, and unfiltered rows.
```

### Backlog-derived variation

Select one entry. Copy its full seven-field scope contract into the seed and
elaborate within that fence. For promoted work, read the contract in the
ticket and cite both the ticket key and the local promotion stub. Check both
the source commitments and the live code before user review. Require the
resulting plan to include and verify the backlog update when the work ships.
While execution is pending, mark an unpromoted entry plan-authored and link its
plan. Remove the shipped entry or promotion stub after delivery and verification.

In this sample repository, `BACKLOG.md` #42 points to `REPORTS-42`. The ticket's
seven fields appear under their matching headings below, with Verification
under Testing. The assistant opens the stub and ticket, then confirms the
export order in the handler and the test. This seed leaves Overview
derivable, so it takes the preparation route.

```markdown
# Order report CSV rows by report ID

## Outcome

Export report CSV rows in ascending report ID order.

## In scope

Report CSV row order and regression coverage.

## Out of scope

CSV columns, filtering, and other export formats.

## Allowed behavior changes

Change only CSV row order.

## Allowed reorganization

Keep the existing export handler and writer.

## Testing

Export a fixture supplied in descending ID order and verify ascending IDs with the existing header and row set.

After delivery and the export check pass, verify that BACKLOG.md no longer contains the #42 promotion stub.

## Stop / defer

Stop and file separate backlog work if delivery requires changes to report IDs or filtering.

## Risks

Applying the sort to shared report data could change the order in other export formats.

## Deferred

No follow-on work is required for this entry.

## Acceptance criteria

- The CSV lists the fixture rows by ascending ID with the existing header and row set.
- After delivery and verification, BACKLOG.md contains no #42 stub for REPORTS-42.

## Scope guardrails

Limit product changes to CSV row order. Preserve report IDs, columns, filtering, and other formats. Keep the handler and writer in place.

## Audit guardrails

Check CSV row order, the existing CSV contract, and the shipment check for the #42 stub.

## Expected placement

None

## References

- `BACKLOG.md` #42 — local promotion stub for REPORTS-42 and target of the shipment update.
- `REPORTS-42` — source of the scope contract and required ordering.
- `reports/cli.py:export_report` — passes rows to the writer in their input order.
- `tests/test_reports.py:test_export_csv` — pins the header and rows for an unfiltered export.
```

Here, the ticket fixes the existing component boundaries and leaves the
location of the ordering logic within them open. That leaves no additional
placement requirement.

## File-backed intake

- **Pass preflight.** Close every Markdown code fence with a matching fence
  so later headings remain visible. Supply exactly one real `## References`
  with usable, non-placeholder evidence outside fenced code. A heading shown
  inside an example or a References body made entirely of fenced code cannot
  satisfy the check. Supply each of the three guardrail H2s exactly once
  outside fenced code, with a non-empty, non-placeholder body. `_(TODO)_`
  fails. `None` passes guardrail presence, as does fenced content beneath a
  real guardrail heading. Preflight refusals occur before routing, model calls,
  and a run record.
- **Select direct assessment with the canonical body.** After preflight,
  direct readiness requires exactly one non-empty, non-placeholder body
  for each of `## Overview`, `## Problem statement`, `## Architecture`,
  `## Out of scope`, `## Risks`, `## Testing`, `## Acceptance criteria`, and
  `## Deferred` after fenced code is stripped. Heading matching normalizes
  case and an optional closing ATX sequence such as `## Testing ##`. Use
  those names as written. Keep `## Outcome`, `## In scope`, and the rest of the
  scope contract as well. `create` assesses the raw source. A valid
  single-plan result publishes directly and can import valid strict
  `## Steps` or use a step proposal. A split proposes carving the source.
  An invalid assessment gets one repair call; a second invalid reply refuses
  the source.
- **Use preparation for an otherwise valid seed with an incomplete canonical
  body.** A missing, duplicate, empty, or placeholder canonical section
  selects visible preparation. A Testing section containing only a fenced
  command is empty for this check. Preparation can derive Overview, Problem
  statement, and Architecture from intent. Give it source evidence for scope
  exclusions, risks, testing, and acceptance criteria. Name any real
  deferrals and state when there are no known risks. One-plan normalization
  uses the ordinary step proposal. Preparation can also propose a split or
  refuse.

**Read the result after confirmed exit.** A direct or normalized plan is
published and registered. A split proposal or refusal leaves the seed
available without publishing a plan. Follow the printed carving or recovery
action and the rule in “Classify preflight refusals accurately” above. When a
normalized plan is already registered and the command prints
`iteration loop FAILED` or records `iteration_incomplete`, continue it with
`plan-tool completeness-audit <slug> --iterate` and the shared headless and
model-selection rules.

Route out-of-scope findings through [Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry).
That section owns tracker discovery and disposition.

---

# Documentation is forward-looking

Write plans, detail files, seeds, backlog entries, and docs in the
present/future tense — what the thing *is* and *will do*. Past-tense content
earns its place only when a reader needs it to act correctly: don't-reopen
decisions, don't-repeat failures (with the reason), live legacy contracts, and
provenance for a claim. Everything else describing a former state is **deleted,
not archived in place**; warranted history is **dated and framed as past**
("cut 2026-07-29", "superseded by #171"), never left in present tense beside
current design.

After any cut / split / merge / scope-out / renumber / reversed decision, sweep
**both** the invalidated **identifiers** and the removed concept's
**vocabulary** — across the plan body, every detail file, the seeds, *and* the
backlog. The vocabulary half is the one that gets skipped, and it leaves prose
still arguing for the thing you removed.

---

# Escape hatch

Applies to every loop above: if it won't converge — the same finding or region
keeps resurfacing across rounds, or a fix needs structural rework you can't land
inline, stop looping. Surface the issue to the user or file it through
[Filing a backlog or bug entry](#filing-a-backlog-or-bug-entry).
