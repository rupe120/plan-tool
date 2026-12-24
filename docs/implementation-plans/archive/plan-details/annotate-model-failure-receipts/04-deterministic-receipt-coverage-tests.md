> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 4 — Deterministic annotate receipt tests

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds a focused test class in `tests/test_annotate.py` that pins the annotate `model_failure_receipt` contract without a live backend. Cases drive `classify_plan_implementation` with stub invokers and a real `RunLogWriter`, mirroring patterns in `tests/test_roadmap.py:TestMaterializeModelFailureReceipts` and `tests/test_review.py:TestPlanAuditFailureReceipts`. The suite must prove reason selection (`invoke` / `parse` / `invoker-raised`), sidecar disposition and path under `.plan-tool/parse-failures/_annotate/`, redacted JSONL, paired `claude_call_*` rows (including the `(127, "")` stub path), and unchanged `AnnotateError` text when receipts are present or sidecar writes fail. Production code in `plan_tool/annotate.py` is out of scope here: step 2 must already emit receipts; this step only locks the behavior in tests.

## Table of Contents

- [Summary](#summary) — outcome and where tests live.
- [Why](#why) — gap after step 2’s implementation.
- [Input](#input) — contracts from steps 1–2 the tests assume.
- [Files (creates vs edits)](#files-creates-vs-edits) — touched paths only.
- [Implementation](#implementation) — helpers, cases, and invariants.
- [Tests](#tests) — roster and green-before-done gate.
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes.
- [References](#references) — precedents and contract docs.
- [Applicable guardrails](#applicable-guardrails) — plan fences for this step.
- [Deferred](#deferred) — follow-on steps and out-of-scope work.

## Why

Step 2 wires `classify_plan_implementation` to optional `run_logger` and terminal receipts when parsing fails or the invoker raises, while stdout-only stubs still imply exit 0. Without a dedicated suite, regressions in reason choice, redaction, sidecar identity, synthetic `claude_call_end`, or `AnnotateError` text are easy to miss because the dozens of existing classify tests omit `run_logger` by design. This step documents the full failure surface in one place beside the existing `_canned` / `_stub` / `_classify_with` fixtures so auditors and implementers can read the contract from tests alone.

## Input

- **Step 2 (required)** — `classify_plan_implementation` accepts keyword-only `run_logger=None` and `phase="annotate"`; with a logger it emits one `claude_call_start` / `claude_call_end` pair per attempt, and on failure one `model_failure_receipt` after `store_model_response_sidecar` with `producer_slug="_annotate"` and `receipt_identity` `{run_id}-{safe_phase}-attempt1`. Parse success emits no receipt even when `exit_code != 0`. Receipt reasons follow the plan Architecture table: `invoke`, `parse`, `invoker-raised`.
- **Step 1** — `_annotate_invocation_parts` maps stdout-only `str` stubs to `(0, stdout)`; explicit `(rc, stdout)` tuples pass through unchanged. Reply bytes fed to `_parse_annotation_result` stay stdout-driven.
- **`_parse_annotation_result` / `AnnotateError`** — same predicates and messages as at HEAD; receipts must not change operator-facing error text.
- **`plan_tool/shell.py:EXEC_NOT_FOUND_EXIT`** (`127`) — missing-binary semantics; tests stub `(127, "")` rather than spawning a real missing `claude` binary.
- **`plan_tool/model_response_sidecar.py:store_model_response_sidecar` and `durable_write_bytes`** — sidecar root `.plan-tool/parse-failures/_annotate/`; `OSError` on `durable_write_bytes` becomes disposition `write-failed` while digest fields stay populated.
- **`plan_tool/run_log.py:RunLogWriter` / `read_run_events`** — JSONL under `.plan-tool/runs/<slug>/`; filter events by `event` key.

**What this step cannot verify** — that a real `shell_annotate_invoker` → `claude_invoke` subprocess returns correct rc values on every OS; tuple stubs stand in for transport. Hit-rate or prompt quality stays out of scope.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `tests/test_annotate.py` — add receipt helpers and a new test class (e.g. `TestClassifyModelFailureReceipts`) after the guardrails block; import `RunLogWriter`, `read_run_events`, `hash_prompt`, `EXEC_NOT_FOUND_EXIT`, and `plan_tool.model_response_sidecar` only where needed. Do **not** change existing tests’ invoker shapes unless a case is genuinely broken by step 2 defaults (they must stay stdout-only and `run_logger`-absent).

## Implementation

### Foundational logic

**Hermetic tests prove the annotate receipt and invoke-log contract on `classify_plan_implementation` using stub invokers and a real `RunLogWriter`, without editing production modules.**

### Test harness (suggested shape)

One way: colocate small helpers in `tests/test_annotate.py` (same file as `_canned`, `_stub`, `_write_notes`, `_ONE_SECTION`):

- **`_make_classify_run_logger(tmp_path)`** — `RunLogWriter.start(repo_root=tmp_path, slug="annotate-receipt-test", command="annotate", argv=[])` (slug is arbitrary; use one fixed slug per test for simple `read_run_events` lookup).
- **`_filter_events(logger, event_name)`** — wrap `read_run_events(logger.log_path)` and filter on `event`.
- **`_minimal_classify_source(tmp_path)`** — reuse `_write_notes(tmp_path, "notes.md", …)` with the smallest body existing happy paths use (same grounding assumptions as `_classify_with`).
- **`_classify_expecting_annotate_error(tmp_path, invoker, *, run_logger=None, phase="annotate")`** — call `classify_plan_implementation`, return `(type, message)` from the raised `AnnotateError` for byte-identical comparison between logger on/off.
- **`_tuple_invoker(rc, stdout)`** — `lambda _prompt: (rc, stdout)` for invoke-failure arms without touching stdout-only stubs elsewhere.

Always call `run_logger.run_end(outcome=..., rc=...)` in a `finally` or trailing line so JSONL files stay well-formed (mirror `tests/test_detail.py` receipt cases).

**Rejected alternative:** drive receipts only through `cmd_annotate` — that mixes CLI wiring (step 3–5) with the classify contract; step 4 keeps the orchestrator seam isolated.

### Cases to cover (hard requirements)

Map each bullet to at least one named test; combine only when two assertions always share the same fixture setup.

| Scenario | Invoker | Expected classify outcome | Receipt / sidecar | Extra assertions |
| --- | --- | --- | --- | --- |
| Parseable + non-zero rc | `(1, _canned([_ONE_SECTION]))` | Success (`PlanAnnotation`) | **No** `model_failure_receipt`; no new file under `.plan-tool/parse-failures/_annotate/` | Parse treats stdout as success per plan Architecture |
| Non-zero + unparseable | `(7, marker)` with unique `marker` string | `AnnotateError` | One receipt: `reason=="invoke"`, `sidecar_disposition=="written"`, `response_bytes` / `response_sha256` match UTF-8 of `marker`; sidecar file under `_annotate/` contains `marker` | `marker` absent from full JSONL text; `AnnotateError` message **equals** the message from the same invoker with `run_logger=None` |
| Empty stdout invoke failure | `(1, "")` (or any non-zero rc with empty stdout) | `AnnotateError` | `reason=="invoke"`, `sidecar_disposition=="no-response"`, `response_bytes` / `response_sha256` null; no `*.txt` under `_annotate/` for that identity | Distinguishes transport empty from parse-empty-at-rc-0 if needed in a separate case |
| Exit 0 unparseable | `_stub("not json at all")` **or** `(0, "not json at all")` | `AnnotateError` | `reason=="parse"`, `sidecar_disposition=="written"`, path prefix `.plan-tool/parse-failures/_annotate/` | Sidecar bytes match stdout |
| Missing binary | `(EXEC_NOT_FOUND_EXIT, "")` | `AnnotateError` | Receipt `invoke` + `no-response` (empty stdout) | Exactly **one** `claude_call_end` and one `claude_call_start` for the attempt — synthetic end for the 127 stub path |
| Whitespace-only unparseable | `(0, " \n\t ")` or stdout-only equivalent | `AnnotateError` | `reason=="parse"`, `written`, non-zero `response_bytes` | Digest matches whitespace payload |
| Raised invoker | `raise RuntimeError("SECRET")` | Same exception type propagates | `reason=="invoker-raised"`, `no-response`; **no** `SECRET` in JSONL | `pytest.raises` on the exception type/message outside receipt machinery |
| Success | `_stub(_canned([_ONE_SECTION]))` with logger | `PlanAnnotation` | No receipt events | Existing classify behavior unchanged |
| Sidecar `OSError` | `monkeypatch.setattr(model_response_sidecar, "durable_write_bytes", …)` raising `OSError` on unparseable stdout | `AnnotateError` | `sidecar_disposition=="write-failed"`, digest fields retained, no `sidecar_path` | `AnnotateError` message equals the no-logger baseline for the same stdout |
| `run_logger=None` | any failing invoker used above | `AnnotateError` | No `.plan-tool/parse-failures/_annotate/` tree created (or no new files for that attempt) | Proves observability is opt-in |

### Invariants the tests must pin (not free to vary)

- **Stdout-only stubs elsewhere** — all pre-existing tests keep passing without passing `run_logger`; no global change to `_stub` defaulting a logger.
- **Redaction** — assert sensitive reply text with a unique sentinel substring is **not** in `logger.log_path.read_text()` / `json.dumps(events)` (pattern from `TestMaterializeModelFailureReceipts` / `TestPlanAuditFailureReceipts`).
- **`AnnotateError` is not observability** — compare messages with logger on vs off for the same invoker and source; receipts and sidecar failures must not alter the string.
- **Reason vs rc** — `invoke` when `exit_code != 0` and parse fails; `parse` when `exit_code == 0` (including str stub mapped to 0) and parse fails; do not assert receipt on parse success.
- **Attempt** — receipt and `claude_call_*` rows use `attempt == 1` (annotate has no retry).
- **Phase** — default `phase="annotate"` for single-source cases in this file; batch `annotate:<source-key>` stays step 5.

### Gotchas

- Classify still runs grounding and prompt render before invoke; use the same minimal source fixture across compared cases so `AnnotateError` differences reflect only the invoker reply.
- For digest assertions, use `hashlib.sha256(stdout.encode("utf-8")).hexdigest()` and `len(stdout.encode("utf-8"))` to match `store_model_response_sidecar` (same as detail roadmap receipt tests).
- The 127 case tests **stub** `(127, "")`, not `shell_annotate_invoker` on a machine without `claude`; it still must prove classify emits the synthetic `claude_call_end` step 2 documents.

## Tests

Green-before-done: `uv run pytest tests/test_annotate.py -q` must pass, and the full plan `test_command` (`uv run pytest tests/ -q -n auto`) must stay green. All cases below are new unless noted.

### Tests for this step

- `test_parseable_nonzero_rc_succeeds_without_receipt` — `(rc!=0, valid JSON array)` returns `PlanAnnotation`; zero `model_failure_receipt` events.
- `test_nonzero_unparseable_emits_invoke_receipt_without_reply_text_in_jsonl` — `reason`, bytes, digest, sidecar content; sentinel absent from JSONL.
- `test_nonzero_unparseable_annotate_error_matches_no_logger_baseline` — same `AnnotateError` message with and without `run_logger`.
- `test_nonempty_invoke_failure_empty_stdout_is_no_response` — `invoke` + `no-response`, no sidecar file.
- `test_exit_zero_unparseable_emits_parse_with_annotate_sidecar` — `parse` + `written` under `.plan-tool/parse-failures/_annotate/`.
- `test_missing_binary_stub_127_emits_one_claude_call_end` — `(127, "")`; exactly one start and one end.
- `test_whitespace_only_unparseable_parse_retains_byte_identity` — non-zero `response_bytes` for whitespace payload.
- `test_raised_invoker_emits_invoker_raised_no_response_and_reraises` — receipt + propagated exception; no exception text in log.
- `test_success_with_logger_emits_no_model_failure_receipt` — happy stub + logger → no receipt.
- `test_sidecar_durable_write_oserror_emits_write_failed_and_keeps_annotate_error` — monkeypatch `durable_write_bytes`; digest kept; error text unchanged vs no logger.
- `test_run_logger_none_writes_no_annotate_sidecar_on_failure` — failing invoker without logger leaves no `_annotate` sidecar.

**Regression:** the full existing `tests/test_annotate.py` module (stdout-only stubs, no `run_logger`) remains green unchanged.

## Acceptance criteria

- `tests/test_annotate.py` contains a dedicated receipt test class with at least the eleven cases listed above (split or parametrize at implementer discretion).
- Parseable reply with non-zero rc: classify succeeds; zero `model_failure_receipt` rows.
- Non-zero rc + unparseable stdout: one receipt with `reason=="invoke"`, correct `response_bytes` / `response_sha256`, written sidecar; rejected stdout not present in JSONL; `AnnotateError` text matches the `run_logger=None` run on the same inputs.
- Empty stdout with non-zero rc: `sidecar_disposition=="no-response"`.
- Exit-0 (or str-stub) unparseable: `reason=="parse"`, `sidecar_disposition=="written"`, file under `.plan-tool/parse-failures/_annotate/`.
- `(127, "")` stub with logger: exactly one `claude_call_end` paired with one `claude_call_start`.
- Whitespace-only unparseable: receipt retains non-zero byte identity.
- Raised invoker: `invoker-raised`, `no-response`, exception re-raised; no exception string in JSONL.
- Success with logger: no receipt.
- Monkeypatched `model_response_sidecar.durable_write_bytes` raising `OSError`: `write-failed`, digest fields set, same `AnnotateError` as without logging.
- `run_logger=None` on failure: no sidecar under `_annotate`.
- `uv run pytest tests/test_annotate.py -q` passes; no edits outside `tests/test_annotate.py`.

## References

- [`docs/implementation-plans/2-annotate-model-failure-receipts.md`](docs/implementation-plans/2-annotate-model-failure-receipts.md) — Architecture captured-outcomes table and test-seam rule for synthetic `claude_call_end`.
- [`docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md`](docs/implementation-plans/plan-details/annotate-model-failure-receipts/02-plan-tool-annotate-py-make-shell.md) — emission order, identity formula, reason matrix (owner step for behavior under test).
- [`DATA_CONTRACT.md` § `ModelFailureReceipt`](DATA_CONTRACT.md) — receipt fields and disposition vocabulary.
- [`plan_tool/annotate.py:classify_plan_implementation`](plan_tool/annotate.py) — invoke target under test.
- [`plan_tool/model_response_sidecar.py:store_model_response_sidecar`](plan_tool/model_response_sidecar.py) — sidecar path layout and digest rules.
- [`plan_tool/shell.py:EXEC_NOT_FOUND_EXIT`](plan_tool/shell.py) — constant for the 127 stub case.
- [`tests/test_roadmap.py:TestMaterializeModelFailureReceipts`](tests/test_roadmap.py) — redaction, `no-response`, `write-failed`, and whitespace byte identity patterns to mirror.
- [`tests/test_review.py:TestPlanAuditFailureReceipts`](tests/test_review.py) — single-orchestrator receipt class layout and `invoker-raised` case shape.

## Applicable guardrails

- **Plan step intent** — tests only; no production receipt schema, vocabulary, or retry behavior changes in this step.
- **Plan scope guardrails, JSONL redaction** — assertions must enforce absence of raw reply, prompt, source, and exception text in run-log JSONL, not just receipt dict keys.
- **Plan scope guardrails, observable outcomes** — tests must not require changing annotate reports, seeds, batch summary, or exit codes; sidecar failure cases compare `AnnotateError` only, not CLI rc.
- **Plan audit guardrails** — do not assert receipt presence on success or treat missing receipts at out-of-scope producers as gaps.
- **Plan out of scope** — no CLI `cmd_annotate` JSONL tests here (step 5); no live backend requirement.

## Deferred

- **`tests/cli/test_annotate_cmd.py` receipt and batch phase wiring** — plan step 5; needs `cmd_annotate` to open the annotate run log.
- **Batch `annotate:<source-key>` distinct sidecar identities** — step 5 CLI cases; step 4 uses default `phase="annotate"` only.
- **`DATA_CONTRACT.md` / ops docs for the `_annotate` producer** — plan documentation steps; names are read from landed step 2 code when docs run.
- **Consolidating receipt test helpers across roadmap, detail, review, and annotate** — optional reconcile/BACKLOG; each suite keeps local helpers to avoid cross-test coupling.
