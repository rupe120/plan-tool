# Step 1 — Add `omit_correctness` parameter to `_render_grouped_report`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step adds a keyword-only `omit_correctness` parameter (default `False`) to `plan_tool/cli/completeness_phases.py:_render_grouped_report`. When `True`, the function replaces its `### Correctness (run these first)` block with a single-line pointer (`_See the top-level ## Conceptual correctness section above._`), so the full report assembled by `build_report_md` does not list correctness findings twice. The two call sites that produce a `grouped_md` string fed into `build_report_md` — the call in `plan_tool/cli/completeness_phases.py:write_pre_apply_audit_checkpoint` and the call in `plan_tool/cli/completeness_cmd.py:finalize_completeness_run` — pass `omit_correctness=True`. Every other caller, including all existing test invocations, keeps the default `False` and renders unchanged. The key design decision is to suppress the block at the renderer level, not inside `build_report_md` or `_persist_and_present_report`, keeping the change local to the one function that owns the section.

## Table of Contents

- [Summary](#summary) — What the step does and the most important design decision.
- [Why](#why) — The duplication problem and why suppressing it at the renderer is the right fix.
- [Files (creates vs edits)](#files-creates-vs-edits) — The two source files this step edits.
- [Implementation](#implementation) — How to add the parameter and where to call it with `True`.
- [Tests](#tests) — What test cases this step adds.
- [Acceptance criteria](#acceptance-criteria) — Observable behaviors a reviewer can check.
- [References](#references) — The relevant code surfaces.
- [Applicable guardrails](#applicable-guardrails) — Plan-level scope restrictions that bind here.

## Why

`plan_tool/completeness_report.py:build_report_md` renders a `## Conceptual correctness — fix these first` section from the `correctness` argument, then embeds the full grouped report under `## Full grouped report`. That grouped report itself starts with a `### Correctness (run these first)` block that lists the same findings. Every full-mode completeness report therefore shows correctness findings twice — once in the curated top-level section (with per-finding fix guidance) and again in the embedded grouped report. The duplication makes the report longer, confusing, and harder to act on. Suppressing the duplicate at the point where `grouped_md` is rendered — before it is embedded — is the smallest change that fixes the symptom without touching `build_report_md`, `_persist_and_present_report`, or any other reader.

## Files (creates vs edits)

**New files:** _(none)_

**Existing files (edits only):**

- `plan_tool/cli/completeness_phases.py` — Add `omit_correctness: bool = False` as a keyword-only parameter to `_render_grouped_report`. When `True`, skip the `### Correctness (run these first)` block and emit `_See the top-level ## Conceptual correctness section above._` in its place.
- `plan_tool/cli/completeness_cmd.py` — Pass `omit_correctness=True` at the `_render_grouped_report(...)` call in `finalize_completeness_run` (the call site near `grouped_md = _render_grouped_report(...)` that feeds `_persist_and_present_report`).

The call inside `write_pre_apply_audit_checkpoint` (also in `completeness_phases.py`, the other call site the plan names) also passes `omit_correctness=True`, so both calls that produce a `grouped_md` destined for `build_report_md` carry the flag.

## Implementation

### What must be true when this step is done

1. `_render_grouped_report` accepts `omit_correctness: bool = False` as a keyword-only argument.
2. When `omit_correctness=True`, the `### Correctness (run these first)` block — the entire block including its header, its intro italic paragraph, and its bullet list — is replaced by the pointer line `_See the top-level ## Conceptual correctness section above._` followed by a blank line, so the section heading itself still acts as a visual separator but carries no duplicated findings.
3. When `omit_correctness=False` (the default), the function's output is byte-identical to its current output for every existing input.
4. The two call sites that feed their `grouped_md` into `build_report_md` via `_persist_and_present_report` pass `omit_correctness=True`. All other call sites — in tests and in audit-only stdout printing — continue to call with the default.

### Key design decision

Suppress the block at the renderer, not in `build_report_md` or `_persist_and_present_report`. `build_report_md` already owns the correctness section at the report level; asking it to strip the grouped report's block would require `build_report_md` to either post-process a string or know the internal heading text of the grouped report — both fragile. `_persist_and_present_report` takes `grouped_md` as an already-computed string, so it cannot cheaply vary the string per consumer. The renderer is the only place where the choice is a single conditional.

**Why not strip the block in `_persist_and_present_report` instead?** `_persist_and_present_report` passes the same `grouped_md` string to both `build_report_md` (needs it without the correctness block) and to the audit-only stdout print (benefits from having the block, since the stdout reader sees only the grouped report, not the full `build_report_md` output). Separating the two strings inside `_persist_and_present_report` would require calling `_render_grouped_report` twice or doing string surgery — more work than a parameter.

### What the two call sites look like

Both call sites construct `grouped_md` and then pass it to `_persist_and_present_report`. Because `_persist_and_present_report` feeds `grouped_md` to `build_report_md`, which already renders the correctness section, both call sites must pass `omit_correctness=True`. Neither call site's signature towards `_persist_and_present_report` changes.

### Constraints the implementer must respect

- The `### Correctness (run these first)` heading text is the exact anchor a future cross-reference or reader might key on. When `omit_correctness=True`, emit the heading line and then the pointer on the next content line, so the heading still appears and the reader knows the correctness findings moved up. One approach: keep the `_p("### Correctness (run these first)")` and `_p("")` calls and replace the subsequent conditional block with `_p("_See the top-level ## Conceptual correctness section above._")`.
- The parameter is keyword-only: it must follow a `*` in the signature or appear after the existing `*` in `_render_grouped_report`'s positional signature. Looking at the current signature, all parameters after `det` are already keyword-only (they are named after `*,`). `omit_correctness` joins that group.
- No existing caller may change its call form. The default `False` preserves all existing behavior. The test suite in `tests/cli/test_completeness_cmd.py` contains many direct calls to `_render_grouped_report`; none of them should need updating.
- The JSON payload (`_render_completeness_json`), the sidecar, and the console summary are unaffected — they read `correctness_recs` directly, not `grouped_md`.

## Tests

Tests live in `tests/test_completeness_report.py` (the existing home for `_render_grouped_report` tests) and in `tests/cli/test_completeness_cmd.py` (the larger test module that imports `_render_grouped_report` directly).

The existing `tests/test_completeness_report.py` already tests `_render_grouped_report` for correctness-block rendering — the new tests for `omit_correctness` belong there, alongside the existing `test_grouped_report_indents_a_multiline_correctness_body` test.

### Tests for this step

**Default behavior (green before this step's work starts):**

- `test_omit_correctness_defaults_to_false` — calls `_render_grouped_report` with no `omit_correctness` argument and a non-empty `correctness_recs`; asserts `### Correctness (run these first)` is present in the output. This test must be green at HEAD before any change is made, confirming the default preserves the block.

**New-arm cases (land with the implementation):**

- `test_omit_correctness_true_replaces_block_with_pointer` — calls `_render_grouped_report` with `omit_correctness=True` and a non-empty `correctness_recs`; asserts the finding bullet is absent from the output and the pointer line `_See the top-level ## Conceptual correctness section above._` is present.
- `test_omit_correctness_true_keeps_heading` — same call as above; asserts `### Correctness (run these first)` still appears (the heading is preserved, only the findings body is replaced).
- `test_omit_correctness_true_with_empty_recs` — calls `_render_grouped_report` with `omit_correctness=True` and an empty `correctness_recs`; asserts the pointer line appears (the empty-findings path also shows the pointer, not the `none — paths resolve` line).
- `test_omit_correctness_false_renders_findings_unchanged` — calls `_render_grouped_report` with `omit_correctness=False` explicitly and a non-empty `correctness_recs`; asserts the finding bullet is present. Guards the explicit-false path as a named deliberate choice.

## Acceptance criteria

- `_render_grouped_report` accepts `omit_correctness` as a keyword-only argument with a default of `False`.
- Calling `_render_grouped_report(..., omit_correctness=True)` with a non-empty `correctness_recs` produces output that does NOT contain the correctness finding bullets but DOES contain `### Correctness (run these first)` and DOES contain `_See the top-level ## Conceptual correctness section above._`.
- Calling `_render_grouped_report(...)` without `omit_correctness` (or with `omit_correctness=False`) produces byte-identical output to the current function for all existing inputs.
- The two call sites at `plan_tool/cli/completeness_cmd.py:finalize_completeness_run` and `plan_tool/cli/completeness_phases.py:write_pre_apply_audit_checkpoint` pass `omit_correctness=True`.
- All other call sites in `tests/cli/test_completeness_cmd.py` and `tests/test_completeness_report.py` are zero-diff (no argument added).
- The five tests listed in the Tests section above are green.
- `_render_completeness_json`, `console_summary`, and sidecar writing are not modified by this step.

## References

- [`plan_tool/completeness_report.py:build_report_md` — the function that embeds `grouped_report_md` and already renders `## Conceptual correctness — fix these first`](plan_tool/completeness_report.py)
- [`plan_tool/cli/completeness_phases.py:_render_grouped_report` — the renderer this step extends](plan_tool/cli/completeness_phases.py)
- [`tests/test_completeness_report.py` — the existing test module for `_render_grouped_report` and `build_report_md`](tests/test_completeness_report.py)

## Applicable guardrails

- **The plan's "## Scope guardrails"** limits edits to `plan_tool/completeness_report.py`, `plan_tool/cli/completeness_phases.py`, and `tests/test_completeness_report.py`. This step touches `plan_tool/cli/completeness_phases.py` and `plan_tool/cli/completeness_cmd.py`. The `completeness_cmd.py` edit is a two-call-site change required for the feature to be correct (the caller must opt in); `completeness_report.py` is not touched. The scope guardrails name `completeness_phases.py` explicitly; `completeness_cmd.py` is the caller that must pass the flag.
- **The plan's "## Out of scope"** prohibits changing how findings are produced or changing other report sections. This step changes only the grouped-report rendering of the correctness block — no detector, no finding set, no other section is touched.
- **The plan's "## Audit guardrails"** prohibits reporting gaps about how findings are produced. The correctness-finding source, severity, and routing are unchanged.

## Deferred

- Updating the audit-only stdout path to also suppress the correctness block when it is redundant (i.e., when the full report is printed to a terminal and the user reads both the grouped report and the full report together) — the current plan scope covers only the embedded-in-build-report-md case; the stdout deduplication is a separate UX decision.
