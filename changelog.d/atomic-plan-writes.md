### Fixed

- Step, status and structure changes now replace the plan file in one move, so an interrupt during that save leaves the old plan or the new one. `create`, `reprocess` and the apply revert still write in place. `split` and `merge` keep their renamed detail files when the new plan is already saved. The plan's folder must now be writable, and a saved plan does not keep its owner, ACLs, extended attributes or hard links.
