### Fixed

- A failed `plan-tool run` test gate or step gate now keeps the end of
  the gate output in the step `status_note`, so the last line of the
  failure stays visible.
