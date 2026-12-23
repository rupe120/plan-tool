### Fixed

- A step detail file that is not UTF-8 no longer crashes plan archiving, and the skip reason names it. Replacing a
  plan stops before writing. `sweep` and `withdraw` still archive the plan and leave its `plan-details/` folder in
  place. A plan file that is not UTF-8 still stops `sweep` and `withdraw` while they load it.
