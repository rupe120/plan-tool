> **Auto-archived**: this plan was swept on 2026-11-30 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Standing Questions
intent: An operator runs `plan-tool questions` and sees which standing questions are
  due for a look, each with the count its check produced from saved artifacts, or
  the statement that the question has no check and needs a person. The questions live
  in one file, `QUESTIONS.md` at the repository root; `BACKLOG.md` is never read.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/standing-questions.md
steps:
- id: 1
  intent: Give the `audit-rounds` check a read-only round count that shares one loop
    with the display number instead of copying it.
  files:
  - plan_tool/completeness_report.py
  - tests/test_completeness_report.py
  complexity: low
  change_type: refactor
  detail: docs/implementation-plans/plan-details/standing-questions/01-split-counting-loop-out-audit-round.md
  status: done
  description: 'Split the counting loop out of `audit_round_number` in `plan_tool/completeness_report.py`
    into a count-only helper that takes no current-run revision. `audit_round_number`
    keeps its signature and its `ValueError` on an empty revision, and calls the helper
    with the current run''s revision added to the set. The helper returns the number
    of distinct audited plan and detail revisions among saved final sidecars. It skips
    unreadable and ineligible sidecars and sidecars with no audited revision, exactly
    as the loop does today. Behavior is preserved: `audit_round_number` returns the
    same number for every input as before. No file is deleted, overwritten or truncated,
    so there is nothing destructive to dispose of. The existing tests in `tests/test_completeness_report.py`
    stay as they are and pin the display-only behavior. Add a case that the helper
    counts without a current revision, and that `audit_round_number` equals the helper''s
    count when the current revision is already among the saved revisions and the helper''s
    count plus one when it is not. This gives `audit-rounds` a read-only count without
    a second copy of the loop, which `tests/test_duplication.py` would reject.'
- id: 2
  intent: Let the tool find due questions in `QUESTIONS.md` by exact structure so
    a near-miss is reported instead of silently dropped.
  creates:
  - plan_tool/questions.py
  - tests/test_questions.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/standing-questions/02-create-plan-tool-questions-py-questions.md
  status: done
  description: 'Create `plan_tool/questions.py` with the `QUESTIONS.md` reader and
    nothing else yet. It reads the file for reading only and finds sections structurally.
    A section starts at a line that is exactly `## Q<N> — <question>` and runs to
    the next `## ` heading or the end of the file. Inside a section the reader recognizes
    only column-zero lines that are exactly `Status:`, `Revisit:`, `Check:` or `Backlog:`
    followed by a value. It trims trailing whitespace and CR, treats an indented line
    as not a label, and reads no notes. It ignores every heading and line inside a
    fenced block, using `plan_tool/review.py:fenced_spans`; it does not write a second
    fence recognizer. A section is malformed, reported by id and never guessed at,
    if it has no `Status:`, has `Revisit:` without `Check:` or the reverse, repeats
    a label, has a column-zero line that starts with one of those four labels but
    whose value cannot be parsed (including a `Backlog:` value that is neither `#<N>`
    nor `none`; `Added:`, `Why ask:`, `### Notes` and note lines are deliberately
    ignored, never malformed), or repeats an id. An unfenced heading that starts `##
    Q` followed by a digit and is not exactly `## Q<N> — <question>` (hyphen or colon
    variants) is malformed and reported with its line number. `## Questions` and any
    other heading that does not start `## Q<digit>` is not a question. A `Check:`
    name outside the shipped closed set (`audit-rounds`, `findings-by-severity`, `step-count`)
    or `none`, or a non-date `since`, is malformed and never run. Any other `## `
    heading ends the section above it and is otherwise ignored. A question is due
    when `Status` is `open`, a `Revisit:` date exists and it is today or earlier;
    a section with no `Revisit:` is not tracked, and an answered or promoted section
    is never due. The module takes today''s date as a parameter. The function never
    opens `BACKLOG.md`. Tests in `tests/test_questions.py` build sections as strings
    and pin both the rejections and the carve-outs: an untracked section with no `Revisit:`,
    an answered question with a past date, `Check: none` accepted without a number,
    an event-style trigger refused, a fenced entry-shape example ignored, and the
    reader never touching `BACKLOG.md`. Add a unit test that reads the real `QUESTIONS.md`,
    including its unfenced `## Questions` and `## Rules` headings and its fenced entry
    shape, and asserts no malformed report and no section other than Q-numbered ones;
    it holds both before and after step 5 adds Q1 and Q2. Add a test that a well-formed
    section carrying `Added:`, `Why ask:`, `### Notes` and note lines is not reported.
    This module carries no model invoker and no write path, so it has no destructive
    operations to dispose of.'
