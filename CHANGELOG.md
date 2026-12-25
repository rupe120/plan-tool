# Changelog

Release notes for plan-tool. Unreleased changes wait as fragments in
[`changelog.d/`](changelog.d/README.md); cutting a release collects them below
(see [`docs/RELEASING.md`](docs/RELEASING.md)).

<!-- scriv-insert-here -->

<a id='changelog-1.14.0'></a>
## 1.14.0 — 2026-12-25

### Changed

- A prompt over 170,000 bytes is refused for `agy`. `agy` cuts a longer prompt and still reports success. Shorten the input or use another backend. Large `roadmap` prompts can exceed this limit, so run them on another backend.

- An `agy` prompt over 100,000 bytes is sent with `--input-format stream-json`. This is verified on `agy` 1.6.2;
  older versions are untested.

- `reconcile-plan` (including `--refresh`) refuses `--step` on a step marked `done`, and a plan whose committed
  steps are all `done`. Pass `--allow-implemented` to run it anyway. `--dry-run` and a whole-plan run on a
  partly done plan work as before.

### Removed

- The advisory `claim-vs-delivery` finding from `validate` and the completeness audit. Every one of 112 findings
  judged was a false positive.

### Fixed

- A prompt over 100,000 bytes is sent to `agy` on stdin, so it no longer fails to start on Linux with "Argument list too long".

- Answering apply-all on a review finding that is refused or fails no longer turns apply-all on.

- Token counts in run logs for `claude` calls now cover the whole call. Long calls, and calls with subagents,
  previously reported only their last segment, sometimes a small fraction of the real total. Runs logged
  before this keep the lower figures.

- A `create` run that is refused, fails or is interrupted now records the reason in its run log. A seed
  distillation reply that fails to parse or validate is now saved, with the rule it failed.

- A prompt over 100,000 bytes is sent to `cursor` on stdin, so it no longer fails to start on Linux with "Argument list too long".

- `reconcile-plan-walk` no longer marks a `reconcile-code` finding it cannot act on as `applied`. Apply now says so and records the finding as skipped, not applied; earlier `applied` marks stay until revisited with `--rewalk`.

- `split` and `merge` check the archive folders before drafting intents, so your answers are not lost to a refusal.

- `merge` and the review walk refuse an unsupported member detail file before asking you to confirm.

- A graceful stop during `detail` that applies an automatic split now names the new steps left without an
  `intent`.

- An `archive` path that cannot be used no longer crashes `sweep` or `withdraw`; the plan stays where it is and the
  report says why.
- `sweep --archive-duplicates` reports a duplicate it could not move instead of saying nothing.
- `sweep --dry-run` names the file the real run will write, and a plan-details collision note names the folder that
  was taken.
- `sweep --commit` includes the manifest only when the sweep changed it.

- `plan-tool sweep --archive-duplicates --commit` now says in the commit title how many duplicate plan files it archived, when
  it archived no completed plan. It used to say "manifest hygiene".

<a id='changelog-1.13.0'></a>
## 1.13.0 — 2026-12-23

### Added

- A split applied from a finding (`detail --split`, the convergence loop or the review walk) offers each new step an
  `intent` after you confirm it, the same way `split` does.

- `split` and `merge` draft an `intent` for each new step that lacks one. At a terminal you accept, edit or decline
  each draft; with `-y` the drafts are accepted and printed; without a terminal or `-y` nothing is drafted and the
  steps are named so you can fill them in. A merged step keeps the intent its
  members share. This makes one backend call, including under `--no-detail`. The review walk's merge does the same.

### Changed

- The shared assistant directives state that validating code is expected to cost far more than writing it, and that
  a high token cost alone is no reason to shorten a required review or test run.

### Fixed

- A step detail file that is not UTF-8 no longer crashes plan archiving, and the skip reason names it. Replacing a
  plan stops before writing.

- Replacing a plan, `create` now stops without writing when it cannot archive the old one. It overwrote the old plan
  and dropped its manifest entry.
- A failure part way through removing an archived plan's detail folder keeps the archived copy and names it. That
  copy was deleted as well.
- A failed `create` clears a plan's branch link only when that run set it.

- `create --from-existing` pointed at the new plan's own path no longer moves the new plan to `archive/`. It reported
  success and left the manifest naming a missing file.
- `create` no longer warns that a source "no longer exists" when replacing a same-named plan already archived it, and
  it goes on to archive that source's original seed.

- A registered plan file that is not UTF-8 no longer crashes `plan-tool`. Commands on that plan name the file, and `list`,
  `validate` and `sweep` report it as malformed. Before this fix, one such file stopped commands on other plans too.

- `sweep`, `withdraw` and `run --archive` leave a plan in place and registered when a detail file cannot be
  read or written, so you can fix the file and run `plan-tool sweep` or `withdraw` again. They archived the plan and left the whole `plan-details/` folder behind.
- A detail folder that cannot be removed after it was copied is reported, and the plan is still deregistered. The
  command crashed.

- `sweep --commit` leaves out a plan it could not archive, so edits you make to it while the sweep runs stay
  uncommitted, and the report lists it under "not archived:".
- `sweep --archive-duplicates` no longer overwrites an earlier archived plan of the same name; the duplicate is
  archived as `<name>.2.md`.

<a id='changelog-1.12.0'></a>
## 1.12.0 — 2026-12-23

### Changed

- The `split` and `merge` commands print the old-to-new step numbers, as `--dry-run` does.

- After `split`, `merge` or `scope-out`, the step-reference report lists the lines that mention a moved or removed step number under one heading, and no longer states what happened to each step.

### Fixed

- Step, status and structure changes now replace the plan file in one move, so an interrupt during that save leaves the old plan or the new one. `create`, `reprocess` and the apply revert still write in place. `split` and `merge` keep their renamed detail files when the new plan is already saved. The plan's folder must now be writable, and a saved plan does not keep its owner, ACLs, extended attributes or hard links.

