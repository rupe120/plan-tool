### Changed

- `plan-tool convergence` now reports `enough-history`, not `converging`, for a
  plan with three or more saved audits and nothing showing they converged.
  `converging` is reported only when the latest audits ran on an unchanged plan
  with no recurring structural finding and no open critical or high finding.
