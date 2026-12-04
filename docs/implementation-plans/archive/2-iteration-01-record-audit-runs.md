> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Iteration 01 Record Audit Runs
intent: Every `completeness-audit` run that produces a final report saves it, with
  or without `--json`, so a headless caller builds the same history as an operator.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/iteration-01-record-audit-runs.md
steps:
- id: 1
  intent: Make a headless `--json` audit leave the same saved report history as the
    same run done by an operator.
  files:
  - plan_tool/cli/completeness_cmd.py
  - plan_tool/cli/completeness_phases.py
  - tests/cli/test_completeness_cmd.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/iteration-01-record-audit-runs/01-plan-tool-cli-completeness-cmd-py.md
  status: done
  description: 'In `plan_tool/cli/completeness_cmd.py:finalize_completeness_run`,
    stop the `args.json` branch from returning before the report is saved. A `--json`
    run makes the same `_persist_and_present_report` call, with the same arguments,
    as the run without `--json`: the same `skip_sidecar_write` for an audit-only run
    that reused a saved audit, the same withheld findings sidecar on a terminal plan-quota
    coverage, the same `## Halt` report when the iterate loop halted, and the same
    `audit_stage` and verdict. Under `--json`, stdout carries only the payload from
    `_render_completeness_json`, whether or not a report file was saved. `quiet_presentation=True`
    alone does not deliver this: `_persist_and_present_report` suppresses printing
    only when `report_path` is set, so a reused audit under audit-only, or a failed
    report write, falls through to the console summary or grouped report. Under `--json`
    only, print nothing to stdout in those cases too, in audit-only and `--iterate`
    runs, including the pre-apply checkpoint call made during a `--json` run. A run
    without `--json` keeps its current fallback output, even where a call already
    passes `quiet_presentation=True`. The saved-path `info` line and warnings go to
    stderr. Leave the payload fields, the `early_exit_code`/rc precedence, the `--commit`
    gate (`not args.json` stays) and the `--fail-on-findings` handling as they are.
    Confirm that `_emit_convergence_loop_advisories` writes only to stderr before
    running it under `--json`. Destructive operations: none are added or changed.
    `write_completeness_report` only adds new timestamped `-completeness.md`/`.json`
    files under `plan_reports_dir`, nothing on this path deletes or overwrites a report,
    and retention or cleanup stays out of scope. Tests go in `tests/cli/test_completeness_cmd.py`.
    (1) A paired case runs the same audit-only run with and without `--json` and asserts
    both save a report and a sidecar with the same findings ids. The `--json` stdout
    must parse as JSON with nothing else in it, and the payload and rc must be unchanged.
    (2) The same pairing for an `--iterate` run, plus a halted run that returns its
    `early_exit_code`. (3) Carve-outs that must hold the same way under `--json`:
    a run that reuses a saved audit writes no new sidecar, and a plan-quota coverage
    writes the Markdown report but withholds the sidecar. (4) `--json --commit` still
    makes no commit. (5) Stdout parses as JSON in both no-report cases, a reused audit
    and a failed report write. Update the existing case near line 8112 that calls
    `finalize_completeness_run` with `args.json = True` if it now sees the new report
    file. Its existing assertion that a reused audit writes no sidecar must keep passing.'
- id: 2
  intent: Keep the documented `--json` contract true and record the user-visible change,
    as the acceptance criteria require.
  files:
  - DATA_CONTRACT.md
  - docs/how-to/pipeline/audit.md
  - docs/GATES.md
  creates:
  - changelog.d/json-audit-runs-save-reports.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  depends_on_notes:
    1: 'the shipped behavior: `--json` runs save the same report the run without it
      saves, and stdout stays the JSON payload alone'
  detail: docs/implementation-plans/plan-details/iteration-01-record-audit-runs/02-document-that-completeness-audit-json.md
  status: done
  description: 'Document that `completeness-audit --json` now saves its final report.
    In `DATA_CONTRACT.md` § `completeness-audit --json`, say that the payload itself
    is still not persisted and is unchanged, and that the run saves the same timestamped
    report and sidecar as the run without `--json`. In `docs/how-to/pipeline/audit.md`,
    update the places that describe `--json` to say the same thing. Add the clean-tree
    risk: a `--json` caller now finds a new report file under the plan''s reports
    directory, and a later clean-tree gate can fail on it. Say plainly that `--commit`
    under `--json` is deliberately left unchanged. Say too, in the docs and the changelog
    fragment, that a later run may now reuse the audit a `--json` run saved, without
    a new model call, and that `--no-reuse-audit` forces a fresh one. Update passages
    worded as "non-JSON" or "JSON output" that imply a JSON run saves no report, including
    the terminal plan-quota paragraph, and widen the verification search to those
    phrases. Update the passages of `docs/GATES.md` that say only a non-JSON run writes
    the report and sidecar, including its terminal plan-quota sentence, and include
    that file in the verification search, so every live description says both kinds
    of run save the same ones. Add a `changelog.d` fragment naming the change, following
    `changelog.d/README.md`. Verification for this non-code step (the test-authoring
    gate keys on `change_type` and does not apply): `rg -n -- ''--json'' DATA_CONTRACT.md
    docs/how-to/pipeline/audit.md` finds no remaining claim that a `--json` run saves
    nothing, `tests/test_data_contract.py` passes, and the fragment''s filename and
    format match its siblings.'
---
# Iteration 01 Record Audit Runs

## Overview

`--json` runs save the report that the same run without `--json` would save.

This is part 1 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It depends on nothing.

## Problem statement

`cli/completeness_cmd.py:finalize_completeness_run` returns from its `args.json`
branch before `_persist_and_present_report`, so a `--json` run saves no final
report. Nothing that reads report history can see those runs.

## Architecture

Settled by the owner on 2026-12-04: `--json` runs write report files.

- A `--json` run records exactly what the same run without `--json` records.
- Stdout stays the JSON payload alone.

## Scope guardrails

- No model call is added.
- The JSON payload and exit codes are unchanged.

## Audit guardrails

Do not ask for new report content.

## Expected placement

`plan_tool/cli/completeness_cmd.py`; `DATA_CONTRACT.md`,
`docs/how-to/pipeline/audit.md` and `docs/GATES.md` where they describe `--json`.

## References

- `plan_tool/cli/completeness_cmd.py`: `finalize_completeness_run`.
- `plan_tool/cli/completeness_phases.py`: `_render_completeness_json`.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- `--commit` behavior under `--json`.
- New report fields, a new store, retention or cleanup.

## Risks

- A caller sees a final report file that `--json` did not write before, which can
  fail a later clean-tree gate.
- A later run may reuse the audit a `--json` run saved instead of auditing
  again, as it does after a run without `--json`. `--no-reuse-audit` forces a
  fresh audit.

## Testing

A `--json` run leaves the same findings in the history as the same run without
it, and its payload and exit code are unchanged.

## Acceptance criteria

- Every `completeness-audit` run that would save a report without `--json` saves
  one with it.
- A `changelog.d` fragment names the change.

## Deferred

- Anything that reads the history (`iteration-02`).
