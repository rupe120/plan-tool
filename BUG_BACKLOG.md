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

### `reconcile-plan-walk` records a `reconcile-code` finding as `applied` when nothing was done

- **Files:** `plan_tool/review_walk.py` (`_APPLY_AS_FINDING_SOURCES`,
  `should_apply_as_finding`), `plan_tool/cli/review_cmd.py:cmd_review_walk`.
- **Symptom:** reproduced 2026-12-24. Choosing apply on a finding from a saved
  `reconcile-code` report makes no backend call, changes no file and prints no
  message, and the saved annotation becomes `applied`. A `[REDIRECT]` block is
  not replayed either. The command's help says it edits nothing.
  `test_walking_a_reconcile_code_save_records_apply_but_edits_nothing` pins it.
- **Fix:** do not offer apply for a finding the walk cannot dispatch, or record
  it under another status. Other non-dispatchable sources share the walker rule.
- **Route:** direct · **Readiness:** ready · **Tier:** experienced.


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

- **Files:** the owners of the open reconcile calls (`plan_tool/launcher.py`
  `apply_finding`), and the owners of the uncovered completeness paths
  (`plan_tool/detail.py` `_cached_purity_findings`, `plan_tool/launcher.py`
  `apply_finding`, `plan_tool/cli/completeness_cmd.py`,
  `plan_tool/cli/completeness_phases.py`), and their focused run-log and
  command tests.
- **Symptom:** the open reconcile calls (listed under Remaining slices), the completeness
  purity scan and `apply_finding` calls, and the non-`--iterate` standalone
  completeness audit do not retain the facts an operator needs to diagnose a
  failed model call:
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
  only where a run logger exists. The sink installs wherever one does; BACKLOG
  #332 keeps the no-run-logger case.
- **Completeness slice shipped 2026-12-02:** the completeness audit's
  conceptual call under `--iterate` emits the shared receipt (phase
  `plan_audit`).
- **Reconcile slice shipped 2026-12-03:** step-scoped reconcile (`run_step`
  modes `detail-reconcile` and `run-reconcile`) emits the shared receipt for a
  failed, raised or malformed-findings call that has a run logger.
- **Seed materialization slice shipped 2026-12-18:** `roadmap --materialize` and
  `--refresh-seeds` emit the shared receipt from `_materialize_plan_seed` when a
  run logger is attached (`_MaterializationObserver`), with `phase`
  `seed-materialize:<plan-id>`, `attempt` equal to 1-based `seed_attempt`,
  `reason` one of `invoke` / `parse` / `gates`, and sidecars under
  `.plan-tool/parse-failures/_roadmap/<roadmap-slug>/`. Gate rejections retain
  replies via the default sidecar retention path; there is no `gate_violations`
  row.   Diagnostic write failure does not change materialize or refresh results.
- **Annotate slice shipped 2026-12-18:** `plan-tool annotate` via
  `classify_plan_implementation` with `cmd_annotate`'s run logger; phases
  `annotate` / `annotate:<source-key>`; reasons `invoke` / `parse` /
  `invoker-raised`; `attempt` 1; sidecars under
  `.plan-tool/parse-failures/_annotate/`; receipt only with a logger;
  validation-only exits open no log; diagnostic write failure does not change
  command outcome.
- **Reconcile-plan slice shipped 2026-12-19:** `plan-tool reconcile-plan` and
  its `reconcile`/`review` aliases via `review_plan_full` and optional
  `extract_and_append_review_lessons` with `cmd_review`'s run logger; phases
  `reconcile_plan` / `reconcile_plan_lessons`; reasons `invoke` / `empty` /
  `invoker-raised` on the audit call and `invoke` / `parse` / `invoker-raised`
  on lessons; `attempt` 1; sidecars under
  `.plan-tool/parse-failures/<plan-slug>/`; receipt only on the logged CLI audit
  path; diagnostic write failure does not change command outcome.
- **Verify-all slice shipped 2026-12-19:** `plan-tool verify-all` and
  `reconcile-all`/`review-all`/`verify` aliases via `run_all_done_steps` on the
  logged CLI; phases `review_sweep` / `verify_rollup`; reasons `invoke` /
  `invoker-raised` / `malformed-findings`; `attempt` 1; sidecars under
  `.plan-tool/parse-failures/<plan-slug>/` with `{run_id}-verify-all-step{NN}-attempt1`;
  no receipt on `--dry-run`, usable findings, or incomplete logger; diagnostic
  write failure does not change outcomes.
