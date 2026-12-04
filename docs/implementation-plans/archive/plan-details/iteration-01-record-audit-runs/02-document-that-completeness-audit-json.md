> **Auto-archived**: this plan was swept on 2026-12-04 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Document that `completeness-audit --json` saves its final report

<!-- plan-tool:detail-format-version: 1 -->

## Summary

The live docs will say that `completeness-audit --json` saves the same timestamped report and findings sidecar as the same run without `--json`. The JSON payload is still printed only, never saved, and is unchanged. The edits are in `DATA_CONTRACT.md`, `docs/how-to/pipeline/audit.md`, `docs/GATES.md` and a new `changelog.d` fragment. The full explanation lives in one new subsection of `docs/how-to/pipeline/audit.md`, and the other files state the fact briefly.

## Table of Contents

- [Why](#why) — which statements step 1 makes wrong
- [Input](#input) — the behavior from step 1 that the docs describe
- [Files (creates vs edits)](#files-creates-vs-edits) — the four files touched
- [Implementation](#implementation) — what each file must say
- [Tests](#tests) — checks for a docs-only step
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [Applicable guardrails](#applicable-guardrails) — plan limits that bind this step
- [Deferred](#deferred) — what this step leaves alone

## Why

`docs/GATES.md` says only a non-JSON run writes the report and sidecar. `DATA_CONTRACT.md` and `docs/how-to/pipeline/audit.md` word the plan-quota case the same way. Step 1 makes `--json` runs save too, so these passages become wrong. A `--json` caller also needs to know about the new file in the working tree and the new chance of audit reuse. The already-implemented matches (`### Run`, `## Completeness`) are unrelated headings.

## Input

Step 1 makes `--json` runs save the final report. Confirm these points against the landed code in `plan_tool/cli/completeness_cmd.py` and `plan_tool/cli/completeness_phases.py`. If the code differs, the code wins.

- **Same artifacts:** runs with and without `--json` share one persist call.
- **Same exceptions:** a reused audit under audit-only writes no new report or sidecar. A plan-quota stop writes the Markdown report and withholds the final findings sidecar.
- **Output:** stdout under `--json` holds only the payload.
- **Commit:** `--commit` creates no commit under `--json`.
- **Reuse:** `_maybe_reuse_saved_audit` accepts only a saved audit that is still fresh. `--json` runs and other non-interactive runs auto-accept one with qualifying coverage. An interactive run asks first. `--audit-passes N` asks for a fresh audit unless reuse is requested explicitly, and `--no-reuse-audit` always audits fresh.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/json-audit-runs-save-reports.md`
- **Existing files (edits only):**
  - `DATA_CONTRACT.md` — the `completeness-audit --json` section and the `early_stop_reason` row of its coverage table.
  - `docs/how-to/pipeline/audit.md` — a new subsection, the high-level flow diagram and the "Terminal plan-quota coverage" paragraph.
  - `docs/GATES.md` — the `completeness-audit` passages about `--json`, the "(non-JSON) report" and saved reports.

## Implementation

**`docs/how-to/pipeline/audit.md`**

- Add one subsection, for example `### Saved reports under --json` (with `--json` in backticks), just before "Round number — display only". It must say:
  - A `--json` run saves the same timestamped report and sidecar as the same run without it, with the same exceptions (see Input).
  - The payload itself is not saved and is unchanged.
  - **Clean-tree risk:** a `--json` caller now finds a new report file under the plan's reports directory, and a later clean-tree gate can fail on it.
  - `--commit` under `--json` is deliberately left unchanged: it commits nothing, so the new files stay uncommitted.
  - A later run may reuse the audit a `--json` run saved, without a new model call. `--no-reuse-audit` forces a fresh one.
- In the "Terminal plan-quota coverage" paragraph, replace "For non-JSON output" so the sentence covers both kinds of run.
- In step 5 of the high-level flow diagram, make clear that every run saves the final report as described, and that `--json` prints the payload instead of the grouped report. Keep the reuse exception visible, either there or through the new subsection.

**`DATA_CONTRACT.md`**

- Under `### completeness-audit --json`, say that the payload is still not persisted and is unchanged, and that the run saves the same timestamped report and sidecar as the run without `--json`. Point to the new subsection for the clean-tree, `--commit` and reuse notes.
- In the `early_stop_reason` row, replace "non-JSON runs still retain the Markdown report" with wording that covers runs with and without `--json`.
- Leave the `## CLI JSON payloads` intro and the payload field table as they are. Both stay true.

**`docs/GATES.md`**

- "Every non-JSON ordinary final run writes…" must cover both kinds of run. Name the exception that a reused audit under audit-only writes nothing new.
- "One exception: a non-JSON terminal Cursor plan-quota stop…" must drop "non-JSON".
- "In the ordinary (non-JSON) report" must not suggest that a `--json` run has no report. One way: say that the grouped report has this layout, and that `--json` prints the payload instead.
- Next to the saved-report paragraph, state the clean-tree risk, the unchanged `--commit` behavior and the reuse note in a sentence or two, with a relative link to the audit how-to.

**Changelog fragment**

- Follow `changelog.d/README.md`. Use the slug filename, since the plan names no ticket key.
- Use a `### Changed` heading and a bullet list written for users of the tool.
- The fragment must say:
  - `--json` runs now save the report and sidecar.
  - A later run may reuse that audit without a new model call, and `--no-reuse-audit` forces a fresh one.
- It is worth one more clause that the new files can fail a later clean-tree gate.

**Wording limit:** do not write that every `--json` run saves both files. The reuse, plan-quota and failed-write cases do not.

## Tests

### Verification (non-code step)

This is a **non-code** step, so the test-authoring gate does not apply (it keys on `change_type`).

1. `rg -n -- '--json' DATA_CONTRACT.md docs/how-to/pipeline/audit.md` — no hit claims that a `--json` run saves nothing.
2. `rg -n -i -- '--json|non-JSON|JSON output|JSON run|plan.quota' DATA_CONTRACT.md docs/how-to/pipeline/audit.md docs/GATES.md` — read each hit. None implies that a `--json` run saves no report. Hits about payload fields or exit codes may stay.
3. `uv run pytest tests/test_data_contract.py -q` — passes.
4. Compare `changelog.d/json-audit-runs-save-reports.md` with a sibling such as `changelog.d/completeness-audit-failure-receipts.md` — the filename style and format match.
5. Follow each new link — the target file and heading anchor exist.

## Acceptance criteria

- `DATA_CONTRACT.md` § `completeness-audit --json` must say that the payload is not persisted and is unchanged, and that the run saves the same report and sidecar as without `--json`.
- `docs/how-to/pipeline/audit.md` must state the clean-tree risk, the unchanged `--commit` behavior, the possible reuse and `--no-reuse-audit`.
- No passage in the three docs may say or imply that only non-JSON runs save the report or sidecar, including both plan-quota sentences and the `early_stop_reason` row.
- `docs/GATES.md` must say that both kinds of run save the same report and sidecar.
- The changelog fragment must exist, mention reuse and `--no-reuse-audit`, and follow `changelog.d/README.md`.
- `tests/test_data_contract.py` must pass.

## Applicable guardrails

- **The plan's "## Scope guardrails":** the docs must describe the JSON payload and exit codes as unchanged.
- **The plan's "## Audit guardrails":** this step describes no new report content.
- **The plan's "## Out of scope":** describe `--commit` under `--json` as it is. Do not document retention, cleanup or a new store.

## Deferred

- Any code or test change for the `--json` save behavior — step 1 owns it.
- Changing `--commit` under `--json` — outside the plan.