- id: 3
  intent: Give each standing question a number produced from saved artifacts, so the
    owner reads evidence and not handoff prose.
  files:
  - plan_tool/questions.py
  - tests/test_questions.py
  complexity: medium
  change_type: feature
  depends_on:
  - 1
  - 2
  depends_on_notes:
    1: Supplies the count-only round helper behind `audit-rounds`.
    2: 'Supplies the parsed `Check: <name> since <date>` value each check receives.'
  detail: docs/implementation-plans/plan-details/standing-questions/03-three-closed-set-checks-plan-tool.md
  status: done
  description: 'Add the three closed-set checks to `plan_tool/questions.py`: `audit-rounds`,
    `findings-by-severity` and `step-count`. Each is defined over the saved final
    completeness reports of the plans whose earliest saved report is dated on or after
    the check''s `since` date. The plans are those listed in the repo''s manifest
    (`.plan-tool/plans.json`, read through `locator.py`); an archived or removed plan
    is deliberately not counted, because the owner is waiting on current plans. A
    plan''s date is the `created_at` of its earliest saved report, and all three checks
    use that one rule. All three checks and that date rule read only sidecars that
    pass the shared eligibility filter; a sidecar that fails it is skipped and is
    not counted as an omitted plan. They read through `review_persistence` (`plan_reports_dir`,
    `list_saved_reviews`, `load_review`) and the same eligibility filter the round
    count uses, so a pre-apply checkpoint is never counted. `audit-rounds` returns
    one number per plan from the count-only helper in step 1. `findings-by-severity`
    returns the first and latest count per severity per plan from saved recommendations. `step-count`
    returns the first and latest committed step count per plan from the saved `plan_mass`
    snapshot, read for reporting only. A plan in the cohort whose reports cannot supply
    a check''s input is omitted and counted, never estimated; a plan with no eligible
    report has no date and is outside the cohort, neither matched nor omitted. The
    result states how many plans matched (those that qualify by manifest and date)
    and how many of those were omitted for a missing input, and when no plan qualifies
    by manifest and date it says there are no plans yet; all plans omitted reads as
    `0 matched, N omitted`, which is a different statement. Detail owns how a plan''s
    date comes from its saved reports, how each check aggregates across rounds, and
    which plans qualify at the edges. The checks write nothing and print no verdict.
    A due date is a checkpoint, not a deadline: nothing closes, promotes or changes
    when it passes. Tests build saved sidecars in `tmp_path` and cover: a plan before
    `since` excluded, a legacy sidecar with no `plan_mass` omitted and counted for
    `step-count`, no matching plans giving the explicit "no plans yet" result, and
    each check returning the documented shape. They also assert that no file under
    the reports directory changes during a check, and that the module issues no backend
    call.'
