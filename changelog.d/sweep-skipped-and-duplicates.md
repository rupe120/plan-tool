### Fixed

- `sweep --commit` leaves out a plan it could not archive, so your uncommitted edits to it stay uncommitted, and the
  report lists it under "not archived:".
- `sweep --archive-duplicates` no longer overwrites an earlier archived plan of the same name; the duplicate is
  archived as `<name>.2.md`.
