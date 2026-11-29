### Added

- `completeness-audit` now states which audit round it is on, in the `--iterate` terminal summary (`round N`) and in the header line of a saved report whenever the round can be computed (#547). A round is one audit of a distinct plan and detail revision, so saving or reusing an audit of unchanged input does not raise the number, while a detail-only edit does. Audit-only and quiet runs show the number only in the saved report. The number is display only: it adds no limit, warning, gate or exit-code change.
