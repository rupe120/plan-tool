### Changed

- `plan-tool split`, `merge` and `scope-out` rewrite the `# Step N` heading of each detail file they rename, and list
  references to moved or carved steps (`step N`, `steps A–B`, `steps 3, 5 and 7`), with the file and line, for you to
  review. A split applied by `run --allow-split` and a merge applied from the review walk list them too. Bodies the
  command writes itself are not listed.