- **Verify-all `--rollup --deep` bullet slice shipped 2026-12-19:** logged
  `plan-tool verify-all --rollup --deep` and `reconcile-all`/`review-all`/`verify`
  aliases via `plan_tool/cli/review_cmd.py:_cmd_verify_body` →
  `plan_tool/launcher.py:verify_plan` → `plan_tool/launcher.py:_run_deep_for_step`;
  phase `verify_rollup`; reasons `invoke` / `invoker-raised` / `parse`; `attempt` 1;
  sidecars under `.plan-tool/parse-failures/<plan-slug>/` with
  `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`; no receipt when
  `_verify_all_failure_receipt_enabled` is false (no/incomplete logger, `--dry-run`,
  skipped deep because reconcile failed, parseable `PASS` / `FAIL` / `UNKNOWN` bullet
  replies); diagnostic write failure does not change command outcome.
- **Reconcile-plan --refresh slice shipped 2026-12-20:** logged
  `plan-tool reconcile-plan <slug> --refresh` and `reconcile`/`review` aliases
  via `plan_tool/cli/review_cmd.py:cmd_review` → `plan_tool/refresh.py:refresh_plan`
  (spend-gated `run_logger_opener`) → `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift`
  → `run_step(..., mode="detail-reconcile", run_logger=...)`; receipt via the same
  step-scoped path as **Reconcile slice shipped 2026-12-03** (`_record_reconcile_failure_receipt`
  / `_record_step_failure_receipt` when a complete logger is present); `phase`
  `claude_call`; reasons `invoke` / `invoker-raised` / `malformed-findings`;
  sidecars under `.plan-tool/parse-failures/_run/<run-log-slug>/`; no log and no
  receipt on no-drift, footprint-only grounding restamp, or a reconcile tail that
  spends no `run_step` (including empty step buckets after drift); run log opens
  only when the opener runs (at least one drifted path maps to a step); diagnostic
  receipt write failure does not change command outcome, printed refresh outcome,
  saved findings, grounding restamp, or exit code. A failed log append at any
  point (including `run_end`) also leaves the outcome unchanged, because the
  writer guards it; a failed run-log open still stops the refresh before it
  spends, by design.
- **Standalone reconcile-plan-walk follow-on detail-reconcile slice shipped 2026-12-21:** logged
  standalone `plan-tool reconcile-plan-walk` / `reconcile-walk` / `review-walk` via
  `plan_tool/cli/review_cmd.py:cmd_review_walk` (TTY, non-empty recommendations,
  resolved `plan_path`; the log and handler open on the first apply or run key that reaches the handler
  apply/run, so skip-only walks write nothing) →
  `plan_tool/cli/review_actions.py:_build_review_action_fn` →
  `_dispatch_detail_reconcile` → `run_step(..., mode="detail-reconcile",
  run_logger=...)`; receipt via the same step-scoped path as **Reconcile slice
  shipped 2026-12-03** (`_record_reconcile_failure_receipt` /
  `_record_step_failure_receipt` when a complete logger is present); `phase`
  `claude_call`; reasons `invoke` / `invoker-raised` / `malformed-findings`. The
  same logger also reaches `_dispatch_detail`, so a `detail` dispatch parse
  failure records a `parse` receipt in the walk's JSONL. Sidecars under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`; JSONL under
  `.plan-tool/runs/<plan-slug>/` with `run_start.command` `reconcile-plan-walk`;
  no log and no receipt on validation/selection failures, empty recommendations,
  remote skip-only, non-TTY report-only, unresolved `plan_path`, or a walk that
  never reaches the handler; a log but no receipt on saved `detail-reconcile`
  reuse without a fresh `run_step`, usable findings, or an incomplete logger;
  diagnostic write failure (receipt write, run-log open, `run_end`) does not
  change walk outcome.
- **Completeness-audit drift auto-reconcile slice shipped 2026-12-20:** logged
  standalone `plan-tool completeness-audit <slug> --iterate` via
  `plan_tool/cli/completeness_cmd.py:cmd_completeness` (`RunLogWriter.start`,
  `command` `completeness`, unless `args._suppress_run_log`) →
  `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop` (pre-apply
  and post-apply drift branches) →
  `plan_tool/cli/reconcile.py:_run_auto_reconcile_on_drift` →
  `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` →
  `run_step(..., mode="detail-reconcile", run_logger=...)`; receipt via the same
  step-scoped path as **Reconcile slice shipped 2026-12-03**
  (`_record_reconcile_failure_receipt` / `_record_step_failure_receipt` when a
  complete logger is present); `phase` `claude_call`; reasons `invoke` /
  `invoker-raised` / `malformed-findings`; sidecars under
  `.plan-tool/parse-failures/_run/<run-log-slug>/`; no log and no receipt when the
  iterate logger is absent or missing any of `repo_root`, `slug`, or `run_id`,
  `--no-auto-reconcile-on-drift`, `--allow-drift` paths
  that skip auto-reconcile, empty auto-reconcile buckets, a post-apply drift
  merged at the collision prompt (the loop continues, so nothing reconciles), or
  successful usable findings; diagnostic write failure does not change command outcome, printed
  drift halt, or saved findings. `invoke` and `malformed-findings` still halt
  with exit `2`; `invoker-raised` still fails the command.
