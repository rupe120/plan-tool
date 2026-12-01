# Changelog

Release notes for plan-tool. Unreleased changes wait as fragments in
[`changelog.d/`](changelog.d/README.md); cutting a release collects them below
(see [`docs/RELEASING.md`](docs/RELEASING.md)).

<!-- scriv-insert-here -->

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
