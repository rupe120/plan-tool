### Added

- Logged `plan-tool reconcile-plan-walk` (and `reconcile-walk` / `review-walk`
  aliases) records a redacted `model_failure_receipt` in the walk run log when a
  follow-on `detail-reconcile` call fails, raises, or returns exit 0 without
  usable findings, with local sidecar retention under
  `.plan-tool/parse-failures/_run/` when applicable. No run log or receipt on
  validation exits, empty saves, remote skip-only or non-TTY report-only walks,
  unresolved plan path, or other no-spend paths.