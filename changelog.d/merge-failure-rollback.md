### Fixed

- A `merge` whose plan write fails now puts the renamed downstream detail files
  back, so the unchanged plan no longer points at a file that moved. `split` now
  also keeps its downstream renames journaled when one of them raises partway.
- `merge` refuses, before changing anything (including `--dry-run`), when another
  step already names the merged step's detail path, instead of leaving that step
  to read the merged body.
