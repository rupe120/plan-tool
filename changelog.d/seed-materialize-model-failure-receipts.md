### Added

- `plan-tool roadmap --materialize` and `--refresh-seeds` record a redacted
  `model_failure_receipt` in the run log for each rejected draft-seed model
  reply, and keep the reply locally when retention applies.