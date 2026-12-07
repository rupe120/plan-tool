### Fixed

- Resume commands printed when a loop ends or is stopped now carry the backend,
  model, `--repo-root` / `--manifest` / `--plans-dir`, and the loop flags you
  passed (including `--max-iterations` and `--yes`). `create`'s loop hints now
  resume with `completeness-audit --iterate`, which repairs the published plan,
  instead of re-running `create`; the saved report's retry advice also lifts the
  stall limit.
