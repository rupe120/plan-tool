### Added

- A rejected `create`, `detail`, or candidate proposal/review reply now leaves a `model_failure_receipt` in the run log beside the existing `parse_failure` row, carrying phase, attempt, reason, response byte count and digest, and sidecar disposition, with a repository-relative path only when the sidecar was written. `create` and candidate-run sidecars use new file names under `.plan-tool/parse-failures/<slug>/`; candidate `parse_failure` rows report `response_capture` as `written`, `no-response`, `not-retained` or `write-failed`.
