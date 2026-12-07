### Changed

- Enabled repair loops in `create`, `detail`, `completeness-audit`, `split`,
  and `merge` have no default round cap. By default, two consecutive
  completed rounds without a new lowest tracked finding count stop the loop.
  Scripts can set a positive per-loop cap with `--max-iterations N` or a
  cooperative elapsed-time limit with `--time-budget SECONDS`.
  Passing `--max-stall-rounds 0` disables the stall safeguard.
