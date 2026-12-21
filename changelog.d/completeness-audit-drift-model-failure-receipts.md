### Added

- Logged `plan-tool completeness-audit --iterate` records a redacted
  `model_failure_receipt` in the command run log when drift auto-reconcile's
  `detail-reconcile` call fails, raises, or returns exit 0 without usable
  findings, with local sidecar retention under `.plan-tool/parse-failures/_run/`
  when applicable. No receipt when auto-reconcile is off, `--allow-drift` skips
  the spend, the iterate run log is suppressed (nested completeness tail), or the
  logger is incomplete.