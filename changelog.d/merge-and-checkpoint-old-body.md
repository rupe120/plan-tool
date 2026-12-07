### Fixed

- An interrupted or failed `merge` no longer lets the next `detail` run give the
  merged step one member's detail body, and a split or merge now discards the
  affected steps' authoring checkpoints so an older body cannot be written back.
