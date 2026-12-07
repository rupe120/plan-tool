### Changed

- Enabled repair loops in `create`, `detail`, `completeness-audit`, `split`,
  and `merge` have no default round cap. By default, two consecutive
  completed rounds without a new lowest tracked finding count stop the loop.
  Scripts can set a positive per-loop cap with `--max-iterations N` or a
  cooperative elapsed-time limit with `--time-budget SECONDS`.
  Passing `--max-stall-rounds 0` disables the stall safeguard. Per-complexity
  scaling of the detail round limit is gone, so an explicit cap applies as given
  (`detail --iterate --max-iterations 3` now allows three rounds on any step).
