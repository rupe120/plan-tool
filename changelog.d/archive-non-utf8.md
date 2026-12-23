### Fixed

- A file that is not UTF-8 no longer crashes plan archiving (replacing a plan, `sweep`, `withdraw`, and
  `annotate --archive`). The archive step is skipped and the reason names the file.
