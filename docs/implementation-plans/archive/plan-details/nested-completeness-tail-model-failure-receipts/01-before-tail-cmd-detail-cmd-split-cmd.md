> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Parent run logger for nested completeness tails

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Nested completeness tails (`plan-tool detail`, `split`, and `merge`) must write iterate-phase events into the parent command’s single JSONL instead of opening a second `completeness` run log. This step stashes the open parent `RunLogWriter` on `args._parent_run_logger`, copies it into the tail namespace via existing `vars(args)` copying in `plan_tool/cli/authoring.py:_run_completeness_tail`, and teaches `plan_tool/cli/completeness_cmd.py:cmd_completeness` to forward that writer through the existing `run_logger=` parameters while keeping `_iter_run_logger` unset so lifecycle and interrupt behavior stay unchanged. The chosen carrier name is `_parent_run_logger` (not `_iter_run_logger`). Receipt emission and audit-only sampling are step 2+; step 1 only attaches the logger.

## Table of Contents

- [Summary](#summary) — Outcome and main design choice.
- [Why](#why) — Problem today and why this step comes first.
- [Input](#input) — Namespace fields and lifecycle rules the step reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — Touch list.
- [Implementation](#implementation) — Parent stash, tail copy, completeness forward rules.
- [Tests](#tests) — What step 3 proves; what must stay green here.
- [Acceptance criteria](#acceptance-criteria) — Checkable behaviors.
- [References](#references) — Plan pointers and code anchors.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind this step.
- [Deferred](#deferred) — Later steps and out-of-scope work.

## Why

At HEAD, `plan_tool/cli/authoring.py:_run_completeness_tail` sets `completeness_args._suppress_run_log = True` and calls `cmd_completeness`, so nested iterate tails never open `RunLogWriter.start(command="completeness")` and never pass a logger into `completeness_phases._run_iterate_convergence_loop` or `finalize_completeness_run`. That matches “one JSONL per parent run” but leaves nested `plan_audit` activity unlogged on the parent file, which blocks the plan’s failure-receipt work. Step 1 fixes only the handoff: one borrowed writer, no second `run_end`, no change to audit stdout, reports, or exit codes.

## Input

- **`RunLogWriter` lifecycle** — Parent commands open the log with `RunLogWriter.start` in `plan_tool/cli/authoring.py:cmd_detail`, `cmd_split`, and `cmd_merge`, and close it once in each handler’s `finally` via `run_logger.run_end` (for example `cmd_detail`’s `finally` around line 2379). The nested tail must not call `run_end` on that writer.
- **Existing nested flags** — `plan_tool/cli/authoring.py:_run_completeness_tail` already sets `_suppress_run_log = True` on a copy built with `argparse.Namespace(**vars(args))`. Hand-built test namespaces may omit new fields; reads must use `getattr` with a safe default (repo lesson on CLI handlers).
- **`cmd_completeness` ownership rule** — In `plan_tool/cli/completeness_cmd.py:cmd_completeness`, `_iter_run_logger` is the owned logger: when it is non-`None`, the `KeyboardInterrupt` handler records exit 130 and the `finally` block calls `_iter_run_logger.run_end`. When `_iter_run_logger` is `None` (suppressed nested tail), `KeyboardInterrupt` re-raises and `finally` does not close a log. Step 1 must keep that split; the parent writer is **not** assigned to `_iter_run_logger`.
- **Purity on the nested namespace** — `finalize_completeness_run` installs a `purity_scan` call-end sink when `run_logger` is non-`None` and runs purity only when `getattr(args, "purity", False)`. Default `detail` / `split` / `merge` paths do not enable `--purity` on the copied args, so forwarding the parent logger must not add `purity_scan` rows for the usual nested tail (plan acceptance).

## Files (creates vs edits)

- **New files:** none.

- **Existing files (edits only):**
  - `plan_tool/cli/authoring.py` — In `cmd_detail`, `cmd_split`, and `cmd_merge`, set `args._parent_run_logger` to the open `RunLogWriter` before any completeness tail runs. For `cmd_split` and `cmd_merge`, set it before every call to `plan_tool/cli/authoring.py:_structural_authoring_tail` (both the `published=False` stop path and the normal `published=True` path). Do not change `_structural_authoring_tail`’s signature; `vars(args)` in `_run_completeness_tail` already copies the field onto `completeness_args`.
  - `plan_tool/cli/completeness_cmd.py` — In `cmd_completeness`, after the existing `_suppress_run_log` / `_iter_run_logger` gate, resolve a **borrowed** logger with `getattr(args, "_parent_run_logger", None)`. Pass `_iter_run_logger` when it is set, otherwise the borrowed writer, as `run_logger=` to `completeness_phases._run_iterate_convergence_loop` and `finalize_completeness_run`. Never assign the borrowed writer to `_iter_run_logger`.

## Implementation

### Behavior when the step is done

- **One JSONL per parent run** — A nested tail with `_suppress_run_log` still creates no `command="completeness"` run log and no extra `run_end` from completeness.
- **Parent JSONL can receive tail phase events** — When the parent stashed `_parent_run_logger` and iterate is enabled, iterate/finalize paths that already accept `run_logger=` receive that same writer instance.
- **Lifecycle unchanged for nested tails** — `_iter_run_logger` stays `None` when the log is suppressed; `KeyboardInterrupt` still re-raises; parent `finally` still writes the sole `run_end`.

### Parent commands (`authoring.py`)

- **Assign the carrier after the parent log opens** — Once `run_logger = RunLogWriter.start(...)` succeeds in `cmd_detail`, `cmd_split`, and `cmd_merge`, set `args._parent_run_logger = run_logger` (one way: immediately after `start`, so early `run_end` error paths still refer to the same writer the tail would borrow).
- **`cmd_detail`** — No change to `_run_completeness_tail`’s call site beyond relying on the stashed field; the tail runs only when the existing `rc == 0` / `wrote` / `auto_completeness` gates pass.
- **`cmd_split` / `cmd_merge`** — Set `args._parent_run_logger` before `_structural_authoring_tail` in both call sites (`stopped_before_publication` and the successful authoring path around the `completeness_tail = _structural_authoring_tail(...)` assignments). Do not add a `run_logger=` parameter to `_structural_authoring_tail`.
- **`_run_completeness_tail`** — Keep `completeness_args = argparse.Namespace(**vars(args))` and `_suppress_run_log = True`; do not open a nested log here. Optional hardening (only if a future caller could set `purity` on the parent): force `completeness_args.purity = False` on the copy; default production paths already leave purity false.

### `cmd_completeness` (`completeness_cmd.py`)

- **Resolve borrowed logger** — After computing `budget` and before the `_iter_run_logger` block, define something like `borrowed_logger = getattr(args, "_parent_run_logger", None)` when `getattr(args, "_suppress_run_log", False)` else `None` (standalone suppressed calls without a parent should keep today’s `None` logger behavior).
- **Do not conflate borrowed with owned** — Leave the existing branch that sets `_iter_run_logger = RunLogWriter.start(...)` guarded by `budget.enabled and not _suppress_run_log`. Never assign `borrowed_logger` to `_iter_run_logger`.
- **Forward only through existing parameters** — Introduce a local used at both call sites, e.g. `effective_run_logger = _iter_run_logger if _iter_run_logger is not None else borrowed_logger`, and pass `run_logger=effective_run_logger` into `_run_iterate_convergence_loop` and `finalize_completeness_run`. When suppressed and borrowed, `effective_run_logger` is the parent writer; when standalone iterate, it remains `_iter_run_logger`; when audit-only standalone without iterate log, both stay `None`.
- **`finally` and interrupts** — Unchanged: `run_end` runs only when `_iter_run_logger is not None`; nested suppressed path keeps `_iter_run_logger is None` even if `effective_run_logger` was the parent writer.

### Rejected alternative

- **Assigning the parent writer to `_iter_run_logger`** — Would make completeness own the log, call `run_end` in `finally`, and swallow `KeyboardInterrupt` with rc 130 inside the tail. That breaks the plan’s single-`run_end`-on-parent rule and conflicts with `tests/cli/test_completeness_cmd.py:test_nested_tail_reraises_keyboard_interrupt`.

### Gotchas

- **Monkeypatch seams** — Keep calling `app.cmd_completeness(completeness_args)` from `_run_completeness_tail`; do not re-bind module globals tests patch on `authoring.generate_detail` or `completeness_phases`.
- **Dry-run / `--no-completeness`** — When the tail never runs, stashing `_parent_run_logger` is harmless; no completeness `run_end` either way.
- **Step 2 dependency** — `completeness_phases._sample_conceptual_audit` still takes no `run_logger` at HEAD; audit-only default `detail` tails will not emit `plan_audit` receipts until step 2, even if step 1 forwards the logger through `finalize_completeness_run` for iterate branches.

## Tests

Step 3 owns new assertions for receipts and parent JSONL shape. For step 1, the green-before-done gate is: existing suite stays green, especially nested suppress/interrupt cases, and step 3’s cases can rely on `_parent_run_logger` as a stable attribute.

### Tests for this step

- `tests/cli/test_completeness_cmd.py::TestCompletenessIterateInterruptRunEnd::test_nested_tail_reraises_keyboard_interrupt` — Still passes: suppressed tail does not create JSONL and re-raises `KeyboardInterrupt`.
- `tests/cli/test_completeness_cmd.py::TestCompletenessDriftAutoReconcileRunLogReceipts::test_nested_tail_suppress_run_log_emits_no_receipt` — Still passes at step 1 (no receipt without step 2 sampler + invoker stubs); step 3 rewrites this test to require `_parent_run_logger` forwarding.
- Full suite — `uv run pytest tests/ -q -n auto` (or plan `test_command`) green after the edit.

No new test file is in this step’s `files:` list; do not block step 1 on step 3’s integration roster.

## Acceptance criteria

- `cmd_detail`, `cmd_split`, and `cmd_merge` set `args._parent_run_logger` to their open `RunLogWriter` before invoking `_run_completeness_tail` or `_structural_authoring_tail`.
- `_run_completeness_tail` still uses `argparse.Namespace(**vars(args))` and `_suppress_run_log = True` without signature changes to `_structural_authoring_tail`.
- Nested tail with `_suppress_run_log` does not call `RunLogWriter.start(command="completeness")` (`rg` or runtime: no new completeness JSONL under `.plan-tool/runs/` for `args._suppress_run_log = True` cases that match today’s tests).
- `cmd_completeness` reads `_parent_run_logger` with `getattr(args, "_parent_run_logger", None)` and passes `_iter_run_logger` when set, otherwise that borrowed writer, as `run_logger=` to `_run_iterate_convergence_loop` and `finalize_completeness_run`. The borrowed writer is never assigned to `_iter_run_logger`.
- On nested suppressed tails, `_iter_run_logger` remains `None`, `finally` does not call `run_end`, and `KeyboardInterrupt` still re-raises when `_iter_run_logger is None`.
- Parent handlers still emit exactly one `run_end` on their `run_logger` after the tail returns (unchanged `finally` blocks in the three commands).
- Default nested tail copies do not enable purity (`getattr(completeness_args, "purity", False)` is false for default detail/split/merge); parent JSONL gains no `purity_scan` rows from nested finalize on those paths.
- `uv run pytest tests/cli/test_completeness_cmd.py::TestCompletenessIterateInterruptRunEnd::test_nested_tail_reraises_keyboard_interrupt tests/cli/test_completeness_cmd.py::TestCompletenessDriftAutoReconcileRunLogReceipts::test_nested_tail_suppress_run_log_emits_no_receipt -q` passes.

## References

- [Nested Completeness Tail Model Failure Receipts plan — step 1 description and architecture placement](docs/implementation-plans/2-nested-completeness-tail-model-failure-receipts.md) — Authoritative step text and `_parent_run_logger` name.
- [`plan_tool/cli/authoring.py:_run_completeness_tail`](plan_tool/cli/authoring.py) — Namespace copy and `_suppress_run_log`.
- [`plan_tool/cli/authoring.py:_structural_authoring_tail`](plan_tool/cli/authoring.py) — Split/merge routing into the completeness tail.
- [`plan_tool/cli/completeness_cmd.py:cmd_completeness`](plan_tool/cli/completeness_cmd.py) — `_iter_run_logger`, suppress gate, `finally` / interrupt handling.
- [`plan_tool/cli/completeness_cmd.py:finalize_completeness_run`](plan_tool/cli/completeness_cmd.py) — Existing `run_logger=` threading and purity sink install.
- [`DATA_CONTRACT.md` — `ModelFailureReceipt`](DATA_CONTRACT.md) — Why the parent log must exist for later receipt rows (step 2+).
- [`tests/cli/test_completeness_cmd.py`](tests/cli/test_completeness_cmd.py) — Nested tail suppress and interrupt pins.

## Applicable guardrails

- **Plan intent (failure receipts)** — This step does not emit `model_failure_receipt` events; it only enables the parent JSONL as the log target for later steps.
- **Plan "## Scope guardrails", no second run log** — Must not open a nested completeness run log or add a completeness-owned `run_end`.
- **Plan "## Scope guardrails", no receipt contract churn** — Do not add fields, stores, or new sidecar dispositions; only thread the existing `run_logger` parameter.
- **Plan "## Out of scope", standalone non-iterate completeness** — Do not open a run log for standalone audit-only `completeness-audit` without `--iterate`.
- **Plan "## Audit guardrails", no exit-code or finding changes** — Printed output, saved reports, coverage verdicts, and return codes must match HEAD for the same inputs.

## Deferred

- `completeness_phases._sample_conceptual_audit` `run_logger` parameter and audit-only receipt path — step 2 (`finalize_completeness_run` must receive borrowed logger first).
- Deterministic parent JSONL / sidecar integration tests and rewrite of `test_nested_tail_suppress_run_log_emits_no_receipt` — step 3.
- Purity-scan receipts and `apply_finding` receipts — later plans per plan out-of-scope list.
- Docs (`DATA_CONTRACT.md`, `BUG_BACKLOG.md`, changelog) — step 4.