- **Nested completeness tail plan_audit slice shipped 2026-12-21:** default
  `plan-tool detail`, `split`, or `merge` via
  `plan_tool/cli/authoring.py:cmd_detail` / `cmd_split` / `cmd_merge` →
  `_run_completeness_tail` (`args._suppress_run_log`, `args._parent_run_logger`)
  → `plan_tool/cli/completeness_cmd.py:cmd_completeness` → conceptual sampling
  (`plan_tool/cli/completeness_phases.py:_sample_conceptual_audit` on
  audit-only default `detail`; iterate on default `split` / `merge`) →
  `plan_tool/review.py:check_plan_audit` / `audit_plan_until_stable` with the
  borrowed parent `run_logger`; `phase` `plan_audit`; same `reason`, `attempt`,
  and `.plan-tool/parse-failures/<plan-slug>/plan-audit-<run-id>-pass<N>-reply<K>.txt`
  sidecar rules as standalone `completeness-audit --iterate`; receipts append to
  the parent JSONL under `.plan-tool/runs/<plan-slug>/` (no second `command`
  `completeness` log); no receipt when `_parent_run_logger` is missing or
  incomplete (`slug` / `run_id`); diagnostic write failure does not change audit
  stdout, saved reports, coverage verdicts, or exit codes.
- **Remaining slices:** the open reconcile calls, each its own later plan. The
  open reconcile calls are reconcile walks' own `launcher.apply_finding` calls.
- **Remaining follow-ups, uncovered completeness paths:** the purity scan
  (`detail._cached_purity_findings`); `launcher.apply_finding`; and standalone
  `completeness-audit` without `--iterate`, which opens no run log and emits no
  `plan_audit` receipt.
- **Further uncovered calls, scanned 2026-12-24** (read, not run; the scan
  matched call names, so an oddly named indirect call could be missing). No
  receipt is written for: slug suggestion, risk classification, roadmap
  references, direct source-split assessment, body sections and the step-split
  proposal (all `create.py`); the foundational-logic sweep
  (`foundational_logic.py`); intent proposal (`intent_proposal.py`);
  `suggest-gates` (`gates.py`); `jira` export (`jira.py`, which opens no run
  log); lessons equivalence (`lessons.py`); and detail lesson distillation
  (`detail.py`). Inside covered sites, a raised invoker writes no receipt in
  `run` mode (`launcher.py`), in `create`'s calls (`create.py:_invoke_or_fail`,
  which writes only `attempt_failed`) or on a candidate route's first attempt.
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
  `plan_tool/model_response_sidecar.py` is the shared leaf the migrated producers import. What remains is the open reconcile calls listed under Remaining slices and the uncovered completeness paths.
- **Origin:** observed 2026-09-03 while a candidate proposal completed its
  backend call but ended as `response-rejected`; its run log retained the
  outcome but not the parser reason or response evidence. The narrow candidate
  repair lands separately to avoid entangling the active create vertical.
  Seen again 2026-09-17 on Integration's `integration-aidlc-mvp` roadmap: two
  `--revise-feedback components:fb-1` runs ended `operation-rejected`, and
  `plan_tool/roadmap_revision_run.py` caught the `RevisionContractError`
  without logging its message; a 2026-09-17 `--from-stage 1` run ended `stage-invalid`
  in 13 ms with no reason recorded.
- **Status:** shipped slices: roadmap stages (2026-09-21), `create`, `detail` and candidate proposal and review (2026-12-01), the conceptual completeness audit under `--iterate` (2026-12-02), step-scoped reconcile (2026-12-03), seed materialization (2026-12-18), annotate (2026-12-18), `reconcile-plan` (2026-12-19), `verify-all` sweep/rollup (2026-12-19) and `--rollup --deep` bullets (2026-12-19), `reconcile-plan --refresh` (2026-12-20), completeness-audit drift auto-reconcile (2026-12-20), standalone `reconcile-plan-walk` follow-on `detail-reconcile` (2026-12-21), and nested completeness tail `plan_audit` on parent `detail` / `split` / `merge` (2026-12-21). The open reconcile calls and the uncovered completeness paths remain, each its own later plan.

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
  Reopen condition: this failure on plan-tool 1.x with the retained
  `.plan-tool/checkpoints/<slug>/create-distill-seed.json`, so the distilled
  body that repeats a title can be replayed. It is now a handled refusal that
  writes no crash log; the refusal text is in the run log's `run_end.error`.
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
  `manifest sweep`, `run`, `reconcile-plan` and `reconcile-code` all commit a
  footprint. A concurrent edit to a file
  the verb itself wrote is out of scope and is committed with the verb's change.
