### Fixed

- A timed-out `run` test gate or step `gate` now kills the commands it
  started, so a retry does not race a leftover test process.
