### Fixed

- `create --from-existing` retries the direct source-split assessment once when
  the reply is not the requested JSON, instead of stopping on the first bad reply.
