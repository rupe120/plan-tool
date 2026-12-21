### Added

- Logged `plan-tool reconcile-plan-walk` (and `reconcile-walk` / `review-walk`
  aliases) records a redacted `model_failure_receipt` in the walk run log when a
  follow-on `detail-reconcile` call fails, raises, or returns exit 0 without
  usable findings, with local sidecar retention under
  `.plan-tool/parse-failures/_run/` when applicable. No run log or receipt on
  validation exits, empty saves, remote skip-only or non-TTY report-only walks,
  unresolved plan path, or other no-spend paths.
- The same walk run log also carries `detail` dispatch `parse` receipts, and it
  opens lazily on the first apply or run key, so a walk that only skips or
  annotates writes no log.

### Changed

- `reconcile-plan-walk --help` and the `plan-tool --help` catalog now say "no
  fresh audit (applying a finding may spend claude)" in place of "no claude
  call".
