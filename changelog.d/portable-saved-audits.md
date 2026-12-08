### Fixed

- Eligible saved completeness audits stay current across repository copies
  when the audited inputs match, including compatible legacy absolute detail
  paths. On upgrade, interrupted sampling tied to an old absolute-path
  fingerprint restarts once, and audit-shape advisories tied to that
  fingerprint stop displaying. Plans whose selected details are all outside
  the repository keep the same fingerprint and avoid both upgrade effects.
