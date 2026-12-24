### Added

- `split` and `merge` draft an `intent` for each new step that lacks one. At a terminal you accept, edit or decline
  each draft; with `-y` the drafts are accepted and printed; without a terminal or `-y` nothing is drafted and the
  steps are named so you can fill them in. A merged step keeps the intent its
  members share. This makes one backend call, including under `--no-detail`. The review walk's merge does the same.
