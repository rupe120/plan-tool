> **Auto-archived**: this plan was swept on 2026-11-30 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Add the read-only `QUESTIONS.md` reader in `plan_tool/questions.py`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/questions.py` is a new leaf module that parses `QUESTIONS.md` text into question sections. It reports every near-miss as malformed instead of dropping it. It takes today's date as a parameter and returns which questions are due. It has no CLI, no checks, no model call and no write path, and it never opens `BACKLOG.md`. `tests/test_questions.py` pins the rejections and the deliberate carve-outs. It also reads the real `QUESTIONS.md`, so the file's unfenced `## Questions` and `## Rules` headings and its fenced entry shape are tested before and after step 5 adds Q1 and Q2. The main design decision is to reuse `plan_tool/review.py:fenced_spans` for fence handling and add no second fence recognizer.

## Table of Contents

- [Why](#why) — what the reader prevents
- [Input](#input) — the file shape and the one reused primitive
- [Files (creates vs edits)](#files-creates-vs-edits) — two new files
- [Implementation](#implementation) — parse rules, malformed reports, due rule, constraints
- [Tests](#tests) — named cases and the green gate
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [References](#references) — docs and code to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work other steps own

## Why

Today nothing parses `QUESTIONS.md`; its header says the `Revisit:`, `Check:` and `Backlog:` lines are reserved and "nothing parses them yet". The `plan-tool questions` command needs to find due questions by exact structure. A grep-style reader drops a mistyped heading or label without a sign. The reader reports those instead, so a question that is not being tracked is visible.

## Input

- **File shape:** `QUESTIONS.md` at the repository root. Its `## Entry shape` section holds an example inside a four-backtick fence, and that example contains a literal `## Q<number> — <the question>` heading and a `Status: <status>` line. The reader must ignore both.
- **Unfenced non-question headings at HEAD:** `## Entry shape`, `## Rules` and `## Questions`. After step 5 adds Q1 and Q2, the sections sit under `## Questions`. None of those three headings starts `## Q<digit>`.
- **Prose that contains label names:** the `## Rules` bullets mention `Backlog:` and `Revisit:` inside backticks mid-line. They are not column-zero, so the reader must not treat them as labels. The reader must also not reach any `Status:` line outside a Q-section.
- **Fence primitive:** `plan_tool/review.py:fenced_spans(text)` returns `(start, end)` character offsets. It is length-matching, tilde-aware and CRLF-safe, and an unclosed fence runs to the end of the text.
- **Limit on verification:** the tests prove the reader against hand-built strings and the real file. They do not prove the Q1 and Q2 text that step 5 writes. The real-file test is written so it holds both before and after that step.

## Files (creates vs edits)

- **New files:**
  - `plan_tool/questions.py`: the reader.
  - `tests/test_questions.py`: unit tests mirroring the module.
- **Existing files (edits only):** none. No `CAPABILITIES.md` entry is needed, because this step registers no subcommand. The entry lands with the CLI step.

## Implementation

**Required (not free to vary):**

- **Public shape.** Expose one parse function that takes the file text and returns the question sections plus a list of malformed reports. Expose one due function that takes the parsed result and a `datetime.date` for today. One way: frozen dataclasses for `Question` (id, heading line number, status, revisit date or `None`, check name or `None`, check `since` date or `None`, backlog reference) and `Malformed` (id or `None`, line number, reason). Another function may read the path into text, but it reads only the path it is given.
- **Leaf imports.** The only first-party import is `plan_tool.review.fenced_spans`. Do not import `plan_tool.cli`. Importing `review` is accepted for this step because `fenced_spans` is the repo's one fence scanner; the plan names it. Do not copy it and do not write a regex fence matcher.
- **Fence masking.** Compute `fenced_spans` over the whole text once. Ignore any line whose start offset falls inside a span. A fenced `## ` heading neither starts nor ends a section. A fenced label line is never read.
- **Line handling.** Split on lines, trim trailing whitespace and CR from each, and number lines from 1. A line with leading whitespace is never a label and is never a heading.
- **Section start.** A line that is exactly `## Q<N> — <question>` starts a section, where `<N>` is digits and `<question>` is non-empty, using the em dash with one space on each side. The section runs to the next unfenced line that starts with `## `, or to the end of the file.
- **Near-miss headings.** An unfenced line that starts `## Q` followed by a digit and is not exactly the shape above is reported as malformed with its line number. Hyphen and colon variants are the named examples. It starts no section. `## Questions`, `## Rules`, `## Entry shape` and any other heading not starting `## Q<digit>` is not a question; it only ends the section above it.
- **Labels.** Inside a section the reader recognizes only column-zero lines that start with `Status:`, `Revisit:`, `Check:` or `Backlog:`. Everything else is ignored, including `Added:`, `Why ask:`, `### Notes`, bullet notes and blank lines. Ignoring them is a rule, not an omission: never report them as malformed.
- **Value grammar (a fixed set; the reader never guesses):**
  - `Status:` is `open`, `answered`, or `promoted to #<N>`.
  - `Revisit:` is a `YYYY-MM-DD` date.
  - `Check:` is `none`, or one of `audit-rounds`, `findings-by-severity`, `step-count` followed by `since <YYYY-MM-DD>`. A named check without `since` is malformed. `none` takes no `since`.
  - `Backlog:` is `#<N>` or `none`.
  - Confirm this grammar against the plan body before coding. If the plan's step 3 format text differs, the plan wins, and the difference goes back to the plan instead of being patched silently here.
- **Malformed (reported by id, never guessed at).** A section is malformed when any of these holds:
  - no `Status:` line;
  - `Revisit:` without `Check:`, or `Check:` without `Revisit:`;
  - a repeated label;
  - a label line whose value fails the grammar above, including an unknown check name and a non-date `since`;
  - its id repeats an earlier section's id.
  A malformed section is never returned in the due list and its check is never run.
- **Due rule.** A question is due only when `Status` is `open`, a `Revisit:` date exists, and that date is on or before today. A section with no `Revisit:` is untracked and never due. An `answered` or `promoted` section is never due, whatever its date.
- **No file reads beyond the argument.** The module never opens `BACKLOG.md`; `rg 'BACKLOG' plan_tool/questions.py` may match only a docstring or the `Backlog:` label name, never an `open`/`Path` call.
- **No dispatch on id.** The reader never branches on a specific question number. Q-ids are data.

**Rejected alternatives:**

- A `## Q` regex that accepts hyphen or colon variants. It would make a near-miss silently work and defeat the reason the reader reports them.
- A third-party markdown parser. A line scan plus `fenced_spans` is the smallest thing that meets the contract.
- A second fence regex. `CLAUDE.md`'s fence rule in this repo forbids it; `fenced_spans` is already correct and tested.

**Gotchas:**

- The real file's fence uses four backticks around an example that contains no triple backticks. `fenced_spans` handles the length match, so do not special-case it.
- Offsets from `fenced_spans` are character offsets including line endings. Track each line's start offset with `splitlines(keepends=True)` so the two agree.
- A date parse must reject `2026-13-01` and `2026-1-5`. Use a strict `YYYY-MM-DD` pattern, then `date.fromisoformat`.

## Tests

All cases live in `tests/test_questions.py`, are unit tests with no marks, and build sections as strings. Only the real-file case reads from disk.

### Tests for this step

Every test below must be green before the step is finished.

- `test_well_formed_open_section_with_revisit_and_check_parses` — fields are read correctly.
- `test_section_ends_at_next_h2_and_ignores_unrelated_heading` — `## Rules` ends the section above and is not a question.
- `test_untracked_section_without_revisit_is_never_due_and_not_malformed` — carve-out: no `Revisit:` and no `Check:` is valid and untracked.
- `test_answered_question_with_past_revisit_date_is_never_due` — carve-out: `answered` and `promoted to #N` are never due.
- `test_due_on_today_and_earlier_but_not_future` — boundary: the revisit date equal to today is due, tomorrow is not.
- `test_check_none_is_accepted_without_a_number` — carve-out: `Check: none` with a `Revisit:` is valid.
- `test_event_style_trigger_is_refused` — an unparseable `Revisit:` such as `after the next release` is malformed, and the question is not due.
- `test_unknown_check_name_is_malformed_and_never_returned_as_runnable` — a name outside the closed set is rejected.
- `test_non_date_since_is_malformed` — `Check: audit-rounds since last week` is rejected.
- `test_none_with_since_is_malformed` — `none` takes no `since`.
- `test_revisit_without_check_and_check_without_revisit_are_malformed` — both directions.
- `test_missing_status_is_malformed_by_id` — the report carries the question id.
- `test_repeated_label_is_malformed` — a doubled `Revisit:` or `Status:` is reported.
- `test_unparseable_status_and_backlog_value_are_malformed` — `Backlog: soon` and `Status: done` are rejected; `Backlog: #540` and `Backlog: none` are accepted.
- `test_repeated_question_id_is_malformed` — the second section with the same `Q<N>` is reported.
- `test_near_miss_heading_variants_are_reported_with_line_number` — `## Q1 - x` and `## Q1: x` are reported with their line numbers and start no section.
- `test_h2_not_starting_q_digit_is_not_a_question` — `## Questions` and `## Quarterly notes` are ignored without a report.
- `test_indented_label_line_is_not_a_label` — an indented `  Status: open` does not satisfy the `Status:` requirement.
- `test_trailing_whitespace_and_crlf_are_trimmed` — a CRLF file parses like an LF file.
- `test_fenced_entry_shape_example_is_ignored` — a fenced `## Q<number> — ...` block with a `Status: <status>` line produces no section and no malformed report.
- `test_fenced_h2_does_not_end_the_section_above` — a fenced `## Heading` inside a section leaves the labels after it in the section.
- `test_well_formed_section_with_added_why_ask_notes_is_not_reported` — carve-out: `Added:`, `Why ask:`, `### Notes` and note lines are deliberately ignored, never malformed.
- `test_reader_never_touches_backlog_md` — in a temp directory holding a `BACKLOG.md` and a `QUESTIONS.md`, patch `builtins.open` and `Path.read_text` to fail on any path ending `BACKLOG.md`, then read and parse. Nothing fails.
- `test_real_questions_md_has_no_malformed_report_and_only_q_numbered_sections` — reads the repo's `QUESTIONS.md` and asserts an empty malformed list and that every section id is a `Q<N>`. It holds with zero sections today and with Q1 and Q2 after step 5. Run the checks by mutation: removing the fence from the entry-shape example must turn it red.

## Acceptance criteria

- Parsing the real `QUESTIONS.md` returns no malformed report and no section other than Q-numbered ones.
- A fenced `## Q<N> — ...` example yields no section and no report.
- A near-miss heading yields a malformed report carrying its line number.
- Each malformed condition in `## Implementation` yields a report naming the section id and the reason, and the section never appears in the due list.
- A question is due only when `Status` is `open`, a `Revisit:` date exists, and it is today or earlier.
- `rg 'fenced_spans' plan_tool/questions.py` shows the import and its use, and `rg '```|~~~' plan_tool/questions.py` shows no hand-written fence matcher.
- `rg 'open\(|read_text|BACKLOG' plan_tool/questions.py` shows no read of `BACKLOG.md`.
- `rg 'plan_tool\.cli' plan_tool/questions.py` returns nothing.
- `uv run pytest tests/test_questions.py tests/test_duplication.py -q` is green, with `tests/test_duplication.py` still at zero duplicate groups.

## References

- `QUESTIONS.md` — its `## Entry shape` section defines the heading and the label lines.
- `plan_tool/review.py:fenced_spans` — the fence scanner this step reuses.
- `docs/TRACKING.md` § "Scope contract and anti-creep" — the fence this step stays inside.
- `CLAUDE.md` § "Validating a semantic property you cannot observe" — why the reader asserts structure only.
- `BACKLOG.md` #548 (scope contract), #540, #545 — the entries behind Q1 and Q2; this step reads none of them.

## Applicable guardrails

- **The plan's "## Scope guardrails", no write and no model call:** this module has no write path and no invoker. A check is only a name this reader validates; it never runs one here.
- **The plan's "## Scope guardrails", date-only trigger:** the reader accepts a date as the sole trigger and reports anything else as malformed. Do not add an event trigger or a free-text trigger.
- **The plan's "## Scope guardrails", exit codes:** the module has no exit-code surface. A due or malformed question changes nothing here.
- **The plan's "## Audit guardrails":** do not add a semantic check, a gate or a second store. The tempting place in this step is the `Backlog:` value, where reading the named backlog entry to verify it would be convenient. The reader must not read it; it only validates the value's shape.
- **The plan's "## Out of scope", checks and reading `BACKLOG.md`:** the module holds the closed check-name set only as a validation list. It computes no counts.

## Deferred

- The three check implementations (`audit-rounds`, `findings-by-severity`, `step-count`) — a later step in this plan adds them; this reader only validates their names.
- The `plan-tool questions` handler, its output and exit behavior — a later CLI step owns the wiring and the `CAPABILITIES.md` entry.
- Q1 and Q2 in `QUESTIONS.md` and the `Last number issued:` update — step 5 owns them; the real-file test here holds before and after.
- The format documentation for the `Revisit:`, `Check:` and `Backlog:` grammar and the removal of "nothing parses them yet" from `QUESTIONS.md` — the docs step owns it.
