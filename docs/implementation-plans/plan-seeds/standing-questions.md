# Plan seed: Standing questions

Source: `BACKLOG.md` #548 (owner decisions 2026-11-28, 2026-11-29 and 2026-11-30). Counts audit rounds through a count-only helper factored out of #547's `audit_round_number`. Depends on #550 landing first: #550 creates `QUESTIONS.md` and its header, and this seed adds the reader and the first two sections.

Storage decision, dated: on 2026-11-29 the owner chose to keep questions as bullets on backlog entries; on 2026-11-30 the owner reversed that and chose a dedicated file, then chose the `QUESTIONS.md` that #550 defines, so there is one question file. The bullet-on-entry shape is not built and is not a fallback.

## Outcome

An operator runs `plan-tool questions` and sees which standing questions are due
for a look, each with the count its check produced from saved artifacts, or the
statement that the question has no check and needs a person. The questions live in
one file, `QUESTIONS.md` at the repository root; `BACKLOG.md` is never read.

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

**A question is one section of `QUESTIONS.md`, the file #550 defines.** A
question starts at a line that is exactly `## Q<N> — <question>`; its `Q<N>`
is the id and the rest of the heading is the question. The section runs to the
next `## ` heading or the end of the file. It carries #550's lines, each a plain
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
section, a line it cannot parse (including a `Backlog:` value that is neither
`#<N>` nor `none`), or a duplicate id is reported as malformed with the id and is
never guessed at. A `## Q` heading outside a fence that is not exactly
`## Q<N> — <question>` (for example `## Q3 - question` with a hyphen, or
`## Q3: question` with a colon) is reported as malformed with its line number,
so a near-miss never drops a question silently. Any other `## ` heading, such
as one in the file's header, ends the section above it and is otherwise
ignored.

**Checks come from a closed set the tool ships.** A check name outside the set
is reported as malformed and is never run, so an entry cannot name a command.
Each value is defined over the saved final completeness reports of the plans
whose earliest saved report is dated on or after the `since` date:

| Check | Counts | Source | Shown as |
| --- | --- | --- | --- |
| `audit-rounds` | distinct audited plan and detail revisions per plan | a count-only helper factored out of #547's `audit_round_number`; it inherits that number's display-only limits (not monotonic, reports with no audited revision skipped) | one number per plan |
| `findings-by-severity` | findings per severity in each plan's saved final reports | saved recommendations | a count per severity, per plan |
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
report is omitted and the output says how many plans matched.

**The command is read-only by mechanism.** It opens `QUESTIONS.md` and the saved
reports for reading, takes no model invoker, and writes no file, so it cannot
make a Claude call. It exits non-zero only on failure to complete, never on a
due question or a malformed line, per the repository's exit-code convention.

## In scope

- The optional `Revisit:`, `Check:` and `Backlog:` lines of `QUESTIONS.md`
  sections, and a reader of them and of `Status:`. #550 owns the rest of the
  section shape and the file.
- The read-only `plan-tool questions` command and its output.
- The three checks in the table, reusing the saved-report readers and the
  shared count-only round helper.
- Adding sections to the `QUESTIONS.md` that #550 creates, migrating #540 (`findings-by-severity`, as Q1) and
  #545 (`step-count`, as Q2) as the first two questions. The counts are context for the owner's reading, not an answer
  to #540's question, and the command prints no verdict beside them. The revisit date is set when
  the plan is authored. #540's
  decision is folded into `risk-profile-3-advisory-effectiveness.md`; Q1's
  `Backlog:` line names the entry that owns the decision and is updated if
  that entry is removed.
- The documentation of the three optional lines, placed with #550's pointer in
  `docs/TRACKING.md`, the command's reference entry, and tests.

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

## Risks

- **Heading and line collisions:** prose inside a section could look like a
  heading or a label. Mitigated by exact `## Q<N> — ` line starts, exact-label
  lines, and fence exclusion with the existing scanner. A note that begins a
  line with a label such as `Status:` is the residual case; notes start with a
  date, so they do not.
- **Report variety:** older saved reports lack fields. A plan whose reports
  cannot supply a check's input is omitted and counted, never estimated.
- **Round-count reuse:** `audit-rounds` needs a count-only helper shared with
  #547's `audit_round_number`. A copied loop fails `tests/test_duplication.py`.

## Testing

What proves the Outcome: a question past its date is listed as due with its
check numbers; one before it is not; a question with `Check: none` says so and
prints no number; a malformed line or an unknown check name is reported and
not run; a section with no `Status:`, with only one of `Revisit:` and `Check:`, repeating
or labelling twice within a section, repeating an id, or headed by a near-miss `## Q` line is reported malformed; a section with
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
  an explicit "no plans yet". A "no plans yet" result, including when no saved
  report carries `plan_mass`, meets this criterion and does not trigger the stop
  rule.
- The resulting plan's final step removes #548 from `BACKLOG.md` once shipped.

## Deferred

- Further checks, such as planned-test counts per plan, wait for a named
  question that needs one.
- Event-based triggers stay refused unless an owner decision reopens them with
  an observable.

## References

- `BACKLOG.md` #548 (scope contract), #540, #545; `BACKLOG.md` #550 (creates
  `QUESTIONS.md` and defines the section shape).
- `docs/TRACKING.md` § "Scope contract and anti-creep".
- `CLAUDE.md` § "Validating a semantic property you cannot observe".
- `plan_tool/review.py:fenced_spans`, `plan_tool/review_persistence.py`
  (`plan_reports_dir`, `list_saved_reviews`, `load_review`).
- `plan_tool/completeness_report.py` (`audit_round_number`, from #547; the
  saved `plan_mass` snapshot).
- `docs/how-to/pipeline/audit.md` § "Round number — display only".
