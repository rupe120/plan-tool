### Fixed

- A plan file that is not UTF-8 no longer crashes `plan-tool`. The command names the file, and `list` and `sweep`
  report it as malformed and carry on with the other plans. It stopped every command, including ones on other plans.
