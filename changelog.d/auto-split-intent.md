### Added

- A split applied from a finding (`detail --split`, the convergence loop or the review walk) offers each new step an
  `intent` after you confirm it, the same way `split` does.

### Fixed

- A missing-intent warning names each step by title as well as id.
- An automatic split reports a missing step, instead of crashing, when the plan file was deleted during an apply.
