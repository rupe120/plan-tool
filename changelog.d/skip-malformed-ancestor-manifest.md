### Fixed

- A malformed `.plan-tool/plans.json` in a parent directory no longer stops every command run inside a project whose own manifest is valid. The parent candidate is skipped with a `warning:` line on stderr. A malformed manifest in the project's own root (the nearest root that has a manifest file) still fails with the error.