- **Fix:** a record of the paths the backend itself wrote would close it.
  Deliberately not specified here; it needs new footprint bookkeeping, which the
  scope fence of `commit-scoped-to-verb-footprint` excludes.
- **Approach:** `plan-tool` — the record's shape is a design decision.
- **Verification:** a path written by another process during the backend call is
  not in the step's commit.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** deferred from `commit-scoped-to-verb-footprint`, 2026-11-14 (from
  BACKLOG #209). `reconcile-code --commit` has the same gap over every path that becomes changed
  during the call (under `--all`, the whole sweep); the owner accepted it for that
  verb on 2026-12-22, and its help text says so.

### Failures after a replacement archive do not all report what moved

- **Files:** `plan_tool/create.py:_publish_create_plan`,
  `plan_tool/cli/authoring.py:_rollback_branch_collision`.
- **Symptom:** read in code, not reproduced. Only a skipped archive reports the
  plans already moved. A manifest, write or reparse error afterwards, or an
  interrupt, logs no `archived_paths`. Recovery also says it cleared a binding
  when `git config` could not remove it.
- **Fix:** carry the moved plans on every later exit, and report "cleared" only
  when `clear_binding` succeeds.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: either one met in use.

### Archiving silently skips a detail subfolder it cannot read

- **Files:** `plan_tool/sweep.py:_stage_plan_details`,
  `plan_tool/create.py:_copy_details_bundle_for_archive`.
- **Symptom:** found in review, not reproduced here. `rglob` passes over an
  unreadable folder, so staging does not fail. An unreadable subfolder is left
  out of the published copy; an unreadable or empty `plan-details/<slug>/`
  stages nothing, and `sweep` reports a missing `.tmp` path after moving the
  plan. Nothing is deleted that was not copied. A failed publish of the staged
  copy also leaves the plan archived with its detail folder behind.
- **Fix:** walk with an error callback that raises.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: an unreadable detail folder met in use.

### A failed `sweep` or `withdraw` plan move can leave a copy in `archive/`

- **Files:** `plan_tool/sweep.py:_move_plan_and_details`.
- **Symptom:** read in code, not reproduced. If writing the archived plan or
  removing the source fails, the partial or full copy stays and a rerun
  archives beside it.
- **Fix:** remove the copy while the source still exists.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: a stray archived copy met in use.

### `sweep` and `withdraw` end in a traceback when the manifest cannot be written

- **Files:** `plan_tool/sweep.py:archive_completed_plan`, `plan_tool/sweep.py:withdraw_plan`,
  `plan_tool/cli/manifest.py:_prompt_remove_missing`.
- **Symptom:** read in code, not reproduced. `remove_from_manifest` can raise `OSError`, and these callers catch
  only `CreateError`. The plan has already moved, so no report or commit follows and the entry dangles.
- **Fix:** catch `OSError` at those calls and report it as skipped.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: an unwritable manifest met in use.

### `sweep --dry-run` can promise an archive the real run refuses

- **Files:** `plan_tool/sweep.py:_archive_destination`.
- **Symptom:** read in code, not reproduced. With a read-only plans folder or a dangling `archive` link, the
  preview promises a move the real run then refuses and reports. The same happens for an unreadable or non-UTF-8
  plan-details file, which the preview never reads.
- **Fix:** refuse those cases in the preview, or say it does not test them.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: a wrong preview met in use.

### `withdraw` crashes after succeeding when `archive/` links outside the repository

- **Files:** `plan_tool/cli/manifest.py:cmd_withdraw`.
- **Symptom:** read in code, not reproduced. The plan moves and is deregistered, then `relative_to(repo_root)` on
  the resolved destination raises, so the command reports an unexpected error.
- **Fix:** print the absolute path when it is outside the root, as the sweep report does.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: a linked `archive/` met in use.

### Create replacement and source archives cross the publication lock boundary

- **Symptom:** collision replacement and source-chain archival can move plans
  in checkouts other than the one create holds. A replacement that cannot
  archive the old plan refuses before writing. No loss has been observed from
  these moves.
- **Scope for follow-up:** determine archive target ownership, replacement
  authorization, manifest cleanup, and operator-visible recovery. Include
  source classification changes and symlinked plan entries.
- **Part 03 dependency:** replacement creation remains outside stop-request
  participation until ownership is established. Check whether these writers
  can invalidate ownership claimed by new-plan creation.
- **Decision (2026-12-09, owner):** refuse and report. `create` changes only
  what it can show it owns inside the checkout it locked; a target in another
  checkout, occupied, or unreadable stops it before writing, naming the path.
  Locking every checkout a command might touch was rejected.
- **Decisions (2026-12-23, owner):** an approved replacement stays, for a
  readable plan inside the locked checkout. A source or provenance seed outside
  that checkout is read and left in place with a warning.
