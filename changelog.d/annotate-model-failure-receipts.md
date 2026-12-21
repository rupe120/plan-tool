### Added

- `plan-tool annotate` records a redacted `model_failure_receipt` in the command
  run log when a model reply is rejected or the backend fails, and keeps the reply
  locally when retention applies.