### Added

- The release script accepts `--patch` to select a patch release for compatible changes whose fragments would otherwise select a minor bump. It refuses Breaking fragments and cannot be combined with `--minor` or `--publish`.
