# CLI backends

Additional execution backends beyond `claude`, `codex`, and `cursor`. Each section is one route. New work in this workstream appends a section here (`handoffs/README.md` § "Naming").

| Section | Opened |
| --- | --- |
| [Antigravity CLI backend — handoff](#antigravity-cli-backend--handoff) | 2026-12-16 |

## Antigravity CLI backend — handoff

*Opened 2026-12-16.*

| Field | Value |
| --- | --- |
| Opened | 2026-12-16 |
| Outcome | `plan-tool` drives Antigravity CLI (`agy`) as a registered backend. A `gemini-*` model selects `agy`. Explicit `--backend gemini` stays the provisional descriptor whose binary is `gemini`. |
| Source | `BACKLOG.md` #524. That entry stays parked for Kiro, OpenCode, Copilot, and the enterprise `gemini` binary. This route is the Antigravity slice only. |
| Binary | `agy` 1.5.32 at `~/.local/bin/agy`, logged in on this machine (2026-12-16). `gemini` is not on `PATH`. |
| Disposition | Implemented and committed with the `agy` registration. |
| Read first | [`docs/reference/contracts/antigravity-cli.md`](../docs/reference/contracts/antigravity-cli.md), `tests/fixtures/agy/`, `integrations/agy/backend.json`. |

### What ships

`agy` is a registered backend. Headless argv ends in `--print=<prompt>` (a prompt over 100,000 bytes goes on stdin). `PromptTransport.prompt_text` keeps the logged prompt size equal to the prompt. The manifest field is `prompt_binding`. Discovery loads that binding; a trailing bare prompt is the exit-2 failure this avoids.

The parser keys on `event`. `final_text` is `result.response`. `text_delta` stays out of it. `status` other than `SUCCESS` sets `is_error` and surfaces `result.error`. `default_model` is empty. The four `gemini-4-hydrogen-*` slugs are this account's list, not the manifest.

`agy` is the family key for the `gemini` prefix, with provider alias `google`. `gemini` is not a family key. A project override key `gemini` warns as unknown. The override key is `agy`.

`--sandbox` stays off. The engine passes `--print-timeout 0s`, `--mode accept-edits`, and `--dangerously-skip-permissions`. On 1.5.32, `0` waits until the turn completes. The tool fixture ran `echo hello` with `permission_mode` `always-proceed`.

### Settled

Register the backend as `agy` with binary `agy`. A backend named `gemini` whose binary is `agy` collapses the two CLIs. Gemini CLI (`gemini`) is the Code Assist Standard/Enterprise CLI. Antigravity CLI is the CLI free and Google AI Pro/Ultra accounts use. The owner stated that split on 2026-12-16.

Skill install stays out. `install-skill --integration` is still `claude`, `codex`, and `cursor`. A recommended model row in `integrations/shared/DIRECTIVES.md` stays out.

Do not recapture unless `agy --version` moves off 1.5.32.

### Pickup

No further implementation until `agy --version` moves off 1.5.32.

Cursor recapture edits are a separate route: `docs/reference/contracts/cursor-agent-cli.md` and `tests/fixtures/cursor/agent-*.jsonl`. They stay out of the `agy` commit.

Files in this slice:

- `plan_tool/backend.py`, `plan_tool/model_specs.py`, `plan_tool/cli/parser.py`
- `integrations/agy/backend.json`
- `tests/fixtures/agy/`, `tests/test_backend.py`, `tests/test_model_specs.py`, `tests/cli/test_package_surface.py`, `tests/cli/package_surface_help.golden.txt`
- `docs/reference/contracts/antigravity-cli.md`, `docs/BACKENDS.md`, `docs/ARCHITECTURE.md`, `docs/reference/commands.md`, `RUNBOOK.md`
- `integrations/{claude,codex,cursor}/SKILL.md`, `BACKLOG.md` #524 (still parked), `.plan-tool/lessons/project.md`

### Still open

- Auth copy is provisional. A sandboxed run printed `You are not logged into Antigravity.` The headless docs also say `authentication required`. No logged-out capture on this binary yet.
- A headless tool that still needs approval is documented as a soft deny that exits 0. That path is not captured.
- A multi-line prompt is one argv element in the unit test. It has not been sent to the binary.
