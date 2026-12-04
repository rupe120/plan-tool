### Fixed

- `detail`, `split`, `merge`, and `completeness-audit` now share a lock when they target the same plan through different discovery roots. Automatic completeness audits stay on the plan their parent command selected.
