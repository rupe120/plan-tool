### Fixed

- A review walk or `data-contract apply` step that did not land (blocked, empty diff, reverted,
  escalated, or a wrong path) is now recorded with the reason `not-applied`
  instead of as a deliberate decline, so the audit trend keeps the finding open.
  Reports saved earlier are unchanged.
