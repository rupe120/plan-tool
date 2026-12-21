### Fixed

- A full or read-only disk part-way through a command no longer aborts it. Every
  run-log event (phase and backend-call events, parse failures, checkpoints, and
  the roadmap events), not only the closing event and the model-failure receipt,
  now prints one warning for the run and lets the command carry on with its real
  result. Events after the first failed write may be missing from the log. A run
  log that cannot be opened still stops a command that spends a backend call.
