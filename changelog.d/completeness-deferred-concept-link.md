### Fixed

- `completeness-audit --iterate` no longer stops with a `KeyError` when a
  deferred missing-concept-link finding reaches the deferral summary. The summary
  line now counts those findings and the run finishes normally.
