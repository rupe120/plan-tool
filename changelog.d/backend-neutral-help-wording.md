### Changed

- Help text, the `--help` catalog and runtime messages say "backend call" where
  they said "claude call", "claude tokens" or "spends claude", since `codex`,
  `cursor` and `agy` are supported backends too. This covers the spend wording
  in flag help, the drift halt message, the progress lines of
  `completeness-audit`, the `reconcile-plan --refresh` message and the run-log
  sink warnings. Event, phase and field names such as `claude_call_start` are
  unchanged.