- `detail` no longer overwrites an existing detail file that it cannot archive first; the step fails and names the folder to check.

- A split escalated from a finding no longer renumbers a plan whose step ids have gaps; it says to number the steps in order first, since `split` refuses such a plan too.

- A prompt longer than 100,000 bytes is sent to `claude` and `codex` on standard input. Passing it as a command
  argument failed on Linux with "Argument list too long". A CLI that exits before reading such a prompt is
  reported with its own exit code and error.

- The `reconcile-code --commit` subject names the plan without its priority prefix, matching the other commands.

- Backend calls retry an unreadable Git baseline once before starting. If the baseline remains unavailable, a failed backend attempt stops instead of retrying over possible partial edits.

- Interrupting `plan-tool scope-out` while it applies now restores the plan and detail files, the same as a failed write does.

- `split` and `merge` refuse, leaving the plan unchanged, when a detail file in a rename's way cannot be archived, instead of overwriting it.

- Interrupting `split` or `merge` while the replaced step's detail body, or a body in a merge's way, is being archived now restores it.

- `split` and `merge` record one `run_end`, with exit code 2, for an invalid iteration budget.

- A detail file that already carries its step's new number in its name gets the matching heading, and a failed or interrupted `split`, `merge` or `scope-out` puts heading numbers back.

<a id='changelog-1.11.0'></a>
## 1.11.0 — 2026-12-22

### Added

- plan-tool registers the Antigravity CLI as the `agy` backend. Install
  `agy`, run `agy login`, and select it with `--backend agy` or
  `PLAN_TOOL_BACKEND=agy`.

- `plan-tool annotate` records a redacted `model_failure_receipt` in the command
  run log when a model reply is rejected or the backend fails, and keeps the reply
  locally when retention applies.

- Logged `plan-tool completeness-audit --iterate` records a redacted
  `model_failure_receipt` in the command run log when drift auto-reconcile's
  `detail-reconcile` call fails, raises, or returns exit 0 without usable
  findings, with local sidecar retention under `.plan-tool/parse-failures/_run/`
  when applicable. No receipt when auto-reconcile is off, `--allow-drift` skips
  the spend, the iterate run log is suppressed (nested completeness tail), or the
  logger is incomplete.

- `plan-tool completeness-audit --iterate` records a redacted
  `model_failure_receipt` in the run log for each failed or rejected
  conceptual-audit call, and keeps the reply locally when there is one.

- `plan-tool completeness-audit` shows new, recurring, and resolved finding
  counts in text and JSON, with a recurring outlook when the same blocking
  finding stays open across three counted revisions.

- `plan-tool completeness-audit` shows a final revision trend in text and JSON,
  with open findings by severity, history availability, and an audit outlook.

- Graceful stop for supported authoring and audit commands lets headless callers
  request a stop with `.plan-tool/stop` and keep completed work.

- Repair loops in `create`, `detail --iterate` and `completeness-audit
  --iterate`, including those reached through `split` and `merge`, report each
  round in one shared form, labelled `Repair round`: open findings by severity, resolved, new and carried
  over, elapsed time, stall progress and how to request a graceful stop. A loop
  that applies nothing says so.
- `completeness-audit` ends with a closing summary of the result, the audited
  stage, the number of plan versions audited in total and at that stage, changes since the previous audit
  and any advisories. It prints on stderr under `--json`.
- The shared directives tell a driving session to relay these summaries, to
  request a graceful stop when asked, and to pause for review every N audit runs
  when asked.

- Nested `plan-tool detail`, `split`, and `merge` completeness tails record a
  redacted `model_failure_receipt` with `phase` `plan_audit` on the parent
  command run log when conceptual audit fails or rejects a reply, with local
  sidecars under `.plan-tool/parse-failures/<plan-slug>/` when applicable. The
  tail does not open a second `command` `completeness` log. Standalone
  `plan-tool completeness-audit` without `--iterate` still opens no run log and
  emits no `plan_audit` receipt. Nested iterate tails with a forwarded parent
  logger also record drift `detail-reconcile` `model_failure_receipt` rows on
  that parent JSONL when auto-reconcile runs.

- A failed or unusable step-scoped reconcile call (`detail --reconcile`,
  `reconcile-code`) records a redacted `model_failure_receipt` in the run log,
  and keeps the reply locally when there is one.

- `plan-tool reconcile-plan` (and its `reconcile`/`review` aliases) records a
  redacted `model_failure_receipt` in the command run log when the semantic
  review call fails or returns an unusable reply, and when `--lessons` fails on
  its separate call, keeping the reply locally when retention applies.

- `plan-tool reconcile-plan --refresh` (and its `reconcile`/`review` aliases)
  records a redacted `model_failure_receipt` in the command run log when a drift
  `detail-reconcile` call fails, raises, or returns exit 0 without usable
  findings, with local sidecar retention when applicable. No run log on no-drift
  or other no-spend paths.

- Logged `plan-tool reconcile-plan-walk` (and `reconcile-walk` / `review-walk`
  aliases) records a redacted `model_failure_receipt` in the walk run log when a
  follow-on `detail-reconcile` call fails, raises, or returns exit 0 without
  usable findings, with local sidecar retention under
  `.plan-tool/parse-failures/_run/` when applicable. No run log or receipt on
  validation exits, empty saves, remote skip-only or non-TTY report-only walks,
  unresolved plan path, or other no-spend paths.
- The same walk run log also carries `detail` dispatch `parse` receipts, and it
  opens lazily on the first apply or run key, so a walk that only skips or
  annotates writes no log.

- `--commit` for `plan-tool reconcile-plan` and `reconcile-code`: the reconcile edits and the saved report are
  committed together, on a working tree that must start clean.

- The release script accepts `--patch` to select a patch release for compatible changes whose fragments would otherwise select a minor bump. It refuses Breaking fragments and cannot be combined with `--minor` or `--publish`.

- `plan-tool roadmap --materialize` and `--refresh-seeds` record a redacted
  `model_failure_receipt` in the run log for each rejected draft-seed model
  reply, and keep the reply locally when retention applies.

