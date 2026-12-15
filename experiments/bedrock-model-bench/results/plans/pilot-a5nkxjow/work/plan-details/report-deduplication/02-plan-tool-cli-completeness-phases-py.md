# Step 2 — Wire the correctness-omitted grouped report into `build_report_md`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step makes `_persist_and_present_report` in `plan_tool/cli/completeness_phases.py` call `_render_grouped_report` a second time — with `omit_correctness=True` — and pass that variant as `grouped_report_md` to `build_report_md`. The original `grouped_md` (without the flag) keeps its existing roles: the audit-only stdout print and the `console_summary` path. The only file changed is `plan_tool/cli/completeness_phases.py`; `build_report_md`'s signature is unchanged because `grouped_report_md` is already a plain `str` parameter. The key design decision is that the two variants are produced from the same inputs at the same call site, so no data flows differently to callers of `_persist_and_present_report`.

## Table of Contents

- [Summary](#summary) — What the step does and why it is narrow.
- [Table of Contents](#table-of-contents) — This list.
- [Why](#why) — The duplication the step removes.
- [Input](#input) — What step 1 must have shipped for this step to work.
- [Files (creates vs edits)](#files-creates-vs-edits) — One file, one additional call.
- [Implementation](#implementation) — Where the work lives and what must be true.
- [Tests](#tests) — Cases to add.
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [Applicable guardrails](#applicable-guardrails) — Scope limits that apply here.
- [Deferred](#deferred) — What this step intentionally does not do.

## Why

`build_report_md` in `plan_tool/completeness_report.py` assembles the full persisted report. It renders a `## Conceptual correctness — fix these first` section from the `correctness` argument, then embeds the `grouped_report_md` string verbatim under `## Full grouped report`. That embedded string currently opens with `### Correctness (run these first)`, which re-lists every correctness finding the reader just saw one heading above. Step 1 added the `omit_correctness=True` flag to `_render_grouped_report` to suppress that block when needed; this step connects the flag to the one place it matters — the `grouped_report_md` argument passed to `build_report_md`.

## Input

This step depends on step 1 shipping `omit_correctness: bool = False` as a keyword-only parameter to `_render_grouped_report` in `plan_tool/cli/completeness_phases.py`. When called with `omit_correctness=True`, the correctness block must be replaced by the pointer line step 1 specifies. If step 1 is not done, the `omit_correctness=True` call in this step will raise `TypeError`. Confirm step 1 is merged before starting.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/cli/completeness_phases.py` — Inside `_persist_and_present_report`, inside the `if not skip_sidecar_write:` branch where `build_report_md(...)` is called, add a second call to `_render_grouped_report` with `omit_correctness=True` and pass its result as `grouped_report_md` instead of `grouped_md`.

## Implementation

**What must be true when done:**

- The `grouped_report_md` argument passed to `build_report_md` is the result of calling `_render_grouped_report` with `omit_correctness=True`, using the same inputs the original call used.
- The `grouped_md` local variable (produced by the original `_render_grouped_report` call without the flag) continues to reach:
  - The audit-only stdout print path (`print(render_markdown_for_console(grouped_md))`).
  - The `console_summary` call (which does not receive `grouped_md` directly, but the correctness-intact report is what an operator reading stdout expects).
- No caller of `_persist_and_present_report` changes — both `finalize_completeness_run` in `plan_tool/cli/completeness_cmd.py` and `write_pre_apply_audit_checkpoint` in `plan_tool/cli/completeness_phases.py` already pass the full `grouped_md` as `grouped_md=`; they do not pass a `grouped_report_md` and nothing about their call shapes changes.
- `build_report_md`'s signature is not modified; `grouped_report_md` already accepts a plain `str`.

**Where the work lives:**

The only edit is inside `_persist_and_present_report` in `plan_tool/cli/completeness_phases.py`, in the `if not skip_sidecar_write:` branch. The learned lesson confirms that `build_report_md` is called only in that branch. The `build_report_md(...)` keyword call already passes `grouped_report_md=grouped_md`; change that one argument to use the second `_render_grouped_report` result.

**Recommended approach:**

One way: produce the correctness-omitted variant right before the `build_report_md(...)` call, keeping it local to that branch:

```
grouped_md_no_correctness = _render_grouped_report(
    plan, args, det,
    correctness_recs=correctness_recs,
    ...,  # same kwargs as the original call
    omit_correctness=True,
)
report_md = build_report_md(
    ...,
    grouped_report_md=grouped_md_no_correctness,
    ...
)
```

The kwargs to pass must match exactly those used by the caller that produced the original `grouped_md`. Both call sites (`finalize_completeness_run` and `write_pre_apply_audit_checkpoint`) build `grouped_md` with a specific set of arguments before calling `_persist_and_present_report`; inside `_persist_and_present_report` those same arguments are available via the parameters it already accepts (`correctness_recs`, `conceptual_recs`, `audit_recs`, `iterate_enabled`, `bundle_status`, `audit_coverage`, `detail_grade`, etc.). The implementer must check the actual `_render_grouped_report` kwargs in each caller and make sure the second call uses the same set. The existing `grouped_md` parameter of `_persist_and_present_report` carries the pre-rendered result, but the second call needs the same arguments; they are all available through `_persist_and_present_report`'s own parameter list.

**Hard requirement:** The second `_render_grouped_report` call must use the same arguments as the first (except `omit_correctness=True`). Diverging any other argument would make the embedded and stdout-printed reports differ in content beyond the correctness block, which is incorrect.

**Where `det` comes from:** The `det` (`_DeterministicReport`) used in the two call sites is a local in each caller, not a parameter of `_persist_and_present_report`. The function does not receive `det` today. One way to handle this is to give `_persist_and_present_report` the individual fields it needs from `det` (since it already receives `smell_recs` and `data_contract_recs` individually) or to add `det` as an optional keyword parameter. The simplest path is whichever the implementer finds cleaner; the constraint is that the correctness-omitted call reproduces the same rendering as the full call except for the correctness block. Inspect the actual `_render_grouped_report` call site in both callers and in `_persist_and_present_report`'s own body — there may already be enough parameters threaded through.

**Note on `skip_sidecar_write`:** The lesson confirms `build_report_md` is only called in the `if not skip_sidecar_write:` branch. The correctness-omitted variant only needs to exist within that branch; computing it outside would be wasted work.

## Tests

All new cases go in `tests/test_completeness_report.py` alongside the existing `build_report_md` cases, and in `tests/cli/test_completeness_cmd.py` for the `_persist_and_present_report` wiring.

### Tests for this step

- `test_build_report_md_embedded_grouped_report_omits_correctness_heading` — calls `build_report_md` with a non-empty `correctness` list and a `grouped_report_md` string that lacks `### Correctness (run these first)`; asserts the correctness heading does not appear in the `## Full grouped report` section while the correctness findings still appear in the `## Conceptual correctness` section above it.
- `test_build_report_md_correctness_section_present_above_grouped` — asserts that when `correctness` is non-empty and the embedded `grouped_report_md` omits the heading, `## Conceptual correctness` appears exactly once in the returned string.
- `test_persist_and_present_report_passes_omit_correctness_to_build_report_md` — drives `_persist_and_present_report` with a fake `_render_grouped_report` capture; asserts the `grouped_report_md` argument passed to `build_report_md` does not contain `### Correctness (run these first)`, while the original `grouped_md` parameter (the full variant printed to stdout) does.
- `test_stdout_grouped_md_still_contains_correctness_heading` — drives the audit-only path of `_persist_and_present_report` and asserts the string passed to `render_markdown_for_console` (i.e. the stdout-printed `grouped_md`) still contains `### Correctness (run these first)`.

Every test must be green before this step is considered finished.

## Acceptance criteria

- `build_report_md` is called with a `grouped_report_md` string that does not contain `### Correctness (run these first)` when `correctness` is non-empty.
- The original `grouped_md` (containing `### Correctness`) continues to reach the audit-only stdout print and is not changed.
- Neither call site of `_persist_and_present_report` (`finalize_completeness_run` in `plan_tool/cli/completeness_cmd.py` and `write_pre_apply_audit_checkpoint` in `plan_tool/cli/completeness_phases.py`) has a diff — zero-line-diff for both.
- `tests/test_completeness_report.py` and `tests/cli/test_completeness_cmd.py` are green with the new cases added.
- The `### Correctness (run these first)` heading appears at most once in a fully rendered report (once in the `## Full grouped report` section is now zero; once in the correctness block above is what remains if the caller renders it).

## Applicable guardrails

- The plan's **"## Scope guardrails"** limits edits to `plan_tool/completeness_report.py`, `plan_tool/cli/completeness_phases.py`, and `tests/test_completeness_report.py`. This step touches only `plan_tool/cli/completeness_phases.py` and adds test cases to `tests/test_completeness_report.py` and `tests/cli/test_completeness_cmd.py`. `tests/cli/test_completeness_cmd.py` is not in the plan's declared scope; the implementer may need to add it to the plan's file list or confirm the plan author accepts it. No edit touches `plan_tool/completeness_report.py`.
- The plan's **"## Out of scope"** prohibits changing how findings are produced or changing other report sections. The second `_render_grouped_report` call must use identical inputs except `omit_correctness=True`; it must not alter any finding, count, or section other than the correctness block within the embedded grouped report.

## Deferred

- Adding `tests/cli/test_completeness_cmd.py` to the plan's declared `files:` list — that is a plan-level decision, not a step-level one; the implementer should raise it with the plan author if the scope fence is strict.
- Changing the `build_report_md` signature or the `grouped_report_md` parameter type — not needed; the parameter already accepts any `str`.
- Deduplicating the `_render_grouped_report` argument list between the two call sites — that is a refactor out of scope for this step.
