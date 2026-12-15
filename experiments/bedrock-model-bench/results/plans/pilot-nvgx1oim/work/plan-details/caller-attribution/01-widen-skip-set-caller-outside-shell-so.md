# Step 1 — Widen the skip set in `_caller_outside_shell` to include `rate_limit_loop.py`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

Today `plan_tool/shell.py:_caller_outside_shell` skips only frames from `shell.py` itself when walking the stack for the unsinked-call warning. A call routed through `plan_tool/rate_limit_loop.py` therefore names that file instead of the actual caller — the warning says `rate_limit_loop.py:NN` and an operator gets no useful attribution. This step widens the skip set to two basenames (`shell.py` and `rate_limit_loop.py`) and adds two tests in `tests/test_shell.py:TestUnsinkedCallWarning` to cover the behavior: one through the rate-limit loop (the new path) and one direct call at the warning-output level (pinning the existing behavior alongside the new one).

## Table of Contents

- [Why](#why) — what is broken today and why it matters
- [Files (creates vs edits)](#files-creates-vs-edits) — scope of this step
- [Implementation](#implementation) — what must be true when done and how to get there
- [Tests](#tests) — the new and existing test coverage
- [Acceptance criteria](#acceptance-criteria) — observable checks for CI and reviewer
- [References](#references) — relevant code anchors
- [Applicable guardrails](#applicable-guardrails) — scope constraints

## Why

`plan_tool/shell.py:_caller_outside_shell` returns the first frame outside `shell.py`. When a call goes through `plan_tool/rate_limit_loop.py:run_with_rate_limit_recovery` (which is how `claude_invoke` works today), the stack at warning time contains `rate_limit_loop.py` frames between `shell.py` and the real caller. The function sees the first non-`shell.py` frame and reports `rate_limit_loop.py:NN`. That is a transport frame the developer cannot act on — it names neither the module that asked for the call nor the phase that is missing a sink. The warning's own docstring says it "names the actual call site," which makes this a violated contract, not just cosmetic noise.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**
- `plan_tool/shell.py` — widen the skip set inside `_caller_outside_shell` from a single-file comparison to a set comparison that includes `rate_limit_loop.py`'s basename.
- `tests/test_shell.py` — add two tests to `TestUnsinkedCallWarning`: one that drives `_emit_call_end` through `run_with_rate_limit_recovery` and asserts the warning names `test_shell.py`, and one that drives `_emit_call_end` directly and asserts the warning names `test_shell.py` at the full warning-output level.

## Implementation

### What must change in `plan_tool/shell.py:_caller_outside_shell`

The function today iterates `traceback.extract_stack()` and skips any frame whose `frame.filename == here` (where `here = __file__`). The comparison uses `Path(frame.filename).name` already in the return value, but the skip test is a direct equality check on the full path string.

The fix is to build a set of basenames to skip and test `Path(frame.filename).name` against that set:

- **Required:** the set must include `Path(__file__).name` (which is `"shell.py"`) to preserve current behavior.
- **Required:** the set must also include `"rate_limit_loop.py"` as a literal basename string.
- Leave everything else in the function unchanged — the return format, the `try/except`, the `"unknown"` fallback, the `[-1]` exclusion on `extract_stack`.

One way to structure this: replace the `here = __file__` local with a small set `_skip_basenames = {Path(__file__).name, "rate_limit_loop.py"}` and change the frame-skipping condition from `frame.filename != here` to `Path(frame.filename).name not in _skip_basenames`.

**Why a set of basenames rather than full paths:** `rate_limit_loop.py` might be installed at a different path in different environments (editable install vs. wheel). Using `Path(frame.filename).name` is the same approach the return statement already uses, so the change is internally consistent. Using a frozen set also makes future additions (a third transport frame) trivially additive with no logic change.

**No changes to the function's signature or return type.** No changes to `_warn_unsinked_call` or `_emit_call_end`. This function has no callers other than `_warn_unsinked_call`.

### What must change in `tests/test_shell.py:TestUnsinkedCallWarning`

Add two tests to the existing class. The `_reset_guard` fixture already resets `_warned_no_sink` for every test in the class, so both new tests get a clean guard automatically.

**Test 1 — warning through the rate-limit loop names the test file:**

Use the existing `run_with_rate_limit_recovery` import (already in the test file's import block at the top level). Write a minimal `run_once` closure that calls `shell._emit_call_end` with no sink and returns a success result, wire `classify` to return a success `AttemptClassification`, and call `run_with_rate_limit_recovery` with that `run_once`. Capture stderr and assert:
- `"test_shell.py:"` appears in the warning.
- `"rate_limit_loop.py"` does not appear as the named caller.

The test must set no sink (`shell.set_active_sink(None)` is the default via the class's autouse fixture). The `run_with_rate_limit_recovery` import is already present in `tests/test_shell.py` via `from plan_tool.rate_limit_loop import RetryPolicy` — but `run_with_rate_limit_recovery` itself must be imported from `plan_tool.rate_limit_loop` or imported via `from plan_tool import shell` and accessed as `shell.run_with_rate_limit_recovery`. The simplest path: add `run_with_rate_limit_recovery` to the existing `from plan_tool.rate_limit_loop import RetryPolicy` import.

Constructing a minimal `AttemptClassification` requires importing it from `plan_tool.rate_limit_loop`. The minimum classify callback: `lambda outcome: AttemptClassification(category=AttemptCategory.SUCCESS, rc=0, payload=outcome[1])`. The `notify`, `select_backend`, `ask_action`, `can_prompt`, `wait`, `sleep`, `clock`, `on_nonsuccess`, `retry_guard`, and other seams can be no-ops or simple lambdas — the loop exits after the first SUCCESS classification.

**Test 2 — direct call at the warning-output level still names the test file:**

Drive `self._emit()` directly (the existing helper already does this) and assert `"test_shell.py:"` appears in `capsys.readouterr().err`. This is the warning-output analog of `test_caller_lookup_returns_a_non_shell_frame`, which covers `_caller_outside_shell` directly at the return-value level. The new test covers it at the full `_warn_unsinked_call` / warning-output level.

This test is structurally very similar to `test_warns_once_for_two_unsinked_calls` but its intent is to pin "direct call names the caller, not shell.py" — not "warns only once." Keep the name and assertion focused on that: a reviewer seeing the two tests side-by-side should be able to tell which pins the loop path and which pins the direct path.

**Constraint:** do not modify `test_caller_lookup_returns_a_non_shell_frame`. It covers `_caller_outside_shell` at the return-value level and remains valid; the new tests cover the same boundary at a higher level and through the loop.

## Tests

### Tests for this step

All tests live in `tests/test_shell.py` inside `TestUnsinkedCallWarning`.

- `test_warning_via_rate_limit_loop_names_test_file` — drives `shell._emit_call_end` with no sink from inside a `run_with_rate_limit_recovery` `run_once` callback; asserts `"test_shell.py:"` appears in stderr and `"rate_limit_loop.py"` does not appear as the named caller.
- `test_warning_on_direct_call_names_test_file` — calls `self._emit()` directly and asserts `"test_shell.py:"` appears in `capsys.readouterr().err`, pinning the direct-call attribution at the warning-output level alongside the loop-routed case.

Both must be green before this step is considered done. The existing `test_caller_lookup_returns_a_non_shell_frame` and all other tests in `TestUnsinkedCallWarning` must remain green (no behavior changes other than the skip set).

## Acceptance criteria

- `shell._caller_outside_shell()` returns a string starting with `"test_shell.py:"` when called from a test (no regression from the existing `test_caller_lookup_returns_a_non_shell_frame`).
- `shell._caller_outside_shell()` returns a string starting with `"test_shell.py:"` when called from within a function that is itself called from `rate_limit_loop.py` frames — specifically the `run_once` callback passed to `run_with_rate_limit_recovery`.
- `test_warning_via_rate_limit_loop_names_test_file` passes: `"test_shell.py:"` appears in the warning, `"rate_limit_loop.py"` does not appear as the named location.
- `test_warning_on_direct_call_names_test_file` passes: `"test_shell.py:"` appears in the warning on a direct `_emit_call_end` call.
- All existing tests in `TestUnsinkedCallWarning` remain green.
- No files outside `plan_tool/shell.py` and `tests/test_shell.py` are modified.

## References

- `plan_tool/shell.py:_caller_outside_shell` — the function being changed; the skip condition and the set of basenames to widen.
- `plan_tool/shell.py:_warn_unsinked_call` — the caller; unchanged by this step but the function whose warning output the new tests assert on.
- `plan_tool/rate_limit_loop.py:run_with_rate_limit_recovery` — the transport frame to skip; already imported in `plan_tool/shell.py` and already imported (as `RetryPolicy`) in `tests/test_shell.py`.
- `tests/test_shell.py:TestUnsinkedCallWarning` — the test class receiving the two new tests.
- `tests/test_shell.py:test_caller_lookup_returns_a_non_shell_frame` — the existing direct-call test at the `_caller_outside_shell` return-value level; the new tests sit beside it and do not replace it.

## Applicable guardrails

- **The plan's "## Scope guardrails" (change `plan_tool/shell.py` and `tests/test_shell.py` only)** — this step must not touch any other file. `rate_limit_loop.py` itself is read-only for this step; the fix lives entirely in the skip set inside `shell.py`.
- **The plan's "## Out of scope" (no adding sinks, no renaming phases)** — the fix is to the stack-walk skip set only. Do not install sinks in callers, change `_emit_call_end`'s behavior, or rename any phase string as a side-effect of these tests.

## Deferred

- Widening the skip set for `launcher.py` frames (if `launcher.py` ever appears between shell.py and the real caller on the streaming path) — out of scope for this step; `rate_limit_loop.py` is the only transport frame the plan names.
