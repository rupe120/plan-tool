### Fixed

- `plan-tool reconcile-plan --refresh --dry-run` now does what its help says. It
  reports the files that drifted and the steps a refresh would reconcile, and it
  stops there: no backend call, no saved findings, no re-stamped baseline, no run
  log. Before this, a drifted plan was reconciled and written even under
  `--dry-run`. Without `--dry-run`, `--refresh` behaves as before.