- `plan-tool verify-all --rollup --deep` (and aliases) records a redacted
  `model_failure_receipt` in the command run log when an acceptance-bullet
  model call fails, raises, or returns a reply with no parseable `## Verdict`,
  with the reply kept locally when retention applies.

- `plan-tool verify-all` (`--mode` sweep and `--rollup`, including aliases)
  records a redacted `model_failure_receipt` in the command run log when a
  per-step model call fails or returns an unusable reply, and keeps the reply
  locally when retention applies.

### Changed

- A `gemini-*` model now selects `agy`. Pass `--backend gemini` to keep
  the provisional `gemini` CLI.

- Help text, the `--help` catalog and runtime messages say "backend call" where
  they said "claude call", "claude tokens" or "spends claude", since `codex`,
  `cursor` and `agy` are supported backends too. This covers the spend wording
  in flag help, the drift halt message, the progress lines of
  `completeness-audit`, the `reconcile-plan --refresh` message and the run-log
  sink warnings. Event, phase and field names such as `claude_call_start` are
  unchanged.

- `plan-tool convergence` now reports `enough-history`, not `converging`, for a
  plan with three or more saved audits and nothing showing they converged.
  `converging` is reported only when the latest audits ran on an unchanged plan
  with no recurring structural finding and no open critical or high finding.

- Enabled repair loops in `create`, `detail`, `completeness-audit`, `split`,
  and `merge` have no default round cap. By default, two consecutive
  completed rounds without a new lowest tracked finding count stop the loop.
  Scripts can set a positive per-loop cap with `--max-iterations N` or a
  cooperative elapsed-time limit with `--time-budget SECONDS`.
  Passing `--max-stall-rounds 0` disables the stall safeguard. Per-complexity
  scaling of the detail round limit is gone, so an explicit cap applies as given
  (`detail --iterate --max-iterations 3` now allows three rounds on any step).

- `plan-tool completeness-audit --json` now saves the same timestamped report
  and findings sidecar as the run without `--json`. The JSON payload and exit
  codes are unchanged.
- A later run may reuse the audit a `--json` run saved, without a new model
  call. Pass `--no-reuse-audit` to force a fresh audit.
- `--commit` still commits nothing under `--json`, so the new report files can
  fail a later clean-tree gate.

- The installed skill now tells a driving session to pass `--backend` or
  `--model` only when you or the project's instructions name one. Otherwise
  plan-tool's own defaults apply: `.plan-tool/backends.json` where the repo has
  one, else `PLAN_TOOL_BACKEND` or `claude` on that backend's default model. In
  a repo without `backends.json`, sessions no longer pass the recommended models
  as flags, so creation runs on the backend's default model unless you set the
  stronger one in `backends.json` or name it.

- `reconcile-plan-walk --help` and the `plan-tool --help` catalog now say "no
  fresh audit (applying a finding may spend claude)" in place of "no claude
  call".

- `plan-tool run --reconcile --commit` now commits the code edits and the saved report, and refuses a dirty working
  tree. It used to warn that `--commit` had no effect and commit nothing.

- `plan-tool roadmap` now reads the current repository in all four stages, so it works for a large change to an existing project as well as for a new one. Stage 4 plans only the work still to be done, and a new project's first plan sets up the skeleton and test harness.
- A roadmap counts only implemented code and its own plans as existing. Unimplemented plans from elsewhere in the repository are not treated as built or as prerequisites.
- Roadmap backend calls now start in the roadmap's repository root, not the directory the command was run from.

- The shared directives now have the assistant ask whether a request holds more than one effort: when drafting a seed, after `create`, and as asks are added.

- `plan-tool split`, `merge` and `scope-out` rewrite the `# Step N` heading of each detail file they rename, and list
  references to moved or carved steps (`step N`, `steps A–B`, `steps 3, 5 and 7`), with the file and line, for you to
  review. A merge applied from the review walk lists them too; a split applied by `detail --split` or the review walk
  does not. Bodies the command writes itself are not listed.

### Fixed

- Ctrl-C during `plan-tool annotate` or `plan-tool lessons consolidate` now
  records `run_end` as interrupted with exit 130, instead of a successful
  run.

- `plan-tool --help` now lists the project `default_backend` in the `--backend` precedence (flag, `--model` family, `PLAN_TOOL_BACKEND`, project `default_backend`, then `claude`), matching how selection works.

- `run --switch-branch`, the `create` branch-collision gate and `attach-branch`
  re-home now decide a branch switch by where HEAD ended up, not by Git's exit
  code. A failing `post-checkout` hook no longer reports "not switched" or "not
  created" after HEAD moved; the hook's complaint is shown as a warning and the
  new branch is bound.
- `run --switch-branch` finds a branch held by another worktree from the worktree
  list, so its guidance appears on Git 2.42 and later, which reworded the refusal.
- A failed `attach-branch` re-home from a detached HEAD names the commit it
  started on.

- `completeness-audit --iterate --commit` titles its commit "applied audit findings"
  only when the run changed the plan or its detail files. A run that only
  saved its reports now commits as "record audit report" and prints
  `committed audit report`.

- The deferred counts in `completeness-audit` (the iteration line, the closing
  summary and the saved report) now name every deferral kind, so the parts add up
  to the total. Advisory-conceptual and open findings were left out before.

- `completeness-audit --iterate` no longer stops with a `KeyError` when a
  deferred missing-concept-link finding reaches the deferral summary. The summary
  line now counts those findings and the run finishes normally.

- Fresh `plan-tool create` shares the receiving Git worktree's lock with existing-plan writers across discovery roots, and refuses to publish while that lock is held.

- Branch switches made by `plan-tool` (create's switch to the default branch
  and its recovery, `run --switch-branch` and the branch re-home) no longer
  overwrite ignored files: Git refuses the
  switch instead, and a failed restore is now reported as failed rather than
  as restored.

