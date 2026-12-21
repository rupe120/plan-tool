### Added

- Nested `plan-tool detail`, `split`, and `merge` completeness tails record a
  redacted `model_failure_receipt` with `phase` `plan_audit` on the parent
  command run log when conceptual audit fails or rejects a reply, with local
  sidecars under `.plan-tool/parse-failures/<plan-slug>/` when applicable. The
  tail does not open a second `command` `completeness` log. Standalone
  `plan-tool completeness-audit` without `--iterate` still opens no run log and
  emits no `plan_audit` receipt. Nested iterate tails with a forwarded parent
  logger also record drift `detail-reconcile` `model_failure_receipt` rows on
  that parent JSONL when auto-reconcile runs.