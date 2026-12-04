> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Save the final report on `completeness-audit --json` runs

<!-- plan-tool:detail-format-version: 1 -->

## Summary

A `completeness-audit --json` run saves the same timestamped report and findings sidecar as the same run without `--json`, and its stdout stays the JSON payload alone. The change is in `plan_tool/cli/completeness_cmd.py:finalize_completeness_run` and `plan_tool/cli/completeness_phases.py:_persist_and_present_report`. Both kinds of run share one persist call, so their arguments cannot drift apart. The persist helper skips all stdout presentation when `args.json` is set.

## Table of Contents

- [Why](#why) — what a `--json` run loses today
- [Files (creates vs edits)](#files-creates-vs-edits) — the three files touched
- [Implementation](#implementation) — reorder the tail and silence stdout under `--json`
- [Tests](#tests) — paired runs, carve-outs and no-report cases
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [Applicable guardrails](#applicable-guardrails) — plan limits that bind this step
- [Deferred](#deferred) — what this step leaves alone

## Why

The `args.json` branch of `finalize_completeness_run` returns before `_persist_and_present_report`, so a `--json` run saves no final report. Anything that reads report history cannot see those runs. The function name matched the already-implemented heuristic, but the function still has the early return, so none of this step is done.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/cli/completeness_cmd.py` — in `finalize_completeness_run`, move the `args.json` branch below the persist and advisory calls.
  - `plan_tool/cli/completeness_phases.py` — in `_persist_and_present_report`, print nothing to stdout when `args.json` is set. Update its docstring.
  - `tests/cli/test_completeness_cmd.py` — add the cases listed under Tests.

## Implementation

**Recommended shape**

1. In `finalize_completeness_run`, let both kinds of run build `grouped_md` and `embedded_grouped_md`, compute `skip_sidecar_write`, call `_persist_and_present_report`, then call `_emit_convergence_loop_advisories`.
2. Place the `if args.json:` block right after the advisory call and before the `--commit` block. Keep its body as it is.
3. In `_persist_and_present_report`, add a `--json` arm ahead of the existing presentation arms. One way:
   - Read `getattr(args, "json", False)`. Tests build `args` without a `json` attribute, so a bare `args.json` would break them.
   - If a report was written, emit the existing `completeness report saved to …` `info` line.
   - Otherwise print nothing.
   - Skip `console_summary`, the grouped report and `_print_next_steps`.
   - Still run the `_final_qualified_result_sink` append and return `report_path`.

**Why the helper decides, not the caller**

- `quiet_presentation=True` is not enough. It only applies when `report_path` is set, so a reused audit or a failed write falls back to printing.
- Reading `args.json` inside the helper also covers `write_pre_apply_audit_checkpoint`, which already passes `args` through. No signature changes.
- Rejected: a second persist call inside the JSON branch. Two argument lists would drift apart.

**Must hold**

- Both kinds of run pass the same arguments to `_persist_and_present_report`, including `skip_sidecar_write`, `halt_reason`, `audit_coverage`, `audit_stage=sampled_audit_stage` and `verdict`.
- `_render_completeness_json` keeps receiving the same inputs, including `audit_stage=audit_stage`. That differs from the persist call's `sampled_audit_stage`; do not unify them.
- `early_exit_code` still wins over the render helper's rc, and `--fail-on-findings` under `--json` stays inside `_render_completeness_json`.
- A `--json` run returns before the `--commit` block. The `not args.json` conditions there and in `cmd_completeness` stay.
- A run without `--json` prints what it prints today, including the fallback output when `quiet_presentation=True` and no report was written.
- Warnings stay on stderr. This covers `warn` for a failed write and the round-number `info` lines.

**Checked at HEAD**

- `_emit_convergence_loop_advisories` prints only with `file=sys.stderr`, so it is safe under `--json`.
- The `print` calls in the iterate loop and deterministic checks in `plan_tool/cli/completeness_phases.py` pass `file=sys.stderr`. The stdout prints to guard are the ones in `_persist_and_present_report`, including its `_print_next_steps` call.
- `plan_tool/cli/authoring.py:_run_completeness_tail` sets `json = False`, so the parent next-steps flow is unaffected.

**Destructive operations:** none are added or changed. `write_completeness_report` only adds new timestamped files under `plan_reports_dir`.

## Tests

All cases go in `tests/cli/test_completeness_cmd.py`, mostly in `TestFinalizeCompletenessRun`. Stub `_sample_conceptual_audit` so no backend runs. "Parses as JSON" means `json.loads` on the whole captured stdout.

### Tests for this step

- `test_json_audit_only_saves_same_report_as_non_json` — both runs save a report and a sidecar with the same findings ids. Use at least one finding so the id comparison can fail. `--json` stdout parses as JSON, and the rc and payload match what `--json` produced before the change.
- `test_json_iterate_saves_same_report_as_non_json` — the same pairing with `IterativeBudget(enabled=True)`.
- `test_json_halted_iterate_persists_halt_section_and_returns_early_exit_code` — the saved Markdown contains `## Halt`, the rc is the `early_exit_code`, and stdout parses as JSON. Extending `test_json_includes_halt_fields_and_returns_rc2` is fine.
- `test_json_reused_audit_only_writes_no_sidecar_and_stdout_is_payload_only` — no new report files, and stdout parses as JSON.
- `test_json_plan_quota_writes_markdown_but_withholds_sidecar` — one `*-completeness.md` and no `*-completeness.json`.
- `test_json_commit_never_commits` — with `commit=True` and iterate enabled, `commit_all` is never called.
- `test_json_failed_report_write_keeps_stdout_payload_only` — make `plan_tool.completeness_report.write_completeness_report` raise `OSError`. Run both audit-only and iterate. Stdout parses as JSON and the warning is on stderr.
- `test_json_pre_apply_checkpoint_prints_nothing_to_stdout_when_write_fails` — call `write_pre_apply_audit_checkpoint` with `json=True` and a failing write. Stdout is empty.
- `test_non_json_pre_apply_checkpoint_keeps_fallback_output_when_write_fails` — the same call with `json=False` still prints the console summary.

**Existing cases**

- `test_audit_only_reuse_replays_budget_coverage_without_audit` reuses an audit, so its `--json` half writes no report. Its no-sidecar assertion must keep passing. Repeating that assertion after the `--json` call is a cheap addition.
- The `--json` half of the iterate reuse case in `TestIterateReuseCoverage` now writes a second report. Its report-count assertion runs earlier, so it needs no change.

Every case above and the whole of `tests/cli/test_completeness_cmd.py` must be green before this step is finished. Then run the plan's `test_command`.

## Acceptance criteria

- A `--json` run that did not reuse an audit under audit-only, has no plan-quota stop and writes successfully must leave one new final `-completeness.md` and `.json` pair.
- For the same inputs, the sidecar findings ids must match between the runs with and without `--json`.
- A `--json` run's stdout must parse as one JSON document, including when no report is saved.
- A reused audit under audit-only must write no new sidecar.
- A plan-quota coverage must write the Markdown report and no final findings sidecar.
- A halted iterate run must save `## Halt` and return `early_exit_code`.
- The payload fields and exit codes must be unchanged.
- `--json --commit` must create no commit.
- Runs without `--json` must produce the same stdout as before.

## Applicable guardrails

- **The plan's "## Scope guardrails":** this step adds no model call, and leaves the JSON payload and exit codes as they are.
- **The plan's "## Audit guardrails":** the saved report gains no new content.
- **The plan's "## Out of scope":** `--commit` under `--json`, the report fields and storage, and retention all stay as they are.

## Deferred

- Documentation of the `--json` contract and the changelog fragment — step 2 owns them. Ship both steps on the same branch.
- The clean-tree effect of a new report file after a `--json` run — step 2 documents it.
