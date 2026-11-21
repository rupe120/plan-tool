### Fixed

- Backend calls retry an unreadable Git baseline once before starting. If the baseline remains unavailable, a failed backend attempt stops instead of retrying over possible partial edits.
