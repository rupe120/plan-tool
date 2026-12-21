### Fixed

- A plan's run logs now live in one folder, `.plan-tool/runs/<plan-slug>/`,
  whichever spelling you type. `run`, `run --reconcile`, `reconcile-plan`,
  `reconcile-plan --refresh`, `verify-all` and `reconcile-plan-walk` used the name
  as typed, so `demo`, `1-demo` and `1-demo.md` produced three folders for one
  plan and `plan-tool runs`, the in-flight view and the in-flight slot treated it
  as three. They now use the plan's canonical slug, as `detail`, `split`, `merge`
  and `completeness-audit` already did. Logs written earlier stay where they are.