- id: 4
  intent: Let an operator run one command and see which standing questions are due,
    with the check numbers beside them.
  files:
  - plan_tool/cli/parser.py
  - plan_tool/cli/app.py
  - CAPABILITIES.md
  creates:
  - plan_tool/cli/questions_cmd.py
  - tests/cli/test_questions_cmd.py
  - docs/cli/questions.md
  complexity: medium
  change_type: feature
  depends_on:
  - 3
  depends_on_notes:
    3: Supplies the reader, due computation and the three checks the handler prints.
  detail: docs/implementation-plans/plan-details/standing-questions/04-read-only-plan-tool-questions-command.md
  status: done
  description: 'Add the read-only `plan-tool questions` command. Add a thin handler
    in `plan_tool/cli/questions_cmd.py`, register it in `plan_tool/cli/parser.py`
    (the subcommand list) and `plan_tool/cli/app.py` (the handler import and dispatch).
    The handler reads any optional flag with `getattr(args, name, default)`. It opens
    `QUESTIONS.md` at the repository root, compares each `Revisit:` date with today,
    and prints each due question with its id, text, the owning `Backlog:` entry and
    its check''s numbers. A `Check: none` question is printed as having no check and
    needing a person, with no number. It prints how many questions are not yet due
    (open questions with a `Revisit:` date after today; untracked, answered, promoted
    and malformed sections are not in that count), and lists malformed sections and
    lines with their id or line number. When `QUESTIONS.md` is absent it prints a
    statement that it is absent (wording owned by detail). It takes no invoker, writes
    no file and makes no model call. It exits non-zero only on failure to run (an
    unreadable `QUESTIONS.md`, a manifest rejected with `ManifestError`, or a bad
    `--today`), never on a due or malformed question. In the same step, add the `CAPABILITIES.md`
    entry citing the `questions` subcommand, its module paths and at least one valid
    MISSION principle id, so `plan-tool validate` reports neither an absent surface
    nor an orphan subcommand. Also add the `TESTING.md` check: the command takes no
    real-backend invoker, so no row is needed, and detail records that. Regenerate
    `docs/cli/questions.md` with `python -m plan_tool.cli_reference --write`; do not
    hand-edit it. Tests in `tests/cli/test_questions_cmd.py` call `main([...])` end
    to end in a temp repository. Integration marker applies to the end-to-end class
    only. They cover a due question listed with numbers, an undue one counted, a malformed
    file reported with exit 0, a hand-built namespace missing the new flags, and a
    file-tree snapshot showing nothing changed.'
- id: 5
  intent: Put the first two real questions into the file and document the convention
    where the other formats are documented.
  files:
  - QUESTIONS.md
  - docs/TRACKING.md
  - docs/reference/commands.md
  creates:
  - changelog.d/standing-questions.md
  complexity: low
  change_type: non-code
  depends_on:
  - 4
  depends_on_notes:
    4: The command must exist to confirm Q1 and Q2 each produce a result.
  detail: docs/implementation-plans/plan-details/standing-questions/05-first-two-questions-questions-md.md
  status: done
  description: 'Add the first two questions to `QUESTIONS.md` and document the convention.
    Before writing Q1 and Q2, confirm that `BACKLOG.md` still has #540 and #545; if
    one was removed or renumbered, name the entry that now owns its decision in the
    `Backlog:` line. Add `## Q1 — <question>` for #540, with `Check: findings-by-severity
    since <date>`, `Backlog: #540` and a `Revisit:` date and a `since` date for each
    of Q1 and Q2, supplied by the owner on 2026-11-30: `since` 2026-12-01 and `Revisit:`
    2027-01-15 for both questions (the executor must not change them; if they are
    ever missing it stops and asks the owner, and says so); a date in the future is
    acceptable, so a question that is not yet due at landing is fine. Add `## Q2 —
    <question>` for #545, with `Check: step-count since <date>` and `Backlog: #545`.
    Use the entry shape the file''s header defines, with dated notes in the past tense.
    Run `plan-tool questions` against both. Each must produce a result, an explicit
    "no plans yet", or a `0 matched, N omitted` statement, and either a "no plans
    yet" result or a `0 matched, N omitted` result (for example when no saved report
    carries `plan_mass`) meets the criterion and does not trigger the stop rule. If
    either question cannot be given a countable check from the table, stop and file
    that, because a list with no checks is the handoff prose this replaces. The counts
    are context for the owner''s reading and carry no verdict. In `QUESTIONS.md`,
    replace the header sentence "Nothing parses them yet, and a section does not need
    them." (the second half of the sentence that begins "Three optional plain lines";
    it wraps across two lines in the file) with a statement that `plan-tool questions`
    reads `Revisit:`, `Check:` and `Backlog:`, and that a section does not need them.
    Document the three optional lines, the closed check table and the date-only trigger
    beside the `QUESTIONS.md` pointer in `docs/TRACKING.md`, which is where the file
    is already described. Add the command''s entry to `docs/reference/commands.md`.
    Add a `changelog.d` fragment for the new command. Add Q1 and Q2 under `## Questions`,
    remove the `_(no questions yet)_` line and set `Last number issued:` to 2, as
    the file''s rules require. Nothing else is deleted: the header''s `Checkpoint
    on 2026-12-30` paragraph stays as a prompt to look, not a verdict, and the questions
    added here do not count toward it, because they are moved in at landing. `BACKLOG.md`
    is untouched. The real file must then yield exactly Q1 and Q2 and no malformed
    report. Verification, since this step has no production code and the test-authoring
    gate keys on `change_type`: run `plan-tool questions` and confirm there is no
    malformed report and that each of the two questions appears either as due, with
    a result, or in the not-yet-due count; run `plan-tool validate`; run `uv run pytest
    tests/cli/test_cli_reference.py -q`.'
