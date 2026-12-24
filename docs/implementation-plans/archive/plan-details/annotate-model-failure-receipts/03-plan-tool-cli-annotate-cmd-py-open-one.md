> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 3 — Open the annotate command run log

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step wires `cmd_annotate` to open one `RunLogWriter` per invocation under `.plan-tool/runs/annotate/`, using fixed slug and command name `annotate`, following the `lessons-consolidate` pattern in `plan_tool/cli/lessons_cmd.py`. The writer starts only after all cmd-level validation passes and the resolved source list is non-empty; early exits leave no run log. The handler passes the writer and a per-source `phase` into `classify_plan_implementation` (step 2 owns emission when a logger is present). Batch behavior, stderr, artifacts, archive moves, and exit codes stay unchanged. One new test in `tests/cli/test_annotate_cmd.py` asserts a successful classify path creates `*.jsonl` under the annotate runs directory.

## Table of Contents

- [Summary](#summary) — outcome and main design choice.
- [Why](#why) — gap this step closes in the annotate CLI.
- [Input](#input) — contracts step 2 lands that this step threads.
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths only.
- [Implementation](#implementation) — log open/close, phase selection, classify threading.
- [Tests](#tests) — new case and green-before-done gate.
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes.
- [References](#references) — precedents and format docs.
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step.
- [Deferred](#deferred) — follow-on steps and out-of-scope work.

## Why

Step 2 adds optional `run_logger` and `phase` on `classify_plan_implementation`, but `plan_tool/cli/annotate_cmd.py` still never opens a writer, so receipts and `claude_call_*` rows have no command-owned log on the real `plan-tool annotate` path. Operators also get no in-flight snapshot for annotate runs. This step is CLI glue only: validate first (no ghost logs), then one log per command, then thread the logger into each classify call without changing reports, seeds, or return codes.

## Input

- **Step 2** — `classify_plan_implementation` accepts keyword-only `run_logger=None` and `phase="annotate"`; when `run_logger` is set, classify emits `claude_call_start` / `claude_call_end` and optional `model_failure_receipt` per step 2’s rules. With `run_logger=None`, classify behavior matches pre-receipt HEAD.
- **`RunLogWriter.start` / `run_end`** — `plan_tool/run_log.py` documents one `run_end` from a single `finally`, `argv=list(sys.argv[1:])`, and a bounded `flags` dict on `run_start`.
- **`cmd_annotate` validation gate at HEAD** — Early returns with rc `2` or `1` (batch) happen at: `args.iterate`, `_expand_annotate_sources` errors, empty `sources`, multi-source with `args.report` / `args.seed`, and `_find_duplicate_annotate_outputs`. Per-source work runs in `_annotate_one` (default-seed collision, fence check, then classify).
- **Plan Architecture `source-key` rule** — Documented in `docs/implementation-plans/2-annotate-model-failure-receipts.md` (relative path inside repo root else resolved path; sanitize; empty stem → `source`; append `-` + first 12 hex chars of SHA-256 of the unsanitized path string). Single-source phase is the literal `annotate`; batch rows use `annotate:<source-key>`.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/cli/annotate_cmd.py` — import `RunLogWriter`; add a private source-key helper; open log after validation; `try` / `finally` with `run_end`; extend `_annotate_one` (and `cmd_annotate` loop) to pass `run_logger` and `phase` into `classify_plan_implementation`.
  - `tests/cli/test_annotate_cmd.py` — one test that a stub-invoker success path creates `.plan-tool/runs/annotate/*.jsonl`.

## Implementation

### Foundational logic

**Open one fixed-slug run log per `cmd_annotate` only after cmd-level validation succeeds, and thread that logger plus phase into every `classify_plan_implementation` call for the run.**

### Validate before open (hard requirements)

- **No `RunLogWriter.start` until** all of the following match today’s `cmd_annotate` order through `_find_duplicate_annotate_outputs`:
  - `--iterate` refusal (rc `2`),
  - expansion errors (rc `2`),
  - empty `sources` after expansion (rc `2`),
  - `--report` / `--seed` with more than one source (rc `2`),
  - duplicate derived outputs (rc `2`).
- **Those paths must not create** `.plan-tool/runs/annotate/` (same expectation as `tests/cli/test_run_cmd.py` gate tests for other commands).
- **Per-source guards in `_annotate_one`** (default seed exists, unmatched fence, classify/render/write failures) run **after** the log is open. A collision-only failure still leaves a completed run log with `run_end`.

### Run log open and close (hard requirements)

- **Precedent:** mirror `plan_tool/cli/lessons_cmd.py` (`cmd_lessons_consolidate` block): `RunLogWriter.start` then `try` / `finally` calling `run_logger.run_end(outcome=..., rc=..., error=...)`.
- **`RunLogWriter.start` arguments:**
  - `repo_root=ctx.repo_root` from `_load_context(args)`.
  - `slug="annotate"` and `command="annotate"` (fixed, not per plan file).
  - `argv=list(sys.argv[1:])`.
  - `plan_path=None`, `step_filter=None`.
  - **`flags`:** small dict of annotate-relevant values (e.g. `archive`, whether explicit `report` / `seed` / `output_dir` / `report_dir` / `seed_dir` were set, and `source_count=len(sources)`). Do not put source bodies or paths in `flags` if that would bloat `run_start`; path detail belongs in per-row `phase`, not `run_start`.
- **`run_end` rc:** must match the int `cmd_annotate` returns today: `0` if every `AnnotateBatchResult.ok`, else `1`. Validation-only rc `2` never reaches `run_end` because no log opens.
- **`outcome`:** `"success"` when final rc is `0`, else `"error"` (same pattern as lessons).
- **Exceptions:** if an unexpected exception escapes the loop, still run `run_end` in `finally` with `rc=1` and a short `error` string if the precedent handler records one; do not swallow bugs.

**Rejected alternative:** one run log per batch row — the plan requires one log per command for single and batch runs (fixed slug `annotate`).

### Phase and `source-key` (hard requirements)

- Add a **private helper** in `annotate_cmd.py` (e.g. `_annotate_source_key(source_path, repo_root)`) implementing the plan Architecture rule:
  - **Unsanitized basis:** if `source_path.resolve()` is under `repo_root.resolve()`, use `_repo_rel` from `plan_tool/cli/console.py`; otherwise use `str(source_path.resolve())`.
  - **Sanitize:** replace each run of characters outside `[A-Za-z0-9._-]` with a single `-`; strip leading/trailing `-`; if the stem is empty, use `source`.
  - **Digest suffix:** append `-` plus the first 12 hexadecimal characters of `hashlib.sha256(unsanitized_basis.encode("utf-8")).hexdigest()` (use the unsanitized string, not the sanitized stem alone).
- **Phase passed to classify:**
  - **One source** (`len(sources) == 1`): `phase="annotate"`.
  - **Batch** (`len(sources) > 1`): `phase=f"annotate:{_annotate_source_key(...)}"` for that row’s resolved source path.
- Step 2 already maps `phase` to sidecar filename safety inside classify; this step must not duplicate sidecar logic in the CLI beyond supplying the correct `phase` string.

### Threading into `_annotate_one` (hard requirements)

- Extend **`_annotate_one`** with keyword-only `run_logger` (optional writer or `None` for tests that might call it directly — production `cmd_annotate` always passes the open writer) and `phase: str`.
- At the existing **`classify_plan_implementation`** call site, add `run_logger=run_logger, phase=phase`. No other signature changes to renderers or archive.
- **`cmd_annotate` loop:** unchanged continue-on-error: still append one `AnnotateBatchResult` per source and return `1` if any row failed; still print `_print_batch_summary` when `len(results) > 1`.

### Invariants (must not vary)

- **Do not edit** `plan_tool/annotate_render.py`, `_archive_source`, `archive_existing_source`, batch summary formatting, or stderr `error` / `success` / `detail` text.
- **Do not open a log** on validation-only exits.
- **Do not require** a run log for direct `classify_plan_implementation(...)` callers with no logger (plan out of scope).
- **No new JSONL fields** with prompt, reply, source text, or `AnnotateError` prose — classify/step 2 owns redaction.

### Suggested structure

One way: keep all log lifecycle in `cmd_annotate`; compute `phase` in the `for source_path in sources` loop body before `_annotate_one`. Use a `rc` variable updated before each `return` inside `try`, or assign `rc` immediately before `return` and duplicate the final return logic once after the loop — match lessons’ readability.

## Tests

Green-before-done: `uv run pytest tests/cli/test_annotate_cmd.py -q` and the full suite per plan conventions must pass before the step is done.

### Tests for this step

- **`test_classify_path_creates_annotate_run_log`** (name may vary but must state intent) — drive `cmd_annotate` with `_write_source` + `_recording_stub()` on the existing success path; assert at least one `*.jsonl` exists under `tmp_path / ".plan-tool" / "runs" / "annotate"`; read JSONL lines and assert a `run_start` (or first event) carries `command` == `"annotate"` (and slug/directory layout matches fixed `annotate`). Stub invoker only — no live backend.

Receipt rows, batch distinct phases, and validation-only “no log” cases belong to plan steps 4–5, not this step’s single test.

## Acceptance criteria

- After a successful stub-invoker `cmd_annotate` on one source, `.plan-tool/runs/annotate/*.jsonl` exists under the repo root used as `repo_root` in the test namespace.
- `RunLogWriter.start` uses `slug="annotate"`, `command="annotate"`, and `argv=list(sys.argv[1:])`.
- No `.plan-tool/runs/annotate/` directory is created when `cmd_annotate` returns early for `--iterate` (existing `test_iterate_is_rejected_before_annotation` path at HEAD).
- Expanding to zero matches, duplicate outputs, or multi-source `--report` still returns rc `2` without creating `runs/annotate/` (behavior unchanged; optional manual check — dedicated “no log on validation” test is step 5).
- Batch run with one failing and one succeeding source still returns rc `1`, prints batch summary, and writes artifacts for the success row only — same as HEAD.
- `classify_plan_implementation` receives non-`None` `run_logger` and `phase` `"annotate"` for single-source; batch receives `annotate:<source-key>` per row.
- `run_end` runs exactly once per command with `rc` matching the handler return (`0` or `1`) for paths that opened a log.
- `rg 'annotate_render|_archive_source' plan_tool/cli/annotate_cmd.py` shows no edits to render/archive helpers beyond any unavoidable import line changes (prefer zero diff in those symbols).

## References

- [Annotate Model Failure Receipts plan — Architecture `source-key` and run-log placement](docs/implementation-plans/2-annotate-model-failure-receipts.md) — phase strings and fixed slug decision.
- [`plan_tool/cli/lessons_cmd.py` — `cmd_lessons_consolidate`](plan_tool/cli/lessons_cmd.py) — `RunLogWriter.start`, `try` / `finally` / `run_end`, `argv` and `flags`.
- [`plan_tool/run_log.py` — `RunLogWriter.start` / `run_end`](plan_tool/run_log.py) — log path layout under `.plan-tool/runs/<slug>/`.
- [`plan_tool/cli/annotate_cmd.py` — `cmd_annotate` / `_annotate_one`](plan_tool/cli/annotate_cmd.py) — validation order and classify call site.
- [`plan_tool/annotate.py` — `classify_plan_implementation`](plan_tool/annotate.py) — step 2 `run_logger` / `phase` parameters (verify signatures at HEAD after step 2 lands).
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) — annotate run-log gap called out for this slice.
- [Step 2 detail — classify logging contract](docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md) — what classify does when `run_logger` is set; zero-diff `annotate_cmd` until this step.

## Applicable guardrails

- **Plan intent** — receipts need a command-owned log; annotate reports, seeds, batch summary, sources (except opt-in archive), and exit codes stay unchanged.
- **Scope guardrails** — no raw model text in JSONL from this step; no new receipt fields, sidecar namespace, or retry loop in the CLI module.
- **Expected placement** — run log opens here; emission stays in `classify_plan_implementation`.
- **Out of scope (plan)** — opening logs on direct classify calls without a CLI logger; docs/backlog updates; extended receipt JSONL assertions and coverage-registry moves scheduled in later plan steps.

## Deferred

- **Deterministic receipt and invoke/parse tests in `tests/test_annotate.py`** — plan step 4.
- **CLI tests for `model_failure_receipt`, batch distinct `source-key` phases, and validation-only no-log assertions** — plan step 5.
- **`DATA_CONTRACT.md` / `OPERATIONS.md` / `RUNBOOK.md` / `BUG_BACKLOG.md` updates** — plan step 6.
- **Consolidating `source-key` derivation with other producers** — only annotate needs this string today; shared extraction is reconcile/BACKLOG unless a second caller appears.
