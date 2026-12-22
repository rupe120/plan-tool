### Added

- `--commit` for `plan-tool reconcile-plan` and `reconcile-code`: the reconcile edits and the saved report are
  committed together, on a working tree that must start clean.

### Changed

- `plan-tool run --reconcile --commit` now commits the code edits and the saved report, and refuses a dirty working
  tree. It used to warn that `--commit` had no effect and commit nothing.
