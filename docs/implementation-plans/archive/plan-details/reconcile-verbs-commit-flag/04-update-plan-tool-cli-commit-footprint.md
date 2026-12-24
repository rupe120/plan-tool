> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Update commit_footprint docstring and CLAUDE.md surface list to include the reconcile verbs

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds `reconcile-plan` and `reconcile-code` to two places that name `--commit` consumers: the module docstring of `plan_tool/cli/commit_footprint.py` and the `--commit` surface list in `CLAUDE.md`. Both currently say the shared footprint logic serves `detail`, `completeness-audit`, and `run` only. After steps 1 and 2 land, that claim is stale. No production code changes; this step is `non-code`.

## Table of Contents

- [Why](#why) — what is stale and why it matters
- [Files (creates vs edits)](#files-creates-vs-edits) — which files this step touches
- [Implementation](#implementation) — what to change and where
- [Tests](#tests) — test cases for this step
- [Acceptance criteria](#acceptance-criteria) — observable outcomes a reviewer can check
- [Applicable guardrails](#applicable-guardrails) — scope constraints from the plan
- [Deferred](#deferred) — explicitly excluded work

## Why

Steps 1 and 2 add `--commit` to `reconcile-plan` and `reconcile-code`, both wired through `plan_commit_footprint` and `commit_state_ignore` in `plan_tool/cli/commit_footprint.py`. The module docstring on line 1–6 says the one footprint rule is "shared by `detail`, `completeness-audit` and `run`" — a list that is complete today but will be wrong once those steps land. `CLAUDE.md`'s `--commit` mandate (the paragraph starting "Prefer the tool's `--commit` flag…") names the same three-plus-one list as "only four surfaces" and instructs future sessions not to pass `--commit` to other verbs. A session following that instruction would skip `--commit` on the two reconcile verbs even when it should use them, defeating the goal the whole plan serves.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `plan_tool/cli/commit_footprint.py` — update the module docstring to name all five consumers
  - `CLAUDE.md` — update the `--commit` surface count and list to include `reconcile-plan` and `reconcile-code`

## Implementation

### What must be true when this step is done

Both edits below are in place and accurately reflect the state after steps 1 and 2.

### `plan_tool/cli/commit_footprint.py` module docstring

The current docstring reads:

> One footprint rule shared by `detail`, `completeness-audit` and `run`, so their footprints cannot drift. First-party imports: `parser`, `review_persistence`, and `cli.gitcommit` (lazily, for the commit).

Change "shared by `detail`, `completeness-audit` and `run`" to include the two reconcile verbs. A minimal edit that preserves the sentence's structure:

> One footprint rule shared by `detail`, `completeness-audit`, `run`, `reconcile-plan`, and `reconcile-code`, so their footprints cannot drift. First-party imports: `parser`, `review_persistence`, and `cli.gitcommit` (lazily, for the commit).

### `CLAUDE.md` `--commit` surface list

Find the paragraph under "Commit before every `plan-tool` invocation…" that contains:

> `--commit` is **not** universal — only four surfaces accept it (`run`, `detail`, `completeness-audit`, and `manifest sweep`/archive)

Change "only four surfaces" to "only six surfaces" and extend the parenthetical list to add `reconcile-plan` and `reconcile-code`. The sentence becomes:

> `--commit` is **not** universal — only six surfaces accept it (`run`, `detail`, `completeness-audit`, `manifest sweep`/archive, `reconcile-plan`, and `reconcile-code`)

Also remove `review` from the exclusion list in the same paragraph. The existing text reads:

> don't tack it onto a command that doesn't take it (`create`, `review`, `jira`, `verify`, `annotate`, …)

Change it to:

> don't tack it onto a command that doesn't take it (`create`, `jira`, `verify`, `annotate`, …)

`review` is an alias for `reconcile-plan` on `p_review` (registered at `review_cmd.py:1450`) and will accept `--commit` once step 1 lands. Leaving it in the exclusion list would instruct future sessions to skip `--commit` on `review` even though the flag is accepted.

The rest of the paragraph (the per-step and per-verb commit semantics for `run`, `detail`, `completeness-audit`, and `manifest sweep`) stays unchanged — it already explains those verbs' specific behaviors accurately.

## Tests

This step makes no production code changes, so there are no new tests to write. The existing test suite continues to pass without modification.

### Tests for this step

None — this is a `non-code` step. The green-before-done gate is that all existing tests pass after the two text edits.

## Acceptance criteria

- `plan_tool/cli/commit_footprint.py`'s module docstring names `reconcile-plan` and `reconcile-code` alongside `detail`, `completeness-audit`, and `run`.
- `CLAUDE.md`'s `--commit` surface list reads "six surfaces" and includes `reconcile-plan` and `reconcile-code` in the parenthetical.
- No production code is changed.
- `uv run pytest tests/ -q -n auto` passes unchanged.

## Applicable guardrails

The plan's scope fence restricts `--commit` changes to `reconcile-plan` and `reconcile-code` only. This step touches only documentation that names the consumer set; it does not add `--commit` to any other verb or change any behavior.

## Deferred

None — this step has no out-of-scope items.
