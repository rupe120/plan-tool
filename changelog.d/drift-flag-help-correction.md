### Fixed

- `--allow-drift` help no longer says a drift halt spends no backend calls. The
  halt skips the next apply, but by default the auto-reconcile pass still runs
  one `detail-reconcile` call per drifted step.
- `--no-auto-reconcile-on-drift` help names the real calls (`detail-reconcile`,
  one per drifted step) and points to `plan-tool detail <name> --reconcile
  --step N`. It pointed to `plan-tool run --mode reconcile`, which does not
  exist.
