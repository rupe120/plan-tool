### Added

- `plan-tool verify-all --rollup --deep` (and aliases) records a redacted
  `model_failure_receipt` in the command run log when an acceptance-bullet
  model call fails, raises, or returns a reply with no parseable `## Verdict`,
  with the reply kept locally when retention applies.