- **Route:** plan · **Readiness:** evidence-gated · **Tier:** architect.
  Evidence gate: an archive move in another checkout that loses or damages a file.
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
- **Decision (2026-12-09, owner):** refuse and report. `create` changes only
  what it can show it owns inside the checkout it locked; a target in another
  checkout, occupied, or unreadable stops it before writing, naming the path.
  Locking every checkout a command might touch was rejected.
- **Route:** plan · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: an occupant lost or wrongly displaced. An occupant is archived, not deleted.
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
- **Unpark when:** one of these routes is hit in use, or the `create`
  refuse-and-report plan needs it (parked 2026-12-09).
- **Route:** plan · **Readiness:** parked · **Tier:** architect.
- **Evidence:** shared writer-lock audit on 2026-12-04, including
  `docs/implementation-plans/plan-details/shared-plan-writer-lock/reports/20261204-210009-completeness.md`.

### Create recovery can leave an unreported empty plan stub

- **Symptom:** an interrupt between the exclusive open and the ownership record
  leaves an unreported empty stub and rolls back the binding. From audit
  reading; not reproduced.
- **Decision (2026-12-09, owner):** refuse and report. `create` changes only
  what it can show it owns inside the checkout it locked; a target in another
  checkout, occupied, or unreadable stops it before writing, naming the path.
  Locking every checkout a command might touch was rejected.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: reproduce the interrupt case.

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
  Reproduced 2026-12-09:
  with the plans folder listable but its entries not stat-able,
  `find_collisions` returned no collision for an existing plan and
  `_classify_created_artifact` returned none.
- **Decision (2026-12-09, owner):** refuse and report. `create` changes only
  what it can show it owns inside the checkout it locked; a target in another
  checkout, occupied, or unreadable stops it before writing, naming the path.
  Locking every checkout a command might touch was rejected.
- **Route:** plan · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: an unreadable entry met in use. The reproduction needs a folder
  that lists but cannot stat its entries, and a fresh create cannot overwrite.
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

### `plan-tool convergence` can read `converging` over a series that lacks evidence

- **Files:** `plan_tool/convergence_diagnosis.py` (`_VERDICT_RANK`),
  `tests/test_convergence_diagnosis.py`.
- **Symptom:** found by code review, read from the code. `converging` outranks
  `insufficient-history`, so an old stable series sets the headline over a newer
  short series on a changed plan.
- **Fix:** decide whether the headline should rank `insufficient-history` higher
  or name the series it speaks for.
- **Approach:** decision first.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** architect

### `plan-tool reconcile-plan --refresh` re-stamps grounding after a failed or unusable drift reconcile, so the next refresh reports the plan as still grounded

- **Files:** `plan_tool/auto_reconcile.py` (`run_auto_reconcile_on_drift` returns `total_findings` and skips a step whose `run_step` exits non-zero or raises a non-format `LauncherError`); `plan_tool/refresh.py` (`refresh_plan` re-stamps when `findings == 0`); `plan_tool/cli/review_cmd.py` (`_render_refresh`); `tests/test_refresh.py`; `tests/test_auto_reconcile.py`.
- **Symptom:** confirmed 2026-12-20 by reproduction. A grounded plan whose declared file then changes, with `run_step` stubbed to exit 1, prints `claude exited 1; skipping`, returns `findings 0`, writes `grounding.json` to the drifted fingerprint, and the next `refresh_plan` takes the no-drift fast path (`drifted False`). The same `findings == 0` restamp happens when an exit-0 reply has no usable findings block, because `extract_reconcile_recommendations` then yields none, and when `run_step` raises `LauncherError` before the invoker (confirmed by deleting a declared file's parent directory so path preflight fails). `invoker-raised` does not restamp, because the exception skips the tail. BACKLOG #68 already keeps the gate dirty when findings are pending; this path never records those findings.
- **Fix:** decide whether a skipped or unusable drift reconcile must leave the grounding sidecar unstamped, and whether `_render_refresh` must say the reconcile did not finish. Do not change receipt emission, spend-gated logging, or the pending-findings restamp rule from #68.
- **Approach:** `plan-tool` if the seam's return contract changes; `direct` if `refresh_plan` can observe the skip without that change.
- **Route:** plan · **Readiness:** decision-needed · **Tier:** experienced.
- **Origin:** `reconcile-plan-refresh-model-failure-receipts` code review pass 2, 2026-12-20. Pre-existing; the receipt slice kept the restamp rule unchanged.

### `claude_call_end` reports only the last turn's cache tokens, so multi-turn calls are undercounted several times over

- **Files:** `plan_tool/backend.py` (the `result` branch of the stream-line parser that builds `ClaudeRunStats`),
  `plan_tool/shell.py` (where the stats become the `claude_call_end` event), `plan_tool/run_log.py` (the event's
  token fields), and their focused parser and run-log tests.
- **Symptom:** `tokens_input`, `tokens_output`, `cache_creation_tokens` and `cache_read_tokens` on `claude_call_end`
  are copied from the stream's closing `result.usage`. For a call with many model turns that object carries the last
  turn's cache figures, not the call's total. Measured over one `create` (3 calls, 64 model turns): the longest
  call logged 933,743 cache-read tokens, while its saved stream shows 4,469,039 summed over its 62 assistant
  messages. Across the run the log showed 952,676 cache-read and 93,523 cache-write tokens; Bedrock counted
  4,487,972 and 189,134. Summing the stream's per-message usage (each message counted once) gives exactly
  4,487,972 and 189,134. Anything that prices or totals these events understates a long call, here by about 4.7x
  on cache reads.
- **Fix:** total the per-message `usage` from the stream's `assistant` events, counting each message id once (a
  message repeats across partial events), and report that total on the call-end event; keep the `result` figures
  for the last-turn fields if a consumer needs them, under distinct names. Decide whether `cost_usd` (taken from
  `total_cost_usd`) shares the problem by pricing the same call from the summed tokens; do not change it before
  that comparison. Pin the behavior with a stream fixture of several turns that share message ids.
