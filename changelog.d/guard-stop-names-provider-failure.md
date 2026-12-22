### Fixed

- When a backend call fails after editing files and plan-tool refuses to retry it, the output now names the failure,
  such as a provider rate limit, before the advice about the uncommitted edits.
