### Fixed

- A timed-out, interrupted, or hung-up `run` test gate or step `gate` now
  kills the commands it started, so a retry does not race a leftover test
  process.
