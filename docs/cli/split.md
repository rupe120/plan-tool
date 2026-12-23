# `plan-tool split`

## Usage

```
plan-tool split [-h] [-y] [--max-iterations N] [--iteration-budget SECONDS] [--time-budget SECONDS] [--max-stall-rounds N] [--allow-drift] [--no-auto-reconcile-on-drift] [--no-triage] [--include-info] [--no-collision-sidecar] --step STEP [--into TITLE] [--iterate | --no-iterate] [--no-detail] [--no-completeness] [--dry-run] name
```

## Arguments

| Argument | Description |
| --- | --- |
| `name` | plan name — slug, filename stem (e.g. 1-my-feature), or filename.md |

## Options

| Option | Default | Description |
| --- | --- | --- |
| `-y`, `--yes` | off | auto-accept Y/N confirmation prompts (proceed with the offered action without asking). Useful for scripted/unattended runs. |
| `--max-iterations` `N` | — | optional positive cap on convergence iterations. Omit for no round cap. Ignored when --no-iterate is set. |
| `--iteration-budget` `SECONDS` | `1800` | debounced no-progress deadline in seconds: stop the convergence loop only once SECONDS pass with no forward progress at all (default: 1800). Resets on every round and every apply_finding call, so one long backend call — even 15-20+ minutes — never trips it on its own; see --time-budget for a true total-elapsed cap. Ignored when --no-iterate is set. |
| `--time-budget` `SECONDS` | — | cooperative wall-clock cap (#123): stop the convergence loop cleanly at the next round boundary once SECONDS of total elapsed time pass — even while still converging — so a long op lands before an external execution ceiling instead of being killed mid-call. Exits 0 with a resume hint. Unlike --iteration-budget (a no-progress stall deadline), this is a hard total-elapsed cap. Falls back to PLAN_TOOL_TIME_BUDGET; default off. Ignored under --no-iterate. |
| `--max-stall-rounds` `N` | `2` | stop after N consecutive completed rounds without a strict new low in the open-finding count, starting from the initial open count (default: 2). Pass 0 to disable. Ignored when --no-iterate is set. |
| `--allow-drift` | off | opt back into the legacy 'warn but proceed' behavior when a watched file's content changes mid-iteration. Default: the loop checks drift BEFORE each apply (skips that apply's backend call and halts if drift is detected; the default auto-reconcile pass still spends one backend call per drifted step unless --no-auto-reconcile-on-drift) AND AFTER (keeps the apply's edits but halts subsequent applies if drift happened during the apply call). No revert, just halt + flag for `git diff` review (task #30). Pass --allow-drift only when you're sure the drift is expected (e.g. an automated formatter touching files in step.files during iteration). |
| `--no-auto-reconcile-on-drift` | on | skip the auto-reconcile pass that fires when drift halts the iteration loop. Default: when drift is detected, plan-tool runs `detail-reconcile` against each step that owns a drifted file (one backend call per step), saves the findings, and prints a structured summary inline with the halt (Lesson 13: audit beats observe). Pass this flag to suppress those calls -- useful in CI runs that prefer a minimal stderr footprint, or when you'll inspect drift manually via `git diff` and `plan-tool detail <name> --reconcile --step N`. |
| `--no-triage` | on | skip the impact-weighted triage gate on findings. Default: when a finding carries impact/complexity tags (the plan-audit prompt's trailing ``(impact=…, complexity=…)`` on conceptual findings; the reconcile prompt's ``Impact:`` / ``Complexity:`` fields), the iteration loop skips applies whose complexity strictly exceeds their impact (low+medium, low+high, medium+high) -- those findings are reported on stderr and dropped from the open-set so convergence short-circuits when only triaged findings remain. Findings without triage tags (deterministic checks, untagged output) default to apply. Pass this flag to force-apply every finding regardless of triage tags -- useful for completeness sweeps where you want to land every applicable edit. |
| `--include-info` | off | apply info-severity findings too. Default: info findings are advisory (a concept too vague to audit, a heuristic hit, a detail-only path) and are excluded from the apply loop -- they're still reported in the deferred summary, just not auto-applied. Pass this to spend backend calls applying them as well. |
| `--no-collision-sidecar` | on | skip the change-collision sidecar pause when drift fires during apply_finding. Default: when drift is detected post-apply, plan-tool saves claude's edits to `<stem>-change-collision<ext>` next to each modified original, restores originals to pre-apply state, and pauses interactively for the user to merge with their preferred tool (vimdiff, `code --diff`, meld, etc.). Pressing Enter at the prompt continues the iteration loop against the merged state; Ctrl-D / typing 'abort' halts as today. Pass this flag to revert to the legacy 'keep claude's edits on disk, review via git diff' behavior -- useful when scripting or piping to a CI consumer that doesn't expect sidecar files. Headless runs (-y or non-TTY) auto-skip the pause and fall through to halt regardless of this flag, since there's no human to merge. |
| `--step` `STEP` | — | id of the step to split. The split renumbers the plan to a contiguous 1..N and repoints downstream detail files; the first new half inherits the target's dependencies and each subsequent half depends on the previous one. |
| `--into` `TITLE` | — | title for one replacement step; pass --into at least twice (e.g. --into "Extract the validator" --into "Wire it into the handler"). The target step is replaced in place by these sub-steps, authored top to bottom. |
| `--iterate`, `--no-iterate` | on | run the per-step detail-quality loop on each new half and the iterate convergence loop in the completeness tail. Default ON -- pass --no-iterate for one-shot authoring + an audit-only completeness report. |
| `--no-detail` | on | split only: offer the new steps an intent (one backend call), renumber the plan and rename downstream detail files, but don't author the new halves' detail bodies or run the completeness tail (author them later with `plan-tool detail <name>`). |
| `--no-completeness` | on | skip the conceptual completeness audit that otherwise runs after the new halves are authored cleanly. Pass --no-iterate instead to keep it as an audit-only report with no apply calls. |
| `--dry-run` | off | preview the split — print the old→new step renumber map and the resulting plan — without writing the plan, renaming detail files, or authoring/auditing anything. |
