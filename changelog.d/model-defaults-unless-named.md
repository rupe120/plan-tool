### Changed

- The installed skill now tells a driving session to pass `--backend` or
  `--model` only when you or the project's instructions name one. Otherwise
  plan-tool's own defaults apply: `.plan-tool/backends.json` where the repo has
  one, else `PLAN_TOOL_BACKEND` or `claude` on that backend's default model. In
  a repo without `backends.json`, sessions no longer pass the recommended models
  as flags, so creation runs on the backend's default model unless you set the
  stronger one in `backends.json` or name it.
