### Changed

- `plan-tool split`, `merge` and `scope-out` rewrite the `# Step N` heading of each detail file they rename, and list
  references to moved or carved steps (`step N`, `steps A–B`, `steps 3, 5 and 7`), with the file and line, for you to
  review. A merge applied from the review walk lists them too; a split applied by `detail --split` or the review walk
  does not. Bodies the command writes itself are not listed.
