### Fixed

- `reconcile-plan-walk` no longer marks a `reconcile-code` finding it cannot act on as `applied`. Apply now says to re-run `reconcile-code` and records the finding as skipped, not applied; earlier `applied` marks stay until revisited with `--rewalk`.
