> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Backlog bookkeeping for shipped `--refresh` receipts

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This non-code step updates `BUG_BACKLOG.md` and `BACKLOG.md` so they match steps 1–4: logged `reconcile-plan --refresh` drift `detail-reconcile` failures emit the shared `model_failure_receipt` on a spend-gated run log. Add one dated **shipped** bullet for the `--refresh` producer, remove `--refresh` / `refresh_plan` from the entry’s open-work lists (**Files**, **Remaining slices**, **Route**, **Status**), and narrow **Symptom** only if it still names `--refresh` after those edits. **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** stay unchanged; the bug entry remains because other producers are still open. For **#176**, drop `--refresh` from the title and body while keeping `jira`, `annotate`, `reconcile-plan-walk`, and the settled wrapper pattern.

## Table of Contents

- [Summary](#summary) — Outcome, two files, and what stays verbatim
- [Why](#why) — Why bookkeeping ships with the slice
- [Input](#input) — Landed code and docs this step must mirror
- [Files (creates vs edits)](#files-creates-vs-edits) — Paths and subsection targets
- [Implementation](#implementation) — Edits per field and BACKLOG #176 shape
- [Tests](#tests) — Non-code verification checklist
- [Acceptance criteria](#acceptance-criteria) — Checkable done conditions
- [References](#references) — Anchors and sibling precedent
- [Applicable guardrails](#applicable-guardrails) — Plan fences for this step
- [Deferred](#deferred) — Cross-references this step must not widen

## Why

The cross-command receipt entry in `BUG_BACKLOG.md` is the durable list of which model-backed producers still lack a terminal `model_failure_receipt`. After this plan wires `plan_tool/cli/review_cmd.py:cmd_review`’s `--refresh` branch through a spend-gated logger into `plan_tool/refresh.py:refresh_plan` and existing `plan_tool/launcher.py:_record_reconcile_failure_receipt`, leaving `--refresh` under **Remaining slices** or in **BACKLOG.md** #176’s “opens no run log” set sends the next audit or plan back over closed ground. This step records only the `--refresh` slice in prose; it does not close drift auto-reconcile, walk producers, or completeness paths the same bug entry still tracks.

## Input

- **Depends on steps 3–4** — the `--refresh` receipt cases in `tests/cli/test_review_cmds.py` must be green on the commit you document, and step 4 must have updated `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, `RUNBOOK.md`, and `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` for spend-gated `--refresh` receipts. **On disagreement, read landed files and mirror them** in the new shipped bullet; do not copy field names from this detail alone.
- **Depends on steps 1–2** — `refresh_plan` must accept `run_logger_opener` and invoke it only when at least one drifted path maps to a plan step before the first spending `run_step(..., mode="detail-reconcile")`; `cmd_review` must open `RunLogWriter.start` with `command="reconcile-plan"` in `finally` when the opener runs. Direct `refresh_plan` calls with no logger stay receipt-less by design (plan out of scope).
- **Receipt contract** — Reuse the **Reconcile slice shipped 2026-12-03** vocabulary: step-scoped reconcile via `run_step` modes `detail-reconcile` / `run-reconcile`, `phase` `claude_call`, reasons `invoke`, `invoker-raised`, `malformed-findings`, sidecars under `.plan-tool/parse-failures/_run/<slug>/`. `--refresh` does **not** use the **Reconcile-plan slice shipped 2026-12-19** semantic-audit phases (`reconcile_plan` / `reconcile_plan_lessons`); that path still short-circuits before `review_plan_full`.
- **BUG entry anchor** — `### Model-backed commands do not share one complete terminal failure receipt` in `BUG_BACKLOG.md` (the block whose **Remaining slices** today lists `reconcile-plan --refresh` first).
- **BACKLOG anchor** — `**#176 — Run-log writers for the remaining Claude-spending verbs`** in `BACKLOG.md` (heading and bullets that still name four verbs including `reconcile-plan --refresh`).
- **Ship date** — One `YYYY-MM-DD` on the new shipped bullet, matching the merge date of steps 1–4 (not a date before the implementation exists).

## Files (creates vs edits)

- **New files:** none.

- **Existing files (edits only):**
  - `BUG_BACKLOG.md` — single entry under the heading above:
    - Add **Reconcile-plan --refresh slice shipped** bullet (after the last verify-all shipped bullet, before **Remaining slices**).
    - Remove `--refresh` / `refresh_plan` from **Files**, **Remaining slices**, **Route**, and **Status** where they still count as open.
    - Narrow **Symptom** only if it still names `--refresh` or `refresh_plan` after **Remaining slices** shrinks.
    - Copy **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** unchanged.
    - Do **not** remove the whole entry (other reconcile and completeness producers remain).
  - `BACKLOG.md` — **#176** only:
    - Drop `reconcile-plan --refresh` from the title, **What**, scope **Outcome** / **In scope** / **Effort** / **Approach** / **Quality** verb counts, and the dedicated `--refresh` paragraph in **What**.
    - Keep `jira`, `annotate`, `reconcile-plan-walk`, static claims about modules with no `RunLogWriter`, and references to `741fdf6` / `_run_logged_audit` precedent intact unless grammar requires a count fix (`four` → `three`).

## Implementation

### Design choice

- **Separate shipped bullet for `--refresh`** — Add a new dated line rather than folding into **Reconcile slice shipped 2026-12-03** or **Reconcile-plan slice shipped 2026-12-19**, because `--refresh` is a distinct CLI branch (`cmd_review` → `refresh_plan` → auto-reconcile `detail-reconcile`) with spend-gated logging and no `review_plan_full` audit. **Rejected:** editing only **Reconcile-plan slice shipped 2026-12-19** — that bullet documents semantic review and lessons, not drift refresh.

### New shipped-slice bullet (add)

- Place after **Verify-all `--rollup --deep` bullet slice shipped 2026-12-19** (or the last verify-all shipped line at HEAD) and before **Remaining slices**.
- **Bold label (one way):** `**Reconcile-plan --refresh slice shipped <YYYY-MM-DD>:**` — match sibling bullets such as **Annotate slice shipped 2026-12-18**.
- **Content must match landed behavior** (from steps 2–4 and the `--refresh` receipt tests in `tests/cli/test_review_cmds.py`):
  - **Surface:** `plan-tool reconcile-plan <slug> --refresh` and `reconcile` / `review` aliases via `plan_tool/cli/review_cmd.py:cmd_review` → `plan_tool/refresh.py:refresh_plan` (spend-gated `run_logger_opener`) → `plan_tool/auto_reconcile.py:run_auto_reconcile_on_drift` → `run_step(..., mode="detail-reconcile", run_logger=...)`.
  - **Receipt producer:** same step-scoped path as **Reconcile slice shipped 2026-12-03** (`_record_reconcile_failure_receipt` / `_record_step_failure_receipt` when a complete logger is present).
  - **Phase:** `claude_call`.
  - **Reasons:** `invoke`, `invoker-raised`, `malformed-findings`.
  - **Sidecars:** `.plan-tool/parse-failures/_run/<slug>/` (run-log slug).
  - **No log / no receipt** on no-drift, footprint-only grounding restamp, or a reconcile tail that will not call `run_step` (including empty step buckets after drift).
  - **Spend-gated log:** run log opens only when the opener runs (at least one drifted path maps to a step); matches BACKLOG #176’s “may spend Claude” rule for this verb.
  - **Closing constraint:** diagnostic write failure does not change command outcome, printed refresh outcome, saved findings, grounding restamp, or exit code — same as sibling shipped bullets.

### Narrow **Files**

- Remove `plan_tool/refresh.py` and `refresh_plan` from the “owners of the open reconcile calls” list.
- Keep `plan_tool/launcher.py` `apply_finding`, `plan_tool/cli/reconcile.py` `_run_auto_reconcile_on_drift`, `plan_tool/cli/completeness_phases.py`, and every completeness-path module named in the same bullet.
- Leave the generic “focused run-log and command tests” phrase unless grammar breaks after deleting `refresh_plan`.

### Narrow **Remaining slices**

- **Delete** the sub-bullet:
  - `reconcile-plan --refresh` (`refresh_plan` is called with no logger);
- **Keep** drift auto-reconcile inside `completeness-audit --iterate`, walk follow-on `detail-reconcile` without logger, and reconcile walks’ `launcher.apply_finding` bullets.

### Narrow **Symptom**

- At HEAD the paragraph points at “open reconcile calls (listed under **Remaining slices**)” and does not name `--refresh` directly.
- After **Remaining slices** drops the refresh line, **Symptom** is usually accurate without edits; run `rg -n 'refresh|--refresh|refresh_plan' BUG_BACKLOG.md` within this entry only and rewrite **Symptom** only if a hit remains inside that paragraph.

### Update **Route**

- Keep `plan · **Readiness:** ready · **Tier:** architect.` and the triaged 2026-11-30 sentence through the `plan_tool/model_response_sidecar.py` clause.
- **Change** the closing “What remains…” sentence so it still references **Remaining slices** and uncovered completeness paths and **must not** treat `reconcile-plan --refresh` as open work.

### Update **Status**

- Extend the “shipped slices:” list to include `reconcile-plan --refresh` (with the same date as the new bullet).
- The trailing “what remains” clause must list only the **other** open reconcile calls and uncovered completeness paths.

### Edit **BACKLOG.md** #176

- **Title:** remove `` `reconcile-plan --refresh` `` from the parenthetical verb list; leave `jira`, `annotate`, `reconcile-plan-walk`.
- **What:** change “these four spend Claude” to **three** (or equivalent); **delete** the paragraph starting with `` `reconcile-plan --refresh` (checked 2026-12-03) `` through the sentence about `model_failure_receipt` for refresh (that gap is closed by this plan).
- **Scope contract — Outcome:** “each of the four verbs” → three verbs that may spend Claude without a run log today.
- **Scope contract — In scope:** remove “the `--refresh` branch of `cmd_review`” (and any sole reference to `plan_tool/cli/review_cmd.py` for refresh-only); keep `jira_cmd`, `annotate_cmd`, and `cmd_review_walk` / standalone walk wording.
- **Allowed behavior changes:** “these four verbs” → three.
- **Effort / Approach / Quality:** adjust “four” → “three”; remove the `--refresh` drift-only logging note in **Effort** (spend-gated refresh logging is no longer #176 work).
- **Do not** remove `annotate` or `jira` or walk claims unless HEAD already shows them shipped elsewhere (this step only retires `--refresh` from #176).

### Must not edit

- **Remaining follow-ups, uncovered completeness paths** — unchanged.
- **Not this effort** — unchanged.
- **Approach** — unchanged in `BUG_BACKLOG.md`.
- **Seed** — unchanged.
- Do not delete other shipped-slice history in the bug entry.
- Do not remove the bug entry entirely.
- Do not edit other `BUG_BACKLOG.md` entries or unrelated `BACKLOG.md` entries in this step (including the Quality/accuracy lens line that still says “four verbs” for #176 — out of scope unless you are explicitly asked to sweep it).

### Gotchas

- **Do not conflate two reconcile-plan receipts** — Semantic audit receipts stay on **Reconcile-plan slice shipped 2026-12-19**; `--refresh` is step-scoped `detail-reconcile` only.
- **#176 vs this plan** — #176 tracks run-log visibility; the bug entry tracks receipts. After this plan, `--refresh` may still appear in #176 until this step lands; both files must agree after the edit.
- **Heading stability** — Do not rename `### Model-backed commands do not share one complete terminal failure receipt`; other docs may link to it.

## Tests

This step is **non-code**; the test-authoring gate does not apply. Use verification below.

### Verification (non-code step)

1. **Bug entry present** — `rg -n '^### Model-backed commands do not share one complete terminal failure receipt$' BUG_BACKLOG.md` → exactly one match.
2. **New shipped bullet** — `rg -n 'Reconcile-plan --refresh slice shipped' BUG_BACKLOG.md` → one match; body mentions `detail-reconcile`, `claude_call`, and `_run/` sidecar path (or the exact path step 4 documents).
3. **Open work lists** — Within that entry, `rg -n 'reconcile-plan --refresh|--refresh.*refresh_plan' BUG_BACKLOG.md` under **Remaining slices** / **Files** / **Route** / **Status** → no matches (shipped bullet may still mention `--refresh`).
4. **Immutable blocks** — `rg -n '^\*\*Remaining follow-ups|^\*\*Not this effort|^\*\*Approach:\*\*|^\*\*Seed:\*\*' BUG_BACKLOG.md` in the entry: diff against pre-edit commit; four blocks byte-identical aside from line wrapping if none.
5. **#176 title and counts** — `rg -n '^#176' BACKLOG.md` → heading no longer contains `--refresh`; `rg -n 'reconcile-plan --refresh' BACKLOG.md` confined to #176 body → zero matches inside #176 section (historical/other entries may still mention refresh in unrelated context — scope grep to lines between #176 and #177).
6. **#176 still names open verbs** — #176 **What** or title still includes `jira`, `annotate`, and `reconcile-plan-walk`.
7. **Doc alignment** — New shipped bullet’s reasons and no-log paths do not contradict `DATA_CONTRACT.md` reconcile-plan / step-scoped bullets updated in step 4.
8. **No production diff** — `git diff --name-only` for this step touches only `BUG_BACKLOG.md` and `BACKLOG.md`.

## Acceptance criteria

- `BUG_BACKLOG.md` contains exactly one new **Reconcile-plan --refresh slice shipped** bullet with a real merge date and a contract consistent with step 4 docs and green step 3 tests.
- The bug entry’s **Remaining slices** lists at most three open reconcile bullets (drift auto-reconcile, walk `detail-reconcile` without logger, walks’ `apply_finding`) and does not list `reconcile-plan --refresh`.
- **Files** no longer names `plan_tool/refresh.py` / `refresh_plan` as an open reconcile owner.
- **Route** and **Status** do not describe `--refresh` as remaining work; **Status** counts the `--refresh` slice as shipped.
- **Remaining follow-ups**, **Not this effort**, **Approach**, and **Seed** in that entry are unchanged in substance.
- The bug entry remains in `BUG_BACKLOG.md` because at least one open producer listed in **Remaining slices** or **Remaining follow-ups** still exists.
- `BACKLOG.md` #176 no longer lists `reconcile-plan --refresh` among verbs that open no run log when drift reconcile spends; `jira`, `annotate`, and `reconcile-plan-walk` remain called out.
- #176 scope **Outcome** / **In scope** / verb counts refer to three remaining verbs, not four.
- This step’s git commit changes no files under `plan_tool/` or `tests/`.

## References

- [`docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/05-close-backlog-slice-edit-bug-backlog-md.md`](docs/implementation-plans/plan-details/verify-all-deep-model-failure-receipts/05-close-backlog-slice-edit-bug-backlog-md.md) — sibling non-code backlog step: shipped bullet placement, immutable blocks, grep verification.
- [`docs/TRACKING.md`](docs/TRACKING.md) — backlog entry labels and “remove when shipped” hygiene for `BACKLOG.md`.
- [`docs/reference/documentation-style.md`](docs/reference/documentation-style.md) — forward tense for backlog prose; historical shipped lines are dated exceptions within an entry.
- Plan steps 1–4 detail files under `docs/implementation-plans/plan-details/reconcile-plan-refresh-model-failure-receipts/` — behavior to transcribe into the shipped bullet.
- `BUG_BACKLOG.md` — **Reconcile slice shipped 2026-12-03** and **Reconcile-plan slice shipped 2026-12-19** as vocabulary precedents for reconcile vs semantic audit.

## Applicable guardrails

- **Step intent** — Record that the `--refresh` producer slice shipped; do not expand into other producers the plan’s **Out of scope** lists.
- **Out of scope** — Do not edit completeness drift auto-reconcile, walk `apply_finding`, or other #176 verbs (`jira`, `annotate`, `reconcile-plan-walk`) beyond removing stale `--refresh` claims from #176.
- **Audit guardrails** — Bookkeeping describes delivery; it must not ask for new gates, exit-code changes, or receipt verification mechanics.
- **Scope guardrails** — No production code, tests, or `changelog.d` in this step (step 4 owns changelog).

## Deferred

- Open reconcile producers still listed after this edit (completeness drift auto-reconcile, walk paths, `apply_finding`) — separate plans per **Remaining slices**.
- Uncovered completeness paths in **Remaining follow-ups** — unchanged by this step.
- Quality/accuracy lens rollup in `BACKLOG.md` that still says “four verbs” for arc #176 — not in step 5’s file list; fix only if a follow-up sweep is scoped.
- Consolidating `refresh_plan` direct callers without loggers — plan **Out of scope** (“direct `refresh_plan` call with no logger”).
- Retiring entire `BUG_BACKLOG.md` entry — deferred until every producer in **Remaining slices** and **Remaining follow-ups** ships.
