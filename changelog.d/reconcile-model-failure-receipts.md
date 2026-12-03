### Added

- A failed or unusable step-scoped reconcile call (`detail --reconcile`,
  `reconcile-code`) records a redacted `model_failure_receipt` in the run log,
  and keeps the reply locally when there is one.
