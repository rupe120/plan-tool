> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Document seed-materialization `model_failure_receipt` producers

<!-- plan-tool:detail-format-version: 1 -->

## Summary

After steps 1–2 land receipt emission in `plan_tool/roadmap.py:_materialize_plan_seed`, this step makes that producer discoverable in the same places as earlier receipt slices: a new producer paragraph in `DATA_CONTRACT.md` § `ModelFailureReceipt`, matching extensions in the roadmap seed-action redaction passage, `docs/OPERATIONS.md`, and `RUNBOOK.md`, plus `changelog.d/seed-materialize-model-failure-receipts.md`. It also updates the `BUG_BACKLOG.md` entry **Model-backed commands do not share one complete terminal failure receipt** with a dated shipped-slice line and narrows **Files**, **Symptom**, and **Remaining slices** so seed materialization is no longer open work. No production code or tests change here; open the landed modules and tests at HEAD and copy spellings from them, not from this plan.

## Table of Contents

- [Summary](#summary) — What gets documented and where.
- [Why](#why) — Why docs and backlog bookkeeping belong in their own step.
- [Input](#input) — Contracts and symbols this step describes after steps 1–2.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list and edit shape per file.
- [Implementation](#implementation) — Required doc content and a workable approach.
- [Tests](#tests) — Non-code verification checklist.
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions.
- [References](#references) — Authoritative docs and in-repo precedents.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Work intentionally not in this step.

## Why

Steps 1–2 wire `record_model_failure_receipt` on `--materialize` and `--refresh-seeds` when `_MaterializationObserver` is attached, but operators and future authors still learn producer shape from `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md`. Those files already list `create`, `detail`, completeness, reconcile, and run receipts; seed materialization is missing, so a failed draft-seed call is easy to misread as “no evidence” even when `attempt_failed` and `claude_call_*` rows exist. The parent backlog entry still names `_materialize_plan_seed` as remaining work; recording the shipped slice and trimming **Files** / **Symptom** / **Remaining slices** keeps triage honest without reopening **Approach**, **Seed**, or **Not this effort**.

## Input

- **Step 1 outcome** — `plan_tool/roadmap.py:_materialize_plan_seed` calls `record_model_failure_receipt` after `materialization_observer.candidate_failed(...)` on invoke, parse, and gate branches when `materialization_observer` is not `None`, passing `slug`, `materialization_observer._phase` (for example `seed-materialize:<plan-id>`), 1-based `seed_attempt`, `failure_kind` as `reason`, and the raw `reply`. Gate branches use the helper’s default `retain_response=True` (no `retain_response=False`, unlike fresh-stage gates). Confirm call sites at HEAD before writing prose.
- **Step 2 outcome (advisory)** — After step 2 lands, the new receipt class in `tests/test_roadmap.py` pins redaction, disposition, gate retention, observer-less behavior, exhaustion, and one `refresh_roadmap_seeds` path. At HEAD before that landing, cite the existing `tests/test_roadmap.py:TestMaterializePlanSeed` and `tests/test_roadmap.py:TestFreshStageModelFailureReceipts` seams. Cite test names in `RUNBOOK.md` only as optional cross-checks, not as doc requirements.
- **Shared receipt contract** — `DATA_CONTRACT.md` § `ModelFailureReceipt` (field table and existing producer paragraphs). Sidecar layout uses `plan_tool/model_response_sidecar.py:store_model_response_sidecar` with `producer_slug=f"_roadmap/{slug}"` and `receipt_identity=f"{run_id}-{phase}-attempt{attempt}"` from `plan_tool/roadmap.py:record_model_failure_receipt`.
- **Reason strings** — Read at HEAD from `plan_tool/roadmap.py`: `FAILURE_INVOKE` (`"invoke"`), `FAILURE_PARSE` (`"parse"`), `FAILURE_GATES` (`"gates"`). The receipt `attempt` must match the run log’s 1-based `seed_attempt` for that row, not `backend_attempt`.
- **Command owners** — `plan_tool/cli/roadmap_cmd.py:_cmd_roadmap_materialize_owned` and `plan_tool/roadmap.py:_refresh_roadmap_seeds` / `_materialize_seed_rows` open the run logger and construct `_MaterializationObserver` per row. A direct `materialize_plan_seed` call with no observer writes no receipt (`record_model_failure_receipt` no-ops when `run_logger` is `None`).
- **Seed-action lifecycle** — `DATA_CONTRACT.md` § `Roadmap seed-action context and lifecycle` and `docs/OPERATIONS.md` § `Roadmap seed actions` already describe phases, `seed_attempt`, redaction, and outcomes; this step adds receipt/sidecar facts without new event types or redaction exceptions for raw reply text in JSONL.
- **Landings win** — If any constant, path segment, or field name in this detail disagrees with the modules above, the module wins.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/seed-materialize-model-failure-receipts.md` — User-facing **Added** bullet under `changelog.d/README.md` conventions (mirror `changelog.d/completeness-audit-failure-receipts.md` / `changelog.d/reconcile-model-failure-receipts.md` tone).
- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — (1) Add one **bold producer paragraph** in § `ModelFailureReceipt` after the step-scoped reconcile paragraph and before the shared “Every sidecar above…” credential warning. (2) Extend § `Roadmap seed-action context and lifecycle` seed-action redaction prose: receipts are allowed redacted byte identity in JSONL; raw replies stay off JSONL and, when retained, live only under the sidecar path named on the receipt.
  - `docs/OPERATIONS.md` — (1) Extend the `model_failure_receipt` event bullet in the run-log catalog (the long producer list near `model_failure_receipt` — redacted evidence…). (2) Add a short receipt sentence in § `Roadmap seed actions` pointing at the DATA_CONTRACT anchor for full field rules.
  - `RUNBOOK.md` — In workflow § “Cross-check against the parse-failure archive” (the block that already covers `parse_failure`, completeness, and reconcile receipts), add a subsection for `roadmap --materialize` and `--refresh-seeds`: JSONL grep, phase/attempt/reason, sidecar path under `.plan-tool/parse-failures/_roadmap/<roadmap-slug>/`, distinction from `attempt_failed` (no reply bytes), and that gate failures keep sidecars without a `gate_violations` partner.
  - `BUG_BACKLOG.md` — Under **Model-backed commands do not share one complete terminal failure receipt**: add **Seed materialization slice shipped** dated line; narrow **Files**, **Symptom**, and **Remaining slices** per plan; update **Status** and the **Route** readiness sentence so neither still counts seed materialization as open. Do **not** edit **Remaining follow-ups**, **Not this effort**, **Approach**, or **Seed**.

## Implementation

### `DATA_CONTRACT.md`

- **`ModelFailureReceipt` producer paragraph** — One paragraph, same shape as the **`create` emits** / **Step-scoped reconcile emits** blocks. It must state:
  - **Producer site:** `plan_tool/roadmap.py:_materialize_plan_seed`, reached from `roadmap --materialize` and `--refresh-seeds` via `_materialize_seed_rows` when `_MaterializationObserver` is attached.
  - **`phase`:** `seed-materialize:<plan-id>` (the plan row id, not the roadmap slug).
  - **`attempt`:** 1-based `seed_attempt` for that row (same value as `seed_attempt` on seed-action context fields and on `attempt_failed` for that rejection).
  - **`reason`:** closed set `invoke`, `parse`, `gates` (the `FAILURE_*` constants — confirm strings at HEAD).
  - **Sidecar directory:** `.plan-tool/parse-failures/_roadmap/<roadmap-slug>/` with identity `{run_id}-{phase}-attempt{attempt}` (wording consistent with `record_model_failure_receipt`).
  - **Gate retention:** rejected gate replies use default retention (`written` / `not-retained` / `no-response` / `write-failed` per shared rules); materialization does **not** emit `gate_violations` and does **not** pair gate receipts with `not-retained` the way fresh-stage `_run_stage` does with `retain_response=False`.
  - **Observer gate:** receipt only when a run logger is attached through `_MaterializationObserver` (CLI materialize/refresh paths). No receipt for observer-less `materialize_plan_seed` calls.
  - **Out of scope for the paragraph:** pre-loop stack-citation exhaustion before any model call (no receipt by design).
  - **Outcome invariant:** sidecar or receipt write failure does not change `RoadmapSeedMaterializeResult`, refresh report, lifecycle `run_end.outcome`, or exit code (same “best-effort diagnostic” stance as other producers).
- **Seed-action redaction passage** (same § `Roadmap seed-action context and lifecycle`, the “Seed-action logs are redacted by contract” bullets) — Add that JSONL may include `model_failure_receipt` with redacted `response_bytes`, `response_sha256`, `sidecar_disposition`, and optional `sidecar_path` only; it still must not include prompts, seed bodies, reply text, reply heads, validation prose, `failure_detail`, or transcripts. Clarify that gate-rejected drafts may still be retained on disk via sidecar while staying out of JSONL.

**Rejected alternative:** a new H3 under `ModelFailureReceipt` only for roadmap — the file’s pattern is bold inline producer labels; follow that.

### `docs/OPERATIONS.md`

- **Producer list bullet** — Append `roadmap --materialize` and `--refresh-seeds` to the enumerated producers on the `model_failure_receipt` line (after reconcile / before or beside `run`, matching reading order used today). Mention phase prefix `seed-materialize:`, reasons `invoke` / `parse` / `gates`, attempt = `seed_attempt`, sidecar under `_roadmap/<roadmap-slug>/`, no `gate_violations`, receipt only with the command run logger.
- **`### Roadmap seed actions`** — After the existing redaction bullets, add 2–3 sentences: rejected model replies also emit `model_failure_receipt`; correlate with `attempt_failed` by `(phase, attempt)`; full field rules link to `DATA_CONTRACT.md#modelfailurereceipt` (verify anchor after edit) and seed lifecycle link stays `…#roadmap-seed-action-context-and-lifecycle`.

**Already partially present:** § `Roadmap seed actions` exists without receipt wording; treat the OPERATIONS heuristic hit as lifecycle-only, not producer documentation.

### `RUNBOOK.md`

- **Placement** — Extend § “4. Cross-check against the parse-failure archive” immediately after the reconcile receipt paragraph and before “5. Clean up when you're done”.
- **Operator steps** — Bullets or short bash examples:
  - Run logs live under `.plan-tool/runs/<roadmap-slug>/` for these commands (same slug as other roadmap runs).
  - `grep model_failure_receipt .plan-tool/runs/<slug>/<run_id>.jsonl` — `plan-tool runs show` may omit `reason` / `sidecar_path` (same note as completeness/reconcile).
  - Filter receipts with `"phase": "seed-materialize:<plan-id>"`; `attempt` is the 1-based seed correction attempt.
  - When `sidecar_disposition` is `written`, `cat` the repo-relative `sidecar_path` under `.plan-tool/parse-failures/_roadmap/<slug>/`.
  - **Materialize vs refresh:** both share the same receipt shape; refresh runs multiple `seed-materialize:<plan-id>` phases in `PlansArtifact.plans` order — mention multi-row grep when batching.
  - **Contrast fresh-stage roadmap runs:** do not tell operators to look for `gate_violations` on seed materialize; gate diagnosis is in the sidecar plus refresh report / CLI result, not a structured `gate_violations` event.
  - **Recovered failures:** a receipt on attempt 1 with a later successful attempt is normal (same story as `attempt_failed` + success elsewhere in the file).

### `changelog.d/seed-materialize-model-failure-receipts.md`

```markdown
### Added

- `plan-tool roadmap --materialize` and `--refresh-seeds` record a redacted
  `model_failure_receipt` in the run log for each rejected draft-seed model
  reply, and keep the reply locally when retention applies.
```

(Adjust wording only if product naming in adjacent changelog fragments differs.)

### `BUG_BACKLOG.md`

- **Add** (after an existing shipped-slice line, same style as **Reconcile slice shipped 2026-12-03:**):

  **Seed materialization slice shipped 2026-12-18:** `roadmap --materialize` and `--refresh-seeds` emit the shared receipt from `_materialize_plan_seed` when a run logger is attached (`_MaterializationObserver`), with `phase` `seed-materialize:<plan-id>`, `attempt` equal to 1-based `seed_attempt`, `reason` one of `invoke` / `parse` / `gates`, and sidecars under `.plan-tool/parse-failures/_roadmap/<roadmap-slug>/`. Gate rejections retain replies via the default sidecar retention path; there is no `gate_violations` row. Diagnostic write failure does not change materialize or refresh results.

- **Files** — Remove `plan_tool/roadmap.py` (`_materialize_plan_seed`) and seed-focused run-log tests from the leading scope list; keep annotate orchestrators, the open reconcile call owners, uncovered completeness paths, and their tests (match the plan’s **Out of scope** list for what stays open).
- **Symptom** — Remove seed materialization from the symptom enumeration; lead with annotate, the open reconcile calls, and the uncovered completeness paths.
- **Remaining slices** — Remove seed materialization; leave annotate, the open reconcile call bullet list, and the separate **Remaining follow-ups, uncovered completeness paths** section untouched.
- **Status** — Add seed materialization to the shipped-slices clause with date 2026-12-18; remaining work is annotate, open reconcile calls, and uncovered completeness paths.
- **Do not edit:** **Remaining follow-ups**, **Not this effort**, **Approach**, **Seed** bodies.

### Constraints and gotchas

- **No new vocabulary** — Do not invent new `reason` values, dispositions, path prefixes, or JSONL fields; describe what `record_model_failure_receipt` already emits.
- **Do not document other roadmap receipt producers** — Fresh-stage, bounded-feedback, and `--revise-feedback` receipts stay as they are; BACKLOG text explicitly defers documenting earlier roadmap-stage producers beyond this one paragraph.
- **Forward tense** — Describe current behavior after step 1 ships; no changelog-style “used to lack receipts” in `DATA_CONTRACT.md` / `OPERATIONS.md` / `RUNBOOK.md`.
- **Link hygiene** — After heading edits, `rg` inbound anchors (`#modelfailurereceipt`, `#roadmap-seed-action-context-and-lifecycle`) from `docs/` and `RUNBOOK.md`.
- **Depends on 1, 2** — If step 1 is not on the branch yet, still author docs to match step 1’s detail and tests; note in the PR handoff that docs land with or immediately after step 1.

## Tests

This step is **non-code** (`change_type: non-code`); the test-authoring gate does not apply. Use the checklist in the next subsection instead of pytest.

### Verification (non-code step)

1. **`DATA_CONTRACT.md`** — `rg -n 'seed-materialize' DATA_CONTRACT.md` shows hits in both § `ModelFailureReceipt` and § `Roadmap seed-action context and lifecycle`; producer paragraph names `_materialize_plan_seed`, three reasons, `_roadmap/<roadmap-slug>/`, observer-only emission, and no `gate_violations`.
2. **`docs/OPERATIONS.md`** — The `model_failure_receipt` catalog bullet lists materialize/refresh; § `Roadmap seed actions` mentions receipts and links to DATA_CONTRACT.
3. **`RUNBOOK.md`** — Materialize/refresh receipt instructions exist under the parse-failure cross-check section; sidecar path uses `_roadmap/` and `seed-materialize:` phases.
4. **`changelog.d/seed-materialize-model-failure-receipts.md`** — File exists with `### Added` and user-facing wording (no internal symbol soup).
5. **`BUG_BACKLOG.md`** — Shipped-slice line dated 2026-12-18 present; **Files** / **Symptom** / **Remaining slices** no longer treat seed materialization as open; the **Route** readiness sentence no longer counts seed materialization among remaining producers; **Approach**, **Seed**, **Not this effort**, and **Remaining follow-ups** unchanged (diff-only review).
6. **Symbol grounding** — `rg -n 'FAILURE_INVOKE|FAILURE_PARSE|FAILURE_GATES' plan_tool/roadmap.py` matches documented `reason` spellings.
7. **No line-number citations** — Grep the five touched paths for `` `:digit` `` line-anchor patterns in new prose (should be absent).
8. **`uv run pytest -m "not integration" tests/test_data_contract.py -q`** — Still passes if that module drift-checks DATA_CONTRACT excerpts (run if present; skip with note if the file has no such test).

## Acceptance criteria

- `DATA_CONTRACT.md` § `ModelFailureReceipt` includes a seed-materialization producer paragraph with `phase` `seed-materialize:<plan-id>`, `attempt` tied to 1-based `seed_attempt`, `reason` in `{invoke, parse, gates}`, sidecar under `.plan-tool/parse-failures/_roadmap/<roadmap-slug>/`, gate replies retained via default sidecar behavior, no `gate_violations`, and receipt emission only when a run logger is attached.
- `DATA_CONTRACT.md` § `Roadmap seed-action context and lifecycle` states that `model_failure_receipt` is allowed in JSONL with redacted byte identity and disposition while raw reply content remains off JSONL.
- `docs/OPERATIONS.md` lists materialize/refresh in the `model_failure_receipt` producer enumeration and summarizes receipts in § `Roadmap seed actions` with a link to DATA_CONTRACT.
- `RUNBOOK.md` explains how to read materialize/refresh receipts and sidecars (JSONL grep, `sidecar_path`, multi-row refresh, contrast with `gate_violations`).
- `changelog.d/seed-materialize-model-failure-receipts.md` exists with an **Added** entry for the user-visible behavior.
- `BUG_BACKLOG.md` entry **Model-backed commands do not share one complete terminal failure receipt** has the **Seed materialization slice shipped 2026-12-18** line; **Files**, **Symptom**, and **Remaining slices** exclude seed materialization; the **Route** readiness sentence no longer counts seed materialization among remaining producers; **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** are byte-unchanged aside from incidental whitespace.
- Verification checklist items 1–7 pass at review time.

## References

- [DATA_CONTRACT.md — `ModelFailureReceipt` and roadmap seed-action lifecycle](DATA_CONTRACT.md) — Field table, disposition rules, and seed-action context to extend.
- [docs/OPERATIONS.md — run-log catalog and Roadmap seed actions](docs/OPERATIONS.md) — Producer list and operator-facing seed-action summary.
- [RUNBOOK.md — parse-failure and receipt cross-check workflow](RUNBOOK.md) — Placement precedent for completeness and reconcile receipts.
- [changelog.d/completeness-audit-failure-receipts.md](changelog.d/completeness-audit-failure-receipts.md) — Fragment shape for a receipt slice.
- [changelog.d/reconcile-model-failure-receipts.md](changelog.d/reconcile-model-failure-receipts.md) — Fragment shape for a reconcile receipt slice.
- `plan_tool/roadmap.py` — `record_model_failure_receipt`, `_materialize_plan_seed`, `_materialize_seed_rows`, `_MaterializationObserver`, `FAILURE_INVOKE`, `FAILURE_PARSE`, `FAILURE_GATES`.
- `plan_tool/model_response_sidecar.py` — `store_model_response_sidecar`.
- `tests/test_roadmap.py` — `TestFreshStageModelFailureReceipts` (gate `not-retained` contrast) and `TestMaterializePlanSeed`; step 2 adds the materialize receipt class after it lands.
- `docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/01-plan-tool-roadmap-py-materialize-plan.md` — Step 1 emission contract.
- `docs/implementation-plans/plan-details/seed-materialize-model-failure-receipts/02-deterministic-receipt-coverage-tests.md` — Step 2 test matrix for RUNBOOK cross-refs.

## Applicable guardrails

- **Plan intent** — Docs describe receipt delivery only; they must not imply new gates, exit-code changes, or verification keyed on receipts.
- **Step intent** — Discoverability and backlog bookkeeping only; no production or test edits in this step’s file list.
- **Scope guardrails** — Do not add raw reply or prompt text to documented JSONL examples; do not change documented materialize/refresh results, lifecycle outcomes, or exit codes; do not extend fresh-stage, bounded-feedback, or local-revision producer docs beyond noting materialize’s different gate retention; do not add new receipt fields, dispositions, or stores.
- **Audit guardrails** — Documentation must not treat missing receipts at out-of-scope producers or at pre-loop stack-citation refusal as gaps for this slice.
- **Out of scope** — Do not document annotate, open reconcile calls, or uncovered completeness paths here except as still-open backlog text; do not add `gate_violations` to materialization or alter fresh-stage `not-retained` policy in prose.

## Deferred

- **Annotate and remaining reconcile / completeness producers** — Still open per the narrowed `BUG_BACKLOG.md` entry; each needs its own plan slice.
- **Documenting fresh-stage / bounded-feedback / `--revise-feedback` roadmap receipts in RUNBOOK** — Explicitly out of this plan’s doc scope except where RUNBOOK contrasts `gate_violations` with seed materialize.
- **BACKLOG #332 (run logger on more commands)** — Unchanged; direct `materialize_plan_seed` without a logger remains receipt-less.
- **Consolidating `record_model_failure_receipt` with `launcher._record_step_failure_receipt`** — Backlog “do-not-merge look-alike”; not part of this documentation step.
