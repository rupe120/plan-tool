> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Record shipped completeness-audit drift receipts in BUG_BACKLOG.md

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This non-code step updates the `BUG_BACKLOG.md` entry **Model-backed commands do not share one complete terminal failure receipt** so it matches steps 1–3: logged standalone `completeness-audit --iterate` drift `detail-reconcile` failures now emit the shared step-scoped `model_failure_receipt` on the existing iterate run log. Add one dated **shipped** bullet for that producer, drop it from **Remaining slices** and the open-reconcile portion of **Files**, and tighten **Route** and **Status** so they no longer treat drift auto-reconcile as open work. **Symptom** stays as-is unless it still names drift after those edits. **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** stay unchanged; keep the entry because walk reconcile and uncovered completeness paths remain.

## Table of Contents

- [Summary](#summary) — Outcome, single file, protected sections
- [Why](#why) — Why backlog text ships with the slice
- [Input](#input) — Tests and docs the shipped bullet must mirror
- [Files (creates vs edits)](#files-creates-vs-edits) — `BUG_BACKLOG.md` subsection targets
- [Implementation](#implementation) — New bullet and inventory edits
- [Tests](#tests) — Reviewer checks (non-code)
- [Acceptance criteria](#acceptance-criteria) — Observable done state
- [References](#references) — Plan, docs, sibling precedent
- [Applicable guardrails](#applicable-guardrails) — Plan fences for this step
- [Deferred](#deferred) — Other producers and files this step must not touch

## Why

That bug entry is the durable map of which model-backed producers still lack a terminal `model_failure_receipt`. After step 1 forwards the iterate `run_logger` into drift auto-reconcile, step 2 pins behavior in tests, and step 3 documents the producer beside `plan_audit`, leaving drift auto-reconcile under **Remaining slices** misleads the next audit or plan into redoing closed work. This step updates only bookkeeping for the completeness drift slice; it does not migrate walk producers or uncovered completeness paths.

## Input

- **Depends on step 2** — Receipt cases in `tests/cli/test_completeness_cmd.py` (and related wiring tests in `tests/test_cli.py` and `tests/test_auto_reconcile.py`) must be green on the commit you document. Do not claim the slice shipped if step 1’s `run_logger=` wiring is missing or tests fail.
- **Depends on step 3** — `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, and `changelog.d/completeness-audit-drift-model-failure-receipts.md` must describe logged standalone `completeness-audit --iterate` drift `detail-reconcile` receipts. **If this detail disagrees with disk, landed step 3 docs win** — transcribe phase, reasons, sidecar path, and no-receipt paths from those files into the new shipped bullet.
- **Receipt contract** — Same step-scoped producer as **Reconcile slice shipped 2026-12-03**: `plan_tool/launcher.py:run_step` with `mode="detail-reconcile"`, `_record_reconcile_failure_receipt` / `_record_step_failure_receipt`, `phase` `claude_call`, reasons `invoke` / `invoker-raised` / `malformed-findings`, sidecars under `.plan-tool/parse-failures/_run/<run-log-slug>/`. Distinct from **Completeness slice shipped 2026-12-02**, which covers only the conceptual call with `phase` `plan_audit`.
- **Entry anchor** — `### Model-backed commands do not share one complete terminal failure receipt` in `BUG_BACKLOG.md` (block whose **Remaining slices** today lists drift auto-reconcile first).
- **Ship date** — One `YYYY-MM-DD` on the new bullet, matching the merge date of steps 1–3 (not a date before the implementation exists).

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `BUG_BACKLOG.md` — same entry only:
    - Add a **Completeness-audit drift auto-reconcile slice shipped** bullet (after **Reconcile-plan --refresh slice shipped 2026-12-20** or the last shipped bullet at HEAD, before **Remaining slices**).
    - Remove the drift slice from **Remaining slices** and from the open-reconcile list in **Files**; narrow **Route** and **Status** as below.
    - Adjust **Symptom** only if it still counts drift among open producers after **Remaining slices** shrinks.
    - Copy **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** unchanged.
    - Do not remove the whole entry.

## Implementation

### Design choice

- **Separate shipped bullet for completeness drift** — Add a new dated line instead of folding into **Reconcile slice shipped 2026-12-03** or **Completeness slice shipped 2026-12-02**, because drift is a second producer on the same `command: completeness` log (`plan_audit` vs `claude_call` on `detail-reconcile`). **Rejected:** editing only the 2026-12-02 completeness bullet — that would mix conceptual-audit semantics with auto-reconcile drift.

### New shipped-slice bullet (add)

- Place immediately before **Remaining slices**.
- **Bold label (one way):** `**Completeness-audit drift auto-reconcile slice shipped <YYYY-MM-DD>:**` — match tone of **Reconcile-plan --refresh slice shipped 2026-12-20**.
- **Content must match landed behavior** (from step 2 tests and step 3 docs; do not invent fields):
  - **Surface:** logged standalone `plan-tool completeness-audit <slug> --iterate` via `plan_tool/cli/completeness_cmd.py:cmd_completeness` (`RunLogWriter.start`, `command` `completeness`, unless `args._suppress_run_log`) → `plan_tool/cli/completeness_phases.py:_run_iterate_convergence_loop` (pre-apply and post-apply drift branches) → `plan_tool/cli/reconcile.py:_run_auto_reconcile_on_drift` → `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` → `run_step(..., mode="detail-reconcile", run_logger=...)`.
  - **Receipt producer:** same step-scoped path as **Reconcile slice shipped 2026-12-03** (cite that bullet; do not re-define field names).
  - **Phase:** `claude_call`.
  - **Reasons:** `invoke`, `invoker-raised`, `malformed-findings`.
  - **Sidecars:** `.plan-tool/parse-failures/_run/<run-log-slug>/`.
  - **No log / no receipt** when the iterate logger is absent or missing any of `repo_root`, `slug`, or `run_id` (nested tail with `plan_tool/cli/authoring.py:_run_completeness_tail` suppressing the log), `--no-auto-reconcile-on-drift`, `--allow-drift` paths that skip auto-reconcile, empty auto-reconcile buckets, or successful usable findings.
  - **Closing constraint:** diagnostic write failure does not change command outcome, printed drift halt, saved findings, drift-halt exit code, or exit `2` on `invoke` / `malformed-findings` vs command failure on `invoker-raised` — same constraint family as sibling shipped bullets.

### Narrow **Files**

- In “owners of the open reconcile calls”, remove `plan_tool/cli/completeness_phases.py` and the drift-specific mention of `plan_tool/cli/reconcile.py` `_run_auto_reconcile_on_drift` if no **Remaining slices** bullet still names that seam as open after this edit (walk producers use other paths).
- Keep `plan_tool/launcher.py` `apply_finding` in that open-reconcile list.
- Keep the full “owners of the uncovered completeness paths” list unchanged, including `plan_tool/cli/completeness_phases.py` there — uncovered paths are a different bucket from the shipped drift slice.
- Leave the generic “focused run-log and command tests” phrase unless grammar breaks after the deletions.

### Narrow **Remaining slices**

- **Delete** the sub-bullet for drift auto-reconcile inside `completeness-audit --iterate` (`cli/completeness_phases.py` through `cli/reconcile.py:_run_auto_reconcile_on_drift`; no logger passed).
- **Keep:**
  - a walk's follow-on `detail-reconcile` when that walk carries no logger;
  - reconcile walks' `launcher.apply_finding` calls.
- Keep the intro sentence (“the open reconcile calls, each its own later plan”) if it still matches the shortened list.

### Narrow **Symptom**

- At HEAD the paragraph points at “open reconcile calls (listed under **Remaining slices**)” and purity / non-iterate completeness work; it does not name drift auto-reconcile by path.
- After **Remaining slices** drops the drift bullet, **Symptom** is usually accurate without edits. Run `rg -n 'completeness-audit --iterate|completeness_phases|drift auto-reconcile|no logger passed' BUG_BACKLOG.md` within this entry; rewrite **Symptom** only if a hit remains inside that paragraph and still counts drift as open.

### Update **Route**

- Keep `plan · **Readiness:** ready · **Tier:** architect.` and the triaged 2026-11-30 sentence through the `plan_tool/model_response_sidecar.py` clause.
- **Change** the closing “What remains…” sentence so it still points at **Remaining slices** and uncovered completeness paths only, and **must not** treat completeness-audit drift auto-reconcile as open work.

### Update **Status**

- Extend the “shipped slices:” enumeration to include completeness-audit drift auto-reconcile with the same date as the new bullet (one way: add “completeness-audit drift auto-reconcile (`<date>`)” after the `reconcile-plan --refresh` mention).
- The trailing “what remains” clause must list only the **other** open reconcile calls and uncovered completeness paths — not drift auto-reconcile.

### Must not edit

- **Remaining follow-ups, uncovered completeness paths** — copy unchanged.
- **Not this effort** — copy unchanged.
- **Approach** — copy unchanged.
- **Seed** — copy unchanged.
- Do not delete other shipped-slice history bullets in this entry.
- Do not remove the entry entirely.
- Do not edit other `BUG_BACKLOG.md` entries in this step.
- Do not edit `BACKLOG.md` in this step (this plan’s step 4 scope is only `BUG_BACKLOG.md`).

### Gotchas

- **Heading stability** — Do not rename `### Model-backed commands do not share one complete terminal failure receipt`.
- **Two completeness producers** — **Completeness slice shipped 2026-12-02** stays `plan_audit` only; the new bullet owns drift `detail-reconcile` only.
- **Module path style** — Match sibling bullets: backtick CLI names, `plan_tool/...` paths, and `cli/...` shorthand only where the entry already uses it in **Remaining slices**.

## Tests

This step is **non-code**; the test-authoring gate does not apply (`change_type: non-code`). Use the verification list below.

### Verification (non-code step)

1. **Entry present** — `rg -n '^### Model-backed commands do not share one complete terminal failure receipt$' BUG_BACKLOG.md` returns exactly one match.
2. **New shipped bullet** — `rg -n 'Completeness-audit drift auto-reconcile slice shipped' BUG_BACKLOG.md` matches once; body mentions `completeness-audit --iterate`, `detail-reconcile`, and `claude_call` (or the exact phase step 3 documents).
3. **Drift not open in Remaining slices** — `rg -n 'no logger passed' BUG_BACKLOG.md` returns no matches under **Remaining slices** (historical shipped bullets may mention past state in past tense).
4. **Open reconcile inventory** — `plan_tool/cli/completeness_phases.py` does not appear under “owners of the open reconcile calls” in **Files**; it may still appear under uncovered completeness paths.
5. **Remaining reconcile work kept** — **Remaining slices** still lists walk `detail-reconcile` without logger and reconcile walks' `apply_finding`.
6. **Protected sections** — **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** are byte-identical in substance to the pre-edit entry (visual diff or compare to parent commit).
7. **Route and Status** — Neither **Route** nor **Status** describes completeness-audit drift auto-reconcile as remaining open work; **Status** counts the drift slice as shipped with a date.
8. **Doc alignment** — Spot-read the new bullet against `DATA_CONTRACT.md` and step 3 operator docs for reason triple and `_run/` sidecar path.
9. **No production diff** — This step’s commit touches only `BUG_BACKLOG.md`.

## Acceptance criteria

- `BUG_BACKLOG.md` still contains the full entry **Model-backed commands do not share one complete terminal failure receipt** with **Fix** and all pre-existing shipped-slice bullets intact except the new drift bullet and any **Route** / **Status** / **Files** / **Remaining slices** / **Symptom** narrowing described above.
- Exactly one new **Completeness-audit drift auto-reconcile slice shipped** bullet exists with a real merge date and a contract consistent with green step 2 tests and step 3 docs.
- **Remaining slices** no longer lists completeness-audit `--iterate` drift auto-reconcile as open work.
- **Files** no longer lists `plan_tool/cli/completeness_phases.py` (or drift-only `reconcile.py` seam text) among open reconcile owners; uncovered completeness path owners stay listed.
- **Route** readiness prose and **Status** do not count drift auto-reconcile among remaining producers; **Status** lists the drift slice as shipped.
- **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** are unchanged in substance from the pre-step-4 entry.
- The entry remains in `BUG_BACKLOG.md` because at least one producer in **Remaining slices** or **Remaining follow-ups** is still open.
- Steps 2 and 3 acceptance criteria are satisfied on the same commit as this backlog edit.
- Git diff for this step includes no paths under `plan_tool/` or `tests/`.

## References

- [BUG_BACKLOG.md — Model-backed commands do not share one complete terminal failure receipt](BUG_BACKLOG.md) — Sole file this step edits.
- [docs/implementation-plans/2-completeness-audit-drift-model-failure-receipts.md](docs/implementation-plans/2-completeness-audit-drift-model-failure-receipts.md) — Plan intent and step 4 description.
- [docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/03-update-producer-documentation-so.md](docs/implementation-plans/plan-details/completeness-audit-drift-model-failure-receipts/03-update-producer-documentation-so.md) — Operator-facing vocabulary to mirror in the shipped bullet.
- [docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/05-update-backlog-bookkeeping-this-shipped.md](docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/05-update-backlog-bookkeeping-this-shipped.md) — Sibling non-code backlog step shape (shipped bullet, **Files** / **Remaining slices** / **Route** / **Status** narrowing).
- [DATA_CONTRACT.md — ModelFailureReceipt](DATA_CONTRACT.md) — Authoritative receipt fields after step 3.
- [docs/TRACKING.md — backlog entry habits](docs/TRACKING.md) — Format when editing tracked bugs.

## Applicable guardrails

- **Plan step intent** — Record that the completeness drift receipt slice shipped; do not widen into walk reconcile, `apply_finding`, or uncovered completeness paths named in the plan’s out-of-scope list.
- **Plan scope guardrails** — This step emits no receipts and changes no code; it only updates backlog prose to match landed behavior.
- **Explicit keep list** — Do not alter **Remaining follow-ups**, **Not this effort**, **Approach**, or **Seed**; do not remove the bug entry while other slices remain open.

## Deferred

- Walk follow-on `detail-reconcile` without a logger and reconcile walks' `launcher.apply_finding` — still under **Remaining slices**; separate plans per entry text.
- Uncovered completeness paths in **Remaining follow-ups** — unchanged by design; includes purity scan, iterate `apply_finding`, non-`--iterate` audit, and nested tails.
- `BACKLOG.md` #176 run-log writer work — out of this plan’s step 4 file list; file only if a future plan assigns it.
- Consolidating **Do-not-merge look-alike** receipt helpers — tracked elsewhere in the same entry; not part of the drift slice.
