### Fixed

- Fresh `plan-tool create` shares the receiving Git worktree's lock with existing-plan writers across discovery roots, and refuses to publish while that lock is held.
