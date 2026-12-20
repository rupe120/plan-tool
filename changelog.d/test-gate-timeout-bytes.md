### Fixed

- A `run` test gate or step `gate` that times out after printing output now
  returns exit 124 with the captured tail, instead of crashing with
  `TypeError: can't concat str to bytes`.