- id: 6
  intent: Close out the backlog entry this plan came from so it does not read as pending
    work.
  files:
  - BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 5
  depends_on_notes:
    5: Q1 and Q2 and the documentation must have shipped before the entry is removed.
  detail: docs/implementation-plans/plan-details/standing-questions/06-update-backlog-md-that-work-has-shipped.md
  status: done
  description: 'Update `BACKLOG.md` now that the work has shipped. Remove the #548
    entry and its promotion stub if one exists (see `docs/TRACKING.md` § "Promotion
    stubs"). Leave #540 and #545 in place, since they own their own decisions and
    Q1 and Q2 point at them. Check the remaining `BACKLOG.md` text for references
    to #548 and for prose describing the bullet-on-entry storage option, which was
    rejected on 2026-11-30, and delete or correct what the removal invalidates. This
    step reads and edits `BACKLOG.md` only as a document. The `questions` command
    still never reads it. Deferred follow-ups, such as planned-test count checks and
    event triggers, stay refused or deferred by the seed and need no new entry.'
---
# Standing Questions

## Overview

A question the project is waiting on evidence for lives today as prose in a
backlog entry or a handoff, and nothing brings it back. A question becomes one
section of `QUESTIONS.md` with a revisit date and a named check. One new
read-only command reads that file, compares each date with today, and prints
the due ones with the check's numbers. It decides nothing.

## Problem statement

A question such as #540's (whether the audit should see the declared risk tier,
or whether calibrating the detail bundle is the lever) waits on evidence from
plans that have not been written yet. The measurements that answer them have each been a one-off script.
No command reads backlog entries today, so there is nothing to build on except
the saved audit reports that checks would count.

## Architecture

**A question is one section of `QUESTIONS.md`.** A
question starts at a line that is exactly `## Q<N> — <question>`; its `Q<N>`
is the id and the rest of the heading is the question. The section runs to the
next `## ` heading or the end of the file. It carries these lines, each a plain
line starting at column zero: `Added: <YYYY-MM-DD>`, `Why ask: <one line>` and
`Status: open`, `answered` or `promoted to #<N>`, then a `### Notes` list. This
seed adds three optional plain lines: `Revisit: <YYYY-MM-DD>`,
`Check: <name> since <YYYY-MM-DD>` (or `Check: none`) and `Backlog: #<N>` (or
`none`) naming the backlog entry that owns the decision. `Revisit:` and
`Check:` come together, so that a question without a check says so
(`Check: none`) instead of omitting the field. A question is due when its
`Status` is `open`, it has a `Revisit:` date, and that date is today or
earlier. A question with no `Revisit:` line is not tracked by the command. The
date is the only trigger: an event trigger ("after three plans") is refused
because it is a judgment, not an observable.

