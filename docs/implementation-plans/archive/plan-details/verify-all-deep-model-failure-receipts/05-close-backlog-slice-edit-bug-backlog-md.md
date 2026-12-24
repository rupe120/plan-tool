> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Close the verify-all deep bullet slice in BUG_BACKLOG.md

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This non-code step updates the `BUG_BACKLOG.md` entry **Model-backed commands do not share one complete terminal failure receipt** so it reflects that logged `verify-all --rollup --deep` per-bullet failures now emit the shared `model_failure_receipt` contract (steps 1–4). The edit adds one new dated **shipped** bullet, tightens the existing **Verify-all slice shipped 2026-12-19** line to rollup-only scope, and removes `_run_deep_for_step` from the open-work inventory in **Files**, **Remaining slices**, **Route**, and **Status**. **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** stay verbatim; the entry stays in the backlog because other producers are still open.

## Table of Contents

- [Summary](#summary) — Outcome and touch list at a glance.
- [Why](#why) — Why backlog bookkeeping is part of shipping this slice.
- [Input](#input) — What steps 3–4 must have landed before this edit.
- [Files (creates vs edits)](#files-creates-vs-edits) — Single file, named subsection targets.
- [Implementation](#implementation) — How to edit each backlog field without drifting siblings.
- [Tests](#tests) — Reviewer-runnable checks (non-code).
- [Acceptance criteria](#acceptance-criteria) — Observable done conditions.
- [References](#references) — Contracts this entry must stay aligned with.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Work this step must not touch in the same entry.

## Why

The cross-command receipt backlog entry is the durable tracker for which model-backed producers still lack a terminal `model_failure_receipt`. After steps 1–2 ship emission in `plan_tool/launcher.py:_run_deep_for_step`, step 3 pins CLI behavior, and step 4 updates operator docs, leaving the entry saying “`--rollup --deep` per-bullet calls remain open” misleads audits and future plans into redoing work that already merged. This step closes only the deep-bullet slice in prose; it does not resolve the remaining reconcile or completeness producers the same entry lists elsewhere.

## Input

- **Depends on step 3** — Logged `plan-tool verify-all --rollup --deep` (and aliases sharing `_cmd_verify_body`) must record bullet failure receipts in `tests/cli/test_review_cmds.py:TestVerifyAllCmdRunLogReceipts` per step 3’s acceptance criteria. Do not edit the backlog to claim the slice if those tests are not green on the commit you are documenting.
- **Depends on step 4** — `DATA_CONTRACT.md` § `ModelFailureReceipt`, `docs/OPERATIONS.md`, `RUNBOOK.md`, and `changelog.d/verify-all-deep-model-failure-receipts.md` must describe bullet producers under `verify_rollup` with reasons `invoke`, `invoker-raised`, and `parse` and identity `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1`. On disagreement between this detail and disk, **landed docs win** — read step 4’s files and mirror their contract in the new shipped bullet.
- **Entry anchor** — The target is the `###` heading **Model-backed commands do not share one complete terminal failure receipt** in `BUG_BACKLOG.md` (starts near the **Files** bullet that names `plan_tool/launcher.py` `_run_deep_for_step` today).
- **Ship date** — Use the date the plan’s code and docs actually merge (one `YYYY-MM-DD` on the new bullet). Do not invent a date that predates the deep-bullet implementation.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `BUG_BACKLOG.md` — one entry only, subsections below:
    - Add a new **shipped-slice** bullet (after **Verify-all slice shipped 2026-12-19**, before **Remaining slices**).
    - Revise **Verify-all slice shipped 2026-12-19** (remove the clause that deep per-bullet calls remain open).
    - Narrow **Files** (drop `_run_deep_for_step` from the open-reconcile owner list; keep `apply_finding` and all completeness-path owners).
    - Narrow **Remaining slices** (remove the `_run_deep_for_step` / per-bullet `--rollup --deep` sub-bullet).
    - Update **Route** readiness prose (remaining work must not imply `--deep` bullets are still open).
    - Update **Status** (count deep bullets as shipped; do not list `--deep` among remaining producers).
    - Leave **Symptom** unchanged unless it still names deep work explicitly after the edits above (at HEAD it only points at **Remaining slices**).
    - Copy **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** unchanged.

## Implementation

### Design choice

- **Split rollup vs deep in shipped history** — Keep **Verify-all slice shipped 2026-12-19** as the rollup/`run_all_done_steps` record and add a separate dated bullet for `--rollup --deep` bullets. **Rejected:** folding deep into the 2026-12-19 bullet only — that date is already tied to sweep/rollup in **Status** and would blur two producer surfaces with different reasons and sidecar stems.

### New shipped-slice bullet (add)

- Place it immediately after **Verify-all slice shipped 2026-12-19** and before **Remaining slices**.
- **Bold label (one way):** `**Verify-all --rollup --deep` bullet slice shipped <YYYY-MM-DD>:**` — match the tone of sibling bullets such as **Reconcile-plan slice shipped 2026-12-19**.
- **Content must match landed behavior** (transcribe from step 2 code and step 4 docs, do not invent fields):
  - **Surface:** logged `plan-tool verify-all --rollup --deep` and `reconcile-all` / `review-all` / `verify` aliases when they run the rollup worker with `--deep` (`plan_tool/cli/review_cmd.py:_cmd_verify_body` → `plan_tool/launcher.py:verify_plan` → `plan_tool/launcher.py:_run_deep_for_step`).
  - **Phase:** `verify_rollup` (same as rollup when the CLI threads it).
  - **Reasons:** `invoke`, `invoker-raised`, `parse` — not `malformed-findings`.
  - **Attempt:** `1`.
  - **Sidecars:** under `.plan-tool/parse-failures/<plan-slug>/` with `{run_id}-verify-all-step{NN}-bullet{MM}-attempt1` (1-based, zero-padded bullet index).
  - **No receipt** when `_verify_all_failure_receipt_enabled` is false (no/incomplete logger, `--dry-run`, skipped deep because reconcile failed, parseable `PASS` / `FAIL` / `UNKNOWN` bullet replies).
  - **Diagnostic write failure does not change command outcome** — same closing constraint as sibling shipped bullets.

### Revise **Verify-all slice shipped 2026-12-19**

- Keep rollup scope: `run_all_done_steps`, phases `review_sweep` / `verify_rollup`, reasons `invoke` / `invoker-raised` / `malformed-findings`, identity `{run_id}-verify-all-step{NN}-attempt1`, dry-run / usable-findings / incomplete-logger exclusions.
- **Remove** the trailing clause: `` `--rollup --deep` per-bullet calls remain open. `` (including the semicolon before it if that leaves a clean sentence ending on “diagnostic write failure does not change outcomes.”).

### Narrow **Files**

- Today the opener lists `plan_tool/launcher.py` `_run_deep_for_step` **and** `apply_finding` among open reconcile owners.
- **Change:** remove `_run_deep_for_step` from that list; keep `apply_finding` and every completeness-path module named in the same bullet.
- Do not add test file paths unless the entry already names them for open work (it mentions “focused run-log and command tests” generically — leave that phrase unless you must re-read it for grammar after deleting `_run_deep_for_step`).

### Narrow **Symptom**

- At HEAD the paragraph refers to “open reconcile calls (listed under **Remaining slices**)” and does not name `_run_deep_for_step` directly.
- After **Remaining slices** drops the deep bullet, **Symptom** is accurate without a rewrite unless grep still finds `deep`, `_run_deep_for_step`, or `per-bullet` in that paragraph.

### Narrow **Remaining slices**

- **Delete** the sub-bullet:
  - the per-bullet calls of `verify-all --rollup --deep` (`launcher._run_deep_for_step`);
- **Keep** all other open reconcile bullets (`reconcile-plan --refresh`, drift auto-reconcile, walk `detail-reconcile` without logger, reconcile walks’ `apply_finding`).

### Update **Route**

- Keep `plan · **Readiness:** ready · **Tier:** architect.` and the triaged 2026-11-30 sentence through the `model_response_sidecar.py` clause.
- **Change** the closing “What remains…” sentence so it still points at **Remaining slices** and uncovered completeness paths only, and **must not** say or imply that `--rollup --deep` per-bullet calls are open work.

### Update **Status**

- In the “shipped slices:” enumeration, extend the verify-all mention so **deep per-bullet receipts count as shipped** with the same date you put on the new bullet (one way: “`verify-all` sweep/rollup (2026-12-19) and `--rollup --deep` bullets (<date>)”).
- The trailing “what remains” clause must still name only the **other** open reconcile calls and uncovered completeness paths — **not** `--deep`.

### Must not edit

- **Remaining follow-ups, uncovered completeness paths** — copy unchanged.
- **Not this effort** — copy unchanged.
- **Approach** — copy unchanged.
- **Seed** — copy unchanged.
- **Do not remove** the entire entry or delete other shipped-slice history bullets above the verify-all lines.
- **Do not** edit other `BUG_BACKLOG.md` entries in this step.

### Gotchas

- **Heading anchor** — Other docs may link to `### Model-backed commands do not share one complete terminal failure receipt`; do not rename the heading.
- **Module path style** — Match existing entry spelling (`launcher._run_deep_for_step` in **Remaining slices** today; shipped bullets use backtick command names and `plan_tool/...` paths where siblings do).
- **Two verify-all shipped bullets** — After the edit, rollup-only and deep-bullet contracts must not contradict `DATA_CONTRACT.md` or step 4 prose (reason vocabulary and `-bullet` sidecar stem are the usual audit checks).

## Tests

This step is **non-code** (`change_type: non-code`); the test-authoring gate does not apply. Use the verification list below.

### Verification (non-code step)

1. **Entry still present** — `rg -n '^### Model-backed commands do not share one complete terminal failure receipt$' BUG_BACKLOG.md` returns exactly one match.
2. **New shipped bullet exists** — `rg -n 'rollup --deep.*bullet slice shipped' BUG_BACKLOG.md` (or the exact bold label you used) matches once; body includes `parse` and `bullet` in the sidecar identity description.
3. **Old “remain open” clause gone** — `rg -n 'per-bullet calls remain open' BUG_BACKLOG.md` returns no matches in this entry.
4. **Deep path not open in inventory** — `rg -n '_run_deep_for_step' BUG_BACKLOG.md` returns no matches under **Files** or **Remaining slices** (historical **shipped** bullets may still mention producers in past tense — read context; goal is no listing as *open* work).
5. **Remaining slices still lists other reconcile work** — **Remaining slices** still contains `refresh_plan`, `_run_auto_reconcile_on_drift`, and `apply_finding` walk bullets.
6. **Protected sections byte-stable** — `diff` or visual compare shows **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** paragraphs unchanged from pre-edit (allow only if your tooling normalizes whitespace — intent is no substantive edit).
7. **Status and Route** — `rg -n 'Status:|Route:' BUG_BACKLOG.md` within the entry: **Status** mentions deep bullets as shipped; neither **Route** nor **Status** says `--deep` is remaining open work.
8. **Cross-check docs** — Spot-read the new shipped bullet against `DATA_CONTRACT.md` § `ModelFailureReceipt` verify-all bullet subsection for reason triple and `-bullet{MM}` identity (step 4 output).

## Acceptance criteria

- `BUG_BACKLOG.md` still contains the full entry **Model-backed commands do not share one complete terminal failure receipt** with **Fix** and all pre-existing shipped-slice bullets intact except the revised **Verify-all slice shipped 2026-12-19** line.
- A new dated shipped-slice bullet documents logged `verify-all --rollup --deep` bullet receipts with phase `verify_rollup`, reasons `invoke` / `invoker-raised` / `parse`, and sidecar identity containing `verify-all-step` and `-bullet` before `-attempt1`.
- **Verify-all slice shipped 2026-12-19** no longer contains text that deep per-bullet calls remain open.
- **Files** does not list `plan_tool/launcher.py` `_run_deep_for_step` as an open reconcile owner.
- **Remaining slices** does not list per-bullet `verify-all --rollup --deep` / `_run_deep_for_step` as open work.
- **Route** readiness prose and **Status** do not count `--deep` among remaining producers; **Status** lists the deep bullet slice as shipped with a date.
- **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** are unchanged in substance from the pre-step-5 entry.
- Steps 3–4 acceptance criteria are satisfied on the same commit (or you document the merge commit this backlog edit accompanies).

## References

- `BUG_BACKLOG.md` — entry **Model-backed commands do not share one complete terminal failure receipt** (sole file this step edits).
- `docs/implementation-plans/2-verify-all-deep-model-failure-receipts.md` — step 5 description and plan intent for backlog reconciliation.
- `docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/02-emit-verify-all-bullet-receipts-plan.md` — bullet receipt classification, `bullet_index`, and sidecar identity stem to transcribe into the shipped bullet.
- `docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/04-update-producer-documentation-so-rollup.md` — operator-facing vocabulary to keep the backlog bullet aligned with `DATA_CONTRACT.md` / `RUNBOOK.md`.
- `DATA_CONTRACT.md` § `ModelFailureReceipt` — authoritative field and identity contract after step 4.
- `docs/TRACKING.md` — backlog entry format and scope-contract habits when editing tracked bugs.

## Applicable guardrails

- **Plan step intent** — Record that the deep bullet receipt slice shipped; do not widen into migrating other producers named in the plan’s **Out of scope** (refresh, drift auto-reconcile, walks, completeness paths, etc.).
- **Plan scope guardrails** — This step emits no receipts and changes no code; it only updates backlog prose so it matches landed behavior from steps 1–4.
- **Explicit keep list from step description** — Do not alter **Remaining follow-ups**, **Not this effort**, **Approach**, or **Seed**; do not remove the backlog entry while other slices remain open.

## Deferred

- Migrating remaining open reconcile producers (`refresh_plan`, `_run_auto_reconcile_on_drift`, walk `detail-reconcile`, walk `apply_finding`) — still tracked under **Remaining slices**; separate plans per entry text.
- Uncovered completeness paths in **Remaining follow-ups** — unchanged by design this step.
- Consolidating duplicate sidecar-then-receipt sequences (**Do-not-merge look-alike**) — not part of verify-all deep work; entry already routes shared-helper extraction elsewhere.
