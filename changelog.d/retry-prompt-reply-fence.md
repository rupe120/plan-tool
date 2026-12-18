### Fixed

- `create` and `detail` retry prompts quote a rejected reply in a fence longer
  than any backtick run it contains, so a fenced reply stays inside the quoted
  block.
