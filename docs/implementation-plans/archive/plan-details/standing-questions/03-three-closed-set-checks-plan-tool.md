> **Auto-archived**: this plan was swept on 2026-11-30 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Add the three closed-set checks to `plan_tool/questions.py`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/questions.py` gains `audit-rounds`, `findings-by-severity` and `step-count`. Each reads the saved final completeness reports of manifest-listed plans whose earliest saved report is dated on or after the check's `since` date. A call returns a frozen result: how many plans matched, which were omitted for a missing input, and one row per counted plan. When no plan qualifies the result says there are no plans yet. The checks write nothing, call no backend, and print no verdict. The main design decision is that one internal loader supplies a plan's eligible sidecars to all three checks, so the date rule and the eligibility filter exist once.

## Table of Contents

- [Why](#why) — what the three numbers are for
- [Input](#input) — the saved-report contracts this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — the two files touched
- [Implementation](#implementation) — date rule, per-check aggregation, result shape, constraints
- [Tests](#tests) — named cases and the green gate
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [References](#references) — docs and code to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work other steps own

## Why

The owner reads standing questions to decide whether a design is working. Today the evidence is handoff prose. This step produces three counts from saved artifacts (audit rounds, findings by severity, step count over time) so a due question carries a number. The step only supplies the numbers. Step 2 parses which question names which check and `since` date, and the CLI step prints the result.

## Input

- **Step 1 output:** `plan_tool/completeness_report.py:saved_audit_revision_count(plan_slug, repo_root, plan_path)` returns an `int`. `audit-rounds` calls it and does not re-count. It returns `0` when it counts nothing.
- **Step 2 output:** the check name and `since` date arrive as already-parsed values (a `str` and a `datetime.date`). This step does not parse `QUESTIONS.md`.
- **Manifest:** `plan_tool/locator.py:load_manifest_plan_paths(repo_root)` returns resolved absolute plan `.md` paths from `.plan-tool/plans.json`. It returns `[]` when the manifest file is missing and raises `ManifestError` on bad JSON.
- **Sidecars:** `plan_tool/review_persistence.py` supplies `plan_reports_dir(plan_path)`, `list_saved_reviews(...)` (newest-first, includes the sampler checkpoint file) and `load_review(path)` (raises `ReviewLoadError`).
- **Sidecar fields read:** `plan_tool/review_persistence.py:SavedReview.created_at` (ISO-8601 UTC string such as `2026-05-05T12:34:56Z`), `plan_tool/review_persistence.py:SavedReview.recommendations` (each has a `severity` string), and `plan_tool/review_persistence.py:SavedReview.plan_mass` (a `dict` from `plan_mass_to_json`, or `None` on a legacy sidecar). `plan_mass["step_count"]` counts committed steps.
- **Eligibility filter:** the same as `first_saved_plan_mass` and the round-count loop. The name must end with `COMPLETENESS_SIDECAR_SUFFIX`, `load_review` must succeed, and `is_reusable_audit_sidecar(saved)` must be true.
- **Limit on verification:** the tests prove the checks against sidecars built in `tmp_path`. They do not prove the counts match what an operator sees in a real repo. Step 5 reads the real repo for Q1 and Q2.

## Files (creates vs edits)

- **New files:** none. Step 2 creates both files, so this step edits them.
- **Existing files (edits only):**
  - `plan_tool/questions.py`: add the three checks, the result types, the shared sidecar loader, and a `CHECKS` table from check name to function.
  - `tests/test_questions.py`: add the cases under Tests.
- **Deliberately not touched:** `plan_tool/completeness_report.py` (step 1 owns it) and `plan_tool/review_persistence.py`. `first_saved_plan_mass` stays as is. `step-count` does its own scan so it reads each sidecar once.

## Implementation

**Required (not free to vary):**

- **One date rule.** A plan's date is the `created_at` of its earliest eligible sidecar that parses, converted to a UTC `datetime.date`. All three checks use it. A plan qualifies when that date is `>= since` (inclusive).
- **Plans come from the manifest only.** Use `load_manifest_plan_paths`. Do not glob the plans directory, and do not require the plan file to exist on disk. A path not in the manifest is never counted, which is how archived or removed plans stay out.
- **Shared eligibility.** One private loader returns a plan's eligible `SavedReview` objects oldest-first. Date, `audit-rounds` input, severity counts, and step counts all derive from it or from step 1's helper. A pre-apply checkpoint or other ineligible sidecar must never reach a check.
- **Undated plans are skipped, not omitted.** A plan with no eligible sidecar, or none whose `created_at` parses, has no date. An unparseable earliest `created_at` falls back to the next parseable one. It is neither matched nor omitted. Failing the filter is not a missing input.
- **Matched counts before omission.** `matched` is the number of plans that qualify by manifest and date. `omitted` is how many of those lack the check's input. Report both. `0 matched` yields the explicit "no plans yet" state, and `0 matched, N omitted` is impossible by definition, so name the reading as `matched == N omitted == N`, which means all matched plans were omitted. Do not merge the two states.
- **Omit, never estimate.** A plan that cannot supply the input is listed in `omitted_slugs`. No default or fallback value stands in for it.
- **Read-only.** No write, no `mkdir`, no backend call. Do not import `plan_tool.shell`, `plan_tool.launcher`, `plan_tool.backend` or `plan_tool.cli`.
- **No verdict.** The result carries numbers and slugs. It carries no pass/fail, ok/warn, or "due" flag, and a passing due date changes nothing.

**Per-check aggregation (detail owns these choices):**

- **`audit-rounds`:** one `int` per plan from `saved_audit_revision_count`. A count of `0` (eligible sidecars exist but none carries an audited revision) means the plan cannot supply the input, so it is omitted.
- **`findings-by-severity`:** read the earliest and the newest eligible sidecar, never a sum across rounds (summing would count the same unresolved finding once per round). Return `first` and `latest`, each a count per severity string present, so the trajectory is visible. An empty recommendation list is a measured zero, not an omission. Because every eligible sidecar has a recommendation list, this check omits no plan in practice. Keep the omission path anyway, since the result shape is shared.
- **`step-count`:** `first` is `step_count` from the earliest eligible sidecar whose `plan_mass` is a dict with an `int` `step_count`. `latest` is the same from the newest. A plan with no such sidecar (all legacy) is omitted. The two values may be equal. Read for reporting only, with no threshold.

**Suggested shape (one way):**

- Frozen dataclasses: a `CheckResult` (check name, `since`, `matched`, `omitted_slugs`, `rows`) with a property `no_plans_yet` true when `matched == 0`, and a small row type per check (slug plus its numbers).
- A table `CHECKS = {"audit-rounds": ..., "findings-by-severity": ..., "step-count": ...}` and one `run_check(name, since, repo_root)` that looks the name up. It must not branch on the check's name, and an unknown name raises `ValueError`. Step 2's parser owns the user-facing rejection of unknown names.
- Rows sorted by slug, so output is stable.

**Rejected alternatives:**

- Aggregating `findings-by-severity` across all rounds: it double-counts persistent findings and would need a de-duplication rule the plan does not authorize.
- Calling `first_saved_plan_mass` for the `first` step count: it works, but it re-reads every sidecar a second time for no new behavior.
- A check that estimates a missing `plan_mass` from the plan file: it contradicts "omitted and counted, never estimated".

## Tests

All in `tests/test_questions.py`. Build sidecars in `tmp_path` by mirroring the `_save_round` helper in `tests/test_completeness_report.py`. If `save_review` does not let a test set `created_at` and the filename timestamp, write the sidecar JSON directly from a saved one with those two values edited. Check the helper first. Build a manifest file at `tmp_path/.plan-tool/plans.json`.

### Tests for this step

- `test_plan_dated_before_since_is_excluded` — a plan whose earliest report is before `since` is not matched and not omitted.
- `test_since_boundary_date_is_inclusive` — a plan dated exactly `since` is matched.
- `test_plan_date_is_earliest_eligible_report_not_latest` — a later report after `since` does not rescue a plan whose first report is before it.
- `test_plan_not_in_manifest_is_never_counted` — an archived or removed plan with reports on disk is absent from every result.
- `test_pre_apply_checkpoint_is_never_counted_or_dated` — a checkpoint sidecar neither supplies the date nor adds a round, a severity count, or a step count.
- `test_ineligible_sidecar_is_skipped_not_omitted` — a plan with only ineligible sidecars is undated: `matched` excludes it and `omitted_slugs` does not list it.
- `test_unparseable_first_created_at_falls_back_to_the_next_parseable` — a bad earliest date falls back to the next parseable one, and a plan where none parse is undated rather than raising.
- `test_no_matching_plans_gives_no_plans_yet` — an empty manifest and an all-too-early manifest both give `matched == 0` and `no_plans_yet` true, for each check.
- `test_all_plans_omitted_is_not_no_plans_yet` — every matched plan lacks the input: the result keeps `matched == N`, lists N omitted, and `no_plans_yet` is false.
- `test_audit_rounds_returns_one_count_per_plan` — two plans with distinct revision counts return those numbers, matching `saved_audit_revision_count`.
- `test_audit_rounds_omits_plan_with_no_audited_revision` — the zero-count plan is in `omitted_slugs`.
- `test_findings_by_severity_reports_first_and_latest_report_not_a_sum` — the first report's counts and the latest report's counts are returned separately, and nothing is summed.
- `test_findings_by_severity_empty_recommendations_is_a_zero_row_not_an_omission` — a final report with no findings is a counted row.
- `test_step_count_reports_first_and_latest_committed_count` — a plan whose count changes across reports returns both numbers.
- `test_legacy_sidecar_without_plan_mass_is_omitted_and_counted_for_step_count` — an all-legacy plan is omitted for `step-count` and still counted in `matched`, while `audit-rounds` still counts it.
- `test_step_count_first_skips_legacy_sidecar_to_earliest_with_mass` — legacy earliest, mass later: `first` comes from the earliest sidecar that has mass.
- `test_each_check_returns_the_documented_shape` — one parametrized case over `CHECKS` asserts the result type, field names, and slug-sorted rows.
- `test_checks_write_nothing_under_reports_dir` — snapshot file names, bytes and mtimes under the reports directory before and after each check; they must be identical, and no directory is created for a plan with none.
- `test_checks_issue_no_backend_call` — patch `subprocess.Popen` and `subprocess.run` to raise, run all three checks, and assert `plan_tool.questions` imports no `shell`, `launcher`, `backend` or `cli` module.
- `test_result_carries_no_verdict_field` — assert the result and row field names contain no verdict, status, or due flag.

Green-before-done gate: every case above must be green before the step finishes. Mutate-check the two carve-outs: dropping the `is_reusable_audit_sidecar` call must redden the checkpoint test, and summing severities across reports must redden the final-report test.

## Acceptance criteria

- `run_check("audit-rounds", since, repo_root)` returns per-plan counts equal to `saved_audit_revision_count` for each matched plan.
- `run_check("findings-by-severity", ...)` returns first and latest severity counts from each plan's earliest and newest eligible sidecars.
- `run_check("step-count", ...)` returns `first` and `latest` committed step counts, and omits a legacy-only plan while counting it in `matched`.
- A plan before `since`, and a plan not in the manifest, appear in no result.
- With no qualifying plan, `no_plans_yet` is true; with all matched plans omitted, it is false and the omitted slugs are listed.
- No file under any reports directory changes during a check.
- `rg 'shell|launcher|backend|plan_tool\.cli|subprocess' plan_tool/questions.py` returns no import of those modules.
- `rg 'name ==|check ==' plan_tool/questions.py` shows the checks table is looked up, not branched on.
- `uv run pytest tests/test_questions.py tests/test_duplication.py -q` is green, with zero new duplicate groups.

## References

- `BACKLOG.md` #548 (scope contract), #540, #545; `QUESTIONS.md` — the questions these checks serve.
- `docs/TRACKING.md` § "Scope contract and anti-creep".
- `plan_tool/review_persistence.py` — `plan_reports_dir`, `list_saved_reviews`, `load_review`, `SavedReview`.
- `plan_tool/completeness_report.py` — `is_reusable_audit_sidecar`, `first_saved_plan_mass` (the closest existing pattern), `plan_mass_to_json`, `PlanMass`.
- `plan_tool/locator.py` — `load_manifest_plan_paths`, `slug_from_filename`.
- `docs/how-to/pipeline/audit.md` § "Round number — display only".

## Applicable guardrails

- **The plan's "## Scope guardrails", writes nothing and makes no model call:** this module may not write a file or invoke a backend. A check is a name looked up in the shipped table and never a command. The tempting site is the sidecar loader, where "repair" or "backfill" of a legacy `plan_mass` would be a write. Omit and count instead.
- **The plan's "## Scope guardrails", exit codes:** a result with omitted plans or no plans yet is returned data, never an error or a non-zero exit signal. This module raises only on a bad manifest or an unknown check name.
- **The plan's "## Audit guardrails", no semantic check, event trigger, gate, or second store:** the result carries no verdict, threshold, or "due" flag. `step-count` is reporting only, with no limit such as "over-engineered above N".
- **The plan's "## Out of scope", checks beyond the three named:** this step adds exactly three checks. Any fourth needs its own named question.
- **The plan's "## Out of scope", reading `BACKLOG.md`:** this module reads only the manifest and saved sidecars.

## Deferred

- CLI handler, command output, and rendering of the three results — the CLI step owns them; this step returns data only.
- Writing Q1 (#540) and Q2 (#545) into `QUESTIONS.md` and choosing which check each uses — step 5 owns that.
- Format documentation of the check names and result fields — the format-docs step owns it.
- A `CAPABILITIES.md` entry — it lands with the CLI step that registers the subcommand.
- Consolidating `first_saved_plan_mass` with this module's sidecar scan — a cross-module refactor, so route to `BACKLOG.md` if wanted.
