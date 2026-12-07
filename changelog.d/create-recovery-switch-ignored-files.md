### Fixed

- Branch switches made by `plan-tool` (create's switch to the default branch
  and its recovery, `run --switch-branch` and the branch re-home) no longer
  overwrite ignored files: Git refuses the
  switch instead, and a failed restore is now reported as failed rather than
  as restored.
