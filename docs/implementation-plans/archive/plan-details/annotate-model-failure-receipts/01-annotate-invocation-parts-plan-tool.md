> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Annotate invocation normalization helper

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds `_annotate_invocation_parts` in `plan_tool/annotate.py` so `classify_plan_implementation` can read backend exit codes in a later step without breaking today’s stdout-only test stubs. The invoker result type widens to `str | tuple[int, str]`; production `shell_annotate_invoker` keeps returning stdout only. Classification still feeds `_parse_annotation_result` the same reply bytes as at HEAD. One new regression test in `tests/test_annotate.py` pins the str-return stub path.

## Table of Contents

- [Summary](#summary) — outcome and main design choice.
- [Why](#why) — gap this step closes before receipts.
- [Input](#input) — contracts this step reads at HEAD.
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths only.
- [Implementation](#implementation) — helper shape, type alias, call-site rule.
- [Tests](#tests) — cases and green-before-done gate.
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes.
- [References](#references) — docs and mirror in `review.py`.
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step.
- [Deferred](#deferred) — follow-on steps and out-of-scope work.

## Why

At HEAD, `classify_plan_implementation` treats `invoker(prompt)` as the model reply string and never sees subprocess exit status. `shell_annotate_invoker` discards `claude_invoke`’s return code. Step 2 needs a single place that turns either a legacy `str` stub or a production `(rc, stdout)` tuple into `(exit_code, stdout)` so receipts and parsing can share one call site without rewriting every test stub. This step lands that adapter only; observable annotate output stays byte-for-byte equivalent for the paths the suite exercises today.

## Input

- **`AnnotateInvoker` at HEAD** — `plan_tool/annotate.py` defines `AnnotateInvoker = Callable[[str], str]`. Tests and `plan_tool/cli/annotate_cmd.py` pass closures that return JSON text only.
- **`shell_annotate_invoker`** — calls `claude_invoke(prompt)`, returns stdout, drops rc (same discard pattern as many detail stubs).
- **`classify_plan_implementation`** — after `render_annotate_prompt`, assigns `raw = invoker(prompt)` and passes `raw` into `_parse_annotation_result` with no rc handling.
- **Mirror precedent** — `plan_tool/review.py:_plan_audit_invocation_parts` normalizes `PlanAuditInvokerResult` (`tuple[int, str]` or `_PlanAuditInvocation`) for plan audit; annotate’s helper is the smaller two-field version (no `failure_kind` dataclass in this step).
- **What this step does not verify** — that real `claude_invoke` rc values are correct; step 2 wires production `(rc, stdout)` and run-log emission.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/annotate.py` — add `_annotate_invocation_parts`; widen `AnnotateInvoker` / introduce an `AnnotateInvokerResult` alias if that keeps the alias readable; route `classify_plan_implementation` reply extraction through the helper only; leave `shell_annotate_invoker` returning `str`.
  - `tests/test_annotate.py` — add one regression case for stdout-only stubs; keep all existing classify tests green unchanged.

## Implementation

### Foundational logic

**Normalize annotate invoker returns to `(exit_code, stdout)` with stdout-only stubs implying exit 0.**

### Helper behavior (hard requirements)

- Add **`_annotate_invocation_parts`** in `plan_tool/annotate.py`, modeled on **`review.py:_plan_audit_invocation_parts`** but limited to what step 2 needs next:
  - **`str` input** → `(0, that_string)` so every existing stub that returns only stdout keeps implying success rc without edits.
  - **`tuple[int, str]` input** → unpack to `(exit_code, stdout)` unchanged.
- **Do not** import `review.py` for this (orchestrator module; wrong dependency direction). **Do not** add `_PlanAuditInvocation` or `failure_kind` here; step 2 classifies failures using rc and parse outcome, not audit’s `ClaudeFailureKind`.
- If a third shape appears at runtime, **raise `TypeError`** with a clear message (same spirit as tuple-only paths in audit). Do not silently coerce arbitrary types.

### Type alias (hard requirement)

- Widen the invoker contract so callers **may** return `str | tuple[int, str]`:
  - One way: `AnnotateInvokerResult = str | tuple[int, str]` and `AnnotateInvoker = Callable[[str], AnnotateInvokerResult]`.
  - **`shell_annotate_invoker`** signature and body stay **`-> str`** (still `return stdout` after `claude_invoke`).
- **`plan_tool/cli/annotate_cmd.py`** is a deliberate **zero-line-diff** consumer: str-returning stubs remain valid without edits.

### `classify_plan_implementation` (hard requirement)

- After `invoker(prompt)`, **must** obtain the reply string only via `_annotate_invocation_parts`:
  - e.g. `_exit_code, raw = _annotate_invocation_parts(invoker(prompt))`.
- **`_exit_code` must not change behavior in this step** — no branches on rc, no `AnnotateError` text changes, no early returns keyed on non-zero rc. Step 2 owns rc-driven receipts and disposition.
- Everything after `raw` is assigned (`_parse_annotation_result`, `_apply_grounding_floor`, `PlanAnnotation` construction) stays the same.

### Rejected alternative

- **Changing `shell_annotate_invoker` to return `(rc, stdout)` in this step** — couples production shell-out shape to test churn before the helper exists; the plan splits that into step 2.

### Gotchas

- **Parsing uses stdout only** — even after the type widens, a tuple stub with non-zero rc and parseable stdout would still classify successfully until step 2 adds receipt rules; do not add rc gates early.
- **Invoker seam tests** — `tests/test_annotate.py` and `tests/cli/test_annotate_cmd.py` rely on `invoker=` overrides; widening the return type must remain backward compatible for `str` returns.
- **No run log, no sidecar, no receipt fields** — this step touches neither `RunLogWriter` nor `store_model_response_sidecar`.

## Tests

Green-before-done: full `tests/test_annotate.py` (and the rest of the suite the author normally runs for annotate edits) must pass before the step is complete.

### Tests for this step

- `test_classify_stdout_only_invoker_stub_classifies_unchanged` — a stub `invoker` returning only a `str` (same JSON as an existing happy-path case, e.g. beside `test_classify_returns_sections_from_stubbed_invoker`) still yields the same `PlanAnnotation` section headings and statuses as today; documents that `_annotate_invocation_parts` maps str → exit 0 without changing parse output.
- **Regression:** all pre-existing `tests/test_annotate.py` cases — must stay green with no stub rewrites.

Optional but useful if the author wants belt-and-suspenders without waiting for step 2:

- Direct tests of `_annotate_invocation_parts` (import the private helper in the test module, same pattern as other annotate tests) for `str` → `(0, s)` and `(42, "body")` → `(42, "body")`.

## Acceptance criteria

- `_annotate_invocation_parts` exists in `plan_tool/annotate.py` and implements str → `(0, stdout)` plus tuple unpacking.
- `AnnotateInvoker` (or equivalent exported alias) accepts invoker results of type `str | tuple[int, str]`.
- `shell_annotate_invoker` still returns `str` only; `rg 'def shell_annotate_invoker' plan_tool/annotate.py` shows a `-> str` return and a single stdout return from `claude_invoke`.
- `classify_plan_implementation` does not pass `invoker(prompt)` directly into `_parse_annotation_result`; reply text flows only through `_annotate_invocation_parts`.
- No edits under `plan_tool/cli/annotate_cmd.py` for this step.
- `test_classify_stdout_only_invoker_stub_classifies_unchanged` passes.
- `uv run pytest tests/test_annotate.py -q` passes.

## References

- [BUG_BACKLOG.md — Model-backed commands terminal failure receipt](BUG_BACKLOG.md) — parent effort; annotate producer wiring lands in later plan steps.
- [`DATA_CONTRACT.md` § `ModelFailureReceipt`](DATA_CONTRACT.md) — receipt shape step 2+ will emit; not implemented here.
- [`plan_tool/review.py:_plan_audit_invocation_parts`](plan_tool/review.py) — normalization pattern to mirror (narrower result union for annotate).
- [`plan_tool/shell.py:claude_invoke`](plan_tool/shell.py) — returns `(rc, stdout)`; step 2 will thread that through `shell_annotate_invoker`.
- [`docs/implementation-plans/2-annotate-model-failure-receipts.md`](docs/implementation-plans/2-annotate-model-failure-receipts.md) — step 2 depends on this helper for rc-aware receipts.

## Applicable guardrails

- **Plan intent (receipts)** — this step must not emit `model_failure_receipt`, open a run log, or write sidecars; it only prepares rc visibility.
- **Step intent** — prepare exit-code access without breaking stdout-only stubs; no receipt or logging work.
- **Scope guardrails** — no raw reply/prompt/exception text in JSONL; no changes to annotate reports, seeds, archive, batch summary, or CLI exit codes; no new store/namespace/disposition vocabulary; no retry loop.
- **Audit guardrails** — auditors judge only `classify_plan_implementation` reply handling; no gate on receipt presence; do not expand `_parse_annotation_result` quality rules in this step.
- **Out of scope (plan)** — run log in `annotate_cmd`, sidecar writes, changing classification/grounding floor, and other producers stay untouched.

## Deferred

- **`shell_annotate_invoker` returns `(rc, stdout)`** — plan step 2.
- **Run logger, `claude_call_*`, `model_failure_receipt`, sidecar `producer_slug="_annotate"`** — plan steps 2–3.
- **Branches on non-zero rc inside `classify_plan_implementation`** — plan step 2 (parse vs invoke disposition).
- **Shared module extracting `_annotate_invocation_parts` and `_plan_audit_invocation_parts`** — different unions and import weight; route to reconcile/BACKLOG if duplication becomes painful, not this step.
- **`tests/test_run_log_call_coverage.py` `DEFERRED_SITES` update** — plan step 2 when classify binds a sink.
