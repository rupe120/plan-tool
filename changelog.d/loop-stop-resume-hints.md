### Fixed

- The resume commands printed when an iteration loop stops now change the run. `detail` and `completeness-audit` default `--iterate` off, so their printed commands ran no loop and ignored the larger budget; `detail` hints now carry `--iterate --force` (a written step body is skipped without `--force`, so these hints re-author the step) and `completeness-audit` hints carry `--iterate`. The `--max-iterations` hint is derived from the cap the run used instead of a fixed `5`, so a run that already used 5 or more rounds is no longer told to re-run with a value that is not larger.
