### Fixed

- A full or read-only disk no longer turns a finished command into a traceback.
  If the run log cannot be closed, or a model-failure receipt cannot be
  appended, plan-tool prints one warning and the command keeps its real result
  and exit code. The in-flight snapshot is still cleaned up, so the run does not
  look hung. A run log that cannot be opened still stops a command that spends a
  backend call, except `reconcile-plan-walk`, which warns and continues without
  a log.
