### Fixed

- `sweep`, `withdraw` and `run --archive` leave a plan in place and registered when a detail file cannot be
  read or written, so you can fix the file and run `plan-tool sweep` or `withdraw` again. They archived the plan and left the whole `plan-details/` folder behind.
- A detail folder that cannot be removed after it was copied is reported, and the plan is still deregistered. The
  command crashed.
