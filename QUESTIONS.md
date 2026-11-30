# Open questions

A question about something that might become a backlog item, kept with a
running dated record of what has been learned. A question that is already work
belongs in [`BACKLOG.md`](BACKLOG.md) or [`BUG_BACKLOG.md`](BUG_BACKLOG.md), not
here. See [`docs/TRACKING.md`](docs/TRACKING.md) § "Which file does my entry go in?".

## Entry shape

````text
## Q<number> — <the question>

Added: <YYYY-MM-DD>
Why ask: <one line>
Status: <status>

### Notes

- <YYYY-MM-DD>: <what was learned, in the past tense>
````

`<status>` is one of `open`, `answered` or `promoted to #<N>`. The three
optional lines `Revisit:`, `Check:` and `Backlog:` are read by the `questions`
listing once #548 ships; this file does not need them.

## Rules

- A question and its notes live in exactly one place. A section whose
  `Backlog:` line names an entry is an index and revisit record for that
  entry's decision, not a copy of it.
- When a question becomes work, its notes move into the new backlog entry as
  provenance. The section here keeps its heading, `Status: promoted to #<N>`
  and a pointer, and loses its notes. Promotion is the one case where notes
  leave a section.
- Notes are dated, append-only and written in the past tense. A note is never
  rewritten, and it is free text that no tool parses.
- An answered question stays, with `Status: answered` and a final dated note,
  until the owner removes it. Removing deletes the whole section. Move an
  answer worth keeping to its durable home first.
- A question number is the next integer and is never reused.
- Find the open questions with `grep -n '^Status: open$' QUESTIONS.md`. A
  status is a line that is only `Status: <value>`, which is why the shape above
  never writes a literal status.
- To have a question answered, ask a coding session to read that section,
  notes included. Nothing in `plan-tool` does this.
- This file is not a place to keep finished work.

## Questions

_(no questions yet)_
