> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — CLI annotate run-log receipt wiring tests

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds CLI-level tests in `tests/cli/test_annotate_cmd.py` that prove `plan-tool annotate` records failure receipts in `.plan-tool/runs/annotate/*.jsonl`, not only `classify_plan_implementation` in isolation (step 4). A failure-path case drives `cmd_annotate` through real `_annotate_one` with a stub invoker, then asserts one redacted `model_failure_receipt`, paired `claude_call_start` / `claude_call_end` rows, and no rejected reply text in the JSONL. A batch case asserts two classify failures in one command get distinct `annotate:<source-key>` phases and distinct sidecar identities under `.plan-tool/parse-failures/_annotate/`, including the digest suffix when sanitized paths would collide. A validation-only case asserts early exits such as `--iterate` or zero glob matches create no annotate run log. Production code is out of scope; step 3 must already open the log and thread `run_logger` / `phase`.

## Table of Contents

- [Summary](#summary) — outcome and scope.
- [Why](#why) — gap after classify-only receipt tests.
- [Input](#input) — contracts from steps 2–4 and step 3’s CLI glue.
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths only.
- [Implementation](#implementation) — helpers, three cases, constraints.
- [Tests](#tests) — roster and green-before-done gate.
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes.
- [References](#references) — precedents and contracts.
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step.
- [Deferred](#deferred) — follow-on work outside this step.

## Why

Step 4 pins receipt emission on `classify_plan_implementation` with an explicit `run_logger`. Step 3 wires `cmd_annotate` to open one command-owned log and pass `phase` into classify, and may add a success-path “log file exists” test. Operators still need proof that the public handler path (`cmd_annotate` → `_annotate_one` → classify) actually binds that logger, writes under the fixed `annotate` slug, redacts JSONL, and applies batch `source-key` phases. Without these tests, a regression could leave classify receipts correct while the CLI never opens a writer or passes the wrong phase.

## Input

- **Step 2 (required)** — `plan_tool/annotate.py:classify_plan_implementation` accepts keyword-only `run_logger` and `phase`; with a logger it emits paired `claude_call_*` rows and at most one terminal `model_failure_receipt` on parse/invoke failure. Invokers may return stdout-only `str` (implied rc 0) or `(rc, stdout)`. Parse success emits no receipt. Behavior under test is spelled out in `docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md`.
- **Step 3 (required)** — `plan_tool/cli/annotate_cmd.py:cmd_annotate` opens `RunLogWriter.start` only after cmd-level validation and a non-empty source list; uses `slug="annotate"` and `command="annotate"`; wraps the batch loop in `try` / `finally` with `run_end`; passes `run_logger` and per-row `phase` (`annotate` single-source, `annotate:<source-key>` batch) into classify. Private helper `_annotate_source_key(source_path, repo_root)` implements the plan Architecture digest rule.
- **Step 4 (required)** — `tests/test_annotate.py` documents receipt reasons, redaction, and sidecar layout; CLI tests must not re-prove every reason matrix entry—only that the wired path produces a receipt and respects JSONL redaction.
- **Existing CLI suite** — `tests/cli/test_annotate_cmd.py` already drives `cmd_annotate` with hand-built `argparse.Namespace` via `_ns`, `_write_source`, and `_recording_stub` (stdout-only JSON). `test_unparseable_response_returns_1` already uses `invoker=lambda prompt: ""` on the real handler path without asserting run logs.
- **Duplicate-output guard at HEAD** — `plan_tool/cli/annotate_cmd.py:_find_duplicate_annotate_outputs` rejects batch inputs that map to the same derived seed or report path. Two sources with the **same file stem** (e.g. both `plan.md`) usually collide on default `…/plan-seeds/<stem>.seed.md` before any classify call (`test_same_named_sources_in_shared_default_fail_before_any_backend`, `test_batch_rejects_duplicate_derived_output_paths`). A batch JSONL case therefore needs **distinct stems** for derived artifacts while still exercising `source-key` / digest semantics on full paths.
- **What this step cannot verify** — real `shell_annotate_invoker` / OS-specific subprocess rc values; receipt content beyond what the stub failure supplies; annotate report/seed/archive bytes or exit codes beyond existing tests (must stay unchanged).

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `tests/cli/test_annotate_cmd.py` — add small run-log helpers; add a focused test class (e.g. `TestAnnotateCmdRunLogReceipts`) with three cases: failure receipt + invoke pairing, batch distinct phases/sidecars, validation-only no log. Reuse `_ns`, `_write_source`, and stub patterns; extend stubs where needed for `(rc, stdout)` failure without changing existing success-path stubs.

## Implementation

### Foundational logic

**Prove the annotate command-owned run log records redacted failure receipts and batch phases on the real `cmd_annotate` / `_annotate_one` path, and validation-only exits create no annotate JSONL.**

### Test harness (suggested shape)

Colocate helpers near the existing stub fixtures (after `_recording_stub` or inside the new class):

- **`_annotate_run_log_paths(repo_root: Path) -> list[Path]`** — `sorted((repo_root / ".plan-tool" / "runs" / "annotate").glob("*.jsonl"))`. Call only after a command that should have opened a log.
- **`_read_annotate_cmd_events(repo_root: Path) -> list[dict]`** — assert exactly one `*.jsonl` file in the annotate runs directory (mirror `tests/cli/test_roadmap_cmd.py:TestMaterializeMode._lifecycle_events`); load via `plan_tool.run_log.read_run_events`.
- **`_events_by_name(events, name)`** — list comprehension filter on `event["event"]`.
- **`_tuple_invoker(rc, stdout)`** — `lambda _prompt: (rc, stdout)` for invoke failures without patching classify.
- **`_assert_no_rejected_text_in_jsonl(events, sentinel: str) -> None`** — `assert sentinel not in json.dumps(events)` (same pattern as `test_materialize_recovered_invoke_emits_model_failure_receipt_in_command_jsonl` in `tests/cli/test_roadmap_cmd.py`).

**Rejected alternative:** only extend `test_unparseable_response_returns_1` — that case pins rc and artifacts but not JSONL receipts, batch phases, or validation no-log; keep a dedicated class so intent stays obvious to auditors.

### Case 1 — failure receipt on the real CLI path (hard requirements)

- Drive **`cmd_annotate(_ns(src, repo_root=tmp_path), invoker=…)`** on a minimal grounded source (`_write_source` or the same body existing happy paths use).
- Use an invoker that fails classify without spawning a backend. One way: keep the existing empty-string stub from `test_unparseable_response_returns_1` (parse failure at rc 0), or use `(7, unique_marker)` for an invoke failure with a retained sidecar — pick one failure shape; do not duplicate step 4’s full reason matrix here.
- Assert handler outcome unchanged: rc `1`, no `.annotated.md` when classify fails before render (existing behavior).
- Assert **`.plan-tool/runs/annotate/*.jsonl`** exists; read events.
- Assert **exactly one** `model_failure_receipt` for phase **`annotate`** (single-source).
- Assert **exactly one** `claude_call_start` and **exactly one** `claude_call_end` with matching `phase` and `attempt == 1` (pairing keyed on phase, not global event counts, if other lifecycle events exist).
- Assert a unique **sentinel** substring present in the rejected stdout (when using a non-empty unparseable payload) is **absent** from `json.dumps(events)` — proves redaction on the command log, not only in receipt field names.
- Do **not** assert prompt, source body, or `AnnotateError` message text in JSONL.

### Case 2 — batch distinct `source-key` phases and sidecars (hard requirements)

- One **`cmd_annotate`** batch with **`len(sources) > 1`**, stub invokers returning distinct unparseable payloads per call (e.g. alternating `(0, marker1)` / `(0, marker2)` via a small closure, or two failure shapes with unique sentinels).
- **Fixture constraint:** derived report/seed paths must not collide under `_find_duplicate_annotate_outputs`. Use **different file stems** (e.g. under `tmp_path / "dir-a"` and `tmp_path / "dir-b"`) while choosing **full path strings** so `_annotate_source_key` would collide without the SHA-256 suffix (paths that differ only in characters replaced by sanitization — see plan Architecture in `docs/implementation-plans/2-annotate-model-failure-receipts.md`). Import or re-call **`annotate_cmd._annotate_source_key`** to compute expected keys; do not hand-guess sanitized forms.
- For two paths that share the **filename** `plan.md` in different directories: assert **`_annotate_source_key(d1 / "plan.md", repo_root) != _annotate_source_key(d2 / "plan.md", repo_root)`** in the same test (digest rule / basename disambiguation). A full batch run with **identical stems** remains blocked at HEAD by the duplicate-output guard — document that in a one-line comment rather than weakening the guard.
- After batch `cmd_annotate` (rc `1`), read the **single** command JSONL; assert **two** `model_failure_receipt` events with **distinct** `phase` values **`annotate:{key1}`** and **`annotate:{key2}`** matching the helper.
- Assert **two** paired `claude_call_start` / `claude_call_end` sets, one per phase.
- Assert **two** sidecar files under **`.plan-tool/parse-failures/_annotate/`** whose names correspond to safe phase identities (no `:` in filenames; identities derive from `{run_id}-{safe_phase}-attempt1` per step 2 detail). Assert the two sidecar paths differ.
- Assert each sentinel appears in its sidecar file but **not** in the JSONL blob (batch redaction).

### Case 3 — validation-only exit creates no log (hard requirements)

- Drive a **validation-only** early return already covered in this file, without invoking classify:
  - **`test_iterate_is_rejected_before_annotation`** shape (`iterate=True`, rc `2`, zero invoker calls), **or**
  - **`test_zero_match_glob_returns_usage_error`** shape (rc `2`, zero invoker calls).
- After `cmd_annotate`, assert **no** `*.jsonl` under **`.plan-tool/runs/annotate/`**. One way: `assert not (repo_root / ".plan-tool" / "runs" / "annotate").exists()` or the directory exists but `glob("*.jsonl")` is empty — match how `tests/cli/test_run_cmd.py:test_gate_rejection_opens_no_run_log` treats ghost logs.
- Do **not** monkeypatch `RunLogWriter.start` unless necessary; prefer observable filesystem absence.

### Invariants (not free to vary)

- **Handler seam** — every new test calls **`cmd_annotate`** with **`invoker=`**; do not patch `classify_plan_implementation` or skip `_annotate_one`.
- **No production edits** — this step is tests-only; failures imply fixing steps 2–3, not expanding receipt schema here.
- **Observable outcomes** — do not require new assertions on report/seed content, batch summary text, or exit codes beyond what each scenario already pins.
- **Step 3 success test** — if `test_classify_path_creates_annotate_run_log` (or equivalent) lands in step 3, step 5 does not need to duplicate success-path log creation unless a regression guard is missing; step 5’s load is failure receipt, batch phase, and validation no-log.

### Gotchas

- Set **`repo_root=tmp_path`** on the namespace when the source lives under `tmp_path` so run logs and `source-key` rel paths match step 3 wiring (`_ns` defaults `repo_root` to the source’s parent).
- Batch failure still runs **`run_end`** once; JSONL must remain parseable via `read_run_events`.
- stdout-only failure stubs remain valid; tuple stubs exercise rc-aware receipt reasons without converting the whole module to tuple invokers.

## Tests

Green-before-done: `uv run pytest tests/cli/test_annotate_cmd.py -q` must pass, and the full suite (`uv run pytest tests/ -q -n auto`) must stay green before this step is finished.

### Tests for this step

- `test_unparseable_stub_invoker_emits_model_failure_receipt_in_annotate_jsonl` — single-source `cmd_annotate` with failing stub; one receipt; paired `claude_call_*` for phase `annotate`; sentinel absent from JSONL; rc `1` and no report file.
- `test_batch_distinct_source_keys_emit_distinct_phases_and_sidecars` — one batch command, two classify failures; two receipts with `annotate:<source-key>` phases; two sidecar files; digest-backed keys differ when sanitization would collide; sentinels only in sidecars.
- `test_validation_only_iterate_opens_no_annotate_run_log` — `--iterate` (or zero-match glob) returns rc `2`, invoker uncalled, no `runs/annotate/*.jsonl` (name should state which validation path is pinned).

Existing module tests (stdout-only stubs, handler grain, archive/batch summaries) must remain green unchanged.

## Acceptance criteria

- `tests/cli/test_annotate_cmd.py` contains a dedicated class (or clearly grouped functions) for run-log receipt wiring with at least the three cases above.
- Single-source failure through `cmd_annotate`: `.plan-tool/runs/annotate/*.jsonl` exists with exactly one `model_failure_receipt`, exactly one paired `claude_call_start` / `claude_call_end` for phase `annotate`, and rejected reply sentinel absent from `json.dumps(events)`.
- Batch failure through one `cmd_annotate`: one JSONL file with two `model_failure_receipt` rows whose `phase` values are distinct and equal `annotate:{_annotate_source_key(...)}` for each source; two distinct sidecar paths under `.plan-tool/parse-failures/_annotate/` without `:` in filenames.
- Validation-only `cmd_annotate` exit (`--iterate` or zero glob matches): rc `2`, invoker not called, zero `*.jsonl` under `.plan-tool/runs/annotate/`.
- No edits outside `tests/cli/test_annotate_cmd.py`.
- `uv run pytest tests/cli/test_annotate_cmd.py -q` passes.

## References

- [`docs/implementation-plans/2-annotate-model-failure-receipts.md`](docs/implementation-plans/2-annotate-model-failure-receipts.md) — Architecture: `source-key` sanitization, digest suffix, phase strings, JSONL redaction.
- [`docs/implementation-plans/plan-details/annotate-model-failure-receipts/03-plan-tool-cli-annotate-cmd-py-open-one.md`](docs/implementation-plans/plan-details/annotate-model-failure-receipts/03-plan-tool-cli-annotate-cmd-py-open-one.md) — when the run log opens and how `phase` is threaded.
- [`docs/implementation-plans/plan-details/annotate-model-failure-receipts/04-deterministic-receipt-coverage-tests.md`](docs/implementation-plans/plan-details/annotate-model-failure-receipts/04-deterministic-receipt-coverage-tests.md) — classify-level contract step 5 complements, not duplicates.
- [`DATA_CONTRACT.md` § `ModelFailureReceipt`](DATA_CONTRACT.md) — receipt fields and disposition vocabulary assertions may reference.
- [`plan_tool/cli/annotate_cmd.py:cmd_annotate`](plan_tool/cli/annotate_cmd.py) / [`_annotate_one`](plan_tool/cli/annotate_cmd.py) — handler under test.
- [`plan_tool/run_log.py:read_run_events`](plan_tool/run_log.py) — JSONL reader.
- [`tests/cli/test_roadmap_cmd.py:TestMaterializeMode.test_materialize_recovered_invoke_emits_model_failure_receipt_in_command_jsonl`](tests/cli/test_roadmap_cmd.py) — CLI receipt + redaction precedent.
- [`tests/cli/test_run_cmd.py:test_gate_rejection_opens_no_run_log`](tests/cli/test_run_cmd.py) — validation-only no ghost log precedent.

## Applicable guardrails

- **Plan step intent** — tests only; prove the public annotate command records receipts, not classify in isolation.
- **Plan scope guardrails, JSONL redaction** — assertions must enforce absence of raw reply, prompt, source, and exception text in command run logs.
- **Plan scope guardrails, observable outcomes** — do not require changing reports, seeds, batch summary, archive behavior, or exit codes; failure cases keep rc `1` / `2` semantics already pinned.
- **Plan audit guardrails** — do not assert receipts on success paths in this step; do not treat out-of-scope producers as gaps.
- **Plan expected placement** — tests read logs under `.plan-tool/runs/annotate/` opened by `annotate_cmd`, not logs invented inside tests with arbitrary slugs (except where helpers only read command output).

## Deferred

- **`tests/test_run_log_call_coverage.py` `DEFERRED_SITES` → `LOGGED_SITES` for `classify_plan_implementation`** — owned by step 2’s coverage move when classify binds `bind_shell_sink`; not in this step’s `files:` list.
- **Docs / backlog updates (`DATA_CONTRACT.md`, `OPERATIONS.md`, etc.)** — plan step 6.
- **Duplicating step 4’s full receipt reason matrix at CLI grain** — classify tests remain authoritative per reason; CLI proves wiring and redaction only.