- **Approach:** direct edit to the stream-line parser and call-end event, tested with a recorded multi-turn stream fixture; no prompt or schema change.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `experienced`.
  Evidence gate: whether the closing `result` also undercounts when Claude Code runs against the Anthropic API
  rather than Bedrock. The measurement above is Bedrock only.
  **Answered 2026-12-24, so the gate is met:** it does. In saved stream logs,
  `result.usage` cache reads differ by more than 1% from the per-message sum in
  9 of 767 multi-turn calls with non-Bedrock message ids and no subagent (the
  widest gap seen across all calls, 12,142,305 tokens). Far rarer than on the
  Bedrock run above. `plan-tool runs clear` deletes these streams.
- **Origin:** 2026-12-17 reconciliation of a `create` run against Bedrock's token counts.

### `claude_call_end` output tokens are about half of what Bedrock bills for the same call

- **Files:** same as the entry above.
- **Symptom:** over the same run the call-end events sum to 8,297 output tokens and Bedrock counted 16,043. The
  per-message output counts in the saved stream are partial (about 1 per message), so the stream cannot supply
  the missing figure. The cause is not established; extended thinking output that the closing `result.usage` omits is
  the first suspect.
- **Fix:** establish where the extra output tokens come from (a call with thinking off against the same
  comparison separates the hypotheses), then report the corrected figure or document the field as excluding it.