- A top-level verbosity flag (`--debug`, `-v`, `--verbose`) typed after the subcommand now says it belongs before the subcommand, for example `plan-tool --debug run <plan>`, instead of only reporting an unrecognized argument.

- A full or read-only disk no longer turns a finished command into a traceback.
  If the run log cannot be closed, or a model-failure receipt cannot be
  appended, plan-tool prints one warning and the command keeps its real result
  and exit code. The in-flight snapshot is still cleaned up, so the run does not
  look hung. A run log that cannot be opened still stops a command that spends a
  backend call, except `reconcile-plan-walk`, which warns and continues without
  a log.

- `create --from-existing` retries the direct source-split assessment once when
  the reply is not the requested JSON, instead of stopping on the first bad reply.

- `create --from-existing` accepts a split-assessment reply that is wrapped whole
  in one code fence, instead of refusing the plan.

- The installed assistant guidance now lists `root` with `list`, `status` and `validate` as commands that need neither `--backend` nor `--model`, so an assistant no longer passes a backend flag to `plan-tool root`.

- `--allow-drift` help no longer says a drift halt spends no backend calls. The
  halt skips the next apply, but by default the auto-reconcile pass still runs
  one `detail-reconcile` call per drifted step.
- `--no-auto-reconcile-on-drift` help names the real calls (`detail-reconcile`,
  one per drifted step) and points to `plan-tool detail <name> --reconcile
  --step N`. It pointed to `plan-tool run --mode reconcile`, which does not
  exist.

- A failed `plan-tool run` test gate or step gate now keeps the end of
  the gate output in the step `status_note`, so the last line of the
  failure stays visible.

- An interrupted or failed `merge` no longer lets the next `detail` run give the
  merged step one member's detail body, and a split or merge now discards the
  affected steps' authoring checkpoints so an older body cannot be written back.

- A `merge` whose plan write fails now puts the renamed downstream detail files
  back, so the unchanged plan no longer points at a file that moved. `split` now
  also keeps its downstream renames journaled when one of them raises partway.
- `merge` refuses, before changing anything (including `--dry-run`), when another
  step already names the merged step's detail path, instead of leaving that step
  to read the merged body.

- A step that declares a `.pdf` file and cites it in backticks in its detail body no longer gets a "declared path not mentioned" nit.

- Eligible saved completeness audits stay current across repository copies
  when the audited inputs match, including compatible legacy absolute detail
  paths. On upgrade, interrupted sampling tied to an old absolute-path
  fingerprint restarts once, and audit-shape advisories tied to that
  fingerprint stop displaying. Plans whose selected details are all outside
  the repository keep the same fingerprint and avoid both upgrade effects.

- `plan-tool reconcile-plan --refresh --dry-run` now does what its help says. It
  reports the files that drifted and the steps a refresh would reconcile, and it
  stops there: no backend call, no saved findings, no re-stamped baseline, no run
  log. Before this, a drifted plan was reconciled and written even under
  `--dry-run`. Without `--dry-run`, `--refresh` behaves as before.

- Resume commands printed when a loop ends or is stopped now carry the backend,
  model, `--repo-root` / `--manifest` / `--plans-dir`, and the loop flags you
  passed (including `--max-iterations` and `--yes`). `create`'s loop hints now
  resume with `completeness-audit --iterate`, which repairs the published plan,
  instead of re-running `create`; the saved report's retry advice also lifts the
  stall limit.

- `create` and `detail` retry prompts quote a rejected reply in a fence longer
  than any backtick run it contains, so a fenced reply stays inside the quoted
  block.

- The review walk records what a `detail` or `detail-reconcile` action did. A
  failed call is marked `failed` and re-prompted on the next walk, and a call that
  wrote nothing, or saved findings it did not walk (non-TTY), is marked `skip`
  instead of `applied`. A nested detail-reconcile walk no longer lends its last
  finding's mark to the finding that started it, and a structural split that
  landed is recorded `applied` instead of `skip`.

- When a failed backend call is not retried because files changed, the message now says those files may include your own edits, so check them before discarding.

- A roadmap revision can no longer drop a settled decision or change its status, chosen option, or anchor. A new candidate and its promotion are both refused. A settled decision the feedback does not reach cannot be edited at all.

- A plan's run logs now live in one folder, `.plan-tool/runs/<plan-slug>/`,
  whichever spelling you type. `run`, `run --reconcile`, `reconcile-plan`,
  `reconcile-plan --refresh`, `verify-all` and `reconcile-plan-walk` used the name
  as typed, so `demo`, `1-demo` and `1-demo.md` produced three folders for one
  plan and `plan-tool runs`, the in-flight view and the in-flight slot treated it
  as three. They now use the plan's canonical slug, as `detail`, `split`, `merge`
  and `completeness-audit` already did. Logs written earlier stay where they are.

- A full or read-only disk part-way through a command no longer aborts it. Every
  run-log event (phase and backend-call events, parse failures, checkpoints, and
  the roadmap events), not only the closing event and the model-failure receipt,
  now prints one warning for the run and lets the command carry on with its real
  result. Events after the first failed write may be missing from the log. A run
  log that cannot be opened still stops a command that spends a backend call.

- A failure to write a `run` step's model-failure receipt now prints a warning and
  the step reports its real failure and way forward, instead of ending with the
  log write error.

- `detail`, `split`, `merge`, and `completeness-audit` now share a lock when they target the same plan through different discovery roots. Automatic completeness audits stay on the plan their parent command selected.

- `split --dry-run` and `merge --dry-run` now list the detail bodies a real run
  would move to `archive/`, or say `detail bodies archived: none`.

- `split` and `merge` (including `--dry-run`) refuse, before changing anything,
  when moving a downstream detail file would land on a file another step names,
  instead of archiving that body and leaving the step pointing at it.
- Pressing Ctrl-C between a `split` or `merge`'s detail renames and its plan write
  now rolls the renames back, like any other failure.

- Splitting a step now moves its detail body to `archive/` as part of the split,
  so a replacement that keeps the original title is authored fresh instead of
  adopting the body written for the whole step.

