### Added

- `plan-tool reconcile-plan --refresh` (and its `reconcile`/`review` aliases)
  records a redacted `model_failure_receipt` in the command run log when a drift
  `detail-reconcile` call fails, raises, or returns exit 0 without usable
  findings, with local sidecar retention when applicable. No run log on no-drift
  or other no-spend paths.