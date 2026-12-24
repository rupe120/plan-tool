> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Document standalone walk follow-on detail-reconcile receipts and close the backlog slice

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step updates operator-facing docs and backlog bookkeeping so a logged TTY `reconcile-plan-walk` that dispatches follow-on `detail-reconcile` is listed beside the other step-scoped reconcile producers. You will extend the **Step-scoped reconcile** prose in `DATA_CONTRACT.md`, mirror it in `docs/OPERATIONS.md`’s `model_failure_receipt` bullet, and fix `RUNBOOK.md` tables that currently claim the walk spends no Claude — without touching generated argparse help. Add `changelog.d/reconcile-plan-walk-model-failure-receipts.md`, ship a dated line on the BUG backlog entry, and narrow that entry to the still-open producers. Drop `reconcile-plan-walk` from `BACKLOG.md` **#176** now that step 1 opens a walk-owned run log. No production code changes; green step 2 tests are part of the done gate.

## Table of Contents

- [Summary](#summary) — Outcome and files touched.
- [Why](#why) — Gap this step closes.
- [Input](#input) — Upstream wiring and doc patterns to match.
- [Files (creates vs edits)](#files-creates-vs-edits) — New changelog plus doc/backlog edits.
- [Implementation](#implementation) — What to add, where, and what to leave alone.
- [Tests](#tests) — Non-code verification and pytest gate from step 2.
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [References](#references) — Contracts and sibling docs.
- [Applicable guardrails](#applicable-guardrails) — Plan fences for this step.
- [Deferred](#deferred) — Explicitly not here.

## Why

Step 1 opens `RunLogWriter` with `command="reconcile-plan-walk"` on the logged TTY walk path and forwards `run_logger` into `_build_review_action_fn`; step 2 pins receipt JSONL for follow-on `detail-reconcile`. Operators still read `DATA_CONTRACT.md`, `docs/OPERATIONS.md`, and `RUNBOOK.md` that name logged `--refresh` and completeness drift auto-reconcile but not the standalone walk, and `RUNBOOK.md` still says `reconcile-plan-walk` spends no Claude. The BUG backlog entry still lists the walk-with-no-logger gap, and **#176** still treats the walk as wholly unlogged. This step aligns docs and backlog with the shipped wiring so receipts are discoverable and the slice can close.

## Input

- **Step 1 outcome** — `plan_tool/cli/review_cmd.py:cmd_review_walk` opens one log only after validation, non-empty recommendations, TTY, not remote skip-only, and `plan_path is not None`; `command` is `"reconcile-plan-walk"`; `run_logger` is passed into `_build_review_action_fn`. No log on report-only, skip-only, validation exits, empty saves, or unresolved plan path.
- **Step 2 outcome** — `tests/cli/test_review_cmds.py` receipt class (e.g. `TestReconcilePlanWalkCmdRunLogReceipts`) and `tests/test_review_walk.py:TestCliReviewWalkSubcommand` extensions prove the same `model_failure_receipt` shape as logged `reconcile-plan --refresh` for walk-owned JSONL when apply runs follow-on `detail-reconcile` via `plan_tool/launcher.py:_record_reconcile_failure_receipt`.
- **Existing producer doc pattern** — In `DATA_CONTRACT.md`, the **Step-scoped reconcile** paragraph already documents logged `reconcile-plan --refresh` and logged standalone `completeness-audit --iterate` drift auto-reconcile: same `phase` `claude_call`, reason set, `_run/<run-log-slug>/` sidecars, no-receipt gates. Mirror that shape for the walk.
- **BUG backlog entry** — `BUG_BACKLOG.md` section **Model-backed commands do not share one complete terminal failure receipt**: **Remaining slices** still lists a walk follow-on `detail-reconcile` when the walk carries no logger; parallel shipped lines (e.g. **Reconcile-plan --refresh slice shipped 2026-12-20**) show the edit pattern.
- **BACKLOG #176** — Title and **What** still group `jira`, `annotate`, and `reconcile-plan-walk` as verbs that open no run log; `annotate` already logs elsewhere; this plan satisfies the walk portion via step 1.

## Files (creates vs edits)

- **New files:**
  - **`changelog.d/reconcile-plan-walk-model-failure-receipts.md`** — User-facing **Added** note for logged walk + follow-on `detail-reconcile` receipts.

- **Existing files (edits only):**
  - **`DATA_CONTRACT.md`** — In **Step-scoped reconcile** (the block anchored on `run_step` modes `detail-reconcile` / `run-reconcile` and `plan_tool/launcher.py:_record_reconcile_failure_receipt`), add logged standalone `plan-tool reconcile-plan-walk` (and aliases) with walk-owned JSONL under `.plan-tool/runs/<plan-slug>/`, same receipt rules, and explicit no-receipt gates matching step 1.
  - **`docs/OPERATIONS.md`** — Extend the long `model_failure_receipt` event bullet (same producer list as `DATA_CONTRACT.md`) to include logged standalone `reconcile-plan-walk` follow-on `detail-reconcile`; optional one-line note under **Run logs** that `run_start.command` may be `reconcile-plan-walk` when the TTY walk logged.
  - **`RUNBOOK.md`** — Fix Claude-spend wording in (a) the plan-audit posture table row for `reconcile-plan-walk` and (b) the four near-neighbors **Claude call?** row; do **not** edit `plan_tool/cli/review_cmd.py` parser `help=` strings.
  - **`BUG_BACKLOG.md`** — Add **Standalone reconcile-plan-walk follow-on detail-reconcile slice shipped** with today’s date; remove that slice from **Remaining slices**; narrow **Files**, **Symptom**, **Remaining slices**, and **Route** to producers still open (walk `apply_finding`, completeness paths, etc.).
  - **`BACKLOG.md`** — In **#176**, remove `reconcile-plan-walk` from the unlogged-verb list and adjust **What** / **In scope** / **Outcome** so only `jira` (and any still-unlogged verb) remains. Drop the **Test pin** sentence that tells readers to add `reconcile-plan-walk` to `CALLER_BOUND_SITES`; this slice does not add a command-level `bind_shell_sink` in `cmd_review_walk`. Note that walk model calls stay callee-bound through `launcher.run_step` and `launcher.apply_finding`.

## Implementation

### `DATA_CONTRACT.md`

- **Placement** — Add a new paragraph immediately after the completeness-audit drift auto-reconcile paragraph inside **Step-scoped reconcile**, before the **`verify-all` emits this receipt** heading break. Keep one producer per paragraph; do not duplicate the global field table.
- **Required content** — Name the path: logged standalone `plan-tool reconcile-plan-walk` / `reconcile-walk` / `review-walk` via `plan_tool/cli/review_cmd.py:cmd_review_walk` → `plan_tool/cli/review_actions.py:_build_review_action_fn` → `_dispatch_detail_reconcile` → `run_step(..., mode="detail-reconcile", run_logger=...)`. Receipt emission stays the existing step-scoped path (`_record_reconcile_failure_receipt` / `_record_step_failure_receipt` when the logger is complete). Repeat the settled contract: `phase` `claude_call`, `attempt` `1`, reasons `invoke` / `invoker-raised` / `malformed-findings`, sidecars under `.plan-tool/parse-failures/_run/<run-log-slug>/`, walk JSONL under `.plan-tool/runs/<plan-slug>/` with `run_start.command` `reconcile-plan-walk`.
- **No-receipt gates (hard)** — Match step 1 and step 2 negatives: no log and no receipt on validation/selection failures, empty recommendations, remote skip-only walk, non-TTY report-only walk, unresolved `plan_path`, usable findings reply, saved `detail-reconcile` reuse without a fresh `run_step`, or logger missing `repo_root` / `slug` / `run_id`. State that the walk does not run `review_plan_full` (no semantic-audit receipt on this command); only follow-on `detail-reconcile` on apply can emit step-scoped receipts.
- **Rejected alternative** — A new top-level `model_failure_receipt` subsection for the walk — duplicates **Step-scoped reconcile** and drifts from how `--refresh` and completeness drift were documented.

### `docs/OPERATIONS.md`

- **Primary edit** — Fold logged standalone `reconcile-plan-walk` into the existing `model_failure_receipt` bullet in **Run logs** (the bullet that already lists step-scoped reconcile, `--refresh`, and completeness drift). Use the same phrasing constraints as `DATA_CONTRACT.md`: grep path hint `.plan-tool/runs/<slug>/<run-id>.jsonl`, pointer to `DATA_CONTRACT.md` for field rules.
- **Optional** — If the headless subsection **plan-tool reconcile-plan / reconcile-plan-walk** reads as “no backend spend,” add one short clarifier: the walk replays disk; an interactive TTY apply (or in-walk `yes_to_all` fast-forward) may still dispatch `detail-reconcile` when the walk is logged and the recommendation is dispatchable. Do not cite `-y`/`--yes` as a walk argv trigger: `cmd_review_walk` never reads `args.yes`. Do not change exit-code or apply semantics.

### `RUNBOOK.md`

- **Plan-audit table** (`reconcile-plan-walk` row, currently “no claude call”) — Replace with wording that matches apply dispatch: the verb does not re-run the saved audit; on a logged TTY walk, applying a finding may call follow-on `detail-reconcile` (Claude only when dispatch runs that path). Keep **Mutating** posture unchanged.
- **Four near-neighbors table** (`Claude call?` for `reconcile-plan-walk`) — Replace **None (replays disk)** with a split label: **No audit** (replays saved findings) and **On apply** optional follow-on `detail-reconcile` when logged — parallel to how `--refresh` is “only if code drifted.”
- **Hard constraint** — Do not change `plan_tool/cli/review_cmd.py` `p_review_walk` `help=` (still says “no claude call”); plan scope routes operator truth to RUNBOOK/operations/DATA_CONTRACT only. *(Superseded 2026-12-21: code review found the help text and catalog line, the golden file, `docs/cli/README.md` and the three SKILL.md routers also claimed the walk spends no Claude, so they were reworded to "no fresh audit (applying a finding may spend claude)". The constraint applied at authoring time and no longer holds.)*
- **Heading/link check** — If you rename table-adjacent headings, `rg` inbound `#` anchors before editing (documentation-style habit).

### `changelog.d/reconcile-plan-walk-model-failure-receipts.md`

- Follow `changelog.d/README.md`: slug filename, **### Added** bullets written for tool users.
- Content — Logged `plan-tool reconcile-plan-walk` (and aliases) records `model_failure_receipt` in the walk run log when a follow-on `detail-reconcile` fails, raises, or returns exit 0 without usable findings, with sidecars under `.plan-tool/parse-failures/_run/` when applicable; no receipt on no-spend / no-log paths (mirror `changelog.d/reconcile-plan-refresh-model-failure-receipts.md` and `changelog.d/completeness-audit-drift-model-failure-receipts.md` tone).

### `BUG_BACKLOG.md`

- **Shipped line** — Add **Standalone reconcile-plan-walk follow-on detail-reconcile slice shipped 2026-12-21:** (use the ship date of the commit) with the same density as sibling shipped bullets: `cmd_review_walk` opens the logger, follow-on `detail-reconcile` uses step-scoped receipt + `_run/` sidecars, diagnostic write failure does not change walk outcome.
- **Remaining slices** — Remove the bullet about a walk’s follow-on `detail-reconcile` when the walk carries no logger; keep **reconcile walks’ own `launcher.apply_finding` calls** and the **uncovered completeness paths** list unchanged in intent.
- **Files** — Drop owners that only served the shipped walk-receipt slice if nothing else in the entry still needs them; keep `plan_tool/launcher.py:apply_finding` and completeness-path owners.
- **Symptom** — Reword so the open reconcile gap no longer claims walk follow-on `detail-reconcile` lacks receipts; still describe missing terminal records for `apply_finding` and completeness paths.
- **Route** — Refresh triage text so it no longer says the walk logger slice is open; **Readiness** may stay **ready** for remaining producers.

### `BACKLOG.md` **#176**

- Remove `reconcile-plan-walk` from the title parenthetical, **What** bullet, **In scope** (`cmd_review_walk`), and **Outcome** “three verbs” counting.
- Drop the **Test pin** sentence that says to add `reconcile-plan-walk` to `CALLER_BOUND_SITES` when its bind lands. This plan opens a walk log and forwards `run_logger`; it does not add `_audit_sink` / `bind_shell_sink` in `cmd_review_walk`. Replace that sentence with a note that walk model calls stay callee-bound through existing `launcher.run_step` and `launcher.apply_finding` sinks. Do not claim the walk is still unlogged, and do not send readers to add a caller-bound site this slice does not ship.
- Leave **jira** (and any verb still without a writer) as the remaining **#176** work.

### Cross-doc consistency

- After edits, the three producer surfaces must agree on: command name `reconcile-plan-walk`, receipt path (step-scoped / `_run/`), and the same no-receipt gates step 2 tests pin.
- **Vocabulary sweep** — `rg 'reconcile-plan-walk' DATA_CONTRACT.md docs/OPERATIONS.md RUNBOOK.md BUG_BACKLOG.md BACKLOG.md` and fix any line that still says the walk never opens a run log or never spends Claude without the apply nuance.

## Tests

### Verification (non-code step)

`enforce_step_tests` does not apply (`change_type: non-code`). Use this checklist before marking the step done:

1. **Paths exist** — Every path in this detail’s **Files** section and the plan step `files:` list exists on disk after the edit (new changelog created).
2. **Producer alignment** — `DATA_CONTRACT.md` and `docs/OPERATIONS.md` both name logged standalone `reconcile-plan-walk` follow-on `detail-reconcile` with the same gates as step 1 (`cmd_review_walk` logged region) and receipt emission in `plan_tool/launcher.py:_record_reconcile_failure_receipt`.
3. **RUNBOOK vs help** — `RUNBOOK.md` reflects apply-driven `detail-reconcile`; `plan_tool/cli/review_cmd.py` parser help for `reconcile-plan-walk` is unchanged (byte-compare or `git diff` shows no `review_cmd.py` in this step’s commit).
4. **Backlog** — `BUG_BACKLOG.md` has the dated shipped line and no longer lists the walk-no-logger follow-on slice under **Remaining slices**; `BACKLOG.md` **#176** no longer lists `reconcile-plan-walk` as unlogged, and its **Test pin** no longer tells readers to add the walk to `CALLER_BOUND_SITES`.
5. **Changelog** — New fragment parses under `changelog.d/README.md` rules (category heading + user-facing bullets).
6. **Links** — `DATA_CONTRACT.md` anchor `#modelfailurereceipt` (or current heading slug) still resolves from `docs/OPERATIONS.md` relative links.
7. **No line-number citations** — Doc edits use symbol/section anchors only (future reconcile audits).
8. **Step 2 green** — `uv run pytest tests/cli/test_review_cmds.py -k reconcile_plan_walk -q` and `uv run pytest tests/test_review_walk.py::TestCliReviewWalkSubcommand -q` pass on the branch that includes steps 1–2.

## Acceptance criteria

- `DATA_CONTRACT.md` **Step-scoped reconcile** includes logged standalone `reconcile-plan-walk` follow-on `detail-reconcile` with `phase` `claude_call`, the three reasons, `_run/<run-log-slug>/` sidecars, walk JSONL location, and no-receipt gates matching step 1.
- `docs/OPERATIONS.md` `model_failure_receipt` bullet includes the same walk producer without contradicting `DATA_CONTRACT.md`.
- `RUNBOOK.md` plan-audit and near-neighbor tables describe walk Claude spend consistently with apply dispatch; `git diff` for this step includes no edits under `plan_tool/cli/review_cmd.py` parser registration.
- `changelog.d/reconcile-plan-walk-model-failure-receipts.md` exists with at least one **### Added** user-facing bullet.
- `BUG_BACKLOG.md` contains **Standalone reconcile-plan-walk follow-on detail-reconcile slice shipped** with a calendar date; **Remaining slices** omits the walk-no-logger follow-on item; **Files** and **Symptom** describe only still-open producers.
- `BACKLOG.md` **#176** no longer names `reconcile-plan-walk` among verbs that open no run log, and its **Test pin** no longer instructs adding the walk to `CALLER_BOUND_SITES`.
- `uv run pytest tests/cli/test_review_cmds.py -k reconcile_plan_walk -q` exits 0.
- `uv run pytest tests/test_review_walk.py::TestCliReviewWalkSubcommand -q` exits 0.

## References

- [DATA_CONTRACT.md](DATA_CONTRACT.md) — **Step-scoped reconcile** and `model_failure_receipt` field contract.
- [docs/OPERATIONS.md](docs/OPERATIONS.md) — **Run logs** event list and headless reconcile notes.
- [RUNBOOK.md](RUNBOOK.md) — Plan-audit command table and reconcile near-neighbor discriminator table.
- [changelog.d/README.md](changelog.d/README.md) — Fragment naming and categories.
- [docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/01-cmd-review-walk-open-runlogwriter-when.md](docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/01-cmd-review-walk-open-runlogwriter-when.md) — Logger gates to copy into doc no-receipt lists.
- [docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/02-pin-standalone-reconcile-plan-walk.md](docs/implementation-plans/plan-details/reconcile-plan-walk-detail-reconcile-model-failure-receipts/02-pin-standalone-reconcile-plan-walk.md) — Receipt tests that must stay green.
- [changelog.d/reconcile-plan-refresh-model-failure-receipts.md](changelog.d/reconcile-plan-refresh-model-failure-receipts.md) — Changelog tone precedent for step-scoped drift reconcile.

## Applicable guardrails

- **Plan intent** — Docs describe receipts for follow-on `detail-reconcile` on a logged standalone walk only; do not imply walk `apply_finding` receipts or completeness-path coverage.
- **Step intent** — Bookkeeping and operator docs only; no production code or argparse help edits.
- **Scope guardrails** — No new receipt fields, sidecars, or exit-code policy in prose; no raw model text in JSONL; walk printed results and apply outcomes stay as-is in documentation claims.
- **Out of scope (plan)** — Walk `apply_finding` receipts, uncovered completeness producers, `jira` logging for **#176**, parser `help` updates, and any gate keyed on receipts.

## Deferred

- **BACKLOG #176 for `jira`** — Walk logging is this plan; `jira` still needs a run-log writer when that backlog item is picked up.
- **Walk `apply_finding` receipts** — Still listed under BUG backlog **Remaining slices**; separate plan.
- **Argparse help for `reconcile-plan-walk`** — Plan explicitly refuses rewriting `help=`; RUNBOOK carries the nuanced Claude-spend story until a dedicated help pass is scoped.
- **`docs/cli/` generated flag reference** — Regenerating CLI reference is out of this step’s `files:` list; RUNBOOK/OPERATIONS/DATA_CONTRACT are the operator contract for this slice.
