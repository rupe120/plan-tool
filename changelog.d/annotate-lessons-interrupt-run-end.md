### Fixed

- Ctrl-C during `plan-tool annotate` or `plan-tool lessons consolidate` now
  records `run_end` as interrupted with exit 130, instead of a successful
  run.
