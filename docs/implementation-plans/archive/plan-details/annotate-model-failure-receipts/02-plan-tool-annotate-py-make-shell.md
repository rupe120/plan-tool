> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 2 — Classify receipts and invoke logging

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step wires `classify_plan_implementation` so a present `run_logger` gets one `claude_call_start` / `claude_call_end` pair per model attempt and one redacted `model_failure_receipt` (plus sidecar under `_annotate`) when `_parse_annotation_result` rejects the reply or the invoker raises. Production `shell_annotate_invoker` starts returning `(rc, stdout)` from `claude_invoke`. Parse success stays stdout-driven, so a parseable reply with non-zero rc still succeeds and emits no receipt. The step updates `tests/test_run_log_call_coverage.py` so `classify_plan_implementation` is a logged site as soon as `bind_shell_sink` lands. Deterministic receipt tests stay in plan step 4; this step’s declared files are `plan_tool/annotate.py` and the coverage registry only.

## Table of Contents

- [Summary](#summary) — outcome and main design choice.
- [Why](#why) — gap this step closes in the annotate pipeline.
- [Input](#input) — contracts step 1 lands and this step reads.
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths only.
- [Implementation](#implementation) — logging, synthetic ends, receipts, disposition.
- [Tests](#tests) — coverage registry and green-before-done gate.
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes.
- [References](#references) — precedents and format docs.
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step.
- [Deferred](#deferred) — follow-on steps and out-of-scope work.

## Why

Annotate calls the model once with no retry and no run-log trail today: `shell_annotate_invoker` drops `claude_invoke`’s exit code, `classify_plan_implementation` never binds `RunLogWriter`, and a backend failure with empty stdout is indistinguishable from a parse failure in operator-facing output. Step 1 adds `_annotate_invocation_parts` so classify can read `(exit_code, stdout)` without breaking stdout-only test stubs; this step uses that tuple for `claude_call_*` pairing and terminal `model_failure_receipt` emission when parsing fails or the invoker raises, while keeping `AnnotateError` text, CLI exit codes, and artifact writes unchanged.

## Input

- **Step 1** — `_annotate_invocation_parts` in `plan_tool/annotate.py` maps `str` invoker results to `(0, stdout)` and unpacks `tuple[int, str]` unchanged; `classify_plan_implementation` must already route reply bytes only through that helper before `_parse_annotation_result`.
- **`AnnotateInvoker` / `shell_annotate_invoker` at step-1 boundary** — type accepts `str | tuple[int, str]`; production wrapper still returns stdout-only until this step switches it to `(rc, stdout)`.
- **`_parse_annotation_result` and `AnnotateError`** — unchanged predicates and message strings; receipts are chosen only after parse raises.
- **`plan_tool/shell.py`** — `claude_invoke` / `EXEC_NOT_FOUND_EXIT` (`127`) with `""` stdout; missing binary emits no `ClaudeCallEnd` (documented on `claude_invoke_outcome`).
- **`store_model_response_sidecar` and `RunLogWriter.model_failure_receipt`** — shared owners; disposition vocabulary is closed (`written`, `no-response`, `not-retained`, `write-failed` per `DATA_CONTRACT.md` § `ModelFailureReceipt`).
- **`plan_tool/create.RunLoggerLike`** — structural `object` typing precedent for an optional logger parameter without pulling CLI wiring into classify.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/annotate.py` — `shell_annotate_invoker` returns `(rc, stdout)`; extend `classify_plan_implementation` with keyword-only `run_logger` (default `None`) and `phase` (default `"annotate"`); add run-log + receipt path around the single invoke; keep success and non-logger paths silent.
  - `tests/test_run_log_call_coverage.py` — move `("annotate.py", "classify_plan_implementation")` from `DEFERRED_SITES` to `LOGGED_SITES`.

## Implementation

### Foundational logic

**When a run logger is present, classify logs one model attempt, records one terminal receipt on rejection, and leaves success and logger-free calls unchanged.**

### `shell_annotate_invoker` (hard requirements)

- **Return `(rc, stdout)`** from `claude_invoke(prompt)`; stop discarding `rc`.
- **`AnnotateInvoker`** must accept `str | tuple[int, str]` (or the step-1 alias) so existing stdout-only stubs keep working via `_annotate_invocation_parts`.

### New parameters on `classify_plan_implementation` (hard requirements)

- **`run_logger: Optional[RunLoggerLike] = None`** and **`phase: str = "annotate"`** — keyword-only; default behavior when omitted matches HEAD (no JSONL, no sidecar).
- **`plan_tool/cli/annotate_cmd.py`** is a deliberate **zero-line-diff** caller until step 3 passes a real writer.

### Invoke logging (hard requirements)

When `run_logger is not None`, after `render_annotate_prompt`:

1. **`claude_call_start`** with `phase`, `attempt=1`, `prompt_bytes=len(prompt.encode("utf-8"))`, `prompt_sha256=hash_prompt(prompt)` — import `hash_prompt` from `plan_tool.run_log` (same pattern as `plan_tool/detail.py:collect_detail_quality_findings`).
2. **`bind_shell_sink(phase=phase, attempt=1)`** around the single `invoker(prompt)` call — mirror detail quality audit’s `contextlib.nullcontext()` when logger is absent.
3. **Paired `claude_call_end`** — production `claude_invoke` (via `shell_annotate_invoker`) writes the end through the active sink for normal subprocess paths. Any invoke the sink does **not** close still needs exactly one synthetic end:
   - stdout-only **`str`** stub (tests),
   - **missing binary** `(127, "")` (`shell.py` fast path),
   - **raised invoker** (synthesize `rc=1`, empty stdout),
   - **explicit `(rc, stdout)` tuple stub** that never called `claude_invoke`.

   **Rejected alternative:** rely on `bind_shell_sink` alone — stub invokers and the 127 path never spawn a subprocess, so step 5’s JSONL assertions would see an orphaned `claude_call_start`.

   **One way to avoid double ends:** after normalization, call `launcher._emit_claude_call_end` (lazy-import to keep import graph light) only when a synthetic end is required. A practical guard matching the plan Architecture § “Keep the test seam”:
   - synthesize when `invoker is not shell_annotate_invoker` (custom stub), **or**
   - `exit_code == EXEC_NOT_FOUND_EXIT` (`127`) from `plan_tool.shell` after the real shell wrapper ran.

   Do **not** synthesize when `invoker is shell_annotate_invoker` and a subprocess ran (`exit_code` not 127) — `shell` already emitted `claude_call_end` inside the sink block. Pass `started_monotonic` from a `time.monotonic()` bracket around the invoke for duration fields, matching `launcher._invoke_and_log_end`.

4. **Raised invoker** — catch around `invoker(prompt)` inside the sink context; normalize to `(1, "")` for logging; after sidecar + receipt with reason `invoker-raised`, re-raise the **same** exception unchanged (use bare `raise`, not a wrap).

### Parse and success (hard requirements)

- **Always** pass normalized **stdout** into `_parse_annotation_result` — same as HEAD. **Parseable reply ⇒ success** even when `exit_code != 0`; emit **no** sidecar and **no** receipt.
- **Do not** branch on rc before parse for classification outcomes.

### Receipt emission (hard requirements)

Only when `run_logger is not None` and parsing fails (`AnnotateError` from `_parse_annotation_result`) or the invoker-raised path above fired:

| Step | Requirement |
| --- | --- |
| **Reason** | After parse failure: `invoke` if `exit_code != 0` (including 127); `parse` if `exit_code == 0` **or** the invoker returned a bare `str` (stub implies exit 0). Invoker raised: `invoker-raised` with `raw_response=None` → sidecar `no-response`. |
| **Sidecar identity** | Filename-safe stem of `phase`: `re.sub(r"[^A-Za-z0-9._-]+", "-", phase).strip("-")` or `"annotate"` if empty (same character class as plan Architecture; see `plan_tool/roadmap_candidate_run.py` for a sibling pattern). **`receipt_identity`**: `{run_id}-{safe_phase}-attempt1` — literal `attempt1` suffix, not a timestamp. |
| **Sidecar write** | `store_model_response_sidecar(repo_root=..., producer_slug="_annotate", receipt_identity=..., raw_response=stdout or None)` — `repo_root` from `getattr(run_logger, "repo_root", None)`; skip quietly if missing (mirror `roadmap.record_model_failure_receipt` guard). |
| **Receipt** | `run_logger.model_failure_receipt(phase=phase, attempt=1, reason=..., response_bytes=..., response_sha256=..., sidecar_result=...)` immediately after sidecar. |
| **Order** | sidecar → receipt → raise `AnnotateError` (same message as HEAD) or re-raise invoker exception. |
| **Best-effort** | Catch `OSError` on sidecar or receipt write; warn on stderr; never alter `AnnotateError` text, CLI rc, reports, seeds, archive, or batch summary. |

Do **not** import `roadmap.record_model_failure_receipt` — annotate uses `producer_slug="_annotate"` and the phase-based identity above; inline the small sidecar+receipt block or a private helper in `annotate.py` only.

### Invariants (must not vary)

- **`run_logger=None`** — no `claude_call_*`, no sidecar, no receipt (existing tests unchanged).
- **`AnnotateError` strings** — identical to HEAD for the same stdout (receipt is observability only).
- **No raw reply, prompt, source, or exception text in JSONL** — only redacted receipt fields from `model_failure_receipt`.
- **No retry** — `attempt` is always `1` on start, end, and receipt.
- **Classify still returns or raises before CLI report/seed disk writes** — step 3 owns opening the log; step 2 only adds optional logging inside classify.

### Suggested structure

One way: extract a private `_record_annotate_failure_receipt(...)` beside classify for the sidecar+receipt block (keeps classify readable); keep invoke logging inline or mirror `launcher._invoke_and_log_end` in a classify-local `_annotate_invoke_and_log_end` if the raise/synthesize branches grow.

## Tests

Green-before-done: `uv run pytest tests/ -q -n auto` (plan `test_command`) must pass, including `tests/test_run_log_call_coverage.py` and all existing `tests/test_annotate.py` stub cases without rewriting stubs.

### Tests for this step

- **`test_logged_call_site_binds_a_call_end_sink` parametrized row** — after moving `classify_plan_implementation` into `LOGGED_SITES`, AST scan of the function body matches `SINK_RE` (`bind_shell_sink`, `install_call_end_sink`, or `_emit_claude_call_end`).
- **`test_deferred_site_is_still_unlogged`** — `classify_plan_implementation` must **not** remain in `DEFERRED_SITES` (would fail once the body contains `bind_shell_sink`).
- **Regression** — full existing `tests/test_annotate.py` suite with default `run_logger` omitted (no receipt noise).

Receipt-specific cases (`invoke` vs `parse`, non-zero rc success, `invoker-raised`, JSONL redaction) are **step 4** per plan file list — do not block step 2 on adding them to `tests/test_annotate.py` unless the implementer chooses belt-and-suspenders early.

## Acceptance criteria

- `shell_annotate_invoker` returns `tuple[int, str]` from `claude_invoke`; `AnnotateInvoker` still accepts stdout-only `str` stubs.
- `classify_plan_implementation` exposes keyword-only `run_logger=None` and `phase="annotate"`.
- With `run_logger` set: exactly one `claude_call_start` per classify attempt with `prompt_sha256=hash_prompt(prompt)`; exactly one `claude_call_end` per attempt (shell or synthetic per rules above, never two for one invoke).
- Parse success emits no sidecar and no receipt, including when `exit_code != 0`.
- Parse failure with logger: `model_failure_receipt` with `attempt=1`, correct `reason` (`invoke` / `parse` / `invoker-raised`), sidecar under `producer_slug="_annotate"` with identity `{run_id}-{safe_phase}-attempt1`; `AnnotateError` message unchanged vs HEAD for the same stdout.
- Invoker raise: receipt with `invoker-raised`, then same exception re-raised.
- `run_logger=None`: no new files under `.plan-tool/` from classify.
- `("annotate.py", "classify_plan_implementation")` appears in `LOGGED_SITES`, not `DEFERRED_SITES`.
- `rg 'bind_shell_sink' plan_tool/annotate.py` matches inside `classify_plan_implementation`.
- `rg 'record_model_failure_receipt' plan_tool/annotate.py` returns nothing (no roadmap helper import).

## References

- [`DATA_CONTRACT.md` § `ModelFailureReceipt`](DATA_CONTRACT.md) — receipt fields, disposition, redaction rules.
- [`plan_tool/shell.py:claude_invoke`](plan_tool/shell.py) — `(rc, stdout)` and 127 no-`ClaudeCallEnd` behavior.
- [`plan_tool/run_log.py:RunLogWriter.bind_shell_sink`](plan_tool/run_log.py) — sink install/restore around invoke.
- [`plan_tool/model_response_sidecar.py:store_model_response_sidecar`](plan_tool/model_response_sidecar.py) — sidecar path and digest bytes.
- [`plan_tool/launcher.py:_invoke_and_log_end`](plan_tool/launcher.py) — synthetic `claude_call_end` when the invoker is not the shell streaming path.
- [`plan_tool/detail.py:collect_detail_quality_findings`](plan_tool/detail.py) — `claude_call_start` + `bind_shell_sink` around a non-retry invoker.
- [`docs/implementation-plans/2-annotate-model-failure-receipts.md`](docs/implementation-plans/2-annotate-model-failure-receipts.md) — Architecture table for `invoke` / `parse` / `invoker-raised` and sidecar naming.

## Applicable guardrails

- **Plan intent** — receipts are delivered, not verified; no gate on receipt presence; annotate reports/seeds/exits stay as today.
- **Scope guardrails** — no new producer namespace beyond `_annotate`, no new shared reason vocabulary, no retry loop, no raw model text in JSONL.
- **Audit guardrails** — judge only classify-owned replies; do not widen `_parse_annotation_result` quality rules in this step.
- **Out of scope (plan)** — opening `RunLogWriter` in `annotate_cmd`, docs/backlog updates, and other producers stay untouched.

## Deferred

- **`plan_tool/cli/annotate_cmd.py` run log + phase threading** — plan step 3 (`annotate` vs `annotate:<source-key>`).
- **Deterministic receipt tests in `tests/test_annotate.py`** — plan step 4.
- **CLI JSONL wiring tests in `tests/cli/test_annotate_cmd.py`** — plan steps 3 and 5.
- **`DATA_CONTRACT.md` / `OPERATIONS.md` / `RUNBOOK.md` / `BUG_BACKLOG.md`** — plan step 6.
- **Shared `record_model_failure_receipt` import from `roadmap.py`** — plan explicitly reuses leaf + inline emission only; consolidation routes to reconcile/BACKLOG, not this step.
