### Fixed

- A malformed `.plan-tool/plans.json` in a parent directory no longer stops every command run inside a project whose own manifest is valid. The parent candidate is skipped with a `warning:` line on stderr. A malformed manifest in the innermost project root still fails with the error.
