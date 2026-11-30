# Open questions

A question about something that might become a backlog item, kept with a
running dated record of what has been learned. A question that is already work
belongs in [`BACKLOG.md`](BACKLOG.md) or [`BUG_BACKLOG.md`](BUG_BACKLOG.md), not
here. See [`docs/TRACKING.md`](docs/TRACKING.md) § "Which file does my entry go in?".

Checkpoint on 2026-12-30: look at whether this file is being used. No question
or note added since 2026-11-30 is a reason to look, not a verdict. Keep the
file, change it or remove it (with its pointers in `docs/TRACKING.md`) as the
owner decides then.

## Entry shape

````text
## Q<number> — <the question>

Added: <YYYY-MM-DD>
Why ask: <one line>
Status: <status>

### Notes

- <YYYY-MM-DD>: <what was learned, in the past tense>
````

`<status>` is one of `open`, `answered` or `promoted to #<N>`. Three
optional plain lines, `Revisit:`, `Check:` and `Backlog:`, are read by
`plan-tool questions`, and a section does not need them.

## Rules

- A question and its notes live in exactly one place. A section whose
  `Backlog:` line names an entry is an index and revisit record for that
  entry's decision, not a copy of it.
- When a question becomes work, its notes move into the new backlog entry as
  provenance. The section here keeps its heading, `Status: promoted to #<N>`
  and a pointer, and loses its notes. Promotion is the one case where notes
  leave a section that stays.
- Notes are dated, append-only and written in the past tense. A note is never
  rewritten, and it is free text that no tool parses. The only deletions are
  promotion, which moves a section's notes out, and removing the whole section.
- An answered question stays, with `Status: answered` and a final dated note,
  until the owner removes it. Removing deletes the whole section. Move an
  answer worth keeping to its durable home first.
- A question number is one more than the number on the `Last number issued:`
  line below, and that line is updated when a question is added. A number is
  never reused, even after its section is removed.
- Find the open questions with `grep -n '^Status: open$' QUESTIONS.md`. A
  status is a line that is only `Status: <value>`, which is why the shape above
  never writes a literal status.
- To have a question answered, ask a coding session to read that section,
  notes included. Nothing in `plan-tool` does this, deliberately: a command
  that calls the assistant is a product surface that
  [`docs/history/backlog-decisions.md`](docs/history/backlog-decisions.md) § "#188"
  retired.
- Remove the `_(no questions yet)_` line when the first section is added, and
  restore it when the last section is removed.
- A review date or a `Revisit:` date is a checkpoint, a prompt to look and
  decide. It never closes, removes or promotes a question by itself.
- This file is not a place to keep finished work.

## Questions

Last number issued: 2

## Q1 — Does audit-visible tier context change anything, or was the bundle the lever?

Added: 2026-11-30
Why ask: BACKLOG #540 waits on evidence for whether the plan's declared tier moves the audit.
Status: open
Revisit: 2027-01-15
Check: findings-by-severity since 2026-12-01
Backlog: #540

### Notes

- 2026-11-30: Moved in from the #540 decision record.

## Q2 — Does a concrete count on a plan show a reason to ask whether it is overengineered?

Added: 2026-11-30
Why ask: BACKLOG #545 waits on replay evidence for its complexity-review criteria.
Status: open
Revisit: 2027-01-15
Check: step-count since 2026-12-01
Backlog: #545

### Notes

- 2026-11-30: Moved in from the #545 decision record.
