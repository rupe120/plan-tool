### Fixed

- `run --switch-branch`, the `create` branch-collision gate and `attach-branch`
  re-home now decide a branch switch by where HEAD ended up, not by Git's exit
  code. A failing `post-checkout` hook no longer reports "not switched" or "not
  created" after HEAD moved; the hook's complaint is shown as a warning and the
  new branch is bound.
- `run --switch-branch` finds a branch held by another worktree from the worktree
  list, so its guidance appears on Git 2.42 and later, which reworded the refusal.
- A failed `attach-branch` re-home from a detached HEAD names the commit it
  started on.
