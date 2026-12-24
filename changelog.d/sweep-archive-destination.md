### Fixed

- An `archive` path that cannot be used no longer crashes `sweep` or `withdraw`; the plan stays where it is and the
  report says why.
- `sweep --archive-duplicates` reports a duplicate it could not move instead of saying nothing.
- `sweep --dry-run` names the file the real run will write, and a plan-details collision note names the folder that
  was taken.
- `sweep --commit` includes the manifest only when the sweep changed it.
