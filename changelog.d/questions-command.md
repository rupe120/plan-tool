### Added

- `plan-tool questions` lists the standing questions in `QUESTIONS.md` whose `Revisit:` date has arrived, each with its id, text, `Backlog:` entry and the numbers its check produced (or a note that it has no check and needs a person). A check's `since` date selects plans whose first saved final report is on or after it. The command also prints how many questions are not yet due and how many are open without a revisit date, and lists malformed sections. It is read-only, makes no model call, and exits 0 for due and malformed questions; `--today YYYY-MM-DD` fixes the date.
