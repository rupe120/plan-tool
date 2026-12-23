### Fixed

- `create --from-existing` pointed at the new plan's own path no longer moves the new plan to `archive/`. It reported
  success and left the manifest naming a missing file.
- `create` no longer warns that a source "no longer exists" when replacing a same-named plan already archived it, and
  it goes on to archive that source's original seed.
