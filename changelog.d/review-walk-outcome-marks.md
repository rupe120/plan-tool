### Fixed

- The review walk records what a `detail` or `detail-reconcile` action did. A
  failed call is marked `failed` and re-prompted on the next walk, and a call that
  wrote nothing, or saved findings it did not walk (non-TTY), is marked `skip`
  instead of `applied`. A nested detail-reconcile walk no longer lends its last
  finding's mark to the finding that started it, and a structural split that
  landed is recorded `applied` instead of `skip`.
