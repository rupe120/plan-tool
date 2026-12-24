### Changed

- `reconcile-plan` (including `--refresh`) refuses `--step` on a step marked `done`, and a plan whose committed
  steps are all `done`. Pass `--allow-implemented` to run it anyway. `--dry-run` and a whole-plan run on a
  partly done plan work as before.
