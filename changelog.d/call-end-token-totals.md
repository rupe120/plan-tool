### Fixed

- Token counts in run logs for `claude` calls now cover the whole call. Long calls, and calls with subagents,
  previously reported only their last segment, sometimes a small fraction of the real total. Runs logged
  before this keep the lower figures.
