> **Auto-archived**: this plan was swept on 2026-12-03 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Prove both reconcile commands put the failure receipt in their own run log

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Two CLI tests show that `detail --reconcile` and `reconcile-code` each leave one `model_failure_receipt` in the run log the command opens, with the exit code and report behavior unchanged. Both tests run the real command and the real `run_step`, replacing only the model call with a stub. The detail case goes in `tests/cli/test_reconcile_engine.py` and the code case in `tests/cli/test_run_cmd.py`. No production code changes.

## Table of Contents

- [Why](#why) — the gap these tests close
- [Input](#input) — contracts the tests rely on
- [Files (creates vs edits)](#files-creates-vs-edits) — what changes
- [Implementation](#implementation) — how to drive each command
- [Tests](#tests) — the two cases and the green-before-done gate
- [Acceptance criteria](#acceptance-criteria) — observable results
- [References](#references) — code and docs to read
- [Applicable guardrails](#applicable-guardrails) — plan limits that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

Step 1 covers `run_step` with a logger the test builds itself. That does not show that a command hands its own logger to `run_step`, or that the saved report and exit code stay the same through the CLI. The existing CLI reconcile tests mostly replace `run_step` with a fake, so they never reach receipt emission.

## Input

- **Step 1** makes `plan_tool/launcher.py:run_step` record `invoke` and `malformed-findings` receipts for the two reconcile modes.
- **CLI wiring:** `plan_tool/cli/reconcile.py:_run_detail_reconcile_path` and `_run_run_reconcile_step` both pass `run_logger=run_logger` to `run_step`. Neither passes `invoker`.
- **Run log:** `<repo_root>/.plan-tool/runs/<slug>/<run_id>.jsonl`, read with `plan_tool/run_log.py:read_run_events`. The slug is the plan name given on the command line.
- **Saved report:** `<plan dir>/plan-details/<slug>/reports/*-<kind>.json`, read with `plan_tool/review_persistence.py:load_review`.
- **Non-zero exit:** both functions return before the save.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `tests/cli/test_reconcile_engine.py` — add the `detail --reconcile` case.
- `tests/cli/test_run_cmd.py` — add the `reconcile-code` case.

`tests/cli/test_authoring_cmds.py` is in the step's file list but needs no edit. It only reaches `detail --reconcile` up to a flag guard. `tests/cli/test_reconcile_engine.py` is the reconcile-focused home for the detail case.

## Implementation

**Stub the model call, not `run_step`.**

- `run_step` binds its `invoker=shell_invoker` default when the function is defined, so patching `plan_tool.launcher.shell_invoker` has no effect.
- One way: set `plan_tool.cli.reconcile.run_step` to `functools.partial(launcher.run_step, invoker=stub)`. The real `run_step` then receives the CLI's own logger.
- The stub takes the prompt and returns `(exit_code, stdout)`. It needs no `_last_stats`, so the sidecar keeps `stdout`.
- Record the stub's calls and assert exactly one.
- Rejected: patching `plan_tool.launcher._run_streaming_once`. It runs the backend recovery code too, which these tests do not need.

**Drive each command through `main([...])`.**

- Use a `tmp_path` repo with a one-step plan, a `--manifest` file, the declared code file and a `.git` directory, then `chdir` into it. `_iter_basic_plan` and `_iter_setup_manifest` in `tests/test_cli.py` show the minimum shape. A small local helper is enough.
- Detail direction: `detail <name> --reconcile --step 1`.
- Code direction: `reconcile-code <name>` with no `--step`, on a step with status `current`. This reaches `_run_run_reconcile_step` without the extra setup that an explicit done-step selection needs. `run --reconcile` shares this function, so it needs no second case.
- Keep stdin non-interactive and pass no `--yes`, so no walk starts.
- Mark each case, or its class, `@pytest.mark.integration`.

**Reply text.** Put a unique marker string in each stub reply. Use it to check that the sidecar holds the reply and the JSONL does not.

**If a test fails because no receipt appears**, fix it in step 1's launcher change. Do not patch the CLI in this step.

## Tests

- `test_detail_reconcile_unusable_reply_leaves_one_receipt_and_keeps_report_and_exit_code` (`tests/cli/test_reconcile_engine.py`) — the stub returns exit 0 with no findings block. It asserts:
  - the command returns 0;
  - the one run-log file holds exactly one `model_failure_receipt`, with reason `malformed-findings`;
  - the receipt's `sidecar_path` points to a file under `.plan-tool/parse-failures/_run/<slug>/` that holds the reply;
  - exactly one `detail-reconcile` report is saved, with `outcome_evidence_valid` false;
  - the plan file is byte-identical;
  - the marker is not in the JSONL.
- `test_reconcile_code_failed_call_leaves_one_receipt_and_saves_no_report` (`tests/cli/test_run_cmd.py`) — the stub exits with a distinct non-zero code such as 3. It asserts:
  - the command returns that code;
  - stderr still has `step 1 exited with code 3; plan unchanged.`;
  - the one run-log file holds exactly one `model_failure_receipt`, with reason `invoke`;
  - no `run-reconcile` report exists;
  - the plan file is byte-identical;
  - the marker is not in the JSONL.

### Tests for this step

- The two cases above are the full set.
- Each must go red if step 1's emission for its reason is removed, or if its command stops passing `run_logger` to `run_step`.
- Both, and the existing suite, must be green before the step is finished (`uv run pytest tests/ -q -n auto`).

## Acceptance criteria

- Both new tests pass with no backend binary spawned and without `@pytest.mark.allow_real_claude`.
- Each command's own run log holds exactly one `model_failure_receipt`.
- `detail --reconcile` returns 0 on an unusable reply and saves a report with `outcome_evidence_valid` false.
- `reconcile-code` returns the stub's non-zero code and saves no report.
- No reply text appears in either JSONL.
- The step's diff touches no file under `plan_tool/`.

## References

- `plan_tool/cli/reconcile.py` — `_run_detail_reconcile_path`, `_run_run_reconcile_step`.
- `plan_tool/launcher.py` — `run_step`.
- `DATA_CONTRACT.md` § `ModelFailureReceipt` — receipt fields and dispositions.
- `TESTING.md` — invoker neutralization rules.

## Applicable guardrails

- **The plan's "## Scope guardrails", log redaction:** both tests check that the reply stays out of the JSONL.
- **The plan's "## Scope guardrails", unchanged outcomes:** the tests assert current exit codes and report behavior. Do not change production code to fit a test.
- **The plan's "## Audit guardrails":** assert that the receipt is delivered. Add no gate or reply-quality check.
- **The plan's "## Expected placement":** the cases go in the test files the plan names.
- **The plan's "## Out of scope":** add no cases for the excluded model calls.

## Deferred

- Receipt reason, disposition and write-failure variants — step 1 tests them at `run_step`.
- Separate CLI cases for `--all` sweeps, the walk's follow-on `detail-reconcile` call and `run --reconcile` — this step proves one path per direction.
- `DATA_CONTRACT.md`, operator docs, `BUG_BACKLOG.md` and the changelog fragment — step 3.
