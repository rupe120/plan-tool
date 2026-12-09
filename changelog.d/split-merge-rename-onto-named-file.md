### Fixed

- `split` and `merge` (including `--dry-run`) refuse, before changing anything,
  when moving a downstream detail file would land on a file another step names,
  instead of archiving that body and leaving the step pointing at it.
- Pressing Ctrl-C between a `split` or `merge`'s detail renames and its plan write
  now rolls the renames back, like any other failure.