- Ctrl-C during `plan-tool suggest-gates` or a standalone
  `plan-tool completeness-audit --iterate` now records `run_end` as
  interrupted with exit 130, instead of `rc=1` with no error.

- A `run` test gate or step `gate` that times out after printing output now
  returns exit 124 with the captured tail, instead of crashing with
  `TypeError: can't concat str to bytes`.

- A timed-out, interrupted, or hung-up `run` test gate or step `gate` now
  kills the commands it started, so a retry does not race a leftover test
  process.

- A review walk or `data-contract apply` step that did not land (blocked, empty diff, reverted,
  escalated, or a wrong path) is now recorded with the reason `not-applied`
  instead of as a deliberate decline, so the audit trend keeps the finding open.
  Reports saved earlier are unchanged.

- When a backend call fails after editing files and plan-tool refuses to retry it, the output now names the failure,
  such as a provider rate limit, before the advice about the uncommitted edits.

<a id='changelog-1.10.0'></a>
## 1.10.0 — 2026-12-01

### Added

- `completeness-audit` now states which audit round it is on, in the `--iterate` terminal summary (`round N`) and in the header line of a saved report whenever the round can be computed (#547). A round is one audit of a distinct plan and detail revision, so saving or reusing an audit of unchanged input does not raise the number, while a detail-only edit does. Audit-only and quiet runs show the number only in the saved report. The number is display only: it adds no limit, warning, gate or exit-code change.

- A rejected `create`, `detail`, or candidate proposal/review reply now leaves a `model_failure_receipt` in the run log beside the existing `parse_failure` row, carrying phase, attempt, reason, response byte count and digest, and sidecar disposition, with a repository-relative path only when the sidecar was written. `create` and candidate-run sidecars use new file names under `.plan-tool/parse-failures/<slug>/`; candidate `parse_failure` rows report `response_capture` as `written`, `no-response`, `not-retained` or `write-failed`.

- `plan-tool questions` lists the standing questions in `QUESTIONS.md` whose `Revisit:` date has arrived, each with its id, text, `Backlog:` entry and the numbers its check produced (or a note that it has no check and needs a person). A check's `since` date selects plans whose first saved final report is on or after it. The command also prints how many questions are not yet due and how many are open without a revisit date, and lists malformed sections. It is read-only, makes no model call, and exits 0 for due and malformed questions; `--today YYYY-MM-DD` fixes the date.

### Changed

- The installed directives gain a "Defend every artifact" section, and the claude, codex and cursor routers point to it before any artifact is created. Every seed, plan, detail file, backlog entry, audit disposition, commit, pull-request description and document will be questioned, so it records its reason, names what was searched to verify each checkable claim, lists the alternatives it rejected, keeps unknowns visible, and dates owner decisions. It is a self-check, not a gate: no new model pass, ledger or exit-code change.

- The prompts that propose a plan's steps, write its body, author a step's detail, audit the plan, and implement a step now ask "Are we overengineering this?" before the model finalizes its output. The question sits inside each prompt's existing smallest-proof guidance and adds no response field, section, or document. The roadmap, apply-finding, and reconcile prompts deliberately do not carry it; `integrations/shared/DIRECTIVES.md` records why.

### Fixed

- The conceptual completeness audit's stop rule no longer lets adjacent findings tagged `[out-of-scope-deferred]` extend a scope-bound audit. Tagged advisory findings stay in the saved report and do not count toward novelty. A reply the parser cannot read unambiguously keeps its findings and earns no dry-pass credit, and a resumed audit recounts under the updated rule. The audit guide explains which findings are excluded.

- The unclosed-code-fence check on a plan (run, detail, scope-out, the run prompt render and the audit input) now refuses a plan whose fence is unclosed in either frontmatter split: the one parsing reads or the lenient one the scope-fence readers use. The two differ when a line only the lenient splitter accepts as `---`, such as an indented `---` inside a block scalar, sits in the frontmatter, and a check that judged only one split let the other reader silently swallow later sections. A plan whose body is balanced but whose frontmatter holds such a line followed by a fence line is refused too, since the lenient readers would lose sections; remove the stray `---` or fence line from the frontmatter.

- The resume commands printed when an iteration loop stops now change the run. `detail` and `completeness-audit` default `--iterate` off, so their printed commands ran no loop and ignored the larger budget; `detail` hints now carry `--iterate --force` (a written step body is skipped without `--force`, so these hints re-author the step) and `completeness-audit` hints carry `--iterate`. The `--max-iterations` hint is derived from the cap the run used instead of a fixed `5`, so a run that already used 5 or more rounds is no longer told to re-run with a value that is not larger.

- A `.plan-tool/plans.json` whose top level is not a JSON object (for example `[]`) now stops with one `ManifestError` line naming the file and the type found, instead of a Python traceback.

- Restoring or rendering a protected `## References` block after a later writer edited one of its lines no longer appends a second full copy. The restore now appends only the items of the original block that are missing, each whole (a top-level line with the indented lines and fenced block under it), and leaves the section alone when every item is already present.

- A malformed `.plan-tool/plans.json` in a parent directory no longer stops every command run inside a project whose own manifest is valid. The parent candidate is skipped with a `warning:` line on stderr. A malformed manifest in the project's own root (the nearest root that has a manifest file) still fails with the error.

<a id='changelog-1.9.0'></a>
## 1.9.0 — 2026-11-23

### Added

- Use `plan-tool sweep <name>` to preview or archive one completed registered
  plan. A bare sweep continues to cover the whole manifest (#542).

### Changed

- `plan-tool detail --help` explains the default completeness audit and where
  to find its saved report (#486).

- Plan detail prompts ask for outcome-first instructions that explain project
  abbreviations and distinguish requirements from suggestions (#167).

- The installed skill follows the host repository's tracker rules for
  out-of-scope discoveries and verifies the evidence before updating
  already-addressed entries (#378).

- Detail authoring and plan audits use the same plain-language examples and
  preserve exact technical wording (#497).

### Fixed

- Mutating commands lock the checkout they operate on, including when
  `--plans-dir` points to another checkout. If the destination is already
  locked, the command stops before changing it.

- When `create --from-existing` generates body or step text for a roadmap-derived plan, its authoring prompts carry the source's full version-store citations through normalization, including when a proposal resumes from checkpoints.

- Roadmap writes through a default plans-directory alias respect the destination checkout's mutation lock.

- Mutating commands preserve existing repository lock markers. If a crash leaves a marker behind, stop every writer for the checkout and inspect the interrupted work before removing the marker at the reported path.

- Mutating commands respect the lock on a separate non-Git checkout selected
  through its `docs/implementation-plans` directory, even when the command
  uses a different repository root.

- When `create` proposes multiple plans, it saves the split worksheet in the output directory selected during plan preparation.

- Commands that require a mutation lock reject a custom external
  `--plans-dir` when its checkout cannot be determined. Run from the
  destination checkout or select it with `--repo-root`.

<a id='changelog-1.8.0'></a>
## 1.8.0 — 2026-11-19

### Changed

- `plan-tool install-skill` names the assistant to reload and prints a refresh command for copied skill files.

<a id='changelog-1.7.0'></a>
## 1.7.0 — 2026-11-19

### Changed

- The conceptual audit of a roadmap-derived plan is now shown the paths that the other plans in the same roadmap will create, so it stops reporting those as missing files. Its findings are not filtered, so a finding of that kind is still worth checking against the sibling plans' `creates:`.
- The saved audit revision moves to version 4 and records a `sibling_paths_digest`. After upgrading, a saved audit of a roadmap plan that has sibling plans reads stale once, and re-auditing is enough; a plan without siblings is unchanged, and so is an older saved report of one.

- plan-tool uses `gpt-6.2-sol` by default when it selects Codex. Choose another model with `--model` or in your project’s backend configuration.

- Start your first plan from a one-line request in the README, then follow a worked due-dates example through the seed, plan, audits, and step details.

### Fixed

- A plan written by an older `create`, whose `source_seed` is recorded relative to the plans directory, now resolves its seed. Its audit sees the seed's scope contract and, for a roadmap plan, the `creates:` paths of the sibling plans, and its saved audits read stale once after upgrade: re-audit once and treat that run as the new baseline. A `source_seed` that resolves repo-relative resolves exactly as before, and a plan whose seed file is gone stays unresolved.

<a id='changelog-1.6.0'></a>
## 1.6.0 — 2026-11-17

### Added

- A pre-baked getting-started demo (`docs/demos/getting-started/`) builds a disposable repository with one branch per pipeline step, from seed through code review, so each step can be shown instantly and the same step run live on a separate branch.

### Changed

- A roadmap draft seed cites each member file of its roadmap by repo-relative version-store path (`<roadmap folder>/.roadmap-versions/<version-id>/0N-*.md`), and the seed writer is told to write that path wherever the seed names one. The draft-seed gates refuse a bare member filename such as `04-roadmap.md` anywhere in a seed body, fenced text included, and require the References section to use those paths. `create --from-existing` refuses a version-store citation that names no stored file, even under `-y`, with refusal token `roadmap-seed-unresolved-citation`. A seed that cites bare filenames, which earlier versions accepted, must be rewritten to the version-store form (BACKLOG, roadmap-seed-accepted-version-citations).

<a id='changelog-1.5.0'></a>
## 1.5.0 — 2026-11-16

### Added

- `create` prints `create-refused: reason=<token>` on its own stderr line when it refuses a seed or inline description before the slug resolves, so a driver can tell why no run log exists. The tokens are a closed set, listed in `DATA_CONTRACT.md` § "Pre-slug `create` refusals"; the exit code stays `2` (BACKLOG #502).

### Changed

- The plan audit judges an infrastructure plan's isolation, scoping, and least-privilege claims only against the resources the plan's own code creates. A resource the toolchain or platform creates, such as a deployment tool's bootstrap roles, is informational when the plan names it in a closed exception list with a reason; an unlisted toolchain resource is still audited (BACKLOG #487).

- The installed `claude`, `codex`, and `cursor` skill routers name the `DIRECTIVES.md` sections to read in full before each phase (authoring, auditing, running and the post-run tail, roadmap), with a short checklist per phase. No rule changes; each item points at the section that owns it (BACKLOG #518).

<a id='changelog-1.4.0'></a>
## 1.4.0 — 2026-11-16

### Added

- The first `--commit` in a repo without `.plan-tool/.gitignore` fills the gaps in its ignore rules for plan-tool's runtime state (run logs, `run-prefs.json`, telemetry, review and checkpoint caches, the mutation lock): it writes only the patterns the repo's own rules leave undecided, and commits the file on its own (`plan-tool: ignore runtime state by default`). The file is tracked so a team shares one copy. It is never overwritten, a committed deletion opts out, and a runtime file a repo already tracks stays tracked.
- Projects can set `default_backend` and backend-specific `commands.<command>.model` defaults in `.plan-tool/backends.json`. Explicit invocation overrides take precedence, and bundled skill guidance honors project choices.

### Changed

- `--commit` on `run`, `detail`, `completeness-audit` and `manifest sweep` commits only the paths that verb wrote: the plan, its `plan-details/<slug>/` directory, declared detail files and lessons log, the files under `.plan-tool/` that `.gitignore` does not exclude, any archive moves, and for `run` the files the step changed. Changes another process makes elsewhere in the tree stay out of the commit (BACKLOG #209).
- A failed `--commit` now says whether the commit landed. A commit that went in before a hook rewrote a file is reported as committed, with no `git reset` advice.
- `roadmap` keeps every requirement the brief states. The smallest-proof rule now limits how a requirement is met and refuses work the brief does not ask for, but no longer drops a stated requirement; a stage that reads one as optional keeps it and records a `pending` decision for the owner. Stage 4 prefers several small, independently verifiable plans over one broad plan, with no plan-count target.

### Fixed

- `--commit` commits a staged delete (`git rm`, the old side of `git mv`), commits a symlink as a link, works from a project root nested below the git top level, and leaves pre-commit hooks' own glob matching alone.

<a id='changelog-1.3.1'></a>
## 1.3.1 — 2026-11-12

### Changed

- Plan creation, detail, execution and conceptual audit explicitly challenge new machinery against the smallest end-to-end proof using existing code and platform features. Necessary safety and audit properties and owner decisions remain authoritative; this introduces no size score or automatic scope rewrite.

<a id='changelog-1.3.0'></a>
## 1.3.0 — 2026-11-06

### Changed

- Running `plan-tool` with no arguments prints a short core path (skill
  install, plan, both audits, detail, run, reconcile) before its usage error,
  instead of the full usage block (BACKLOG #521). It still prints to stderr
  and exits 2. `plan-tool --help` still lists every subcommand.
- The installed skill now offers to set up a repository's project profile,
  asking for the intent and confirming the wording before it runs
  `plan-tool init`.

- plan-tool's wheel and source distribution now include a `NOTICE` file
  alongside the Apache-2.0 `LICENSE`, naming the copyright holder.

<a id='changelog-1.2.0'></a>
## 1.2.0 — 2026-11-05

### Added

- The release script offers an explicit `--publish` command to tag a merged release on main, push its tag, and verify the destination. Conflicting tags are refused and failed pushes can be retried.

### Removed

- Retire legacy Jira-grade detail inputs and the `--grade` selectors on `detail`, `jira`, `completeness-audit`, `convergence`, and `gate-status`, plus `run --detail-grade`. Use canonical detail authored by `plan-tool detail` and omit the removed selectors. Legacy compact detail files are not migrated or accepted as inputs; author canonical detail for affected plans. Jira stories and their paired developer handoff retain their output contracts (IPPT-17).

- Remove `completeness-apply`, `direct-run`, and `direct-jira`. Read saved conceptual findings and apply judged edits in the driving session, then re-audit. Use the individual authoring, execution, and Jira export commands in place of the direct pipelines. Existing reports, annotations, sidecars, and run logs remain readable (BACKLOG #376).

### Fixed

- Saved completeness reports show each conceptual-correctness finding once while standalone grouped output retains the findings.
- Code citations resolve direct class methods, including private and async methods, while preserving registered-contract field validation.

- Invalid fields in plan feature entries name the feature container and list its supported fields instead of plan-level fields.

- Jira exports reject story and handoff destinations that collide with a declared step detail path, even when the detail file is missing.

- Roadmap candidate batches accept a new row’s self-reference when the row is grounded in reached context; a self-reference alone still cannot authorize an addition.

<a id='changelog-1.1.0'></a>
## 1.1.0 — 2026-10-22

### Added

- The release script supports versions 1.0 and later. Explicit Breaking changelog sections select a major release and stay in release notes; compatible changes select minor or patch. Before 1.0, Breaking selects minor, and `--minor` never lowers a major bump.

### Changed

- Newly generated seeds default to `docs/implementation-plans/plan-seeds/`. Existing seed files and recorded legacy publication locations remain in place; explicit destinations still take precedence.

- New and rewritten plans use step `description`; legacy step `title` remains accepted. Matching dual-key strings are accepted, while conflicting or invalid values are rejected. Plan format stays v1 with no explicit upgrade required; older installations that do not recognize `description` cannot read the new output (BACKLOG #517).

### Fixed

- The run test-authoring gate recognizes new or modified tests committed by the backend during a step. Files already dirty before the call remain excluded, and test execution gates still apply.

- Concept synchronization preserves unowned H1 headings and content after owned decision sections. Section replacement uses the reader's H1/H2 boundaries, including fence-safe handling and LF/CRLF/CR source offsets.

- Concept synchronization no longer normalizes existing LF, CRLF and CR body newlines when reading plans. Scope-out failure rollback restores the original plan newline bytes and matching provenance.

- Run help and warnings identify retained loop flags as compatibility options and direct reconciliation through supported commands, rather than suggesting iteration loops that do not execute.

- Scope-out recovery preserves concurrent plan/concept edits, restores only its own published bytes, and reports incomplete rollback with affected paths. Publication is durable, retains existing file modes and symlink targets, and detail undo refuses occupied destinations.

- Default annotate output refuses existing seeds and colliding source names, and preserves files created concurrently. Explicit output destinations retain their existing replacement behavior.

- Rewriting a plan preserves its body bytes, including CRLF and CR line endings, while retaining concurrent-edit protection (BACKLOG #517).

- `plan-tool validate` names preferred step `description` and accepted legacy `title` in missing-field and typo diagnostics, and points plan-level `description` to the step where it belongs. Validation rules and exit codes are unchanged.

<a id='changelog-1.0.0'></a>
## 1.0.0 — 2026-10-21

### Changed

- Promote the current release to version 1.0.0.

<a id='changelog-0.2.0'></a>
## 0.2.0 — 2026-10-21

### Added

- A candidate can now correct one stale shared paragraph in an existing roadmap artifact. The new `correct-prose` operation replaces one issued block that names several rows, leaves every typed row unchanged, and is refused when the same candidate adds, edits, or removes a row the block names (IPPT-18).
- Structural candidate review and the stack digest now show the exact before and after text of each correction, and an edit that changes the correction requires a fresh approval (IPPT-18).

- Candidate review now lists live prose that still names a design row the candidate's own carried removals record as removed. The evidence is computed from the candidate each time, shown on the propose, review, answer and decide surfaces before approval, and nothing is stored (IPPT-19).
- The confirming approve and the answer-bound seal refuse a candidate whose live prose names a removed row, and the refusal names the defect and both exits: correct the paragraph with the `correct-prose` operation, or mark it as history. A reference to an id that is also a present row is shown as non-blocking and never refuses (IPPT-19).

- Roadmap version comparison now shows a candidate's verified row-linked prose amendments (`bound`) when its direct predecessor is the base, and reports `no-operation-evidence`, `not-applicable`, or `not-directly-bound` otherwise. The raw patch output is unchanged.

- Run-log model-call starts include a SHA-256 digest of the rendered prompt for repeated-prompt analysis, without storing prompt text. Older events remain readable.

### Changed

- The pre-send prompt-budget warning now measures a prompt against the selected model's context window when it is known, instead of always assuming 200,000 tokens. For Codex it reads the usable share of the model's window from `models_cache.json` under `$CODEX_HOME` (default `~/.codex`; refresh it with `codex debug models`). For Claude it uses the window the CLI reported on an earlier call in the same run, when that call used one model or listed the selected model's id (a result that mixes models gives only its smallest window), so a run stops warning `high` about prompts that fit a 1,000,000-token window. When no window is known the warning still uses 200,000 and now says `(default)`.
- A selected `run-reconcile` prompt is the one budget check that can refuse a send. It uses the Codex catalog's window but never a window learned during the run, so its verdict does not depend on which calls happened first.

- plan-tool declares Apache-2.0 licensing and includes the license in its package metadata and distributions.

- A roadmap candidate proposal now admits a canonical context up to 384 KiB, up from 192 KiB, so a legitimate follow-up on a modest roadmap is no longer refused before a model call with `full canonical batch payload exceeds the fixed context ceiling`. Candidates already stored under the 64 KiB or 192 KiB ceiling keep that ceiling and their exact bytes.

- Roadmap mapping guidance decomposes broad scopes into cohesive implementation plans with explicit shared responsibilities, dependencies and eventual acceptance evidence. Materialized seeds retain those boundaries and use canonical testing and acceptance sections. Mapping and seed guidance preserves source-required business production and update responsibilities; base plans retain assigned implementation work when prerequisites are pending.

### Fixed

- Re-running the proposal for a selector-era roadmap candidate stored under the 64 KiB ceiling no longer fails with `candidate capsule cannot be reproduced from its predecessor`. A stored capsule is now reproduced at the ceiling it was issued under, so a later ceiling change cannot break re-entry, review, or promotion of an existing candidate.

- Reviewing, editing, or approving a roadmap candidate whose context includes a decision row no longer refuses with `stored capsule row cannot be restored`. A stored capsule that genuinely cannot be restored now names the artifact, row, and reason.

- A roadmap candidate batch whose rows share narrative paragraphs no longer exceeds the context ceiling because each shared paragraph was repeated once per row. The batch now carries each shared paragraph once, so batches that were refused with `full canonical batch payload exceeds the fixed context ceiling` only because of that repetition can be proposed again. Candidates already stored keep their original context and verify unchanged.

- File-backed plan creation retains supplied local References through normalization, publication and continuation alongside generated research.

- Input-contract audits recognize files declared for creation by eligible registered sibling plans. Roadmap plans share promises only within the same accepted roadmap owner; missing undeclared files and stale symbols in existing files still produce findings.

- Run logs retain completion events for finding applications and direct-source assessments, and record starts for risk classification, conceptual audits, repair retries, intent proposals, and gate suggestions.

<a id='changelog-0.1.0'></a>
## 0.1.0 — 2026-09-25

### Added

- `plan-tool --version` prints the version. In a source checkout it reads
  `pyproject.toml`, so a version bump shows in an editable install without
  reinstalling.

- A reviewer feedback ledger for enrolled roadmaps. Submit, edit, retarget, defer, close and reopen feedback items with
  `plan-tool roadmap <slug> --submit-feedback ITEM_ID --feedback-target ARTIFACT:KIND[:ROW_ID] --feedback-request TEXT`
  and `--edit-feedback`, `--retarget-feedback`, `--defer-feedback`, `--close-feedback` and `--reopen-ledger-feedback`,
  without amending an accepted artifact.
- `--migrate-feedback-ledger` imports the feedback embedded in a legacy enrolled roadmap into the ledger, once.
- `--reject-candidate` and `--discard-candidate` release the active candidate.
- `--respond-decision-settlement RECEIPT_FINAL` with `--decision-settlement-yes` or `--decision-settlement-no` confirms or
  declines a decision settlement that would stale an active candidate.

- `plan-tool run --skip-merge-check` skips the new pre-run merge check for one run.

### Changed

- `--v`, `--ve`, and `--ver` no longer abbreviate `--verbose`, because they now
  also match `--version`. Use `-v`, `--verbose`, or `--verb`.

- `plan-tool roadmap <slug> --decide-candidate ID --candidate-decision approve` is now two invocations. The first prints every unpromoted candidate stacked above the accepted roadmap, the cumulative diff, and a stack digest, and changes nothing. The second, given `--confirm-stack-digest DIGEST`, seals and promotes only when the digest matches the stack.
- `plan-tool roadmap <slug> --propose-candidate` now stacks a new batch under an active structural candidate instead of refusing. A structural change anywhere in a stack needs the confirmed structural approval, and the reviewed answer route (`--review-candidate`, `--answer-question`) refuses such a stack and names `--decide-candidate`.

- `--revise-feedback` and `--propose-candidate` no longer take a feedback selector. One run snapshots every eligible
  ledger item into one inert candidate, and each later run starts from the promoted version.
- Roadmap versions created after enrollment carry no feedback rows; feedback lives in the ledger.
- Answering a review question seals a replacement that becomes the active candidate, and promoting it releases the
  candidate pointer so the next run can start at once.
- Decision settlement on an enrolled roadmap cites an eligible ledger item as its evidence.

- `plan-tool run` now refuses to run on a repository's default branch, and refuses until the plan and a detail file for every committed step are on `origin`'s default branch. A merged plan pull request is the review that precedes `run`. The check does not apply to a repository with no `origin`. Turn it off for a repository with `run.require_merged_plan: false` in `.plan-tool/config.json`, or with `PLAN_TOOL_REQUIRE_MERGED_PLAN=0`.
