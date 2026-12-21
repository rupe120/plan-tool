### Added

- `plan-tool reconcile-plan` (and its `reconcile`/`review` aliases) records a
  redacted `model_failure_receipt` in the command run log when the semantic
  review call fails or returns an unusable reply, and when `--lessons` fails on
  its separate call, keeping the reply locally when retention applies.