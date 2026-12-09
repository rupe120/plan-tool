### Added

- Repair loops in `create`, `detail --iterate` and `completeness-audit
  --iterate`, including those reached through `split` and `merge`, report each
  round in one shared form, labelled `Repair round`: open findings by severity, resolved, new and carried
  over, elapsed time, stall progress and how to request a graceful stop. A loop
  that applies nothing says so.
- `completeness-audit` ends with a closing summary of the result, the audited
  stage, the number of plan versions audited in total and at that stage, changes since the previous audit
  and any advisories. It prints on stderr under `--json`.
- The shared directives tell a driving session to relay these summaries, to
  request a graceful stop when asked, and to pause for review every N audit runs
  when asked.
