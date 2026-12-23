### Fixed

- A prompt longer than 100,000 bytes is sent to `claude` and `codex` on standard input. Passing it as a command
  argument failed on Linux with "Argument list too long". A CLI that exits before reading such a prompt is
  reported with its own exit code and error.
