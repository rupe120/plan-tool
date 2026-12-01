### Fixed

- Restoring or rendering a protected `## References` block after a later writer edited one of its lines no longer appends a second full copy. The restore now appends only the items of the original block that are missing, each whole (a top-level line with the indented lines and fenced block under it), and leaves the section alone when every item is already present.
