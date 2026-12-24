### Changed

- `reconcile-plan` (including `--refresh`) refuses `--step` on a step marked `done`, and a plan whose steps are all
  `done`. Pass `--allow-implemented` to run it anyway. A partly done plan is audited as before.
