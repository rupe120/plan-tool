### Added

- `plan-tool verify-all` (`--mode` sweep and `--rollup`, including aliases)
  records a redacted `model_failure_receipt` in the command run log when a
  per-step model call fails or returns an unusable reply, and keeps the reply
  locally when retention applies.