**The reader finds sections structurally.** It recognizes only a line that
starts a `## Q<N> — ` heading and, inside that section, a line that is
exactly one of `Status:`, `Revisit:`, `Check:` or `Backlog:` followed by its
value. It reads no note, and it ignores any heading or line inside a fenced
code block, which is where the file's header writes the entry shape, using the repository's one fence scanner (`review.py:fenced_spans`); it
does not write a second recognizer. Trailing whitespace and a CR are trimmed,
and an indented line is not a label. A section with no `Status:` line, with
`Revisit:` but no `Check:` (or the reverse), a repeated label within one
section, a column-zero label line whose value it cannot parse (including a `Backlog:` value that is neither `#<N>` nor `none`; `Added:`, `Why ask:`, `### Notes` and note lines are deliberately ignored, never malformed), or a duplicate id is reported as malformed with the id and is
never guessed at. A heading outside a fence that starts `## Q` followed by a digit and is not exactly `## Q<N> — <question>` (for example `## Q3 - question` with a hyphen, or `## Q3: question` with a colon) is reported as malformed with its line number, so a near-miss never drops a question silently. `## Questions` is not a near-miss. Any other `## ` heading, such
as one in the file's header, ends the section above it and is otherwise
ignored.

**Checks come from a closed set the tool ships.** A check name outside the set
is reported as malformed and is never run, so an entry cannot name a command.
Each value is defined over the saved final completeness reports of the plans
whose earliest saved report is dated on or after the `since` date. The plans are those listed in the repo's manifest (`.plan-tool/plans.json`, read through `locator.py`); an archived or removed plan is deliberately not counted, because the owner is waiting on current plans. A plan's date is the `created_at` of its earliest saved report, all three checks use that one rule, and a sidecar that fails the shared eligibility filter is skipped, not counted as an omitted plan:

| Check | Counts | Source | Shown as |
| --- | --- | --- | --- |
| `audit-rounds` | distinct audited plan and detail revisions per plan | a count-only helper factored out of #547's `audit_round_number`; it inherits that number's display-only limits (not monotonic, reports with no audited revision skipped) | one number per plan |
| `findings-by-severity` | findings per severity in each plan's first and latest saved final reports | saved recommendations | first and latest count per severity, per plan |
| `step-count` | committed step count in each plan's saved final reports | saved `plan_mass`, read for reporting only, inside #238's fence | first and latest count per plan |

`audit_round_number` cannot be called read-only: it requires the current run's
audited revision and adds it to the count. The check therefore needs the
counting loop factored into a count-only helper that both callers share, not a
second copy of the loop. How a check aggregates across a plan's rounds, and
which plans qualify at the edges, how a plan's date is established from its
saved reports, and the output when `QUESTIONS.md` is absent, are left to
`detail`.

Every value is counted from saved artifacts only, has one producer (the check
function), and is consumed only by the command's output. A plan with no saved
report has no date and is outside the cohort: it is neither matched nor omitted. The output says how many plans matched and how many of those were omitted for a missing input.

**The command is read-only by mechanism.** It opens `QUESTIONS.md` and the saved
reports for reading, takes no model invoker, and writes no file, so it cannot
make a Claude call. It exits non-zero only on failure to complete (an unreadable `QUESTIONS.md`, a rejected plan manifest or a bad `--today`), never on a
due question or a malformed line, per the repository's exit-code convention.

## Scope guardrails

- The command writes nothing and makes no model call; a check is a name from the
  shipped table, never a command.
- The revisit trigger is a date and nothing else.
- Exit codes follow the existing convention; a due or malformed question never
  changes one.

