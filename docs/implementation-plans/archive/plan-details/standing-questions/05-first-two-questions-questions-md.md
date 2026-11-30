> **Auto-archived**: this plan was swept on 2026-11-30 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Add Q1 and Q2 to `QUESTIONS.md` and document the convention

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`QUESTIONS.md` gets its first two sections: Q1 for BACKLOG #540 (check `findings-by-severity`) and Q2 for BACKLOG #545 (check `step-count`). The `Last number issued:` line becomes 2, the `_(no questions yet)_` line goes away, and the header sentence saying nothing parses `Revisit:`, `Check:` and `Backlog:` is replaced by one saying `plan-tool questions` reads them. `docs/TRACKING.md` documents the three optional lines, the closed check table and the date-only trigger beside the existing `QUESTIONS.md` pointer. `docs/reference/commands.md` gets the command entry, and `changelog.d/standing-questions.md` is new. The key rule is that the owner supplies the revisit and `since` dates. The executor does not pick them and stops to ask if they are missing.

## Table of Contents

- [Why](#why) — what the first two questions prove
- [Input](#input) — owner-supplied dates and the outputs of steps 2 to 4
- [Files (creates vs edits)](#files-creates-vs-edits) — one new file, three edits
- [Implementation](#implementation) — pre-checks, the two sections, the doc edits
- [Tests](#tests) — verification for a step with no production code
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [References](#references) — docs and code to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves out

## Why

Steps 2 to 4 ship the reader, the three checks and the command, but the real `QUESTIONS.md` has no sections, so the command has nothing to report. Q1 and Q2 are the two questions that motivated the plan. Putting them in, with a countable check each, shows that a standing question carries a number and not handoff prose. This step also writes the convention into `docs/TRACKING.md` and `docs/reference/commands.md`, so a reader finds the format where the other tracking formats live.

## Input

- **Owner-supplied values (required before any edit):** a `Revisit:` date and a `since` date for each of Q1 and Q2 (four values). The owner supplied them on 2026-11-30: `since` 2026-12-01 and `Revisit:` 2027-01-15 for both Q1 and Q2. If any are missing, the executor must stop, say it is waiting on the owner for them, and edit nothing. A future date is fine, so a question that is not yet due at landing is acceptable.
- **Step 2 output:** `plan_tool/questions.py` parses sections and reports each near-miss as malformed. Read the landed label spellings and date formats from the module and the file header. The landed names win over any name in this detail.
- **Step 3 output:** the `CHECKS` table in `plan_tool/questions.py`. The valid names are `audit-rounds`, `findings-by-severity` and `step-count`.
- **Step 4 output:** the `plan-tool questions` command and its generated `docs/cli/questions.md`. The command's flags and output wording come from `plan_tool/cli/questions_cmd.py`, not from this detail.
- **`BACKLOG.md`:** the entries numbered #540 and #545 hold the wording and the decision each question tracks. Read them. Do not edit them.
- **Limit on verification:** the real counts depend on which saved reports exist in this checkout. They are context for the owner and carry no verdict. A `0 matched, N omitted` or "no plans yet" result is a valid outcome.

## Files (creates vs edits)

- **New files:**
  - `changelog.d/standing-questions.md`: one fragment for the new `plan-tool questions` command. Copy the heading and tone of a sibling fragment already in `changelog.d/`. This path is in the step's declared file list.
- **Existing files (edits only):**
  - `QUESTIONS.md`: add Q1 and Q2 under `## Questions`, set `Last number issued: 2`, remove the `_(no questions yet)_` line, and replace the "Nothing parses them yet" sentence.
  - `docs/TRACKING.md`: extend the `QUESTIONS.md` description with the three optional lines, the check table and the date-only trigger.
  - `docs/reference/commands.md`: add the `plan-tool questions` entry in the same form as the neighboring read-only commands.
- **Deliberately not touched:** `BACKLOG.md` and `BUG_BACKLOG.md`. `CAPABILITIES.md` and `docs/cli/questions.md` landed with step 4.

## Implementation

**Required (not free to vary):**

- **Confirm the backlog entries first.** Grep `BACKLOG.md` for `#540` and `#545`. If either was removed or renumbered, put the number of the entry that now owns that decision on the `Backlog:` line, and say so in the handoff.
- **Stop on missing dates.** The executor must not choose a date. This includes the revisit date, which is a prompt to look and not a deadline.
- **Q1 section.** Heading `## Q1 — <question>` for #540. Use the entry shape the file's header defines: `Added:`, `Why ask:`, `Status: open`, then the optional lines `Revisit: <owner date>`, `Check: findings-by-severity since <owner date>` and `Backlog: #540`, then `### Notes`. Take the question wording from the #540 entry, not from memory.
- **Q2 section.** Same shape for #545, with `Revisit: <owner date>`, `Check: step-count since <owner date>` and `Backlog: #545`. The `Revisit:` line is required here too: without it Q2 is untracked and never due.
- **Notes are dated and past tense.** One way: a single note per section recording that the question was moved in from the backlog entry's decision on the landing date, for example "2026-11-30: moved in from the #540 decision record." Do not invent findings.
- **Both questions must have a countable check from the closed table.** If either cannot be given one, stop and file that. A list with no checks is the handoff prose this replaces.
- **Header edits in `QUESTIONS.md`.**
  - Replace the sentence "Nothing parses them yet, and a section does not need them." with a statement that `plan-tool questions` reads `Revisit:`, `Check:` and `Backlog:`, and that a section does not need them.
  - Leave the `Checkpoint on 2026-12-30` paragraph unchanged. Q1 and Q2 do not count toward it, because they are moved in at landing.
  - Delete nothing else.
- **`docs/TRACKING.md` content.** Next to the existing `QUESTIONS.md` pointer, document:
  - the three optional plain lines, each on its own line;
  - the check table: `audit-rounds`, `findings-by-severity` and `step-count`, each reading saved completeness reports of manifest-listed plans, with `Check: none` meaning a person decides;
  - the trigger: a date and nothing else, computed when the command runs, never closing or promoting a question.
  
  Read the exact spellings off the landed module. Do not rename a heading in that file without grepping for inbound anchor links first.
- **`docs/reference/commands.md` content.** State that the command is read-only, takes no model call, prints due questions with their check numbers, prints the not-yet-due count and lists malformed sections, and exits non-zero only on failure to run. Link the generated `docs/cli/questions.md` for flags and do not copy them.

## Tests

### Verification (non-code step)

This step changes no production code. The test-authoring gate keys on `change_type` and does not apply. Check these in order:

1. `grep -n '#540\|#545' BACKLOG.md` shows both entries, or the replacement owners are named on the `Backlog:` lines.
2. `plan-tool questions` runs with exit 0. Its output has no malformed report and shows exactly Q1 and Q2. Each appears either as due with a result, or in the not-yet-due count. A "no plans yet" or `0 matched, N omitted` result meets this and does not trigger the stop rule.
3. `QUESTIONS.md` has `Last number issued: 2`, no `_(no questions yet)_` line, and the unchanged `Checkpoint on 2026-12-30` paragraph.
4. `grep -n '^Status: open$' QUESTIONS.md` returns both Q1 and Q2 and nothing from the fenced entry shape.
5. `plan-tool validate` reports no new finding.
6. `uv run pytest tests/cli/test_cli_reference.py -q` passes. It guards the generated CLI reference, which this step does not edit, so a failure means a stale `docs/cli/` file from step 4.
7. `git diff --stat` lists only `QUESTIONS.md`, `docs/TRACKING.md`, `docs/reference/commands.md` and `changelog.d/standing-questions.md`. `BACKLOG.md` is untouched.
8. Every link and section pointer added to the docs points to a real file or heading.

## Acceptance criteria

- `QUESTIONS.md` has exactly two sections, `## Q1 — …` and `## Q2 — …`, each with `Status: open`, a `Check:` line naming a table check with a `since` date, and a `Backlog:` line naming the owning entry.
- The revisit and `since` dates in both sections are the owner's, and the executor chose none.
- The header no longer says nothing parses `Revisit:`, `Check:` and `Backlog:`. It says `plan-tool questions` reads them.
- `plan-tool questions` shows no malformed report and accounts for Q1 and Q2.
- `docs/TRACKING.md` documents the three optional lines, the three-name check table and the date-only trigger beside the `QUESTIONS.md` pointer.
- `docs/reference/commands.md` has a `plan-tool questions` entry.
- `changelog.d/standing-questions.md` exists and describes the new command.
- `BACKLOG.md` has no diff.
- `plan-tool validate` and `uv run pytest tests/cli/test_cli_reference.py -q` pass.

## References

- `BACKLOG.md` #548 (scope contract), #540, #545 — the wording and decisions the two questions index.
- `QUESTIONS.md` — its header defines the section shape and the rules this step must follow.
- `docs/TRACKING.md` § "Scope contract and anti-creep", and the `QUESTIONS.md` pointer where the format is described.
- `plan_tool/questions.py` — landed label names, check names and date handling.
- `plan_tool/cli/questions_cmd.py` and `docs/cli/questions.md` — landed command behavior.

## Applicable guardrails

- **The plan's "## Scope guardrails":** the trigger stays a date, a check stays a name from the shipped table, and the docs this step writes must not describe any other trigger or an arbitrary command as a check.
- **The plan's "## Audit guardrails" stop rule:** if Q1 or Q2 cannot get a countable check from the table, this step stops and files that rather than shipping a question with no check.
- **The plan's "## Out of scope":** this step must not read, edit or add bullets to `BACKLOG.md`, must not add a second store beside `QUESTIONS.md`, and must not add a check beyond the shipped table.
- **Exit codes:** the documentation must say a due or malformed question never changes an exit code.

## Deferred

- Any check beyond the three in the table — a new check needs a named question that requires it and its own entry.
- Answering, closing or promoting Q1 or Q2 — those are the owner's decisions, and a date never does them.
- Editing or removing the backlog entries #540 and #545 — they stay until their own work ships.
