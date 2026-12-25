### Changed

- A prompt over 170,000 bytes is refused for `agy`. `agy` cuts a longer prompt and still reports success. Shorten the input or use another backend. Large `roadmap` prompts can exceed this limit, so run them on another backend.

### Fixed

- A prompt over 100,000 bytes is sent to `agy` on stdin, so it no longer fails to start on Linux with "Argument list too long".