## Audit guardrails

- A finding proposing a semantic check, an event trigger, a gate, or a second
  store beside `QUESTIONS.md` (including bullets on backlog entries) is
  invalid, not deferrable.
- Stop if the first two questions (#540, #545) cannot be given a countable check
  from the table: file that and stop, because a list with no checks is the
  handoff prose this replaces.

## Expected placement

- A new read-only module for the reader and the three checks, a thin CLI handler
  for `questions`, and the format documentation beside the other format docs.
- Tests mirror the new module; `QUESTIONS.md` at the repository root carries Q1
  (#540) and Q2 (#545).

## References

- `BACKLOG.md` #548 (scope contract), #540, #545; `QUESTIONS.md` (its header defines the section shape).
- `docs/TRACKING.md` § "Scope contract and anti-creep".
- `CLAUDE.md` § "Validating a semantic property you cannot observe".
- `plan_tool/review.py:fenced_spans`, `plan_tool/review_persistence.py`
  (`plan_reports_dir`, `list_saved_reviews`, `load_review`).
- `plan_tool/completeness_report.py` (`audit_round_number`, from #547; the
  saved `plan_mass` snapshot).
- `docs/how-to/pipeline/audit.md` § "Round number — display only".

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Any check of a semantic property, such as whether a question "changed the
  design" or whether a plan is over-engineered; an event trigger; an arbitrary
  command as a check.
- Model calls, a gate, an exit-code change, a `should_continue` input, or a
  fourth exit.
- Closing a question, filing or editing a backlog entry, a scheduler, cron or
  notification; due is computed when the command runs.
- Any second store beside `QUESTIONS.md` (deliberately not: bullets on backlog
  entries, rejected 2026-11-30), reading `BACKLOG.md`, or a pipeline stage that
  blocks `create`, `detail` or `run`.
- Checks beyond the three named; a new check needs a named question that
  requires it and its own entry.

## Risks

- **Heading and line collisions:** prose inside a section could look like a
  heading or a label. Mitigated by exact `## Q<N> — ` line starts, exact-label
  lines, and fence exclusion with the existing scanner. A note that begins a
  line with a label such as `Status:` is the residual case; notes start with a
  date, so they do not.
- **Report variety:** older saved reports lack fields. A plan in the cohort whose reports cannot supply a check's input is omitted and counted, never estimated; a plan with no eligible report is outside the cohort and is not counted.
- **Round-count reuse:** `audit-rounds` needs a count-only helper shared with
  #547's `audit_round_number`. A copied loop fails `tests/test_duplication.py`.

## Testing

What proves the Outcome: a question past its date is listed as due with its
check numbers; one before it is not; a question with `Check: none` says so and
prints no number; a malformed line or an unknown check name is reported and
not run; a section with no `Status:`, with only one of `Revisit:` and `Check:`, repeating
or labelling twice within a section, repeating an id, or headed by a near-miss `## Q<digit>` line is reported malformed (`## Questions` is not); a section with
no `Revisit:` is not tracked; an answered question with a past date is not listed; a heading or line inside a fenced block is ignored; running the
command changes no file and no exit code beyond failure to run. The tests name
the carve-outs: the reader never opens `BACKLOG.md`, and an event trigger is
refused.

## Acceptance criteria

- `plan-tool questions` lists due questions with check results and states the
  number not yet due.
- The three checks and the `QUESTIONS.md` convention are documented where the
  other formats are.
- `QUESTIONS.md` carries Q1 (#540) and Q2 (#545), and each produces a result or
  an explicit "no plans yet" or `0 matched, N omitted` result. Either meets this criterion, including when no saved report carries `plan_mass`, and neither triggers the stop rule.
- The resulting plan's final step removes #548 from `BACKLOG.md` once shipped.

## Deferred

- Further checks, such as planned-test counts per plan, wait for a named
  question that needs one.
- Event-based triggers stay refused unless an owner decision reopens them with
  an observable.
