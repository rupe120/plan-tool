### Changed

- `plan-tool completeness-audit --json` now saves the same timestamped report
  and findings sidecar as the run without `--json`. The JSON payload and exit
  codes are unchanged.
- A later run may reuse the audit a `--json` run saved, without a new model
  call. Pass `--no-reuse-audit` to force a fresh audit.
- `--commit` still commits nothing under `--json`, so the new report files can
  fail a later clean-tree gate.
