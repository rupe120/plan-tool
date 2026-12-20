### Fixed

- Ctrl-C during `plan-tool suggest-gates` or a standalone
  `plan-tool completeness-audit --iterate` now records `run_end` as
  interrupted with exit 130, instead of `rc=1` with no error.
