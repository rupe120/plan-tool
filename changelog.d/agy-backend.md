### Added

- plan-tool registers the Antigravity CLI as the `agy` backend. Install
  `agy`, run `agy login`, and select it with `--backend agy` or
  `PLAN_TOOL_BACKEND=agy`.

### Changed

- A `gemini-*` model now selects `agy`. Pass `--backend gemini` to keep
  the provisional `gemini` CLI.
