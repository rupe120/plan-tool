### Fixed

- A prompt over 100,000 bytes is sent to `cursor` on stdin, so it no longer fails to start on Linux with "Argument list too long".
