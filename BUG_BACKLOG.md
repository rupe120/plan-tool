# Plan-tool bug backlog

Tracks known correctness issues that are still unresolved. Completed items are
removed; Git history is the record. Forward-looking work belongs in
[`BACKLOG.md`](BACKLOG.md).

## Triage

- Add new items at the bottom of their severity section.
- A promoted item keeps its `###` heading and carries only
  `- **Promoted:** IPPT-123 (YYYY-MM-DD)`; the Jira ticket holds the working brief.
  See [`docs/TRACKING.md`](docs/TRACKING.md#promotion-stubs).
- Drain `BUG`, then `RISK`, then `MINOR`. The `ROADMAP` section is
  owner-tracked and is not part of the team's drain or its Jira promotion.
- Put a new roadmap-owned item under `## ROADMAP` with a `Severity` line.
  An item that touches roadmap code and shared code goes in its severity
  section instead. See
  [`docs/TRACKING.md`](docs/TRACKING.md#roadmap-boundary).
- Every live item needs Files, Symptom, Fix, and Approach; the
  [documentation style guide](docs/reference/documentation-style.md#backlog-entries-and-tickets)
  says how to word them. A promoted item is
  only its heading and its `Promoted` line, and an item under `ROADMAP` also
  carries a `Severity` line. The route, readiness,
  and tier labels in
  [`docs/TRACKING.md`](docs/TRACKING.md#labels-every-entry-carries) apply here
  too; they're being added as entries are touched. Use `plan-tool` for
  changes with open design choices or multi-module persistence contracts.
- Confirm the claimed bug against the test module covering its target code
  before changing it — a passing test that pins the current behavior
  outranks a plausible static diagnosis.
- **Resolving a bug:** add or update regression coverage that fails under the
  prior behavior; run focused tests, then the full suite; review the complete
  diff for sibling call sites, documentation, and error outcomes a class-wide
  fix implies; then remove only the fulfilled entry (or its promotion stub)
  and any obsolete
  references.
- **Retiring a risk or contingent change:** do so only when the accepted scope
  has no current behavioral defect, or an observed input is required before a
  safe remedy can be selected. Do not describe a retirement as fixed. Record
  why it is disproportionate now and its exact re-open condition in
  `docs/history/backlog-decisions.md`; regression coverage remains required
  for any claimed behavior change.

Durable re-open conditions for retired items are recorded in
[`docs/history/backlog-decisions.md`](docs/history/backlog-decisions.md).

## BUG

### `completeness-audit` reports a file as missing when a detail file cites it by bare name, or cites it to say it does not exist

- **Files:** `plan_tool/data_contract.py:_code_anchor_resolves`,
  `_resolve_anchor_path`.
- **Symptom:** Two of the four originally-reported data-contract false
  positives remain (the other two, and all three files-coherence false
  positives, are fixed — see below). (1) A bare filename citation
  (`test_qbo_realm_release.py`) whose real file lives in an unstated
  directory (`tests/integration/test_qbo_realm_release.py`) still reports
  "does not exist". The monorepo-subdirectory / multi-segment tail-match case
  *is* fixed (`_resolve_anchor_path`), but bare-filename fallback was
  deliberately dropped: a bare name is a non-distinctive global search, so it
  could otherwise silently resolve a genuinely broken citation (e.g.
  `config.py`) against an unrelated real file elsewhere in the repo, masking
  the exact defect the check exists to catch. (2) A sentence that cites a
  path specifically to assert its absence ("there is no shared
  `tests/integration/conftest.py` yet") is still flagged as if it were a
  dependency. A negation-detection heuristic was implemented, found buggy by
  review (its lookback window bled across an adjacent, unrelated citation),
  and removed rather than patched: it is the same prose-vocabulary-inference
  shape this repo's own CLAUDE.md documents as a withdrawn anti-pattern (§
  "Withdrawn: the per-`change_type` test-ordering contract") — guessing
  author intent from nearby words, for one sub-case out of seven.
- **Evidence of recurrence (bare name):** completeness reports for
  `model-failure-receipts-producers` dated 2026-12-01 report `create.py` and
  `roadmap.py` as missing; each name matches one tracked file
  (`plan_tool/create.py`, `plan_tool/roadmap.py`). A detail audit on
  2026-12-01 in a separate repository reports `prompt.py` and `audit.py`
  the same way. Across this repository's saved completeness reports as of `35b37253c`, 84 of 91
  distinct (plan, cited name) bare-name findings match exactly one file, 5
  match none and 2 match several; nine plan stages studied separately are
  excluded from that count. A random 20 of the 84 are all shorthand for the
  obviously intended file. Such a finding is a deterministic data-contract
  finding, so it holds the stage until a person edits the citation. File names
  in this repository are mostly distinctive, so these counts do not measure how
  often a bare name would resolve against the wrong file elsewhere.
- **Fix:** no remedy is chosen. A bare-name fix needs the search bounded to
  files the citing plan is related to, so a generic name elsewhere in the
  repository cannot match by accident. One candidate bound: resolve a bare name
  only when exactly one path in the plan's declared `files` and `creates` has
  that name (`_code_anchor_resolves` already receives the plan's planned
  paths). It is unmeasured, including how many of the findings above it would
  resolve. A safe negation fix needs the finding to carry enough
  machine-checkable structure that suppression is not inferred from prose, for
  example an explicit decided-absence marker the detail format recognizes,
  rather than sentence-level negation detection.
- **Approach:** `plan-tool` — needs a design decision (see Fix); not a bounded
  existing-function edit.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
  The reopen condition set at the 2026-11-30 triage (a second independent
  authoring round reports either false positive) is met for the bare-name case
  by the evidence above, subject to the owner agreeing those rounds count.
  Decide first whether to bound a bare-name search as under Fix.
  `tests/test_data_contract.py::test_code_anchor_bare_filename_is_never_fallback_resolved`
  pins the current bare-name behavior as deliberate, so a fix changes or narrows
  that test. Until then the cost is one manual dismissal per audit. The negated
  case has no new evidence.
- **Origin:** 2026-09-01, authoring `login-with-quickbooks` in a sibling repo.
  Of that round's 7 false positives, `check_files_coherence`'s near-miss
  heuristic (3 of 7, an absolute-basename-character-gap fix replacing a
  length-sensitive ratio) and `_code_anchor_resolves`'s monorepo-subdirectory
  resolution (1 of 7) are fixed with regression coverage
  (`tests/test_review.py::TestNearestDeclaredMatch`,
  `tests/test_data_contract.py`); these remaining two are not.

### Model-backed commands do not share one complete terminal failure receipt

- **Files:** `plan_tool/roadmap.py` (`_materialize_plan_seed`), the annotate
  orchestrators, the owners of the open reconcile calls (`plan_tool/review.py`
  `review_plan_full`, `plan_tool/launcher.py` `run_all_done_steps`,
  `_run_deep_for_step` and `apply_finding`, `plan_tool/refresh.py` `refresh_plan`,
  `plan_tool/cli/reconcile.py` `_run_auto_reconcile_on_drift`,
  `plan_tool/cli/completeness_phases.py`), the owners of the uncovered completeness paths
  (`plan_tool/detail.py` `_cached_purity_findings`, `plan_tool/launcher.py`
  `apply_finding`, `plan_tool/cli/completeness_cmd.py`,
  `plan_tool/cli/completeness_phases.py`, `plan_tool/cli/authoring.py`
  `_run_completeness_tail`), and their focused run-log and command tests.
- **Symptom:** seed materialization, annotate, the open reconcile calls (listed
  under Remaining slices), the completeness
  purity scan and `apply_finding` calls, the non-`--iterate` completeness audit
  and the follow-on audit of `detail`, `split` and `merge` do
  not retain the facts an operator needs to diagnose a failed model call:
  phase, attempt, terminal reason, response byte count and digest, and whether
  and where a raw reply was captured. Each needs command-specific
  interpretation instead of one dependable terminal record.
- **Fix:** migrate each of these producers deliberately onto the shared
  `model_failure_receipt` and `store_model_response_sidecar`, preserving the
  no-raw-JSONL rule, making a missing or failed sidecar capture explicit, and
  keeping an optional diagnostic-write failure from changing the command's real
  outcome. Reconcile BACKLOG #332 and the discarded #217 (`docs/history/backlog-decisions.md`) rather
  than creating parallel raw-response storage.
- **Roadmap slice shipped 2026-09-21:** fresh stage authoring (`_run_stage`),
  bounded stage feedback (`_run_bounded_stage_feedback`), and local
  `--revise-feedback` emit the shared receipt for rejected replies. Each
  receipt records the producer-owned phase, attempt, reason, response byte
  count and digest, and sidecar disposition with its safe path only when
  written. Recovered attempts remain observable, and sidecar I/O failure does
  not change the command outcome.
- **Do-not-merge look-alike (checked 2026-11-13):** `plan_tool/launcher.py`'s
  `_record_step_failure_receipt` repeats the sidecar-then-receipt sequence that
  `plan_tool/roadmap.py`'s `record_model_failure_receipt` owns. The two are not
  identical bodies (different `producer_slug` prefix `_run/` versus
  `_roadmap/`, different `receipt_identity` and attempt inputs, and only the
  roadmap one takes `retain_response`), so `tests/test_duplication.py` does not
  flag them and a name-and-eyeball merge would change one of them. Neither
  module imports the other today; a shared helper must live in a leaf both can
  import (for example `plan_tool/model_response_sidecar.py`), not in
  `roadmap.py`, which would add a `launcher` to `roadmap` import edge.
- **Producer slice shipped 2026-12-01:** `create` (`propose_steps`,
  `propose_references`), `detail`'s parse-retry loop, candidate proposal and
  candidate review emit the shared receipt beside their unchanged
  `parse_failure` rows. `create`'s developer-doc research receipt is emitted
  only where a run logger exists; installing that sink is BACKLOG #332.
- **Completeness slice shipped 2026-12-02:** the completeness audit's
  conceptual call under `--iterate` emits the shared receipt (phase
  `plan_audit`).
- **Reconcile slice shipped 2026-12-03:** step-scoped reconcile (`run_step`
  modes `detail-reconcile` and `run-reconcile`) emits the shared receipt for a
  failed, raised or malformed-findings call that has a run logger.
- **Remaining slices:** seed materialization, annotate and the open reconcile
  calls, each its own later plan. The open reconcile calls are:
  - `reconcile-plan` and its `reconcile`/`review` aliases
    (`review.review_plan_full`; the CLI's run log is not passed in);
  - `verify-all` and its `reconcile-all`/`review-all`/`verify` aliases,
    including `--rollup` (`launcher.run_all_done_steps`; no logger passed);
  - the per-bullet calls of `verify-all --rollup --deep`
    (`launcher._run_deep_for_step`);
  - `reconcile-plan --refresh` (`refresh_plan` is called with no logger);
  - the drift auto-reconcile inside `completeness-audit --iterate`
    (`cli/completeness_phases.py` through
    `cli/reconcile.py:_run_auto_reconcile_on_drift`; no logger passed);
  - a walk's follow-on `detail-reconcile` call when that walk carries no logger;
  - reconcile walks' own `launcher.apply_finding` calls.
- **Remaining follow-ups, uncovered completeness paths:** the purity scan
  (`detail._cached_purity_findings`); `launcher.apply_finding`; the
  non-`--iterate` audit, which opens no run log; and the follow-on audit that
  `detail`, `split` and `merge` run, whose run log
  `cli/authoring.py:_run_completeness_tail` suppresses.
- **Not this effort:** exception classification, CLI return-code policy,
  terminal status vocabulary, template-read normalization, and interrupt
  lifecycle behavior. Interrupt lifecycle behavior is not tracked (the discarded #339, see `docs/history/backlog-decisions.md`).
- **Approach:** `plan-tool` — this is a cross-command persistence and
  observability contract, not a safe opportunistic refactor.
- **Seed:** `plan-seeds/roadmap-model-failure-receipts.md` defines the first
  roadmap producer slice. Later producer migrations remain here rather than
  expanding that seed.
- **Route:** plan · **Readiness:** ready · **Tier:** architect.
  Triaged 2026-11-30: the start condition above cleared (Seed Ingestion Routing is archived), and
  `plan_tool/model_response_sidecar.py` is the shared leaf the migrated producers import. What remains is the three producers named under Remaining slices (for reconcile, only the calls listed there) plus the uncovered completeness paths.
- **Origin:** observed 2026-09-03 while a candidate proposal completed its
  backend call but ended as `response-rejected`; its run log retained the
  outcome but not the parser reason or response evidence. The narrow candidate
  repair lands separately to avoid entangling the active create vertical.
  Seen again 2026-09-17 on Integration's `integration-aidlc-mvp` roadmap: two
  `--revise-feedback components:fb-1` runs ended `operation-rejected`, and
  `plan_tool/roadmap_revision_run.py` caught the `RevisionContractError`
  without logging its message; a 2026-09-17 `--from-stage 1` run ended `stage-invalid`
  in 13 ms with no reason recorded.
- **Status:** shipped slices: roadmap stages (2026-09-21), `create`, `detail` and candidate proposal and review (2026-12-01), the conceptual completeness audit under `--iterate` (2026-12-02), and step-scoped reconcile (2026-12-03). Seed materialization, annotate, the open reconcile calls and the uncovered completeness paths remain, each its own later plan.

### `plan-tool sweep` fails with an error while printing its report when the repository path goes through a symlink

- **Promoted:** IPPT-1 (2026-09-24)

### `create` and `reprocess` point users at a `plan-tool completeness` command that doesn't exist

- **Promoted:** IPPT-2 (2026-09-24)

### `create` writes a single "record unbuilt upstreams and stop" step for a seed whose upstream plans are planned but unbuilt, and the bare audit rates that plan CRITICAL

- **Files:** the step-proposal prompt in `plan_tool/create.py`, whose
  prerequisite rule (around line 3009, pinned by
  `tests/test_create.py::TestProposalBusinessDelivery`) keeps implementation
  steps conditional on a prerequisite that is not implemented yet, and
  `plan-audit.md` § "Property coverage versus delivery mechanisms", the rule
  that raised the CRITICAL finding.
- **Symptom:** for three Integration seeds whose upstream plans exist but are not
  built, `create` emitted a one-step plan that records the missing upstreams
  and stops (Integration commit `da657b8`:
  `docs/implementation-plans/2-repository-browse-and-reference.md`,
  `2-static-spa-delivery.md`, and `2-bitbucket-deployment-pipelines.md`).
  Step 1 of the pipelines plan reads "Record unbuilt CDK, SPA, and
  repository-browse dependencies and unresolved API hosting, then stop…".
  The bare audit then rated each plan CRITICAL for having no delivery route:
  `[repository-browse-delivery]` (`20261010-010632`),
  `[static-spa-owner-journey]` (`20261010-012242`), and
  `[pipeline-delivery-route]` (`20261010-012626`, "only records
  prerequisites and stops; it supplies no later delivery route"). One stage
  generates a shape the next gate always refuses, and neither says which
  side is wrong.
- **Fix:** settle one contract and apply it on both sides. Either `create`
  plans against an upstream plan's declared interfaces (its Architecture and
  Acceptance criteria) and states the dependency as an ordering
  prerequisite, or the audit accepts a stop-and-record plan as a valid
  interim shape and routes it to a re-`create` once the upstreams ship. The
  first matches roadmap ordering, which already sequences dependent plans.
- **Deliberately not:** suppressing the CRITICAL finding without changing
  what `create` produces.
- **Approach:** plan-tool; it decides how a plan may depend on an unbuilt
  sibling plan.
- **Route:** plan · **Readiness:** evidence-gated · **Tier:** architect.
- **Checked 2026-12-01:** the shape did not reproduce at HEAD in the basic case.
  A throwaway repository with a registered, unbuilt upstream plan (`1-notes-storage`,
  declaring a `NotesStore` interface) and a seed that consumes it produced, from
  `create` on Opus with a single proposal, two delivery steps: the export code
  and its CLI entry. Step 1 names the upstream plan as a prerequisite and
  consumes its declared interface without building or stubbing it. The bare audit was
  not run on that plan. The replay did not include the incident's three upstreams
  or its unresolved API-hosting dependency, and the git history begins at a
  2026-10-21 snapshot, after the incident, so it cannot show whether the existing
  prerequisite rule predates it.
- **Reopen condition:** a second reproduction on HEAD: a `create` run on a seed
  with several unbuilt upstream plans, or an unresolved external dependency
  beside them, that emits a stop-and-record plan. Record the seed and the run
  log with the new entry. A related lead, unverified: the audit's sibling-paths
  block and `## Input` check recognize only same-roadmap siblings.
- **Origin:** Integration `integration-aidlc-mvp` batch plan creation and bare audits,
  2026-10-10.

### `create --from-existing` records `source_seed` as the seed path it then archives; for a roadmap-published seed the plan points at a file that no longer exists and Gate 1 rates it HIGH

- **Files:** `plan_tool/create.py:_resolve_source_seed` (`:1680`) and the
  seed archive on the superseded-by-new-plan path (`archive_existing_source`,
  `_archive_targets`; the `ARCHIVE_DIRNAME` and `REPLACED_SUFFIX` constants at
  `:496`, `:506`).
- **Verified 2026-11-13 (plain `plan-seeds/` seed only):** one throwaway
  `create --from-existing` plus one single-pass bare audit did **not**
  reproduce the HIGH. `source_seed` stayed `plan-seeds/greeter.md` after the
  seed moved to `plan-seeds/archive/`, the audit still read the seed
  (`source_seed_digest` set, via `latest_seed_archive`), and it raised no
  finding about the path. `tests/test_create.py::test_source_seed_survives_the_cli_archiving_its_own_seed`
  pins the recorded pre-archival path, so recording the archived path instead
  needs a deliberate decision, not a quiet test rewrite. **The roadmap-published
  case (`plan-seed-drafts/` is the durable copy) is untested** and is what
  this entry now covers. n=1, plan-tool 1.3.1, one-step throwaway plan; the
  run's log is a local scratch file (`.tmp/` is gitignored) and is not part of
  this record.
- **Symptom (reported for a roadmap-published seed; the plain `plan-seeds/`
  case is verified clean above):** `_resolve_source_seed` records the
  `--from-existing` path while the file exists, and `create` then moves that file to
  `plan-seeds/archive/<slug>.replaced.md`. Integration commit `da657b8` wrote
  `source_seed: plan-seeds/bitbucket-deployment-pipelines.md` into
  `2-bitbucket-deployment-pipelines.md`, and the same commit holds only
  `plan-seeds/archive/bitbucket-deployment-pipelines.replaced.md`. The
  durable seed is the roadmap draft at
  `roadmaps/integration-aidlc-mvp/plan-seed-drafts/bitbucket-deployment-pipelines.md`.
  The round-five Gate 1 audit (`bitbucket-deployment-pipelines`
  `20261010-042824`/`-042825`) reported `[authoritative-roadmap-snapshot]`
  HIGH on the dangling path, and Integration commit `03b4e23` repointed it by hand.
- **Fix:** for a roadmap-published seed, record the `plan-seed-drafts/` source
  that survives `create`. Leave the plain `plan-seeds/` behavior unchanged: the
  pinned test above records the pre-archival path and the audit already
  resolves it through `latest_seed_archive`. The audit resolves `source_seed`
  through the same rule, so a roadmap plan created before the fix still
  grounds.
- **Approach:** direct.
  **Escalate to plan if:** the roadmap-published seed's draft path is not
  recoverable from the `plan-seeds/` copy without a new link record.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Reproduce the roadmap-published case first (a seed published from a roadmap
  with an accepted head, then `create` and a bare audit); retire the entry if
  it is clean, keep the fix above if it is not.
- **Origin:** Integration `integration-aidlc-mvp` nine-plan roadmap-to-plan run, 2026-10-10.

### `_code_anchor_resolves` does not resolve function-local function citations

- **Files:** `plan_tool/data_contract.py:_code_anchor_resolves` and
  `_module_level_symbol_exists`.
- **Symptom:** a recognized two-part citation `path:outer.inner` fails even
  when `inner` is defined directly inside the module-level function `outer`.
  Ordinary class-method citations resolve; function-local definitions remain
  outside that resolver's supported set.
- **Fix:** select whether direct function-local definitions are supported,
  then pin that boundary without inferring runtime registration or dict keys.
  Three-part symbol paths remain outside the citation grammar; grammar
  expansion is separate work.
- **Route:** `direct` · **Readiness:** `decision-needed` · **Tier:** `experienced`.
- **Origin:** 2026-10-19 Integration `construction-batch-driver` citation report;
  nested-function portion retained separately from the class-method fix.

### `plan-tool create --from-existing` crashes with "concept scope contains duplicate IDs" on a seed that has some but not all of the standard section headings

- **Files:** `plan_tool/create.py` (`_review_create_concepts`, which builds the
  scope list; the concept tree is built in `create_plan` from
  `parse_body_sections(concept_source, ignore_fenced_code=True)`),
  `plan_tool/concept_review.py:_validate_request` (the duplicate-ID check),
  `plan_tool/concept_tree.py:concept_id` (the ID is a hash of the section
  title).
- **Symptom:** confirmed by running the command twice. On plan-tool 0.1.0,
  `plan-tool create milestone-3-diff-plan --from-existing
  plan-seeds/milestone-3-diff-plan.md --output-dir docs/implementation-plans -y
  < /dev/null` finishes "Distilling seed" and "Proposing initial steps", prints
  "test command omitted: no preflight-qualified command and no interactive
  operator input.", then stops with `plan-tool: unexpected error:
  InvalidConceptScopeError: concept scope contains duplicate IDs`. Nothing is
  written or registered. A re-run resumes from the cached checkpoints and fails
  the same way. The seed has these level-2 headings, each once: Outcome, In
  scope, Out of scope, Architecture, Risks, Testing, Acceptance criteria,
  Deferred, References. It has no Overview and no Problem statement, so
  `SEED_FORMAT.md` says it is not "direct-ready" and create distills it
  first. Running `plan_tool.parser.parse_body_sections` on the seed file alone
  returns 9 unique names, and the distilled output saved in
  `.plan-tool/checkpoints/<slug>/create-distill-seed.json` has 8 unique section
  names. Wrapping `review_concept_scope` to print what it receives showed 13
  concepts: overview, problem statement, architecture, out of scope, risks,
  testing, acceptance criteria, deferred, then out of scope, risks, testing,
  acceptance criteria, deferred a second time. Two nodes with the same title
  get the same ID, so the check at `concept_review.py:61` rejects the list.
  Crash logs are in `.plan-tool/crashes/<slug>/` (for example
  `20261018T032229Z.txt`).
- **Fix:** none applied. As of the 2026-10-18 report, the cause was not found:
  why `concept_source` (`seed_body` at that call) holds the five canonical
  sections twice. The report's inference was that the distilled body is joined
  with the original seed's own canonical sections when the seed has some of
  the standard headings but not all of them; **Checked** below records what
  the code at 1.3.1 does. Fix it where the duplicates are introduced. The
  unactionable message for a repeated heading is fixed separately: `create`
  now refuses with the heading named.
- **Checked 2026-11-13 at plan-tool 1.3.1 (the report is from 0.1.0):** not
  reproduced. A test seeded with the nine headings above (no Overview, no
  Problem statement), a stubbed distill returning the eight canonical
  sections, and `yes=True` wrote its plan without error. The model-written
  distill response from the original crash is not retained here, so this
  cannot exclude a response shape the stub does not produce. A one-step
  real-model throwaway run at 1.3.1 (a seed with Outcome, Scope contract,
  Deferred, Risks and References) also succeeded. `parse_body_sections` does
  return repeated headings unchanged, and a repeated heading did reach the
  crash on another route (since refused with a named heading). On the
  normalized route the distilled body comes from `_render_distilled_markdown`,
  which emits each canonical or recognized optional section once and never
  `References`; the only raw-seed text appended afterwards is the seed's own
  `## References` (`create.py`, the `local_references` block that sets
  `distilled_markdown` and then `seed_body`), so the five repeated sections in
  the original report do not come from that append. The report's cause stays
  unverified for 0.1.0. The new refusal's advice (rename or merge the repeated
  headings) does not apply if a distill response itself yields two sections
  with one name: the author's seed has no repeat, and a retry replays the
  cached distill checkpoint and fails the same way.
- **Workaround:** add non-empty `## Overview` and `## Problem statement`
  sections so the seed is direct-ready and skips the distill step. Not tried
  yet.
- **Approach:** direct, starting with a regression test that builds a seed with
  some but not all of the standard headings and calls create with `-y`.
  **Escalate to plan if:** the duplication comes from the distilled body being
  merged with the raw seed by design, and the right merge rule is a product
  decision.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Reopen condition: a crash on plan-tool 1.x with the retained
  `.plan-tool/checkpoints/<slug>/create-distill-seed.json` and the crash log,
  so the distilled body that repeats a title can be replayed.
- **Origin:** the discord-cfg repository (`rupe120/discord-config`), writing a
  seed for its milestone 3 plan, 2026-10-17. Not checked against the existing
  tests for `create`, so a test that pins the current joining behavior may
  exist.

### Create body-patch helpers can normalize existing plan body newlines

- **Files:** `plan_tool/create.py:_patch_plan_body_section`, `_insert_references_section`.
- **Evidence / symptom:** newline-preservation review 2 identifies `read_text`/`write_text` pairs that normalize an existing CRLF/CR body. These helpers are unchanged by the concept-sync/scope-out repair. No end-to-end create reproduction is claimed; investigate whether a reachable finalization path supplies non-LF text before selecting a fix.
- **Outcome / in scope:** establish a real reachable case and, if confirmed, preserve unowned body bytes through these existing patch helpers.
- **Out of scope:** concept-sync and scope-out, section ownership, seed synthesis, alias semantics, broad I/O consolidation or markdown redesign.
- **Verification:** reproduce through the create path; assert raw unowned bytes while intended body edits still apply, including fence and concurrency behavior already supported by each helper.
- **Stop / defer:** close without implementation if the reachable path cannot supply non-LF input; do not add a framework based only on a helper-level possibility.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
- **Origin:** newline-preservation Claude Code review 2, raw finding 2; static evidence only.

### The plan audit can emit a "no gap here" confirmation as a medium finding, and it blocks convergence

- **Files:** `plan_tool/prompts/plan-audit.md` (the output contract at
  `:321-324`, where an empty axis is written `_(none)_`),
  `plan_tool/convergence.py:is_blocking_finding` (a medium
  `plan-correctness` finding blocks unless its domain is `docs`).
- **Symptom:** a single-pass bare audit of a one-step throwaway plan
  (2026-11-13) returned `plan-plan-correctness-50f04139`: severity `medium`,
  axis `correctness`, whose body ends "No gap here; this is a confirmation
  only." It carried no `### Fix`, appeared in `conceptual_bar_blocking_ids`,
  and set `has_blocking_findings: true`, so a clean audit read as blocked.
  Command: `plan-tool --model claude-sonnet-5-5 completeness-audit greeter
  --audit-passes 1 --json` at plan-tool 1.3.1, bare stage, a one-step plan.
  The finding's title opened "Step 1 (`Add greet_all(names)…`) says `greet`
  'stays byte-for-byte unchanged'" and its body went on to say the code at
  HEAD matched. n=1; the run's log is a local scratch file (`.tmp/` is
  gitignored) and is not part of this record.
- **Fix:** tighten the prompt so a confirmation is never written as a finding
  bullet (the empty-axis `_(none)_` marker is the only way to say "nothing
  found"). Deliberately not done: a deterministic matcher over finding prose
  for phrases like "no gap" — a proxy that measures vocabulary, which
  `CLAUDE.md` § "Validating a semantic property you cannot observe" rule 5
  says to kill, not tune; § "Withdrawn: the per-`change_type` test-ordering
  contract" is the measured instance.
- **Approach:** `direct` — a prompt edit plus a regression that pins the
  contract text; confirm the second sample reproduces before editing.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Reopen condition: a second independent audit returns a confirmation-only
  finding. One sample cannot separate a prompt gap from reviewer variation.
- **Origin:** 2026-11-13, a throwaway-repo run made to check the `source_seed`
  entry above.

### `detail --split --commit` leaves an out-of-tree downstream detail file's rename uncommitted

- **Files:** `plan_tool/detail.py:_migrate_downstream_details_after_split` (the
  rename at the `old_path.rename(new_path)` line) and
  `plan_tool/cli/commit_footprint.py:plan_commit_footprint`.
- **Symptom:** a downstream step whose `steps[].detail` names a file outside
  `plan-details/<slug>/` is renamed in place when a split renumbers it. The
  footprint, rebuilt from the post-split plan, lists only the new pointer, so
  the old path's deletion stays in the tree and the next `--commit` is refused
  by its clean-tree gate. The same shape holds in `merge_steps`, which has no
  `--commit`.
- **Refuted 2026-11-15 (part of the original entry):** `detail --force --commit`
  is not affected. `detail` authors at `derive_detail_path`, always
  `<plan dir>/plan-details/<slug>/NN-*.md`, and `_archive_existing_detail` at
  the write site archives that in-tree file, never an out-of-tree pointer.
- **Evidence gate:** none of the 1,033 `detail:` pointers across the 295 plans
  in this repo (live and archived) sits outside `plan-details/`, and
  `PLAN_FORMAT.md` shows only the in-tree form. A fix needs `split` to report
  both sides of each rename, or the format to restrict pointers to
  `plan-details/`; either is larger than the gap warrants until a plan declares
  an out-of-tree pointer.
- **Fix:** have `_migrate_downstream_details_after_split` return the renamed
  paths (both sides) to the `--commit` footprint, or reject out-of-tree
  pointers at `validate`. Deliberately not done: adding each pointer's parent
  directory, which another plan may share.
- **Approach:** `direct`.
- **Verification:** with an out-of-tree downstream pointer, `detail --split
  --commit` ends on a clean tree and the commit holds the old path's deletion.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  **Unpark when:** a real plan declares a `steps[].detail` pointer outside
  `plan-details/`, or `validate` is asked to allow one.
- **Origin:** 2026-11-15, round 4 of the `/code-review` of
  `commit-scoped-to-verb-footprint`; narrowed the same day by the drain.

### `install-skill`'s Phase 1 destination classification is not re-verified before Phase 2 writes (TOCTOU)

- **Files:** `plan_tool/cli/skill_cmd.py:cmd_install_skill`, `_classify_dest`.
- **Symptom:** Phase 1 classifies every destination once (`missing` /
  `already` / `mode-switch` / `collision`); Phase 2 acts on that snapshot
  without re-checking. Two concurrent `install-skill` invocations (or a
  manual `touch`/other process) targeting the same destination between the
  two phases: both see a path as `missing`; one succeeds, the other then
  either crashes (`os.symlink` raises `FileExistsError`) or silently
  overwrites the first process's write (`shutil.copyfile`). The Phase 1
  guarantee ("a collision blocks the whole set before any write") only
  covers collisions that exist *before* Phase 1 runs, not ones created in
  the window between classification and write.
- **Fix:** none applied. A safe fix needs either a lock file scoped to
  `dest_dir` or an atomic create-exclusive write path (`O_EXCL`), and either
  adds real complexity for a race that requires two concurrent
  `install-skill` runs against the identical destination — implausible for
  this CLI's normal single-operator use. Accepted as a low-priority risk
  rather than fixed now; re-open if a concurrent-install use case (e.g. a
  provisioning script running `install-skill` from multiple processes)
  actually surfaces it.
- **Approach:** direct, if ever revisited.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  **Reopen condition:** a concurrent-install use case surfaces (above). Triaged 2026-11-30: `skill_cmd.py:_classify_dest` is still a single Phase 1 snapshot with no lock or exclusive create.
- **Origin:** 2026-09-17, `/code-review high` on the
  `skill-router-and-shared-reference` plan (install-skill's two-phase
  install set, added by that plan's step 2).

### A candidate add-row's prose amendment enforces only the fixed hard byte ceiling, not a project's configured lower limit

- **Files:** `plan_tool/roadmap_candidate.py:_parse_add_row_prose_amendment`
  (imports `HARD_MAX_PROSE_AMENDMENT_BYTES` from `project_config.py`
  directly); compare `plan_tool/roadmap_revision.py:_bind_add_prose` /
  `_validate_prose_bytes`, which check the project-configurable
  `StageFeedbackLimits.max_prose_amendment_bytes` (itself bounded below the
  same hard ceiling via `STAGE_MAX_PROSE_AMENDMENT_BYTES`).
- **Symptom:** the stage-revision path (human-reviewed row prose edits) and
  the candidate-delta path (model-proposed row-owned prose on add-row, added
  by `roadmap-candidate-row-prose-amendments`) both bound the identical kind
  of fragment, but only the former respects a project's configured stricter
  limit. A project that lowers `max_prose_amendment_bytes` below the 4KB hard
  ceiling gets that cap silently ignored on an LLM-authored add-row fragment.
  Separately, `_parse_add_row_prose_amendment` hand-rolls the same nonblank
  check `roadmap_revision.py:_require_nonblank` already provides, as an
  independent implementation with a different exception type
  (`CandidateDeltaError` vs `RevisionContractError`).
- **Fix:** none applied. `parse_candidate_delta` and everything under it is a
  pure, stateless parser (`response_text: str -> CandidateDelta`) with no
  `limits`/project-config concept anywhere in `roadmap_candidate.py`, unlike
  `roadmap_revision.py`'s threaded `StageRevisionContext`. Threading one
  through means a signature change across all 6 `parse_candidate_delta` call
  sites, including the pydantic `mode="before"` field validator
  (`CandidateProposalEvidence._requires_normalized_operations` in
  `roadmap_candidate_run.py`) that reparses stored evidence on every load —
  that call site has no natural place to source a live project-config object
  from. Reusing `_require_nonblank` directly isn't a small fix either: it's
  private to `roadmap_revision.py` and raises the wrong exception type for
  this caller's contract. Whether the candidate-delta path should even share
  the stage-revision path's configurability (the two are architecturally
  different — model-proposed batch delta vs. human-reviewed single edit) is
  an open design question, not obviously smaller than the schema-version gap
  documented above ("A stored candidate with an unreviewed add-row fails to
  reload...").
- **Approach:** `plan-tool` — open design choice (share `limits`
  configurability across the two prose-amendment paths, or keep them
  deliberately separate) against a parser used identically by two different
  call contexts.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
  Triaged 2026-11-30: `roadmap_candidate.py` still imports `HARD_MAX_PROSE_AMENDMENT_BYTES` directly (line 85, used at 645), so the claim holds. Decision first: share the configurable limit across both prose paths, or keep them deliberately separate.
- **Origin:** 2026-09-28, `/code-review high` on
  `run/roadmap-candidate-row-prose-amendments` (commit range through
  `efb78f0a`).

### `_invoker_stats` isolates only the bare `shell_invoker`, so a wrapped invoker under `--jobs N` reads the shared `_last_stats`

- **Files:** `plan_tool/launcher.py:_invoker_stats`.
- **Symptom:** `_invoker_stats` returns per-call stats only when the invoker is the bare `shell_invoker`. A wrapper of it under `--jobs N` still reads the shared `_last_stats`, so concurrent workers can read each other's tokens. Not yet traced to a concrete caller that wraps the invoker.
- **Fix:** thread-local stats for wrappers. Confirm a wrapping caller exists first.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
- **Origin:** split 2026-11-16 from "Run-log call pairing has open gaps"; the other two symptoms are retired in `docs/history/backlog-decisions.md`.

### `run --commit` can still commit a file another process writes during the backend call

- **Files:** `plan_tool/cli/run_cmd.py:_step_footprint` (builds the footprint
  from `after - baseline`); `plan_tool/git_state.py` (the path-name git delta).
- **Symptom:** `run` records the backend's writes only as a git delta of path
  names, so it cannot tell a backend edit from a concurrent write made during
  the same call. A concurrent write to a path that was clean at the baseline
  appears in the delta and lands in the step's commit. A path already dirty at
  the baseline is not part of this residual: it is excluded from the commit and
  `run` names it in a warning at run time.
- **Other unconverted surfaces:** none. `detail`, `completeness-audit`,
  `manifest sweep` and `run` all commit a footprint. A concurrent edit to a file
  the verb itself wrote is out of scope and is committed with the verb's change.
- **Fix:** a record of the paths the backend itself wrote would close it.
  Deliberately not specified here; it needs new footprint bookkeeping, which the
  scope fence of `commit-scoped-to-verb-footprint` excludes.
- **Approach:** `plan-tool` — the record's shape is a design decision.
- **Verification:** a path written by another process during the backend call is
  not in the step's commit.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** deferred from `commit-scoped-to-verb-footprint`, 2026-11-14 (from
  BACKLOG #209). Lands before any widening of `--commit` to more verbs
  (BACKLOG #89).

### `gate-status` reports a converged audit as stale in any other copy of the repository, because the saved audit records each detail file's absolute path

- **Files:** `plan_tool/fingerprint.py:audit_input_detail_revision` (writes `"path": detail.selected_path`);
  `plan_tool/review_persistence.py` (the saved-result view compares `current.revision == audit_revision`);
  `plan_tool/completeness_report.py` (the same comparison for report reuse).
- **Symptom:** a saved audit stops counting as current in a teammate's clone, a second clone, a moved folder or,
  by the same mechanism, a worktree or CI, although no plan or detail file differs. `gate-status` shows
  `view_revision_status: stale` and `converged: false`. The saved reports are committed, so they also publish the
  local folder layout of whoever ran the audit.
- **Cause:** each detail entry in the audit revision holds an absolute path. That path is part of
  `detail_bundle_digest` and of the audit input fingerprint, and the whole revision is compared for equality.
  `audit_input_detail_fingerprint`, in the same module, already makes these paths repository-relative.
- **Reproduction (2026-12-04, `main` at `ac3e04fdb`):** record a detail-stage result against a plan's current audit
  revision, run `gate-status`, copy the whole folder elsewhere and run it again. The first run reports `current` and
  `converged: true`; the copy, with no differing file, reports `stale` and `converged: false`. Capturing one commit
  in two folders gives equal plan and detail content digests and different `detail_bundle_digest` and fingerprint.
  The saved result in this reproduction was written from an existing report, not by a model run.
- **Fix:** record repository-relative paths in the audit revision. Existing reports hold absolute paths and digests
  computed over them, so decide whether they read as stale once or whether the comparison also accepts the old form by
  relativizing on load. Add a test that captures one fixture in two directories and expects equal revisions.
- **Approach:** `plan-tool` — a persisted-contract change with a compatibility choice.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Not checked:** which commands besides `gate-status` and report reuse act on a stale result; worktree and CI runs
  directly; Jira for an existing ticket.
- **Origin:** 2026-12-04, found while checking why committed audit reports contain local paths.

### `plan-tool convergence` reports `converging` for any series of three or more runs

- **Files:** `plan_tool/convergence_diagnosis.py` (`_series_verdict`),
  `tests/test_convergence_diagnosis.py`.
- **Symptom:** a series with at least `WINDOW_SIZE` saved runs reads
  `converging` whatever its findings did, so a flat or growing series gets the
  same verdict as a shrinking one. Checked in code 2026-12-04. A recurring
  structural finding adds an advisory and leaves the verdict unchanged.
- **Fix:** decide what the verdict asserts for a full window, then derive it from
  the findings or rename it to say only that there is enough history.
- **Approach:** decision first.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** architect
- **Origin:** 2026-12-04, drafting the audit outlook seed, which leaves this
  verdict out of scope.

### Iterative completeness audit can halt while summarizing a deferred concept link

- **Files:** `plan_tool/cli/completeness_phases.py` (deferred summary),
  `plan_tool/completeness_report.py:deferred_kind`.
- **Symptom:** when a deferred `concept-coverage` finding reaches the
  summary, `deferred_kind` returns `concept-link`, which the tally omits.
  The command raises `KeyError` after writing its checkpoint. Reproduced
  with an injected concept-link finding while checking Part 02.
- **Fix:** handle the concept-link category in that summary. Verify that a
  deferred concept-link finding reaches normal finalization.
- **Approach:** direct.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced

### Create replacement and source archives cross the publication lock boundary

- **Symptom:** collision replacement and source-chain archival can move plans
  in checkouts other than the one create holds. Partial detail copying or
  deletion also needs recovery that preserves the complete copy and reports
  what remains.
- **Scope for follow-up:** determine archive target ownership, replacement
  authorization, manifest cleanup, and operator-visible recovery. Include
  source classification changes and symlinked plan entries.
- **Part 03 dependency:** replacement creation remains outside stop-request
  participation until ownership is established. Check whether these writers
  can invalidate ownership claimed by new-plan creation.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Evidence:** create publication lock report
  `20261205-190747-completeness.md` in the plan details.

### Normalized create cleanup can change an existing plan outside publication locking

- **Files:** `plan_tool/cli/authoring.py:_archive_normalized_artifact` and
  `plan_tool/create.py:file_backed_route_lifecycle`.
- **Symptom:** the normalized file-backed route can archive an existing plan
  occupying the normalized artifact path. Live or dangling symlinks also
  need a defined cleanup outcome.
- **Scope for follow-up:** determine when the prepared route can touch the
  normalized path, what authorizes displacing an occupant, and when cleanup
  must preserve it and report a skip. Leave direct create unaffected.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
- **Evidence:** the create publication lock
  `20261205-180828-completeness.md` report in its plan details.

### Branch switches and cross-checkout writes can bypass a plan's mutation marker

- **Symptom:** a command can change a different checkout from the one it
  locked. A switch can retarget the selected plan, an archive move can
  displace a checkout's marker, and atomic replacement of a manifest
  symlink changes its directory entry in a different checkout from the
  referent. Separate plans can also share a lessons destination.
- **Scope for follow-up:** verify branch transitions and file targets outside the
  selected plan's checkout. Check archive endpoints and nested checkouts, external artifact
  and export destinations, symlink-aware plan archival and recovery,
  shared manifests and lessons, and the owners of
  evidence used for archive decisions. Preserve current destination and
  discovery behavior where the existing marker can protect those writes.
- **Part 03 dependency:** resolve iterative create publication ownership
  before claiming graceful-stop exclusion for that route. Confirm any
  additional deferred writers that can invalidate participating commands'
  ownership before resuming Part 03.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Evidence:** shared writer-lock audit on 2026-12-04, including
  `docs/implementation-plans/plan-details/shared-plan-writer-lock/reports/20261204-210009-completeness.md`.

### Create recovery does not verify what it cleaned up

- **Symptom:** create's no-plan recovery (`_rollback_branch_collision`) clears a branch binding by slug without
  checking that it still holds this run's value, and an interrupt between the
  exclusive open and the ownership record leaves an unreported empty stub and
  rolls back the binding. Both are from audit reading; neither is reproduced.
- **Scope for follow-up:** reproduce each before designing a change.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.

### Create's collision scan and artifact classification treat unreadable entries as absent

- **Symptom:** `find_collisions` (`is_dir`, `is_file`) and
  `_classify_created_artifact` (`is_file`), and `_controlling_git_repo` (`.git`
  `exists`, on the publication guard's critical path) use path predicates that return
  `False` on an `OSError` under Python 3.14. A same-slug entry that cannot be
  inspected reads as no collision, and a claimed plan that cannot be inspected
  reads as no artifact, so recovery can clear its binding. Neither predicate
  changed in the create-publication-lock branch; every caller shares them.
- **Scope for follow-up:** decide per caller whether an inspection error refuses
  or is tolerated, then use a probe that distinguishes missing from unreadable.
  Reproduce an unreadable entry first.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
- **Evidence:** `run-reconcile` report `20261206-151533` in the create
  publication lock plan details.

### Graceful stop: reported edge cases that were not reproduced

- **Symptom:** three `reconcile-code` findings were set aside, none reproduced.
  (1) A stop after a published split leaves persisted include-regeneration
  concept links in pre-split numbering until a body is written
  (`DetailBatchStop.record_split`, `_persist_final_detail_concepts`).
  (2) Eligibility of `.plan-tool/stop` is recomputed on each Git read and save,
  so an operator who unstages a path mid-run changes it after startup
  disabled stop support. (3) `_commit_footprint` stages an eligible request
  and unstages it before the commit, so the index holds it briefly under the
  checkout's mutation lock; excluding it by pathspec magic conflicts with the
  literal-pathspec protection and makes `git add` reject the path as ignored.
  Round 5 of the review added two cosmetic cases: a `detail` stop that wrote
  nothing prints a "pending" audit the run would not have started, and
  `create` warns about a request skipped after a failed apply only on the
  loop-top route, not after the loop.
- **Scope for follow-up:** reproduce each before changing anything. (2) needs
  deliberate index surgery during a run; (3) has no reader of the index in the
  window.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
- **Evidence:** `run-reconcile` reports `20261207-031939` through
  `20261207-032637` in the graceful-stop plan details.

### Graceful-stop continuations drop the original run's apply-policy flags

- **Symptom:** the printed audit continuation carries only `--purity`,
  `--commit`, `--json` and `--fail-on-findings` (plus sampler settings), and the
  detail continuation carries only `--commit` and the recovery flag, so
  `--include-info`, `--no-triage`, `--max-iterations`, `--allow-drift`, the
  detail continuation's `--yes`, and the global `--backend` and `--model` (only
  a confirmed sampler checkpoint carries them) are lost. A resumed run can edit the plan under
  different rules than the one that stopped, and a headless caller can meet a
  confirmation the original run never showed. Found by code review of the
  graceful-stop branch, read from the builders in
  `completeness_cmd._audit_stop_command` and
  `authoring._detail_stop_continuations`; not run.
- **Scope for follow-up:** decide which flags a continuation must carry, apply
  the same set in the audit, detail and create builders, and test each flag.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.

### Loop-ending hints print commands that can re-select or replace the plan

- **Symptom:** `create`'s `max_iterations`, `deadline_exceeded` and `no_progress`
  hints print `plan-tool create <slug>` (`create.py`, via `loop_resume_command`),
  which re-enters authoring, where `_decide_replace_collisions` can offer to
  archive the plan just published. `detail`'s hints build `plan-tool detail <slug>
  --step N` from the slug and step number alone, so a plan selected through a
  non-default `--repo-root`, `--manifest` or `--plans-dir` can resolve to another
  plan when the hint is copied. The saved completeness report's retry advice
  (`completeness_report.suggested_next_steps`) offers `--max-iterations N` without
  the stall override, so a raised cap can still hit the two-round stall. A
  deadline, time-budget or stop hint also drops the caller's own
  `--max-iterations`, which now means an uncapped retry where an omitted cap
  used to fall back to three rounds (`convergence.loop_resume_command`; fixing it
  there would also change the reconcile loop's hints). All are today's
  behavior. Found by completeness
  audit of the uncapped-loops plan, read from the code; not run.
- **Scope for follow-up:** decide whether these hints reuse the validated
  continuation builders the graceful-stop work added (an audit command for create,
  a selector-carrying detail command) or fall back to manual guidance, then apply
  one rule to every loop-ending hint.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.

### A walk step that could not apply a finding is recorded as a decline

- **Symptom:** `reconcile-plan-walk` records `Annotation(status="skip")` with an
  empty `halt_reason` both when an operator declines a finding and when a handler
  downgrades an apply that did not land (BLOCKED or NOT-APPLICABLE, an empty diff, a
  reverted parse-broken edit, a structural escalation, a missing or stale
  data-contract payload; `review_walk.py` `state.apply_skip`). `_is_decline_close`
  reads both as a deliberate decline. Since the audit trend carries a decline
  forward, such a finding reads closed in every later row and `recurring` cannot
  fire for it, though the audit still blocks on it. Found by code review of the
  recurring-findings branch, read from the code; not run.
- **Scope for follow-up:** decide how the walk records a downgraded apply (for
  example a non-empty `halt_reason` or a distinct status), check every reader of
  the field and `DATA_CONTRACT.md`, and test a downgraded apply against the trend.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.

### Branch-switch failure handling trusts Git's text and exit code

- **Symptom:** several places read a switch's outcome from something other than where
  HEAD ended up. `run --switch-branch` matches `already checked out` to print its
  `worktree remove` guidance, but Git 2.42 and later say `is already used by
  worktree at`, so the user gets the raw fatal; the same command returns 2 on a
  failing `post-checkout` hook although HEAD moved; and the create branch gate
  treats a non-zero switch to the default branch as "did not move", leaving the
  developer there. `git switch -c` in the create gate and in the `attach-branch`
  re-home has the same blind spot: a failing hook reports "not created" after the
  branch exists and HEAD moved, so the new branch is never named (a later create
  picks `-3`; a later attach never binds). Separately, a failed `attach-branch`
  re-home from a detached HEAD names no starting commit. Found by code review; not
  reproduced here.
- **Scope for follow-up:** confirm the Git message on the installed version, decide
  each outcome by `current_branch` (as `restore_branch` does), and record the
  starting commit where HEAD was detached.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.

### `split --dry-run` does not say which detail bodies it will archive

- **Symptom:** the preview lists the renumber and the new plan only; the real run
  also moves the split step's own body to `archive/`. Found by code review.
- **Scope for follow-up:** list the `_split_target_bodies` result in the preview.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.

### A failed merge write leaves downstream files renamed, and a shared body is taken over

- **Symptom:** two gaps found by code review, read from the code. (1)
  `_migrate_downstream_details_after_merge` renames downstream detail files before
  `write_plan`, and nothing undoes it when the write fails, so the unchanged plan
  points at a missing file (split journals these renames; `merge_bridge` also
  reports "nothing mutated"). (2) When another step names the merged step's
  canonical path, the file is left in place, but `merge --no-detail` followed by
  `detail` adopts it, and a normal merge archives it and writes the merged body
  there, so the other step reads the wrong body. Needs a hand-set shared pointer.
- **Scope for follow-up:** journal the merge renames as split does; refuse a merge
  whose survivor path another step names.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.

## RISK

### A `create --iterate` re-proposal that reuses a done or current step's id for a different step drops the executed step from the plan, and a reworded title resets a finished step

- **Severity:** RISK
- **Files:** `plan_tool/create.py:_preserve_on_disk_step_fields` and
  `_is_same_step` (the identity rule), and the merge in the iterate loop that
  reads `existing_by_id`; the step-removal guard beside it.
- **Symptom:** step ids are positional and the re-proposal runs from scratch, so
  identity is "same id and same title". Two cases follow. (1) A re-proposal that
  gives a `done` or `current` step's id to a different step replaces it: the
  executed step is no longer in the plan and the loop only warns, because two
  steps cannot share one id and the id-absent guard that keeps such steps does
  not apply. (2) A re-proposal that rewords a step's title (case, punctuation, a
  synonym) is read as a different step, so a finished step goes back to
  `pending` and a later `run` repeats it. Both need a plan whose steps have
  already run when `create --iterate` re-proposes them, which is rare.
- **Fix:** decide what identifies a step. The choices are a stable step id the
  re-proposal must keep, a refusal to merge when it would replace a `current` or
  `done` step, or the current title heuristic with its limits recorded.
  Deliberately not done: normalizing titles (a synonym cannot be normalized), or
  renumbering the executed step under a new id (its `depends_on` references
  would then point at different steps).
- **Approach:** `plan-tool` — a decision about a persisted identity, taken
  across `schema.py`, `create`, `run` and the manifest.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Origin:** 2026-11-14, review of the fix for the status carry-over bug (the
  former BUG_BACKLOG entry on `create --iterate` carrying `status` onto a
  different step).

### The test-authoring gate passes when the step's new tests could not run

- **Severity:** RISK
- **Files:** `plan_tool/launcher.py` (the test-authoring gate); owning symbol not yet located.
- **Symptom:** a step reports green while its own report says some of its new tests did not execute. Seen once with 16 tests skipped because the executor's sandbox had no browser. Not reproduced here.
- **Fix:** decide first whether "authored but not executed" is a gate failure or a visible warning on the step result. The gate's one checked claim stays "a test file was created or modified", so this must not become a judgment about test quality.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** an external consuming application's plan runs, 2026-10-13; carried here when its runbook was removed, 2026-11-05.

### `detail` and the legacy `scope-review` route accept a plan body whose headings collide, where `create` refuses it

- **Severity:** RISK
- **Files:** `plan_tool/detail.py:609` (`_candidate_buckets`' bootstrap, which calls only the empty-heading check and builds `{node.id: node.title}`); `plan_tool/cli/scope_review_cmd.py:156` (the legacy full-tree route calls `bootstrap_concepts` with neither check); `plan_tool/create.py:7871` (`_reject_repeated_concept_headings`, the refusal `create` runs).
- **Symptom:** a concept id hashes the section name, so two body sections whose headings are the same after case, spacing, trailing `:` or `.`, and Unicode normalization get one id. `create` refuses such a body and names the headings. `detail` builds its deferral buckets into a dict keyed by that id, so the second heading silently replaces the first; the legacy `scope-review` route has no guard before `bootstrap_concepts`, and its outcome with such a body has not been exercised. No recorded reason separates these routes from `create`.
- **Fix:** decide first whether `detail` and the legacy route refuse like `create` (share the check, per the existing `empty_concept_headings_message` pattern in `concept_bootstrap.py`) or keep their current behavior with a stated reason in `DETAIL_FORMAT.md` or `docs/ARCHITECTURE.md`; then pin either choice with a test on each route.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** review of the repeated-heading refusal in `create`; carried here when its temporary handoff was retired, 2026-11-13.

## MINOR

### Candidate consolidation: the lenient text-guard group and the inner "outside fenced spans" idiom (strict plan-body boundary shipped 2026-11-30)

- **Files:** `plan_tool/launcher.py`, `detail.py`, `review.py`, `renderer.py`,
  `scope_out.py`, `reprocess.py`, `create.py`, `annotate_render.py`,
  `jira.py`, `review_persistence.py`, `roadmap.py` (each with a private
  `_reject_unmatched_*_fence`-shaped function), plus three inline
  reimplementations in `cli/run_cmd.py` (x2) and `cli/authoring.py` and
  `cli/scope_review_cmd.py`.
- **Symptom:** a `/code-review` pass flagged that every one of these reads
  plan/source text, strips frontmatter (via either `scope_fence._strip_frontmatter`
  or `parser._split_frontmatter` — the two disagree on trailing whitespace,
  see the fixed `reprocess.py` case in `be28de96`), checks
  `_fenced_code_spans(...).unmatched_opening`, and raises a module-local
  error type with near-identical wording. This is a **resemblance
  observation, not verified evidence** — no AST-normalized comparison has
  been run, per this repo's CLAUDE.md consolidation-entry rule ("a
  consolidation entry must carry machine-verified evidence, never a
  resemblance"). A sibling duplication exists one level down too: the
  "exclude a regex match that falls inside a fenced span" filter idiom
  (`start <= match.start() < end for start, end in spans`) is independently
  hand-written at least five times (`parser.py:_is_outside_spans`,
  `detail.py:_h2_matches_outside_fences`, inline in `create.py`'s
  `_patch_plan_body_section`, inline in `jira.py`'s
  `_run_grade_detail_missing_sections`, inline in `reprocess.py`'s
  `_substitute_todo_sections` — the last one's own comment admits it's
  deliberately "mirroring" rather than sharing the logic). Any consolidation
  pass on the outer check should fold this inner one in too rather than
  treat them separately, since they're the same primitive at two call
  depths.
- **Confirmed, not just hypothesized:** round 4 of the same review
  reproduced the "naive merge onto the lenient variant would reopen that
  exact bug" risk directly — `launcher.py:run_step` (the highest-traffic
  guard site: `_reject_unmatched_plan_fence` via the lenient
  `scope_fence._strip_frontmatter`, immediately followed by
  `parse_plan(plan_path)` via the strict `parser._split_frontmatter` on the
  same `plan_path`, moments later in the same call) has the identical
  sequential-disagreement shape `reprocess.py` had — a closing `---` line
  with trailing whitespace passes the guard, then fails the strict reparse
  with a generic `ParseError` instead of the guard's own clear "unmatched
  opening code fence" message. `create.py`, `detail.py`, `scope_out.py`, and
  `cli/run_cmd.py` share the identical shape (each guards then reparses the
  same `plan_path` shortly after). Left unfixed for now rather than patched
  five more times, narrow-style: the outcome is a confusing error message,
  not silent corruption or a silent bypass (the file is still correctly
  rejected, just with the wrong diagnostic) — lower severity than every
  other finding this session fixed directly, and fixing it site-by-site
  would only add five more near-duplicates to the very set this entry is
  about consolidating. Fold the fix into whichever design closes this
  entry (a single correctly-strict shared implementation resolves both the
  duplication and this disagreement at once) rather than patching it ad hoc.
- **Fix:** not yet designed. Before proposing a merge: (1) run the same kind
  of AST-normalized identity check BACKLOG #79 required (normalizing
  docstrings, function/parameter names) to get an actual count of
  byte-for-byte-equivalent bodies, covering both the outer "reject unmatched
  fence" check and the inner "exclude matches inside fenced spans" filter;
  (2) for each pair the check groups, verify neither is doing something a
  shared helper would silently drop — in particular, a shared implementation
  must use the *strict* (`parser._split_frontmatter`-equivalent) frontmatter
  boundary, per the confirmed `launcher.py`/`create.py`/`detail.py`/
  `scope_out.py`/`cli/run_cmd.py` disagreement above, not the lenient one;
  (3) note any site that is deliberately scoped to a subset of modes/callers
  (e.g. `launcher.py`'s guard fires only for `mode in MUTATING_MODES`) as a
  do-not-merge look-alike, not an oversight to fix by merging.
- **Approach:** direct, if ever unparked.
- **Identity check (2026-11-30):** an AST pass over `plan_tool/` found 29 functions
  that reference `.unmatched_opening`; 11 are dedicated guards, and the other
  18 consume the scan for other purposes (section extraction, `parse_questions`,
  the `cli/` commands and similar) and are not guards. The 11 guards were
  normalized by erasing docstrings, function and parameter names, annotations,
  and the raised exception class and message. They fall into 7 shapes:
  - **Group A, 3 identical** (text argument, lenient `scope_fence._strip_frontmatter`):
    `annotate_render.reject_unmatched_annotation_fence`,
    `reprocess._reject_unmatched_fence`,
    `review_persistence._reject_unmatched_audit_fence`.
  - **Group B, 3 identical** (path argument, reads the file, lenient strip):
    `launcher._reject_unmatched_plan_fence`, `renderer._reject_unmatched_plan_fence`,
    `scope_out._reject_unmatched_plan_fence`.
  - **Do-not-merge look-alikes, each its own shape:** `detail._reject_unmatched_plan_fence`
    (swallows `OSError` and returns), `create.reject_unmatched_create_fence`
    (accepts a precomputed `fence_scan`), `jira._reject_unmatched_handoff_fence`
    (keyword-only, no frontmatter strip because the caller passes the body),
    `review._reject_unmatched_plan_fence` and `reprocess._reject_unmatched_plan_fence`
    (the *strict* `parser._split_frontmatter` boundary; the reprocess one also
    converts `ParseError`).
  - **The strict-versus-lenient disagreement reproduces:** for a plan whose closing
    `---` line has a trailing space, the lenient splitter yields a body and reports an
    unmatched fence, and the strict splitter raises `ParseError` ("no closing
    fence"). Group A and Group B are lenient, so each can pass its guard and then
    fail a strict reparse with the wrong message.
  - **Inner filter** (`any(start <= x.start() < end for ...)` over fenced spans): found
    in `parser._is_outside_spans` (a function, used twice), `detail._matches_outside_fences`,
    and inline in `reprocess.py` (~214), `jira.py` (~2093) and `create.py` (~8343).
    `create.py` (~8394) is the inverse (inside, not outside) and stays separate.
    These bodies were not AST-compared; the shape is a one-line idiom.
  - **Not compared:** the checks embedded inline in `cmd_run`, `_cmd_run_sweep`,
    `cmd_detail` and `cmd_scope_review`, which sit inside functions of 50 to 212 lines.
  - Correction to the Files list: `roadmap.py` has no dedicated guard, and the earlier
    "~12" count is 11.
- **Shipped 2026-11-30:** the strict-boundary half. `parser.plan_has_unmatched_opening_fence`
  (unclosed in either the strict or the lenient body) and `parser.reject_unmatched_plan_fence` replace the private plan guards in `launcher`,
  `renderer`, `scope_out` and `detail` (which keeps its `OSError` pass-through), the inline
  checks in `cli/run_cmd.py` (both) and `cli/authoring.py`, and the audit plan site in
  `review_persistence`. `review.py` and the `reprocess` plan-text guard were already strict
  and are unchanged (`review.py` raises `ParseError` on invalid frontmatter and `reprocess`
  converts it to `ReprocessError`, where the shared helper falls back to the lenient body;
  the two policies differ and are left as they are); `cli/scope_review_cmd.py` already split strictly.
  The lenient plan readers (`extract_plan_guardrails`, `reground.py`, `create.py`) still read
  the lenient body, which is why the guard refuses a plan unclosed in either body.
  Plan-level fence guards that still judge one split, left as they were (each was already
  one-split before this change): strict only in `review.py` (reconcile), `cli/scope_review_cmd.py`,
  `grounding.py`, `reprocess.py` and `create.py` (~8331); lenient only in `roadmap_gates.py`
  and `annotate_render.py`. A plan unclosed in only the other split passes those guards.
- **Remaining, deliberately not merged:** Group A (`annotate_render`, `reprocess._reject_unmatched_fence`,
  `review_persistence._reject_unmatched_audit_fence`) judges seed and annotation text that
  never passes the strict parser, so it stays lenient on purpose; a shared helper would take
  the exception type and the full message, which is the same two lines. The inner idiom
  stays a one-line expression at its five sites.
- **Route:** direct · **Readiness:** parked · **Tier:** experienced.
  **Unpark when:** a fourth caller of the lenient text guard appears, or one of the inner
  idiom's copies diverges and causes a defect.
- **Origin:** 2026-09-02/03, `/code-review high` rounds 2, 4, and 5 on the
  fence-guard-class fix (`be28de96` onward). Round 5 independently
  reconfirmed the same `launcher.py`/`detail.py`/`scope_out.py` disagreement
  shape with concrete line numbers, and put the inner "exclude fenced
  spans" duplication count at 6 sites (adding `scope_fence.py` itself and a
  structurally-equivalent copy in `parser.py` to the five already listed
  above) — consistent with, not a new finding beyond, what's recorded here.

### `renderer.py` hardcodes `mode == "run"` instead of referencing `launcher.MUTATING_MODES`

- **Files:** `plan_tool/renderer.py:render_prompt` (the unmatched-fence
  guard's mode check); `plan_tool/launcher.py:MUTATING_MODES`.
- **Symptom:** not currently a live bug — `MUTATING_MODES` contains only
  `"run"` today, so the two checks agree. But `renderer.py`'s guard
  hardcodes the string literal instead of referencing the frozenset the
  rest of the codebase treats as the single source of truth for which
  modes mutate (`launcher.py`'s own test-authoring gate, done-marking, and
  advancement all key off it). If a second mutating mode is ever added to
  `MUTATING_MODES`, `renderer.py`'s check silently fails to pick it up.
- **Fix:** have `renderer.py` import and check `mode in MUTATING_MODES`
  instead of `mode == "run"`. Blocked on a real cycle, not just tidiness:
  `launcher.py` already imports `DetailGradeError`/`render_prompt` from
  `renderer.py`, so `renderer.py` importing `MUTATING_MODES` back from
  `launcher.py` would be circular. Needs `MUTATING_MODES` moved to a leaf
  both modules can import (or an equivalent restructure) before this can
  land safely.
- **Approach:** direct, but gated on the import-cycle fix above — not a
  drop-in one-liner despite looking like one.
- **Route:** direct · **Readiness:** parked · **Tier:** experienced.
  **Unpark when:** a second mode is added to `launcher.MUTATING_MODES`, or `MUTATING_MODES` moves to a leaf module for another reason. Triaged 2026-11-30: `MUTATING_MODES` is still `frozenset({"run"})` and `launcher.py` still imports `render_prompt` from `renderer.py`, so the cycle and the agreement both hold.
- **Origin:** 2026-09-02, `/code-review high` round 4 on the fence-guard-class
  fix.

### `ruff check` reports an undefined name, `Plan`, in `tests/cli/test_completeness_cmd.py`, so the code check fails on that file even though its tests pass

- **Promoted:** IPPT-5 (2026-09-24)

### `_classify_dest`'s "collision" status discards the "is a directory" fact it already computed

- **Promoted:** IPPT-12 (2026-09-27)

### `docs/TRACKING.md` and `docs/explanations/lessons-learned.md` still describe a `--strict-intent` safety check that was deleted in May 2026, so they tell readers a safeguard exists that does not

- **Promoted:** IPPT-6 (2026-09-24)

### No fixed `producer_slug` prefix can structurally rule out a sidecar-directory collision with a `register`-adopted plan

- **Files:** `plan_tool/model_response_sidecar.py:store_model_response_sidecar`
  (the shared `.plan-tool/parse-failures/<producer_slug>/` directory
  convention); `plan_tool/roadmap.py:record_model_failure_receipt` (the
  `producer_slug=f"_roadmap/{slug}"` namespace root);
  `plan_tool/launcher.py:_record_step_failure_receipt` (the `_run/{slug}`
  namespace root, the same leading-underscore scheme, added 2026-10-13);
  `plan_tool/detail.py:
  _log_parse_failure` (`producer_slug=_plan_slug(plan_path)`);
  `plan_tool/roadmap_candidate_run.py` (`receipt_dir` built from
  `logger.slug` directly); `plan_tool/cli/manifest.py:cmd_register`;
  `plan_tool/locator.py:slug_from_filename`.
- **Symptom:** `detail.py`/`roadmap_candidate_run.py` write parse-failure
  sidecars flat at `.plan-tool/parse-failures/<plan-slug>/`, sharing that
  parent directory with `roadmap.py`'s `_roadmap/<roadmap-slug>/` receipts.
  `SLUG_RE` (`^[a-z0-9][a-z0-9-]*[a-z0-9]$`, `create.py:233`) is enforced
  only inside `create`'s own slug-minting path; `cmd_register` (the
  documented way to adopt an on-disk plan file `create` didn't mint) only
  requires `parse_plan()` to succeed, never validates the resulting slug.
  `slug_from_filename()` (`locator.py:669`) derives a plan's slug from its
  bare filename stem with no character restriction once the optional
  `<digit>-` prefix is stripped, so `cp some-plan.md _roadmap.md &&
  plan-tool register _roadmap.md` registers a plan whose slug is literally
  `_roadmap`, colliding with the namespace root chosen specifically to rule
  this out (round 2 of a `code-review-loop` pass
  chose `_roadmap` believing no valid slug could start with `_`, which is
  true for every `create`-minted slug but not for a `register`-adopted
  one). No fixed literal namespace-root string can close this: `register`'s
  slug space is bounded only by "valid filename, minus an optional numeric
  prefix," so any prefix chosen from that same space can always be defeated
  by a suitably-named registered file — this is the same shape as a
  positional/pattern-exclusion boundary rather than a structural one.
- **Fix:** either (a) validate a `register`-adopted plan's derived slug
  against `SLUG_RE` at registration time (closes the gap for every producer
  that assumes a plan slug is `SLUG_RE`-shaped, not just this one, but is a
  behavior change to `register` itself with its own compatibility
  questions for already-registered plans), or (b) stop sharing
  `.plan-tool/parse-failures/` between plan-slug-keyed producers and
  roadmap-family receipts — e.g. nest roadmap's model-failure sidecars
  under `.plan-tool/runs/<slug>/`, a directory already exclusively owned by
  run-log infrastructure and never written to by `detail.py`/`create.py`/
  `roadmap_candidate_run.py`'s parse-failure convention. Both require
  touching call sites or contracts outside the `roadmap-model-failure-
  receipts` plan's scope (detail.py's `.plan-tool/parse-failures/<plan-
  slug>/` path convention is explicitly pinned by that plan's own step 1).
- **Approach:** `plan-tool` — open design choice (which of (a)/(b), and
  whether the residual risk is worth either given it requires a
  deliberately-crafted `register`-adopted filename).
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
  Triaged 2026-11-30: `SLUG_RE` is still enforced only in `create.py` and `cmd_register` does not validate the derived slug, so a registered `_roadmap` plan can still share a namespace with the roadmap receipts. Decision first: (a) or (b) above, or accept the residual risk.
- **Origin:** 2026-09-22, `/code-review high` round 3 of the
  `code-review-loop` pass on the roadmap model-failure receipts, after rounds 1 and 2 each narrowed but did not
  close the same collision.

### Six code comments say the reconcile prompts ask for a `## Decision` block and put the triage tags in it, but no prompt does either

- **Promoted:** IPPT-8 (2026-09-25)

### A same-batch relation with a multi-typed target can misattribute its refusal reason when two added rows collide on one id

- **Severity:** MINOR
- **Files:** `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`.
- **Symptom:** `_RELATION_ENDPOINT_IDENTITIES[RelationKind.CONSTRAINT_ANCHOR]` now lists three acceptable
  `(artifact, row type)` pairs (`EntityRow`, `BusinessRuleRow`, `WorkflowRow`, all in `domain`). If a same-batch
  delta adds two different eligible row types sharing the same row id (e.g. an `EntityRow` and a `WorkflowRow`
  both named `"x"`), `identities` now has more than one entry where the pre-fix single-pair design could only ever
  produce one, so `exact_additions` can match both and `len(exact_additions) != 1` refuses the relation with
  `"relation-authority"`/`"unauthorized-addition"` instead of the more accurate `"duplicate-row-id"` that
  `check_duplicate_row_ids` would report — that gate runs after `_validate_relation_authority` in
  `materialize_candidate`'s existing ordering, unchanged by this fix. The malformed delta is refused either way; only
  the reported reason is wrong.
- **Fix:** not attempted here — the accurate fix means either reordering `check_duplicate_row_ids` ahead of relation
  authority (an ordering decision affecting every other refusal in between) or duplicating id-collision detection
  locally, and the current fail-safe (wrong label, correct refusal) doesn't warrant either yet.
- **Approach:** `plan-tool` — needs a decision on gate ordering, not a local patch.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
  Triaged 2026-11-30: `_same_batch_added_endpoint_identity` and `_validate_relation_authority` are still ahead of the duplicate-id gate in `materialize_candidate`'s ordering, so the wrong reason label can still appear. The refusal itself is correct.
- **Origin:** 2026-09-28, `/code-review high` round 2 on the `roadmap-candidate-same-batch-relations` post-run
  review, surfaced by the `CONSTRAINT_ANCHOR` multi-type fix itself.

### `review.fenced_spans` reads inline triple-backtick code as an unclosed fence

- **Severity:** MINOR
- **Files:** `plan_tool/review.py:492` (`fenced_spans`, `_FENCE_MARKER_RE`).
- **Symptom:** a line that starts with three backticks and closes them on the same line (an inline code span written ``` ```inline``` ```) matches the fence-opening pattern, so the scanner treats the rest of the text as fenced. Reproduced 2026-11-13: `fenced_spans("para\n```inline``` wrapped text\nmore\n## Heading\n")` returns `[(5, 47)]`, covering the later `## Heading`. Callers that exclude fenced spans (the audit sub-block splitter `_split_audit_restated_and_fix`, `indent_bullet_body`) then ignore real headings after such a line.
- **Fix:** decide whether an opening marker line that carries its own closing run, or any info string containing backticks, opens a fence (CommonMark does not open a backtick fence when the info string contains a backtick); change `fenced_spans` once, since it is the repo's single fence scanner, and pin the case with a test.
- **Out of scope:** a second fence recognizer; changing tilde or length-matching behavior.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Settled so far:** `tests/test_review.py::TestCitationInlineFenceContract` pins the current treatment on purpose (added with IPPT-17, 2026-11-03): citation safety reads a leading triple-backtick inline span as an opener, so the protected `### Fix` after it is never mistaken for the finding's own sub-block. A CommonMark-style fix (a backtick fence's info string holds no backtick) passes the new cases and fails that test; tried 2026-12-01 and reverted. Decide which failure is cheaper (a hidden heading after a rare inline span, or an unprotected citation boundary) before changing `fenced_spans`; if the rule changes, rewrite that test as the new contract.
- **Origin:** left as separate work when BACKLOG #308 (the fence-scanner relocation) shipped; carried here when its temporary handoff was retired, 2026-11-13.

### A failed failure-receipt write can replace a `run` step's real result

- **Files:** `plan_tool/launcher.py` (`run_step`'s `_record_step_failure_receipt`
  calls in `run` mode), `tests/test_launcher.py`.
- **Symptom:** when writing a `model_failure_receipt` to the run log raises
  `OSError`, the error propagates out of `run_step`. The operator sees a log
  write error instead of the step's failure and its way forward. Checked in code
  2026-12-03; not observed in a real run. Step-scoped reconcile calls catch the
  error and warn.
- **Fix:** catch `OSError` from the receipt write in `run` mode and warn, as the
  reconcile calls do. The receipt builder's `ValueError`s still propagate.
- **Approach:** direct.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced
- **Origin:** 2026-12-03, drafting the step-scoped reconcile receipt seed, whose
  scope fence kept `run`-mode behavior unchanged.

### A terminal collision prompt breaks JSON stdout during a completeness audit

- **Files:** `plan_tool/cli/completeness_phases.py` (`handle_drift_collision` caller),
  `plan_tool/change_collision.py` (`prompt_user_to_merge`).
- **Symptom:** if an apply collision produces merge sidecars during
  `completeness-audit --iterate --json` with terminal input and without `-y`,
  the merge prompt writes to stdout ahead of the JSON payload. A focused
  reproduction calls the prompt with a sidecar and terminal input and captures
  its stdout. The path exists before iteration part 01. Closed stdin and
  `-y` use the existing headless path.
- **Fix:** keep stdout reserved for the payload on this route. Verify the
  collision case with terminal input and preserve its headless halt behavior.
- **Approach:** direct if the prompt remains. Check whether the no-prompt
  contract in iteration part 04 removes the route before taking a separate fix.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced

## ROADMAP

Owner-tracked. The `roadmap` verb is experimental work the
project owner develops on their own schedule. The lead does not promote these
entries to Jira, and the team's drain order (BUG, then RISK, then MINOR) does
not include them.

- **What belongs here:** an entry that
  [`docs/TRACKING.md`](docs/TRACKING.md#roadmap-boundary) calls roadmap-owned.
  The definition and its case table live there, so it has one authority.
- **Deliberately not moved:** an entry that touches roadmap code *and* shared
  code stays in its severity section, because a defect in shared code is team
  work. Request the owner's review explicitly for its roadmap part.
- **Severity:** each entry here carries its own **Severity** line, because the
  section no longer states it.

### Incomplete immutable lifecycle journals can permanently block a resumed proposal, review, or promotion

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_revision_publish.py:recover_roadmap_publication`,
  `plan_tool/roadmap_version_promotion.py`, `plan_tool/roadmap_candidate_run.py`,
  `plan_tool/roadmap_candidate_review.py`,
  `plan_tool/roadmap_decision_settlement_enrolled.py`, and their focused
  lifecycle/recovery tests.
- **Symptom:** a review-seal promotion interrupted before its selector changes,
  and candidate proposal, candidate review record, or answer-bound replacement
  publications interrupted after an accepted head exists, leave a
  `PendingGeneration` that the enrolled recovery path cannot safely recognize.
  The enrolled decision-settlement writer's own `"decision-settlement"`
  `PendingGeneration` kind is another instance of the same shape: interrupted
  before its selector swap, it is refused as `journal-unrecoverable` and left
  in place, with no in-tool repair, exactly like the promotion and candidate
  shapes above. Candidate writers do not invoke recovery before retrying. The
  resulting journal blocks every later lifecycle write for that slug. An
  enrolled roadmap carrying one of these journal shapes has no in-tool path
  back to a retryable lifecycle state; this is an availability failure, not
  merely a declined recovery.
- **Fix:** define and validate each exact writer-produced promotion and
  candidate generation shape, including the promotion's seal and candidate
  bindings, then let the relevant lifecycle entry recover only a wholly old,
  wholly new, or recorded mixed state. Leave an unknown, forged, or unrecorded
  member state untouched and refused.
- **Approach:** `plan-tool` — this is a multi-module persistence contract with
  several immutable record shapes. It must not become a general journal
  ownership framework, repair command, or legacy-writer migration.
- **Route:** plan · **Readiness:** ready · **Tier:** architect.
- **Origin:** 2026-09-01 code-review findings 2 and 4 for
  `roadmap-immutable-candidate-versions`; the same review found the narrow
  root and feedback-reopen recovery defects that were fixed in the current
  review batch.
- **Status:** deferred pending final sign-off on #328. Arc assignment remains
  intentionally unassigned because another branch is updating backlog-arc
  documentation structure; assign it only after that sign-off.

### An enrolled roadmap's candidate promotion never re-checks a settled decision against its predecessor

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_impact_snapshot.py:_evaluate_full_roadmap_gates`,
  `plan_tool/roadmap_gates.py:check_settled_decisions`, and their focused
  gate/impact-snapshot tests.
- **Symptom:** `_evaluate_full_roadmap_gates` — the shared evaluator
  `check_complete_roadmap_gates` runs, which backs `promote_review_seal`'s
  `_recheck_stored_candidate` on every enrolled candidate promotion —
  unconditionally builds each stage's `ArtifactEnvelope` with
  `predecessor=None`. `check_settled_decisions` returns immediately whenever
  `predecessor is None`, so it is a permanent no-op on this path: nothing
  stops an ordinary candidate proposal and promotion from changing a
  Roadmap-derived `settled` decision's `id`, `status`, `chosen_option`, or
  `anchor` back once it is live on an enrolled roadmap. The parallel
  inherited-decision check (`check_inherited_decisions`) is unaffected — it
  keys off `envelope.carried_decisions`, a separate argument the caller does
  populate, not `predecessor` — so this gap is specific to Roadmap-derived
  settled decisions on the enrolled lineage. It is already live, not
  dormant: the domain stage prompt already instructs the model to author a
  decision directly as `settled` during ordinary authoring ("Use `settled`
  otherwise"), `roadmap_candidate.py` already accepts a `status` change in
  an ordinary candidate delta with no gating, and an un-enrolled revision
  can already newly settle a decision — every one of those settled rows is
  equally unprotected once the roadmap is enrolled. No operator-confirmed
  route to `settled` has existed until now, but the gap in
  `check_settled_decisions` itself predates and does not depend on one.
- **Fix:** give the enrolled candidate-validity check a real predecessor —
  built from the currently accepted version's own artifacts — for the stage
  gate set that runs `check_settled_decisions`, without changing the
  no-fallback, no-substitution contract `check_complete_roadmap_gates`'s
  docstring already commits to. Verify no other predecessor-keyed gate
  changes behavior for an ordinary (non-settlement) candidate promotion once
  a real predecessor is threaded through.
- **Approach:** `plan-tool` — this changes the shared full-roadmap gate
  evaluator every candidate promotion runs through; needs its own audited
  plan rather than a bundled fix inside an unrelated feature.
- **Route:** plan · **Readiness:** ready · **Tier:** architect.
- **Origin:** 2026-09-18, found by the bare-plan completeness audit round 3
  for `roadmap-decision-settlement` (BUG_BACKLOG "Approved roadmap
  decisions cannot transition from `pending` to `settled`") while designing
  that plan's enrolled-lineage settlement route; round 5 corrected the
  initial "dormant until this plan ships" framing — the gap is already
  live against existing settled-decision producers (ordinary stage
  authoring, ordinary revision, and an ordinary candidate delta), not one
  this plan's route is first to reach. That plan documents this as a
  known, pre-existing limit rather than absorbing the fix.

### Reverting a settled decision to `pending` by hand fails source admission, same as the forward hand-edit

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_gates.py` (the `check_settled_decisions`
  violation messages), and any test covering operator-facing un-settle
  guidance. `RUNBOOK.md` is already corrected (it says never to edit a
  decision's `status` by hand and points at `--settle-decision`).
- **Symptom:** `check_settled_decisions`'s violation messages say "the
  reviewer has to set decision … to status 'pending' … first", describing a
  direct hand-edit of the artifact's `status` field. Exactly like the
  forward direction (`docs/how-to/roadmap.md` §5's "edit `status` to
  `settled`", closed by `roadmap-decision-settlement`), that edit changes a
  field `canonical_projection` includes, so the stage no longer matches its
  recorded `.roadmap-baselines` entry and re-entry refuses it
  ("source changed outside reviewer feedback"). The
  documented instruction leads to a stage every route already refuses.
- **Fix:** correct the messages to describe the actual working recovery
  (revert the edit, matching pre-edit bytes, so the stage matches its
  baseline again, then use whatever confirmed route applies) or add a
  narrow, confirmed un-settle route — the reverse of
  `roadmap-decision-settlement`'s new action — and point both messages at
  it once it exists.
- **Approach:** direct for the documentation correction; `plan-tool` if a
  confirmed un-settle route is built, since it is a new narrow lifecycle
  action with its own refusal surface, not a doc fix.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Escalate to plan if:** a confirmed un-settle route is built (a new lifecycle action with its own refusal surface).
- **Origin:** 2026-09-18, `roadmap-decision-settlement` bare-plan audit
  round 6, finding `unsettle-hand-edit-instructions`. That plan defers
  building an un-settle route (BACKLOG-worthy on its own, not filed here
  since no one has asked for it yet) and does not correct these two
  messages, since neither describes the forward settlement action it adds.

### Enrolled decision settlement folds a corrupt sibling artifact member into an ordinary write-failed refusal

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_decision_settlement_enrolled.py`,
  `plan_tool/roadmap_decision_settlement_run.py`, `plan_tool/roadmap_versions.py`
  (`load_accepted_head`, `_read_member_bytes`).
- **Symptom:** both settlement runners deliberately let
  `DecisionSettlementSourceCorruptError` (an unparsable *selected* accepted
  version member) propagate to the top-level unexpected-error handler
  instead of becoming an ordinary refusal, but `RoadmapVersionError` itself
  stays in the ordinary catch-all — correctly, for its one pinned use (a
  malformed accepted-head *selector* file must stay `write-failed`, per
  `test_invalid_accepted_head_is_write_failed_before_recovery`). The same
  exception type is also what `roadmap_versions.py:_read_member_bytes`
  raises when a *sibling* stored artifact member (any of the three not
  being settled) fails its digest verification or isn't valid UTF-8 —
  genuine store corruption, exactly the class the propagate-don't-swallow
  treatment exists for. Both cases share one exception type with nothing
  structural distinguishing them short of parsing the message string, so
  the corrupted-sibling-member case is currently indistinguishable from the
  malformed-selector case and silently becomes a generic `write-failed`
  too.
- **Fix:** give `load_accepted_head`'s own raise sites (dangling selector
  symlink, malformed/non-canonical selector JSON, slug mismatch) a distinct
  `RoadmapVersionError` subclass, purely additive so every existing bare
  `except RoadmapVersionError` elsewhere in the codebase is unaffected; have
  both settlement runners' propagate-carve-out catch the base
  `RoadmapVersionError` while excluding (or specifically catching-and-
  refusing) only the new selector-specific subclass.
- **Approach:** `plan-tool` — the new subclass lives in `roadmap_versions.py`,
  a foundational module several other features depend on; even though the
  change is additive, it needs its own audited plan rather than a bundled
  fix inside an unrelated feature's code-review pass.
- **Route:** plan · **Readiness:** ready · **Tier:** experienced.
- **Origin:** 2026-09-18, `roadmap-decision-settlement` post-run
  `/code-review` round 4 (re-confirmed round 7). No live trigger without
  actual on-disk corruption of a stored version member; deferred rather
  than fixed in the same pass given the shared-module blast radius.

### Decision settlement's post-receipt-commit recheck can crash without reporting the already-committed receipt id

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_decision_settlement_run.py`,
  `plan_tool/roadmap_decision_settlement_enrolled.py`.
- **Symptom:** after the settlement receipt is durably committed, both
  runners rebuild the candidate a second time (`decision_settlement_candidate_is_current`)
  to check the source is still current. That rebuild calls the same
  `build_decision_settlement_candidate` the initial preflight does, so it
  can raise the same `DecisionSettlementContentIntegrityError` the initial
  call can — deliberately not caught anywhere (see the "settlement folds a
  corrupt sibling artifact member" entry above for why this class of
  exception must propagate rather than become an ordinary refusal). The
  enrolled runner's own post-receipt `_admission_blocks_settlement` call
  can similarly raise `CandidateProposalError`. Both are correctly excluded
  from the write-failed carve-out — that part is deliberate and correct —
  but propagating loses the `receipt_id` that the result would otherwise
  carry: the top-level unexpected-error handler prints the exception's
  message, never the receipt id already sitting in local scope.
- **Fix:** thread the already-committed `receipt_id` into whatever
  propagates from this point, e.g. wrapping the internal-consistency
  exception with the receipt id attached, or having the top-level handler
  accept an optional structured payload — needs a design decision on the
  right mechanism, not a narrow patch.
- **Approach:** `plan-tool` — touches the shared internal-consistency
  exception contract and the CLI's top-level error handler, not scoped to
  one file.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Origin:** 2026-09-18, `roadmap-decision-settlement` post-run
  `/code-review` round 7. Requires a narrow race (an out-of-band artifact
  edit between the initial candidate build and the post-receipt recheck)
  compounded with a genuine settlement-logic bug to trigger; the receipt
  itself is never lost (still durably committed, discoverable via git
  history or the evidence namespace) — only the CLI's crash output doesn't
  surface it.

### `run_roadmap`'s primary success path can discard a fully-completed `RoadmapResult` if the writer guard's own teardown then fails

- **Severity:** BUG
- **Files:** `plan_tool/roadmap.py:run_roadmap`, `plan_tool/roadmap_revision_publish.py:roadmap_writer_guard`
  (`_release_writer_lock`/`os.close`), `plan_tool/cli/roadmap_cmd.py:cmd_roadmap`.
- **Symptom:** `run_roadmap`'s `return _run_roadmap(...)` sits inside
  `with _roadmap_writer_owner(plans_dir, slug) as writer_token:`. If every
  stage completes and `_run_roadmap` returns a successful `RoadmapResult`,
  the `with` block's normal exit still has to run `roadmap_writer_guard`'s
  teardown; when the guarded body raised nothing (`body_error is None`),
  that teardown re-raises a bare `OSError` verbatim on a lock-release or
  `os.close` failure. Python discards the pending return and propagates
  that `OSError` instead. It isn't `RoadmapWriterGuardError`/
  `RoadmapRevisionPublishError`, so `run_roadmap`'s own except clause
  doesn't catch it; it reaches `cmd_roadmap`'s
  `except (OSError, RoadmapEnvironmentalError)` handler, which — finding no
  `roadmap_stage_started` attribute — resolves via its `default=True` to
  `"error"`/rc=1, even though every stage finished and the artifacts are
  already on disk.
- **Fix:** not a narrow patch. The lost `RoadmapResult` can't be recovered
  once `__exit__` has already discarded it, so the fix is a disposition
  decision, not a bug fix: `ROADMAP_FORMAT.md`'s terminal-disposition matrix
  currently has no row for "all stage work completed, then an unrelated
  teardown step failed" — its "Expected failure after start" row
  (`error`/rc=1) is written for "the run did not finish," which is false
  here. Resolving this needs either a documented new row (and the matching
  `run_roadmap`/`cmd_roadmap` mechanism to reach it, e.g. capturing the
  result before the `with` exits and tagging a teardown-only failure the
  way `_preflight_prompt_error` tags a not-yet-started one) or an explicit
  decision that `error`/rc=1 is an acceptable, intentionally conservative
  disposition for this edge case — either way, the matrix and the code need
  to agree on paper, not just by accident.
- **Approach:** `plan-tool` — touches a documented cross-file contract
  (`ROADMAP_FORMAT.md`) plus `run_roadmap`/`cmd_roadmap`, not scoped to one
  file.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Origin:** 2026-09-21, `/code-review high` round 2 of the
  `unpushed-main` code review. Predates this ledger's
  entire reviewed range (present in `origin/main` already); surfaced by
  analogy to a sibling bug the same round found and fixed in
  `_cmd_roadmap_materialize`'s own writer-guard teardown handling. Requires
  a transient lock-release/`close` failure landing on an otherwise fully
  successful run to trigger — narrow, but real.

### A mid-batch writer-token race changes telemetry/outcome classification in `_materialize_seed_rows`, untested either way

- **Severity:** RISK
- **Files:** `plan_tool/roadmap.py:_materialize_seed_rows` (the three
  except branches around its `materialize_and_diff_one_plan(...)` call),
  `_refresh_roadmap_seeds` (its caller).
- **Symptom:** before the `RoadmapWriterGuardError` normalization sweep,
  a writer token that raced stale *between* a batch's own preflight and
  a later row's independent, redundant guard check inside
  `materialize_and_diff_one_plan` propagated as a raw
  `RoadmapWriterGuardError`, caught by `_materialize_seed_rows`'s
  `except BaseException:` branch — recording a
  `run_logger.attempt_failed(..., failure_kind="materialize-error")`
  event and leaving `phase_outcome` at its default `"error"`. Now that
  the inner guard call converts it to `RoadmapError` before it
  propagates, the same race instead hits the `except (RoadmapError,
  RoadmapArtifactError):` branch — no `attempt_failed` event, and
  `phase_outcome` becomes `"preflight-refused"`/`"row-refused"` (the
  classification meant for an ordinary, expected per-row refusal, not
  an infrastructure race). The batch still correctly fails and
  re-raises either way; only the telemetry label and outcome string
  differ. Confirmed by direct execution (`/code-review` gap-sweep); no
  existing or new test exercises this nested/mid-batch race path on
  either side of the change.
- **Fix:** needs a considered choice, not a quick patch — e.g. inspect
  `exc.__cause__` in the `(RoadmapError, RoadmapArtifactError)` branch
  and route a `RoadmapWriterGuardError` cause through the same
  `attempt_failed`/`"error"` treatment as `BaseException`, or accept
  the reclassification as more accurate (a stale token really is a kind
  of refusal) and document it. Add a test pinning whichever
  classification is chosen before closing this.
- **Approach:** direct, but needs a design decision on the "refused"
  vs. "errored" boundary for this specific exception at this nesting
  level.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** 2026-09-02 `/code-review` gap-sweep on the
  `RoadmapWriterGuardError` normalization diff.

### The suite fails at random under `-n auto` when `GateCleanCandidate` is validated before its forward references resolve

- **Severity:** RISK
- **Files:** `plan_tool/roadmap_candidate.py` (`GateCleanCandidate`, first
  validated during candidate materialization) and
  `tests/test_roadmap_version_promotion.py`.
- **Symptom:** a parallel full-suite run sometimes fails three or four tests
  in `tests/test_roadmap_version_promotion.py` with
  `pydantic.errors.PydanticUserError: `GateCleanCandidate` is not fully
  defined; you should define `CandidateImpactAtom` (or `Callable`), then call
  `GateCleanCandidate.model_rebuild()``. The module passes 18/18 on its own,
  and the next full run passes. The failure depends on which tests share a
  worker and the order modules get imported in. Observed 2026-09-12 (four
  tests) and 2026-09-14 (three tests). The pre-push hook runs this suite, so
  the flake can block a push at random.
- **What's known:**
  - The module uses `from __future__ import annotations`, so Pydantic
    resolves annotations lazily.
  - `GateCleanCandidate` annotates `impact_atoms` with `CandidateImpactAtom`,
    a type alias defined further down the module.
  - `Callable` isn't imported in the module, so that name comes from a type
    defined elsewhere.
  - The module never calls `model_rebuild()`.
  - Whether a production import order can hit the same error is unverified.
- **Fix:** reproduce the failing import order in a fresh interpreter first.
  Then make `GateCleanCandidate` resolve regardless of import order, and pin
  that with a test that runs the failing order in a fresh interpreter.
- **Approach:** direct once the failing order is reproduced; an
  investigation until then.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
- **Disposition:** deferred by user direction, 2026-11-04; no initialization
  change is selected. Reopen with the exact failing node/traceback, preceding
  worker test sequence, and interpreter/dependency versions, then reproduce
  that sequence in a fresh interpreter before selecting a remedy.
- **Reproduction evidence (2026-11-04):** at `9364cc7d0`, Python 3.14.7 /
  Pydantic 2.13.3, the two affected modules pass together (136 tests) and the full
  parallel suite passes 14,716 tests with 67 skipped. Six cold import permutations
  of `roadmap_candidate`, `roadmap`, and `roadmap_candidate_run` let both single
  and batch candidate models reach ordinary required-field validation. The
  single model's initially incomplete schema flag alone is not a reproduction:
  its first validation completes normally. No failing order is established.
- **Origin:** 2026-09-14, full-suite validation of the docs restructure. It
  was first noted on 2026-09-12 as "known suite instability" in the roadmap
  brief-source review handoff, but never filed.

### `validate_draft_seed_content` parses a draft seed's frontmatter boundary three times

- **Severity:** MINOR
- **Files:** `plan_tool/roadmap_gates.py:validate_draft_seed_content`,
  `_draft_seed_sections`; `plan_tool/roadmap_artifacts.py:
  parse_draft_seed_provenance`.
- **Symptom:** not a correctness bug — both boundary finders agree on
  well-formed frontmatter — but every draft-seed validation call parses the
  frontmatter/body split three times for the same `text`: inside
  `parse_draft_seed_provenance` (via `_parse_frontmatter`, which computes
  and discards the body), in `validate_draft_seed_content`'s own
  unmatched-fence check, and in `_draft_seed_sections` (each via
  `scope_fence._strip_frontmatter`).
- **Fix:** thread the body `parse_draft_seed_provenance` already computed
  through to the later two parses instead of re-parsing — needs
  `parse_draft_seed_provenance`'s return shape (or a sibling helper) to
  expose the body, which is a small public-API change to a leaf module
  (`roadmap_artifacts.py`) with its own callers to check.
- **Approach:** direct, low priority — wasted work only, no behavioral
  change.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Origin:** 2026-09-02, `/code-review high HEAD~2..HEAD` on the
  `seed-source-references-fallback` sweep.

### `_lift_artifact_text`'s frontmatter search can be misled by a "---" inside an illustrative fenced example in a stage reply's preamble

- **Severity:** MINOR
- **Files:** `plan_tool/roadmap.py:_lift_artifact_text`, `_strip_reply_lines`.
- **Symptom:** flagged three review rounds running (rounds 2, 3, and 4) as
  the same residual gap. `_strip_reply_lines`'s `has_outer_opener` check
  (fixed in rounds 1 and 4 to require a genuinely *unclosed* fence in the
  preamble, not just any line starting with "```") only protects the
  outer-opener decision. `_lift_artifact_text`'s separate "find the first
  literal `---` line" search has no fence-awareness of its own: a preamble
  containing a self-contained illustrative fenced example whose own content
  happens to include a "---"-delimited block, followed later by the real
  artifact's own frontmatter, makes that search lock onto the illustrative
  example's "---" instead. A fence-exclusion fix was attempted and reverted
  in round 4 (see `05a9ff96` era work) because it broke the *common*, tested
  case instead: a genuine whole-reply wrapper (`` ```markdown\n---\n...\n``` ``)
  is itself one *complete* (not unmatched) fenced span once the reply is
  fully wrapped, so "exclude any '---' inside a fenced span" also excludes
  the real frontmatter fence in that far more common shape.
- **Fix:** not yet designed. The real distinguishing property is "the fence
  wraps everything, including the frontmatter" (strip it) vs. "the fence is
  self-contained, unrelated content that happens to precede the frontmatter"
  (don't let it hide the real `---`) — a correct fix needs to tell these
  apart, which a simple "is this position inside any fenced span" check
  cannot. In practice this is a rare, multi-part adversarial shape (preamble
  + a self-closed illustrative example + that example coincidentally
  containing its own "---"), and even when it fires, the stage's own
  `stage.parse()` gate is likely to reject the resulting malformed
  frontmatter and trigger the existing retry loop rather than silently
  publish it — this is why it has been deferred three rounds rather than
  chased into a bigger redesign.
- **Approach:** direct, once a design exists that distinguishes the two
  cases above; needs a design decision first, not just an implementation.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** 2026-09-02/03, `/code-review high` rounds 2, 3, and 4 on the
  fence-guard-class fix.

### The feedback ledger accepts a whitespace-only reviewer request

- **Severity:** MINOR
- **Files:** `plan_tool/roadmap_feedback_ledger.py:ReviewerFeedbackItem._requires_request`;
  `plan_tool/roadmap_feedback_ledger_run.py:submit_reviewer_feedback`,
  `edit_reviewer_feedback`.
- **Symptom:** `_requires_request` rejects only the empty string, so
  `--submit-feedback ... --feedback-request '   '`, or an edit to whitespace,
  creates an open, eligible item whose blank request reaches the candidate
  context as the reviewer's words. Migration already treats
  `not request.strip()` as "no request text" (a blank legacy row imports as a
  closed marker item), and the reopen/edit guard for migrated items uses the
  same predicate, so a reviewer-written item is the one path that still
  accepts it. Not introduced by the `roadmap-versioned-feedback-revision-chain`
  fixes; found while reviewing them.
- **Fix:** reject `not value.strip()` in `_requires_request`, and decide two
  things first: whether a ledger already on disk with a whitespace-only request
  should still load (the schema check also runs at parse time), and how the
  refusal reaches the CLI as one named line rather than a raw validation dump
  (the ledger runner names the row for migration only).
- **Approach:** `direct` — small, one validator plus its tests. Readiness
  waits on the load-compatibility question above.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** 2026-09-23, `/code-review high` pass 4 of the
  `roadmap-versioned-feedback-revision-chain` review.

### Approving or reviewing a stack of candidates crashes with a raw parser traceback, instead of refusing cleanly, when an earlier candidate's stored files no longer parse

- **Severity:** RISK
- **Files:** `plan_tool/roadmap_candidate_run.py:_require_reproducible_batch_diff` (the
  `except (AttributeError, TypeError, UnicodeDecodeError, ValueError)` around `stage.parse`);
  `plan_tool/roadmap_artifacts.py:RoadmapArtifactError`; and the callers of `candidate_stack_route`:
  `plan_tool/roadmap_candidate_review.py:_stack_is_structural` and `build_candidate_stack_view`,
  `plan_tool/cli/roadmap_cmd.py` (the proposal output and the decision precheck), and
  `plan_tool/roadmap_revision_publish.py:_selected_promotion_is_structural`.
- **Symptom:** before an approval or promotion, `plan-tool` works out whether any candidate in the stack of
  unpromoted candidates (each one is a "hop") stores a structural change. That step, `candidate_stack_route`, loads
  and checks every candidate in the stack, and re-reads each one's stored roadmap files inside a `try` that catches
  `ValueError` but not `RoadmapArtifactError`, which derives from `Exception`. If a stored candidate's files still
  match their recorded digest but today's parser rejects them, that error passes through instead of becoming
  `CandidateProposalError`, the error every caller expects for "this stack cannot be read". A user sees the following.
  `--decide-candidate ... approve` and the `--propose-candidate` output end in a Python traceback instead of the
  message "candidate stack route is underivable" (the stack's route cannot be worked out) and exit status 2.
  `--review-candidate` and `--answer-question` pass the raw error on. `_selected_promotion_is_structural`, the check
  that recovery uses to tell whether an interrupted promotion should have invalidated seed state, passes it on
  instead of returning `None` (unknown), so recovery raises the raw parser error instead of declining. No write
  happens on any of these paths, so the guarantee still holds that a structural change reaches the accepted head
  only through a confirmed approval; only the shape of the refusal is wrong. Not reproduced: it needs a parser
  tightened after the candidate was stored. The same function already turns a parse failure in the candidate's
  source into `CandidateProposalError`; the mismatch predates `roadmap-stack-aware-approval`, which exposes it to
  every candidate in a stack.
- **Fix:** add `RoadmapArtifactError` to that catch tuple (the batch path; the identical tuple on the selector-era
  path is never part of a stack and can stay), and pin it with one test that makes a lower candidate fail to parse
  and asserts the "underivable" refusal at `_stack_is_structural` and the unknown (`None`) result at
  `_selected_promotion_is_structural`.
- **Approach:** `direct` — one tuple entry and one test.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Origin:** 2026-09-24, `/code-review high` pass 2 of the
  roadmap stack-aware approval review (finding P2.1, low, PLAUSIBLE), deferred by the
  owner.

### The single candidate correction still names only the first of several defects that the closed diagnostics do not cover

- **Severity:** RISK
- **Files:** `plan_tool/roadmap_candidate.py:_operation_diagnostics` (the pre-pass that collects every
  operation's defects), `_parse_operation`, and `_parse_optional_ordering`.
- **Symptom:** the pre-pass added by `roadmap-candidate-envelope-diagnostics` reports every missing or unknown
  field, every invalid `row_type`, and every row-body field defect across all operations in one correction. It does
  not check three things that `_parse_operation` checks one operation at a time: a malformed `ordering` entry, a
  `replace-row` whose `row.id` differs from its `row_id`, and a non-string `feedback_id`, `artifact_key`, or
  `row_id`. A reply where operation A carries one of these and operation B carries another therefore gets a
  correction naming only A's defect. The root is a fourth case: `parse_candidate_delta` raises a root key defect
  (a missing `derived_feedback` beside `responses`, or an unknown root key) before the operation pre-pass runs, so a
  reply with a root defect and an operation defect reports only the root one. The retry fixes A, fails on B, and the two-attempt bound is spent. None of the
  three appeared in the stored Integration replies, and none falls in the plan's `missing-field` / `unknown-field` /
  `invalid-row-type` vocabulary, so the plan left them out on purpose. Not reproduced against a live model.
- **Fix:** have the pre-pass also run `_parse_optional_ordering` and the `row_id` / `row.id` comparison and collect
  their messages, keeping the same closed wording (no model text echoed), and collect the root diagnostics without
  raising so the operation pre-pass still runs when `operations` is a list. Pin it with one test that puts two of the
  three defects on different operations and one with a root defect beside an operation defect, each asserting both
  appear in the one correction.
- **Deliberately not:** widening the retry budget, or repairing any of these at parse time.
- **Approach:** `direct` — one pre-pass extension and one test. Readiness `ready`.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Origin:** 2026-09-27, `/code-review high` pass 1 of the
  roadmap candidate envelope diagnostics review (findings P1.3 and P2.2, low, PLAUSIBLE),
  deferred.

### `--promote-review-seal` idempotency covers only structural-approval seals, not answered-replacement ones

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_version_promotion.py` (`promote_review_seal`,
  `_load_complete_sealed_candidate`, `_load_reviewed_batch_candidate`, the non-batch
  answered branch), and focused promotion tests.
- **Symptom:** a companion fix made `--promote-review-seal` idempotent for an
  already-promoted `structural-approval` seal (the already-promoted shortcut,
  gated on `seal.decision == "structural-approval"`). The same repeated-promotion
  failure exists for the ordinary `answered-replacement` route
  (`--review-candidate` / `--answer-question` then `--promote-review-seal`):
  `build_active_candidate_pointer_release_generation` runs after any successful
  promotion regardless of `seal.decision`, releasing the active-candidate
  pointer the same way for both. A second `--promote-review-seal` on an
  already-promoted answered-replacement seal falls through the shortcut
  (wrong decision value) into `_load_reviewed_batch_candidate` or the non-batch
  branch, which then sees the released pointer and raises
  `RoadmapVersionPromotionError` — the exact class of failure the structural
  fix exists to prevent, left open for the sibling seal type. No current flow
  auto-invokes promotion for the answered route the way structural approval's
  confirm step does, so this needs a deliberate retry (a script, a network-
  interrupted CLI call) to trigger, not the redundant-documented-next-step
  reflex the structural bug had — traced, not reproduced against a live model.
- **Fix:** extend the already-promoted shortcut to answered-replacement seals.
  Unlike the structural case, the promoted `StoredRoadmapVersion` alone is not
  enough to authorize it: the answered route's slow path
  (`_load_replacement_binding`, `_require_replacement_binding`,
  `_require_final_capsule_binding`, plus the question-inventory/answer
  validation chain) is substantially larger than the structural route's single
  equality block, so a proportionate fix needs its own design pass — not a
  copy of the structural shortcut's shape onto a materially different
  validation surface.
- **Verification:** cover a first successful answered-replacement promotion
  followed by a repeat `--promote-review-seal` on the same seal, asserting
  exit 0 / `already-promoted` and no write; keep the existing refusal for a
  seal that is neither the active replacement nor already promoted.
- **Approach:** `plan-tool` or `direct`, owner's call once scoped — larger than
  the structural fix it parallels.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** architect.
- **Origin:** `/code-review high` on `run/roadmap-candidate-row-prose-amendments`,
  2026-09-29, traced (not empirically reproduced) and confirmed by reading
  `promote_review_seal`'s release step alongside `_load_reviewed_batch_candidate`
  and the non-batch answered branch.

### The candidate relation-authority check accepts an existing row of the wrong type as a relation endpoint

- **Severity:** BUG (low — the downstream gate still refuses the result)
- **Files:** `plan_tool/roadmap_candidate.py:_validate_relation_authority`
  (`endpoint_identities = predecessor_rows.get(relation.endpoint_id, ())`) and
  `_RELATION_ENDPOINT_IDENTITIES`; candidate relation-authority tests.
- **Symptom:** an endpoint added in the same batch is checked against the typed
  endpoint table, but an endpoint that already exists is matched by id alone,
  whatever its row type. A relation that cites an existing row of the wrong type
  (for example an entity id in an ordering entry's `assumption_targets`) passes
  relation authority and is refused afterwards by its gate with that gate's
  message, not the authority wording that names the expected row type.
- **Evidence:** read from the code during `/code-review high` on
  `fix/roadmap-assumption-target-authority`, 2026-10-09; not reproduced end to
  end. The unresolved-reference refusal names the expected type only when no
  row at all carries the id.
- **Fix:** type the predecessor-side match against `_RELATION_ENDPOINT_IDENTITIES`
  for typed kinds, and reuse
  `_unresolved_relation_detail` for the refusal. Decide first whether an existing
  wrong-typed row should be refused at authority or left to its gate: authority
  refusals stop before any gate runs, so a batch that the gates would repair
  through a companion row edit would become unreachable.
- **Verification:** through the real materializer, a typed relation citing an
  existing wrong-typed row is refused with the expected-type wording while the
  same relation citing a correctly typed row is admitted, for each typed kind;
  `DECISION_ANCHOR` follows the owner-stage-scoped rule in the decision-anchor
  entry below (it is not typed by `_RELATION_ENDPOINT_IDENTITIES`, and it does
  not resolve against any row of any artifact); the existing predecessor-side
  authority tests stay green or are rewritten with their reason stated.
- **Route:** direct · **Readiness:** decision-needed (refuse at authority or at
  the gate) · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** split from the unresolved-reference refusal entry when it shipped,
  2026-10-09; no fix applied.

### The candidate prompt never states the `draft_seed_path` rule, and a bad value is refused with a misleading UTF-8 message

- **Severity:** BUG
- **Files:** `plan_tool/prompts/roadmap-candidate-delta.md` (and the
  operation-shape examples in `plan_tool/roadmap_candidate_run.py`);
  `plan_tool/roadmap_candidate.py:_assemble_candidate_artifacts`
  (the `except` that returns `render-mismatch`); `plan_tool/roadmap_artifacts.py`
  (the `draft_seed_path` validator, which says `must begin with
  'plan-seed-drafts/' or 'seeds/'`).
- **Symptom:** an added or replaced plan row must carry a string
  `draft_seed_path` beginning `plan-seed-drafts/` or `seeds/`. The candidate
  prompt states neither the field's requirement nor the prefix. A `null` value
  is refused at parse as `candidate field 'draft_seed_path' must be a string`
  without naming the plan; a string with another prefix (`plan-seeds/plan-a.md`,
  this repo's own seed directory, or `x`, or `""`) passes parse and authority,
  then fails render with `render-mismatch: candidate stage rendering cannot bind
  complete UTF-8 evidence`. That wording names no plan and no field, and the
  cause is not an encoding problem. The retry prompt does not carry the
  rejected reply, so the model regenerates without any pointer to the field.
- **Evidence:** Integration run `2026-10-09T16-03-29+00-00-6f1ebc`, attempt 2 sets
  `draft_seed_path: null` on four of its ten added plans. Attempt 1 supplies six
  valid `plan-seed-drafts/…` paths, so the model follows the convention when it
  guesses right. Probe: the real materializer with `plan-seeds/plan-a.md`
  returns the UTF-8 refusal while the parser's own error names the prefix rule.
- **Fix:** state the field rule in the candidate prompt and in the add-row plan
  example. Check each added or replaced plan's `draft_seed_path` before render
  and refuse with closed wording that names the validated plan id and the two
  allowed prefixes; name the plan on the `null` parse error too. Echo no model
  text.
- **Verification:** through the real materializer and the batch retry, each of
  `null`, `""`, `plan-seeds/…`, and `x` yields a correction naming the plan id
  and both prefixes; the second invoker prompt contains the rule; a
  `plan-seed-drafts/…` path and a `seeds/…` path stay accepted.
- **Approach:** direct — one prompt paragraph, one pre-render check, tests.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Priority:** blocks the next Integration proposal: the stored attempt-2 response
  carries four plans with a `null` seed path.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09; reproduced with a probe.

### Candidate retry corrections often name neither the row nor the id the model must change

- **Severity:** RISK
- **Files:** `plan_tool/roadmap_candidate.py:_gate_correction`,
  `_validate_relation_authority`, `_prepare_operations`,
  `_validate_operation_authority`, `_enum_value`;
  `plan_tool/roadmap_gates.py` (`check_component_coverage`,
  `check_entity_coverage`, and the `undefined-*` gates);
  `plan_tool/roadmap_candidate_run.py`.
- **Symptom:** the retry prompt is a fresh render plus one correction line; it
  does not contain the rejected reply. The correction is therefore all the model
  has, and these refusals leave it too little to locate the defect in the one
  retry the run allows:
  - `uncovered-entity` and `uncovered-component` print `(row identity
    unavailable)`; three uncovered entities give three identical lines, and
    `uncovered-component` is filed under `03-components.md` although the fix is
    a plan's `component_ids` in `04-roadmap.md`. The uncovered id is a defined,
    validated row id and is safe to echo.
  - The `undefined-*` kinds and `unresolved-constraint-anchor` /
    `unresolved-decision-anchor` omit the referenced id, so two bad references
    on one row print identically.
  - Citing a row that appears only in the capsule inventory is refused as
    `every affected predecessor relation endpoint requires full membership`,
    naming no owner, relation, or endpoint; the prompt says an inventory row
    does not authorize an edit but never says it cannot be cited.
  - Operation refusals (`cannot target one row twice`, `existing rows require
    exact full-content capsule membership`, `a plan addition requires its
    matching ordering entry`, `responses must cover all and only admitted
    reviewer items`) name no row or item.
  - `_enum_value` refusals (`candidate field type is not allowed` and the
    plan-disposition, decision-status, and constraint-disposition siblings)
    list no allowed values, and the prompt lists none.
  - `field-reference-target`, `constraint-on-not-load-bearing-attribute`,
    `shared-in-process-store`, `hosting-topology-coherence`, and
    `invalid-plan-id-slug` fall to the generic `repair this gate's named row`
    branch; every `unknown-*` kind prints `reference a defined, permitted
    roadmap row or value` without the vocabulary.
  - Authority and parse refusals return on the first defect, while gate
    corrections list every violation. A reply with one authority defect and
    several gate defects learns only the first, then spends its retry on it.
  - `_validate_relation_authority` iterates `added_rows` and `removed_rows`
    sets, so the defect reported first varies with `PYTHONHASHSEED` once
    refusals name a row.
  - A model-supplied `op` or `row_type` value is echoed unbounded into the
    correction; an empty `response`/`content` or `context_id` parses and is then
    refused as a bare `invalid-delta`.
  - The example entity in the add-row prompt has `fields: []`, which
    `check_entity_fields` refuses (`entity-without-fields`).
- **Evidence:** read from the code and confirmed with probes through the real
  materializer and gate functions, 2026-10-09; 20,000 random envelopes through
  the gates and 4,000 random batch deltas through the materializer raised
  nothing, so the gap is wording and ordering, not crashes. The Integration batch adds
  about four entities and rules, ten constraints, three stack rows, components,
  and four plans in one response, so several of these defects arrive together.
- **Fix:** carry validated ids through closed wording, as
  `_ordering_reference_condition` already does: put the uncovered or
  unresolved id in `referenced_id`, add a per-kind condition for each kind in
  the generic branch, append the closed enum values, and name the row or item in
  each operation refusal when `is_receipt_safe_id` accepts it (otherwise `(identity
  unavailable)`). Iterate in operation order, and collect all authority defects
  into one closed correction. Echo `op`/`row_type` only when it is a member of
  the closed alias set. Give the prompt's entity example one text field.
  This entry subsumes the "first of several defects" entry for the authority
  and gate layers; that entry keeps the parse layer.
- **Deliberately not:** adding the rejected reply to the retry prompt, widening
  the retry budget, or copying raw `Violation.message` text or row prose. The
  `test_gate_correction_excludes_free_form_row_identity_and_message` boundary
  stays.
- **Verification:** for each bullet above, one test through the materializer or
  batch retry that asserts the second invoker prompt names the id, plus the
  existing free-form-exclusion test unchanged; a hash-seed sweep asserts the
  same defect is reported first.
- **Approach:** direct, in batches by file (gates, authority, parse).
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09.

### A new component that needs component-local storage has no legal candidate move

- **Severity:** RISK
- **Files:** `plan_tool/roadmap_candidate.py:_RELATIONLESS_ADD_ROW_TYPES`;
  `plan_tool/roadmap_gates.py:check_store_definitions`.
- **Symptom:** `check_store_definitions` requires every component to name a
  store, refuses a shared in-process store, and tells the model to "define a
  separate in-process store". `stores` is non-addable (parse refuses it as
  `stores cannot be added`), so a new component that needs component-local
  storage can cite only an existing durable store.
- **Evidence:** probe: a store add is refused at parse, and a shared in-process
  store is refused by the gate; the two corrections contradict each other.
- **Fix:** decided 2026-10-09 (owner-approved default): keep stores non-addable,
  and change the `shared-in-process-store` gate correction to say only an
  existing durable store can be cited. `ROADMAP_FORMAT.md` § "Candidate row
  anchors" already states the limit.
- **Approach:** decision, then direct.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09.

### A settled decision with no link to the feedback can be rewritten by any candidate operation

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_candidate_context.py` (the `settled-decision`
  inclusion), `_full_member_authority` and `_validate_operation_authority` in
  `plan_tool/roadmap_candidate.py`.
- **Symptom:** every settled decision is a full capsule member with reason
  `settled-decision`, and full membership is enough authority to replace a row.
  A reviewer item about one entity can therefore change `chosen_option`, or set
  `status` from `settled` back to `pending`, on a settled decision anchored to
  an unrelated, unreached row. A removal is refused only by the incidence check.
  `BUG_BACKLOG` "An enrolled roadmap's candidate promotion never re-checks a
  settled decision" covers the missing promotion-time gate; neither entry names
  this authority path.
- **Evidence:** real materializer on batch and selector capsules with the
  predecessor's existing violations filtered out: replacing an unrelated settled
  decision and flipping it to `pending` both return `ACCEPTED`.
- **Fix:** give `settled-decision`-only members read-only authority, so editing
  one requires `feedback-closure` or `inventory-expansion`. Fix it with the
  promotion-time entry or state why the two stay apart.
- **Verification:** replacing or reverting a settled decision with no other
  inclusion reason is refused on both routes; a settled decision that
  feedback-closure reaches stays editable.
- **Approach:** direct.
- **Route:** direct · **Readiness:** ready · **Tier:** architect.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09; reproduced with a probe.

### Inherited decisions cannot anchor to stack rows, and decision-anchor resolution is defined three ways

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_gates.py:check_inherited_decisions` (local set
  from `design_row_ids`) and `check_decision_records` (`_envelope_rows`,
  stripped anchor); `plan_tool/roadmap_candidate.py` (the untyped
  `DECISION_ANCHOR` fallback in `_validate_relation_authority`);
  `ROADMAP_FORMAT.md` (carried-decisions example, § "Ids, anchors, and
  feedback", decision-record gate table).
- **Symptom:**
  - A Roadmap-derived decision may anchor to a stack row; an inherited one
    cannot (`inherited-decision-nonlocal-anchor`), so a brief-carried settled
    stack decision never passes the stage gate. The format doc's own carried
    example anchors to `hosting-compute`, which the same doc says is not an
    anchor.
  - Candidate authority resolves a decision anchor against any row of any
    artifact (its comment says this "matches its real resolution semantics").
    The gate resolves against the owner artifact and its upstream artifacts,
    excluding hosting and store ids. A decision anchored to a component,
    constraint, or plan from a domain decision passes authority and fails the
    gate as `unresolved-decision-anchor`.
  - Only `check_decision_records` strips whitespace from an anchor; the
    extractor, candidate authority, the inherited check, and the view citation
    map use the raw string. A padded anchor passes the stage gate and is refused
    by candidate authority.
  - `ROADMAP_FORMAT.md` says anchors resolve to "a row in its own artifact, plus
    `01-domain.md`'s rows for a constraints decision"; the code and stage
    prompts resolve to the union of upstream artifacts.
- **Evidence:** probes through the gate functions and the real materializer,
  2026-10-09: derived `stack-platform` anchor `[]`, inherited `stack-platform`
  `inherited-decision-nonlocal-anchor`, domain decision anchored to
  `component-order` accepted by authority and refused by the gate.
- **Fix:** one rule, stated once in `ROADMAP_FORMAT.md`: the union of upstream
  artifacts plus the artifact under check, including stack rows, excluding
  hosting and store ids, compared after the same whitespace handling everywhere
  (or padded anchors rejected at parse). Make `check_inherited_decisions` and
  candidate authority use it; change the carried-decisions example's anchor to a
  disposition or stack id.
- **Verification:** an inherited decision anchored to a stack row passes; a
  hosting anchor is refused with the same kind on both decision forms; a
  candidate decision anchored to a wrong-stage row is refused at authority with
  closed wording naming the owner and anchor.
- **Approach:** direct after the rule is written down.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09.

### A plan that other plans depend on cannot be removed or restructured by a candidate

- **Severity:** RISK
- **Files:** `plan_tool/roadmap_candidate.py:_validate_operation_authority`,
  `_prepare_operations`; `plan_tool/prompts/roadmap-candidate-delta.md`
  (ordering paragraph).
- **Symptom:** a `replace-row` carries no `ordering`, and removing then
  re-adding the same row is refused as targeting one row twice. Removing
  `plan-order` while `plan-b` depends on it is refused (`removing a row must
  remove every incident declared relation`); replacing `plan-b` cannot drop its
  `depends_on`. A batch therefore cannot merge or split plans, or make an
  existing plan depend on a newly added one, short of removing every dependent
  plan as well.
- **Evidence:** probes through the real materializer, 2026-10-09. The prompt
  says an ordering change is allowed "only as an inseparable consequence of
  adding or removing the relevant typed row", so the limit is partly
  deliberate; no test or document states the consequence.
- **Fix:** decide whether a `plans` `replace-row` may carry an `ordering`
  under the same relation authority as other relation edits. If not, document
  the limit in `ROADMAP_FORMAT.md` and have the removal refusal name the
  dependents.
- **Approach:** decision, then direct.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** architect.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09.

### Roadmap docs and prompts disagree with the gates, and stored-batch replay skips relation authority

- **Severity:** MINOR
- **Files:** `ROADMAP_FORMAT.md` (§ constraints schema, § "Ids, anchors, and
  feedback", gate table), `plan_tool/prompts/roadmap-constraints.md`,
  `plan_tool/roadmap_view.py` (citation-map docstring),
  `plan_tool/roadmap_candidate_run.py:_require_reproducible_batch_operations`,
  `_DELTA_ROW_TYPES`.
- **Symptom:**
  - Hosting, store, and stack ids are documented and prompted as "not feedback
    targets", but the embedded stage-feedback route targets them on purpose
    (`_feedback_target_rows`, pinned by
    `test_hosting_ids_stay_out_of_local_design_resolution_but_are_feedback_targets`).
    Only the ledger route excludes them. The docs describe one route as the
    only one.
  - `ROADMAP_FORMAT.md` describes constraint `anchor_ids` as "Ids in
    `01-domain.md`"; the gate, the endpoint table, and the gate table accept
    entity, business rule, and workflow ids only.
  - The citation-map docstring says "exactly eleven" fields and omits
    `ComponentRow.store_ids`; the table maps twelve.
  - Stored batch replay re-runs preparation, authority, application, and
    assembly but not `_validate_relation_authority`, so the anchor and endpoint
    rules apply only at first materialization. Promotion re-runs the gates, not
    authority. A tampered local store whose operations and bytes agree would
    replay clean.
  - `ConstraintRow.attribute` references a disposition by name and is not
    extracted as a relation. It is safe today because an attribute change is
    classified structural and `check_attribute_totality` checks the value.
  - `_DELTA_ROW_TYPES` copies `_ROW_TYPE_BY_CLASS_NAME` with no test tying the
    two together.
- **Fix:** document the two feedback routes and correct the constraints prompt
  sentence; name the three anchor row types; correct the docstring; call
  `_validate_relation_authority` with the stored capsule in replay; add one test
  asserting the two row-type tables are equal.
- **Approach:** direct, docs first.
- **Route:** direct · **Readiness:** ready · **Tier:** beginner.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** roadmap process review, 2026-10-09.

### A stored batch candidate capsule is accepted when its payload's embedded ceiling disagrees with its recorded ceiling

- **Severity:** MINOR
- **Files:** `plan_tool/roadmap_candidate_context.py:_capsule_is_intact` and the
  batch branch of `plan_tool/roadmap_candidate_run.py:_capsule_and_receipt_are_exact`,
  with a test beside `tests/test_roadmap_candidate_context.py`'s supported-ceiling tests.
- **Symptom:** a stored selector capsule is protected because it is re-rendered
  and compared; a stored batch capsule is never re-rendered, so validation checks
  only that `capsule.ceiling_bytes` is a supported value, that
  `receipt.ceiling_bytes` equals it, that `receipt.payload_bytes` equals
  `len(payload)`, and that the digests match. It does not check
  that the payload's own embedded `"ceiling_bytes"` equals the recorded value, nor
  that `len(payload)` is within it. A hand-edited or migrated record whose
  capsule says 64 KiB over a 300 KB payload, or whose payload says 384 KiB while
  the capsule says 192 KiB, validates. It needs write access to stored evidence
  and the digests are unsigned, so this is a consistency gap, not an external
  attack. It predates the 2026-10-09 ceiling change, which adds a third allowed
  value and so makes an accidental mismatch easier.
- **Fix:** in `_capsule_is_intact`, also require `len(payload) <=
  capsule.ceiling_bytes` and the payload's embedded `ceiling_bytes` to equal
  `capsule.ceiling_bytes`; pin both with a batch test.
- **Deliberately not:** re-rendering stored batch capsules (the route is built
  not to recompute them).
- **Approach:** direct, low priority.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** 2026-10-09, `/code-review high` pass 1 on `fix/roadmap-context-ceiling`
  (finding 4).

### `--apply` links promoted seed copies into `plan-seeds/` before it records `published`

- **Severity:** RISK
- **Files:** `plan_tool/roadmap.py` (`apply_roadmap_seeds` →
  `_register_roadmap_seed_promotions`).
- **Symptom:** not reproduced. `--apply` links the copies into `plan-seeds/`,
  then records `published: true`. A failure between the two leaves a file the
  tool wrote, carrying its state marker, while the state says unpublished.
  Refresh and accept leave it untouched (the recorded flag is the only
  publication proof), and `--apply` refuses it as a collision, so the operator
  deletes it by hand.
- **Fix:** decide first: accept the in-file state marker as proof of
  authorship (it names the roadmap and plan id; no parser for it exists
  today), or record `published` before linking and clear it when linking
  fails.
- **Deliberately not:** restoring "an existing destination counts as
  published" for refresh or accept, which overwrote hand-written files
  (fixed in PR #80).
- **Route:** direct · **Readiness:** decision-needed (marker-as-proof or
  record-first) · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** `/code-review high` of PR #80, 2026-10-10.

### `--accept-seed` clears an `invalidated` seed's invalidation when the draft was hand-edited

- **Severity:** RISK
- **Files:** `plan_tool/roadmap.py` (`_accept_roadmap_seed` writes
  `"status": "current"`), `plan_tool/roadmap_seed_manifest.py`
  (`classify_draft_seeds` checks the digest before the status).
- **Symptom:** after a feedback revision marks a seed `invalidated`, a hand
  edit of its draft classifies `digest-mismatched`, not `stale`, so accept's
  guard passes and the entry is rewritten `current`. `create --from-existing`
  then stops asking for stale-use confirmation although the roadmap changed
  after the draft was generated. The unedited invalidated draft is refused
  (pinned by `test_accept_refuses_each_non_digest_mismatched_classification`).
  Not reproduced.
- **Fix:** decide first whether a hand edit made after invalidation counts as
  the operator's re-review (then say so in the accept output), or accept
  preserves `invalidated` / refuses until a refresh. The registration path
  `_register_roadmap_seed_promotions` keeps the prior status.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Arc assignment:** `backlog-arc-roadmap`.
- **Origin:** `/code-review high` of `fix/accept-seed-write-order`, 2026-10-10.

### A publication journal left by a crash blocks most roadmap writers until a stage run, and a non-root journal beside a head can only be removed by hand

- **Severity:** BUG
- **Files:** `plan_tool/roadmap_revision_publish.py` (`publish_roadmap_generation`,
  `recover_roadmap_publication`, `_is_completed_version_owned_generation`, the
  root recognizer's expected-ledger-member comparison); the recovery call sites
  `plan_tool/roadmap.py` (stage run) and
  `plan_tool/roadmap_decision_settlement_enrolled.py` (`--settle-decision`);
  `RUNBOOK.md` and `docs/how-to/roadmap.md` § 3, which name the current route.
- **Symptom:** `publish_roadmap_generation` refuses with "an interrupted
  publication left its journal" while a journal exists, and only the stage run
  and `--settle-decision` recover one. After a crash, `--submit-feedback`,
  `--propose-candidate`, `--promote` and the ledger edits refuse until the
  operator runs the stage command, which recovers a root journal and then
  reports failure (`already has an accepted head`). With a head present,
  recovery accepts only root, selector and decision-settlement journals, so a
  crash inside a ledger edit or candidate store is refused ("enrolled roadmap
  refuses recovery of a non-version-owned generation") and the journal must be
  removed by hand. The root recognizer also compares the initial ledger bytes,
  so a hand edit of the reviewer-editable ledger between the crash and recovery
  makes recovery refuse with no stated remedy.
- **Fix:** add a recover-before-publish step to the shared writer path, and
  decide per journal kind whether recovery rolls back, adopts, or refuses with
  its own remedy. Exempt the root recognizer's ledger comparison once the head
  names the published version, or name the hand-removal remedy. Deliberately
  not: changing the journal format, the first-run rollback semantics, or adding
  a recovery command. If a non-root kind needs a member-state invariant the
  recognizer cannot derive, keep refusing it and record that here.
- **Related:** the entry under `## ROADMAP` titled "Incomplete immutable lifecycle journals can
  permanently block a resumed proposal, review, or promotion" covers the
  promotion, candidate and settlement journal shapes; settle the per-kind
  recovery policy for both together.
- **Approach:** `direct`, once the per-kind recovery policy is decided.
- **Verification:** a test per journal kind (root, selector, ledger edit,
  candidate store, settlement) with a leftover journal and a head: the next
  writer either recovers and publishes or refuses naming the remedy.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** `roadmap-versioned-from-birth` code review 2, 2026-10-06; moved
  from BACKLOG #452, 2026-11-14.
