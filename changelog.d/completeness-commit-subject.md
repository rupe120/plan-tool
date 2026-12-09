### Fixed

- `completeness-audit --iterate --commit` titles its commit "applied audit findings"
  only when the run changed the plan or its detail files. A run that only
  saved its reports now commits as "record audit report" and prints
  `committed audit report`.
