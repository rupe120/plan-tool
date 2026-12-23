### Added

- `split` and `merge` draft an `intent` for each new step that lacks one. At a terminal you accept, edit or decline
  each draft; with `-y` or without a terminal the drafts are accepted and printed. A merged step keeps the intent its
  members share. This makes one backend call, including under `--no-detail`. The review walk's merge does the same.
