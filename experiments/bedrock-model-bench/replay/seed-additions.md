
## Audit guardrails

- Do not report gaps about phase, step or task-family routing, command-specific backends, named model tiers, model discovery or ranking, a configuration writer, a general settings framework, retry or failover policy, or copied-skill freshness; the seed puts all of them out of scope.
- Do not report the unimplemented aspect-routing proposal in `docs/design-plans/BACKEND_SELECTION.md` as a gap.

## Expected placement

- The reader changes in `plan_tool/backend_config.py`; effective model and argv selection in `plan_tool/backend.py`; backend and model resolution before dispatch in `plan_tool/cli/app.py`, using `plan_tool/cli/context.py` for the repository root.
- Skill guidance in the bundled routers installed by `plan_tool/cli/skill_cmd.py` and in `integrations/shared/DIRECTIVES.md`; operator documentation in `docs/BACKENDS.md`.
- Tests beside the code they cover under `tests/`.
