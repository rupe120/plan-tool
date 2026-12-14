### Changed

- `plan-tool roadmap` now reads the current repository in all four stages, so it works for a large change to an existing project as well as for a new one. Stage 4 plans only the work still to be done, and a new project's first plan sets up the skeleton and test harness.
- A roadmap counts only implemented code and its own plans as existing. Unimplemented plans from elsewhere in the repository are not treated as built or as prerequisites.
- Roadmap backend calls now start in the roadmap's repository root, not the directory the command was run from.

### Fixed

- When a failed backend call is not retried because files changed, the message now says those files may include your own edits, so check them before discarding.