- **Approach:** measure first (one call with thinking off, one on, each against Bedrock's count), then change the field or its documentation.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `experienced`.
  Sequenced after the entry above, which shares its files and its comparison method.
- **Origin:** 2026-12-17, same run.

### `create` refuses a plan whose body repeats the guardrail headings, and a rerun replays the same refusal

- **Files:** `plan_tool/create.py` (body assembly and
  `_reject_repeated_concept_headings`), `plan_tool/prompts/distill-seed.md`.
- **Symptom:** observed 2026-12-22 on a `--from-existing` seed with unique
  headings. The distilled reply put `Risks`, `Acceptance criteria` and `Deferred`
  in `sections`, and `create` refused the assembled body because each appeared
  twice. Running the command again resumed the checkpoint, made no model call
  and printed the same error; a run from a clean tree succeeded.
- **Fix:** find which assembly step adds the second copy, and keep one owner for
  those sections. A refusal that a rerun cannot change should not leave a
  checkpoint that replays it.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `experienced`.
  Evidence gate: a stub reply that reproduces the refusal offline.

### `create --from-existing` refuses a seed when the model returns the guardrail sections beside `sections`

- **Files:** `plan_tool/prompts/distill-seed.md`, `plan_tool/create.py` (the
  check that returns "single-plan outcome must contain only `outcome`,
  `sections`, and `evidence_spans`").
- **Symptom:** observed once, 2026-12-21: for a seed with the three guardrail
  sections, Opus 4.6 returned their keys beside `sections`, again on the repair
  (which sees the first reply), and no plan was written. Sonnet 4.6 returned them
  correctly. The prompt says `sections` uses exactly eight keys and does not say
  where the optional keys go, and the repair request does not name them.
- **Fix:** state in the prompt that the guardrail keys go inside `sections`, and
  name the offending keys in the check's message. Do not accept them at the top
  level.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `experienced`.
  Evidence gate: a few runs per supported Claude model on one seed, recording
  where each puts the keys. A rejected reply is kept under
  `.plan-tool/parse-failures/<slug>/propose_distilled_seed-*` and named by a
  `parse_failure` run-log event.

### A long prompt still travels as one argument to `cursor` and `agy`

- **Files:** `plan_tool/backend.py` (`_cursor_batch_argv`, `_cursor_streaming_argv`, `_agy_transport`).
- **Symptom:** Linux caps one argument at 128 KiB, so a longer prompt fails to spawn with "Argument list too
  long". `claude` and `codex` send such a prompt on stdin. Not observed on these two backends.
- **Fix:** check that each CLI reads a prompt from stdin, then route long prompts through `_argv_or_stdin`.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `experienced`.
  Evidence gate: a long prompt on either backend, or the CLI's documented stdin form.
  **Seen 2026-12-24:** run logs hold `cursor` `backend_spawn` events with
  `prompt_bytes` over 131,072 (largest 166,105), on macOS, so the gate is
  met. No spawn failure on Linux is recorded.

### `create --from-existing` crashes on a source that is not UTF-8

- **Files:** `plan_tool/create.py:read_existing_description`,
  `plan_tool/reprocess.py`, `plan_tool/cli/authoring.py` (provenance seed).
- **Symptom:** found in review, not reproduced here. A source, archived
  predecessor or seed that is not UTF-8 ends in a traceback.
- **Fix:** report a decode error that names the file.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: such a file met in use.

## RISK

### `create`, `reprocess` and the apply revert write plan files in place

- **Severity:** RISK
- **Files:** `plan_tool/create.py` (the `write_text` calls on the plan file),
  `plan_tool/reprocess.py`, and `plan_tool/launcher.py`'s apply-revert helpers
  (`_restore_text_files` and its after-exception sibling).
- **Symptom:** read in code, not reproduced. These writes bypass `write_plan`, so
  an interrupt during one can leave the plan truncated.
- **Fix:** publish them through `parser.publish_plan_bytes`, or record why a
  first write does not need it.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: a truncated plan file seen after an interrupt.

### A failed `split` can leave the split step's own detail body in `archive/` when a downstream file takes its name

- **Severity:** RISK
- **Files:** `plan_tool/detail.py:_migrate_downstream_details_after_split`.
- **Symptom:** read in code, not reproduced. The downstream collision archive is
  not journaled because the file is assumed to be an orphan. A hand-edited plan
  whose split target points at a downstream step's destination name breaks that,
  and a later interrupt or failed write does not restore it.
- **Fix:** journal that archive too, as the merge path does, or show the target
  can never own the destination.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: a detail body found only in `archive/` after a failed `split`.

### A repository Git refuses to open gets no retry guard, so a failed backend call can be re-run over its own edits

- **Severity:** RISK
- **Files:** `plan_tool/git_state.py:make_partial_mutation_retry_guard`.
- **Symptom:** when the baseline read fails and `git rev-parse --show-toplevel`
  fails too (dubious ownership, or a spawn error that hits both calls), the
  directory is treated as a non-git tree and the backend retry runs unguarded.
  Found by code review; no failure has been observed.
- **Not the fix:** searching for `.git` entries in Python. It was tried and
  dropped: it disagrees with Git's discovery rules and can raise
  `PermissionError` on an unsearchable `.git`.
- **Fix:** none chosen. It needs a way to ask Git "is there a repository here"
  that does not fail for the same reason the status read did.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: a retried backend call in a repository Git refuses to open.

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
- **Approach:** direct if the prompt remains. Iteration part 04 shipped
  2026-12-07 (`iteration-04-uncapped-loops`) and left `handle_drift_collision`
  on the completeness-audit path. Decide whether this `--json` stdout case
  still needs its own fix.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced

### A detail-reconcile sub-walk that was quit or fully skipped still records its outer finding as applied

- **Files:** `plan_tool/cli/review_actions.py` (`_dispatch_detail_reconcile`,
  `_clear_sub_walk_marks`), `plan_tool/cli/reconcile.py`
  (`_walk_with_reconcile_phase`), `tests/cli/test_review_actions.py`.
- **Symptom:** found by code review, read from the code. The nested walk's result
  (quit early, every sub-finding skipped or failed) is dropped, so the finding that
  dispatched it is recorded `applied` and the next walk pre-skips it. The saved
  sub-report still holds the open findings and resumes with `reconcile-plan-walk`.
  A `detail` dispatch skipped with `already exists` is likewise recorded `skip`
  though the desired end state holds.
- **Scope for follow-up:** decide whether the outer finding should follow the
  sub-walk's outcome (quit or nothing applied reads `skip`) and whether an
  already-present detail reads resolved; then pin the choice in both dispatches.
- **Route:** direct · **Readiness:** decision-needed · **Tier:** experienced.

### An escalated split lists no stale step references

- **Labels:** Route `direct` · Readiness `evidence-gated` · Tier `experienced`
- **Files:** `plan_tool/launcher.py` (`escalate_to_split`),
  `plan_tool/detail.py` (`_handle_phase_b_splits`).
- **Symptom:** A split applied by `detail --split` or the review walk renames and
  renumbers detail files without listing the `step N` references that moved.
- **Fix:** Report once per command from one composed old-to-new map. A report per
  split is wrong when a command splits twice: the second reads prose that still
  carries the first split's old numbers.
- **Approach:** direct.
- **Also missing:** these paths print no old-to-new step numbers either.
- **Reopen condition:** someone misses a reference after a split applied from a
  finding or by `detail --split`.

### A run-log event over 4096 bytes raises and can abort `create`

- **Files:** `plan_tool/run_log.py` (`_append_event_line`),
  `plan_tool/create.py` (the `propose_distilled_seed` `phase_end`).
- **Symptom:** `dropped_references` is an unbounded list on one event. A
  `RunLogWriter` given 95 distinct `Section N` references raises
  `RunLogLineTooLarge` (4177 bytes); 90 are written. The call sits in a `finally`
  with no guard, so `create` would fail there. Reproduced at the writer on
  2026-12-22; no real seed with that many references is known.
- **Fix:** bound the list and record its full count, as other capped lists in the
  run log do.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `beginner`.
  Evidence gate: a real seed that reaches the cap, or the next change to this
  event.

### A rate-limit wait can outlast a short-lived backend credential

- **Files:** `plan_tool/shell.py`, `plan_tool/claude_errors.py`
  (`DEFAULT_RATE_LIMIT_FALLBACK_SECONDS`).
- **Symptom:** a refusal with no reset time waits 3600 seconds. Observed once,
  2026-12-18: a Codex run on Bedrock waited the hour, and its one-hour key had
  expired when it retried.
- **Fix:** decide whether a refusal with no reset time should wait that long, or
  whether an authentication failure after a wait should say the credential may
  have expired during it.
- **Route:** `direct` · **Readiness:** `evidence-gated` · **Tier:** `experienced`.
  Evidence gate: a second occurrence.

### `merge` confirms, and `--dry-run` previews, a change an unusable `archive/` then refuses

- **Files:** `plan_tool/detail.py:split_step`, `merge_steps`; `plan_tool/cli/authoring.py:cmd_merge`.
- **Symptom:** read in code, not reproduced. The archive folder check runs only on the real run, so
  `merge` and the review walk ask for confirmation first, and both `--dry-run` previews succeed.
  The check also covers only bodies to be archived, so a read-only detail folder whose only moves
  are downstream renames is still refused after the intent offer.
- **Fix:** run the check before the dry-run return, and in `cmd_merge` before it confirms; include
  the folders of rename sources.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: an unusable `archive/` met in use.

### `merge` can leave a folded detail file outside `archive/` without saying so

- **Files:** `plan_tool/detail.py:merge_steps`.
- **Symptom:** read in code, not reproduced. With an unusable `archive/` and no body the merged step
  could adopt, the merge succeeds and the member bodies stay in place with no message.
- **Fix:** warn with the path when `_archive_existing_detail` returns `None` for a file that exists.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: an unusable `archive/` met in use.

### A review-walk merge can fold the plan and then end in an error without recording it

- **Files:** `plan_tool/detail.py:merge_bridge`.
- **Symptom:** read in code, not reproduced. The apply branch catches `DetailError` and `OSError`;
  re-authoring can raise `DetailFormatError` for another step's detail file after the fold is saved.
- **Fix:** catch it there and report `applied` with `apply_error` when the fold persisted.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: an unsupported detail file met during a walk merge.

### A refused merge can lose its reason, or crash, in the review walk and `merge`

- **Files:** `plan_tool/detail.py:merge_bridge`, `plan_tool/cli/authoring.py:cmd_merge`.
- **Symptom:** read in code, not reproduced. The walk shows a generic guess for a `DetailError`
  refusal such as a path clash; `merge` reports an unreadable member body as an unexpected error.
- **Fix:** set `apply_error` on the `DetailError` outcome; handle `OSError` in `cmd_merge`.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** beginner.
  Evidence gate: either refusal met in use.

### Quitting a nested reconcile walk still counts the outer finding as applied

- **Files:** `plan_tool/cli/review_actions.py`.
- **Symptom:** read in code, not reproduced. The nested walk's quit, or every sub-apply refused, is
  ignored: the outer finding records `applied`, and an `aa` answer turns apply-all on.
- **Fix:** pass the nested result back and count the outer finding as not applied.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: a quit or fully refused nested walk met in use.

### `aa` after `r` can report an applied finding as not applied

- **Files:** `plan_tool/review_walk.py`.
- **Symptom:** read in code, not reproduced. After `r` lands an edit, `aa` runs the action again;
  a second run with nothing to change records `skip` and leaves apply-all off.
- **Fix:** remember that `r` landed the edit and count the finding as applied.
- **Route:** direct · **Readiness:** evidence-gated · **Tier:** experienced.
  Evidence gate: the sequence met in use.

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
