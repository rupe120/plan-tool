# Record every audit run

## Outcome

Every `completeness-audit` run that produces a final report saves it, with or
without `--json`, so a headless caller builds the same history as an operator.

## Problem statement

`cli/completeness_cmd.py:finalize_completeness_run` returns from its `args.json`
branch before `_persist_and_present_report`, so a `--json` run saves no final
report. Nothing that reads report history can see those runs.

## Overview

`--json` runs save the report that the same run without `--json` would save.

This is part 1 of 5 in the ordered `iteration` group: 01 record every audit
run, 02 trend after each audit, 03 graceful stop, 04 uncapped loops, 05
recurring findings. It depends on nothing.

## Architecture

Settled by the owner on 2026-12-04: `--json` runs write report files.

- Same report, same location, same conditions for withholding it as a run without
  `--json`.
- Stdout stays the JSON payload alone.
- A failed report write does not change the payload or the exit code beyond what
  the same failure does without `--json`.

## In scope

The `--json` path of `completeness-audit` finalization and its documentation.

## Out of scope

- `--commit` behavior under `--json`.
- New report fields, a new store, retention or cleanup.

## Allowed behavior changes

`--json` runs write report files under the plan's reports directory.

## Allowed reorganization

None.

## Scope guardrails

- No model call is added.
- The JSON payload and exit codes are unchanged.

## Audit guardrails

Do not ask for new report content.

## Expected placement

`plan_tool/cli/completeness_cmd.py`; `DATA_CONTRACT.md` and
`docs/how-to/pipeline/audit.md` where they describe `--json`.

## Risks

- A caller that relies on `--json` leaving the tree untouched now sees new files,
  which can fail a later clean-tree gate.

## Testing

With stubbed invokers: a `--json` run saves one report equal in findings to the
run without `--json`; stdout parses as JSON; a withheld report stays withheld;
exit code matches.

## Acceptance criteria

- Every `completeness-audit` run that would save a report without `--json` saves
  one with it.
- A `changelog.d` fragment names the change.

## Deferred

- Anything that reads the history (`iteration-02`).

## Stop / defer

File anything outside this fence in `BACKLOG.md` or `BUG_BACKLOG.md`.

## References

- `plan_tool/cli/completeness_cmd.py`: `finalize_completeness_run`.
- `plan_tool/cli/completeness_phases.py`: `_render_completeness_json`.
