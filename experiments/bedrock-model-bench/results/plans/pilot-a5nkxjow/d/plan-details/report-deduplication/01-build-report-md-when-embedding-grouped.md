# Step 1 — Strip duplicate correctness findings from the embedded grouped report

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`build_report_md` in `plan_tool/completeness_report.py` currently embeds the full `grouped_report_md` string verbatim under `## Full grouped report`, which repeats every conceptual-correctness finding that was already rendered in the top-level `## Conceptual correctness — fix these first` section. This step adds a string substitution inside `build_report_md` that replaces the `### Correctness (run these first)` block in the embedded copy with a one-line pointer to the top-level section — but only when `correctness` is non-empty (meaning the top-level section was actually rendered). The substitution is a local change to `build_report_md`'s return value; the original `grouped_report_md` string is never modified, so the standalone output printed in audit-only mode stays intact. Three new tests cover the deduplication, the no-op when `correctness` is empty/None, and confirm the existing `_render_grouped_report` test that verifies finding bullets in its output still passes.

## Table of Contents

- [Summary](#summary) — What the step does and why it matters at a glance.
- [Why](#why) — The duplicate-finding problem this step fixes.
- [Files (creates vs edits)](#files-creates-vs-edits) — What changes.
- [Implementation](#implementation) — How to make the change.
- [Tests](#tests) — What to add and what must already pass.
- [Acceptance criteria](#acceptance-criteria) — Checkable outcomes.
- [Applicable guardrails](#applicable-guardrails) — Plan fences that bind here.
- [Deferred](#deferred) — What this step deliberately leaves out.

## Why

When `correctness` is non-empty, `build_report_md` renders each finding body in the top-level `## Conceptual correctness — fix these first` section and then also embeds the full grouped report, which contains those same finding bodies under its own `### Correctness (run these first)` heading. A reader counting findings sees each one twice. The fix is surgical: strip the correctness block from the embedded copy only, replacing it with a pointer. The original grouped string — which is what gets printed to stdout in audit-only mode — is unchanged.

## Files (creates vs edits)

**New files:** _(none)_

**Existing files (edits only):**
- `plan_tool/completeness_report.py` — add a string substitution in `build_report_md`, just before the `grouped_report_md` string is appended to `lines`, that replaces the `### Correctness (run these first)` block with a pointer paragraph when `correctness` is non-empty.
- `tests/test_completeness_report.py` — add three new test functions covering the deduplication (test 1), the no-op bypass (test 2), and a confirmation that an existing `_render_grouped_report` test still passes (test 3, satisfied by the already-green test, so only a comment/name confirmation is needed — see Tests below).

## Implementation

**What must be true when this step is done:**

The `## Full grouped report` section inside `build_report_md`'s returned string must not contain the full correctness-finding bodies when the top-level section already carries them. Instead it must contain a short pointer heading that tells the reader where to look.

**Where the work lives:**

The substitution happens in `plan_tool/completeness_report.py:build_report_md`, at the `# --- Embedded grouped report ---` block near the end of the function. That block currently does:

```python
lines.append(grouped_report_md.rstrip())
```

The change applies a text substitution to the string before appending it. The substitution is conditional on `correctness` being non-empty (truthy).

**How to do the substitution:**

One approach: when `correctness` is truthy, work on a local copy of `grouped_report_md` and use a regex or plain string split to locate the `### Correctness (run these first)` heading and replace everything from that heading up to (but not including) the next `### ` heading with the pointer text `### Correctness\n\nSee **§ Conceptual correctness — fix these first** above.\n`. Then append that modified copy instead of the original. The original variable `grouped_report_md` must not be mutated.

A good way to find the boundary: search for `\n### Correctness (run these first)\n` as the start, then find the next occurrence of `\n### ` after it as the end. If the section is the last one (no following `### `), replace to the end of string. Use `re.sub` with a pattern like `r'\n### Correctness \(run these first\).*?(?=\n### |\Z)'` with `re.DOTALL`. The replacement string is `\n### Correctness\n\nSee **§ Conceptual correctness — fix these first** above.\n`.

**Key constraints:**

- The substitution applies only when `correctness` is a non-empty list (the same guard that controls whether `## Conceptual correctness — fix these first` was rendered). When `correctness` is `None` or `[]`, embed `grouped_report_md` unchanged.
- `build_report_md` is a pure function — it must not write any file or modify any parameter.
- The `grouped_report_md` parameter must be left unchanged (do not rebind the parameter name; use a local variable for the modified copy).
- `plan_tool/cli/completeness_phases.py:_render_grouped_report` and its callers are not touched; the grouped string they produce is what gets passed in.
- `plan_tool/cli/completeness_phases.py:_persist_and_present_report`'s stdout path (the grouped report printed in audit-only mode) uses the original `grouped_md` string before it reaches `build_report_md` — this is already the case at HEAD and must remain so.

**Relationship to the caller:**

`_persist_and_present_report` calls `_render_grouped_report` to get the `grouped_md` string, then prints it to stdout (in audit-only mode), then passes it into `build_report_md`. The substitution only touches the copy inside `build_report_md`. No change to `_persist_and_present_report` is needed.

## Tests

### Tests for this step

Add all three to `tests/test_completeness_report.py` in the `# ---------- build_report_md ----------` section. Each must be green before this step is done.

**Test 1 — deduplication when `correctness` is non-empty:**

`test_embedded_grouped_report_strips_correctness_block_when_correctness_nonempty` — calls `build_report_md` with one `correctness` finding (body text `"body dup"`, source `"plan-correctness"`) and a `grouped_report_md` string that contains a `### Correctness (run these first)` section with that same text, followed by a `### Plan sections` heading. Asserts (a) `"body dup"` appears exactly once in the returned report (count == 1), confirming the top-level section has it and the embedded copy does not; (b) `"## Conceptual correctness — fix these first"` is present in the returned report; (c) the embedded grouped section's correctness block contains `"See **§ Conceptual correctness — fix these first** above."` and does not contain `"body dup"` a second time.

For (c), extract the `## Full grouped report` section from the returned string (split on `## Full grouped report`) and check the `### Correctness` heading and pointer text in that substring.

**Test 2 — no-op when `correctness` is empty or None:**

`test_embedded_grouped_report_keeps_correctness_block_when_correctness_empty` — calls `build_report_md` twice, once with `correctness=[]` and once with `correctness=None` (the default), each time passing a `grouped_report_md` that contains a `### Correctness (run these first)` section with finding text `"body kept"`. In both cases asserts that the returned report still contains `"### Correctness (run these first)"` and `"body kept"` (the section is kept intact). Also asserts that `"## Conceptual correctness — fix these first"` is not in the report (the top-level section was not rendered either).

**Test 3 — `_render_grouped_report` output is never stripped:**

The existing test `test_grouped_report_indents_a_multiline_correctness_body` already satisfies this requirement. It calls `_render_grouped_report` with `correctness_recs=[rec]` and asserts the finding bullet appears in the output. No new test function is needed; the step's acceptance criteria require that this existing test still passes. Add a comment in the nearby test section noting it covers the standalone grouped report contract (optional but recommended for clarity).

## Acceptance criteria

- `build_report_md` with a non-empty `correctness` list returns a string where:
  - the finding body text from the correctness list appears exactly once.
  - `"## Conceptual correctness — fix these first"` is present.
  - the `## Full grouped report` section's `### Correctness` block contains `"See **§ Conceptual correctness — fix these first** above."` and does not contain the finding body text again.
- `build_report_md` with `correctness=[]` or `correctness=None` returns a string where `"### Correctness (run these first)"` and the finding body text from `grouped_report_md` are still present in the embedded report section.
- `_render_grouped_report` with `correctness_recs=[rec]` still returns a string containing the finding bullet. The existing `test_grouped_report_indents_a_multiline_correctness_body` test must pass without modification.
- `plan_tool/cli/completeness_phases.py` has zero diff (no edit needed there).
- `build_report_md` does not call any file-writing function.

## Applicable guardrails

- **Plan's "## Scope guardrails"** restricts edits to `plan_tool/completeness_report.py`, `plan_tool/cli/completeness_phases.py`, and `tests/test_completeness_report.py` only. This step touches the first and third; the second is a zero-diff file. Do not edit any other file.
- **Plan's "## Out of scope"** forbids changing how findings are produced or changing other report sections. The substitution must touch only the embedded copy of the `### Correctness (run these first)` block and nothing else inside `build_report_md`.

## Deferred

- **Deduplication of other grouped-report sections** (e.g. conceptual-completeness findings that also appear in the disposition summary) — out of scope for this plan step; this step addresses only the correctness axis.
- **Any change to `_persist_and_present_report` or `_render_grouped_report`** — not needed; the caller's stdout path already uses the unmodified string, so no change is required there.
