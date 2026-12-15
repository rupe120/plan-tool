# Step 1 — Extend `_caller_outside_shell` to skip `rate_limit_loop.py` frames

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/shell.py:_caller_outside_shell` currently skips only `shell.py` frames when walking the stack to name the unsinked-call warning's call site. When a call is routed through `plan_tool/rate_limit_loop.py:run_with_rate_limit_recovery`, the first non-`shell.py` frame is in `rate_limit_loop.py`, so the warning names the retry loop rather than the code that actually asked for the call. This step widens the skip set to include `rate_limit_loop.py` and adds two new tests to `tests/test_shell.py` inside `TestUnsinkedCallWarning` to cover the retry-loop path, while keeping the existing `test_caller_lookup_returns_a_non_shell_frame` test green and unchanged.

## Table of Contents

- [Summary](#summary) — one-paragraph overview for reviewers
- [Why](#why) — what's broken today and why it matters
- [Files (creates vs edits)](#files-creates-vs-edits) — what this step touches
- [Implementation](#implementation) — approach and design decisions
- [Tests](#tests) — test cases this step adds
- [Acceptance criteria](#acceptance-criteria) — observable checks
- [Applicable guardrails](#applicable-guardrails) — scope fences that bind this step
- [Deferred](#deferred) — explicitly out of scope

## Why

`_caller_outside_shell` exists to give the unsinked-call warning a useful call site: "you can find the unsinked call at `create.py:42`" is actionable; "you can find it at `rate_limit_loop.py:145`" is not. After BACKLOG #101 routed `shell.claude_invoke` through `run_with_rate_limit_recovery`, every retry attempt calls `_emit_call_end` from inside the retry loop. When the sink is absent, the warning therefore always names `rate_limit_loop.py` instead of the invoker that set up the retry. The fix is a one-line set extension in the skip logic, but the test gap — no case exercises the retry-loop stack shape — means the regression could return unnoticed.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**
- `plan_tool/shell.py` — widen the skip set inside `_caller_outside_shell` to also exclude frames whose resolved filename matches `plan_tool/rate_limit_loop.py`.
- `tests/test_shell.py` — add two tests inside `TestUnsinkedCallWarning`: one that simulates a call arriving from within `run_with_rate_limit_recovery` and asserts the warning does not name `rate_limit_loop.py`, and one direct unit test for `_caller_outside_shell` through the same path.

## Implementation

### What must be true when done

`_caller_outside_shell` returns a string that does not start with `rate_limit_loop.py` when any frame in the calling stack comes from `rate_limit_loop.py`. It must still return a string starting with the real outer caller's filename in all other cases.

### How to get there

**The skip set.** Today `_caller_outside_shell` builds its "skip this frame" check by comparing each frame's `filename` against `__file__` (the resolved path of `shell.py`). The change is to build a small set of skip paths at module load time — one entry for `shell.py` (`__file__`) and one for `rate_limit_loop.py` — and test `frame.filename in _SHELL_SKIP_FILES` instead of `frame.filename != here`.

Getting the path for `rate_limit_loop.py`: `shell.py` already does `from plan_tool.rate_limit_loop import (RecoveryAction, run_with_rate_limit_recovery)` at module top. After that import, `plan_tool.rate_limit_loop` is registered in `sys.modules`. One way to get its `__file__` is to call `import plan_tool.rate_limit_loop` (which is a no-op import the second time, it just returns the cached module) and use its `.__file__` attribute, or use `sys.modules["plan_tool.rate_limit_loop"].__file__`. Either approach lets the skip set be built once at module level before `_caller_outside_shell` is ever called, with no runtime overhead on the warn-once path and zero overhead in steady state (the function never runs when a sink is installed).

The names and exact mechanism are the implementer's choice. What must hold:
- The skip set is built once, not inside the stack-walking loop.
- Both `shell.py`'s own path and `rate_limit_loop.py`'s path are in it.
- Paths are resolved (use `os.path.abspath` or `Path.resolve()` consistently) so `.pyc` vs. `.py` doesn't matter — `traceback.extract_stack` can return either.
- The best-effort `except Exception` swallow that wraps the whole function must remain, because a diagnostic must never perturb the call result.

**A note on `__file__` vs `.pyc`.** `traceback.extract_stack()` returns the `.py` source file when available and the `.pyc` path in source-stripped environments. The existing code compares raw `frame.filename` against `__file__`, which also returns `.py` normally. This pairing already works in the existing test; the new skip entry for `rate_limit_loop.py` must be built the same way `__file__` is built for `shell.py`, so the comparison type matches.

### Call sites that don't need changing

`_caller_outside_shell` has one caller: `_warn_unsinked_call`, which has one caller: `_emit_call_end`. No other call site is affected. The `_emit_call_end` signature doesn't change.

### Key constraint: no new module-level import

`shell.py` already imports names from `plan_tool.rate_limit_loop` at module top. Adding `import plan_tool.rate_limit_loop` after the existing `from plan_tool.rate_limit_loop import (...)` line would be redundant but harmless — Python returns the cached module from `sys.modules`. Alternatively, using `sys.modules["plan_tool.rate_limit_loop"].__file__` after the existing import works without any new `import` statement. Either approach is fine as long as the resolution happens at module load time (not inside the function body), so the skip set is a constant and the test can confirm it.

## Tests

All new tests go inside `TestUnsinkedCallWarning` in `tests/test_shell.py`. The class already has a `_reset_guard` fixture that resets `_warned_no_sink` before each test.

### Tests for this step

**New tests:**

- `test_caller_lookup_skips_rate_limit_loop_frame` — calls `_caller_outside_shell()` from inside a function that is itself called from `run_with_rate_limit_recovery` (or a minimal simulation of that stack shape) and asserts the returned string does not start with `rate_limit_loop.py`. This directly tests the new skip-set entry.

- `test_emit_call_end_warning_does_not_name_rate_limit_loop` — calls `_emit_call_end` from within `run_with_rate_limit_recovery` (or a function whose basename on the call stack is `rate_limit_loop.py`, achieved by calling through the real function), and asserts the captured stderr does not contain `rate_limit_loop.py:` in the warning.

**Simulation approach.** The simplest way to put a `rate_limit_loop.py` frame on the stack without a full fake subprocess is to call `run_with_rate_limit_recovery` with a `run_once` seam that itself calls `_emit_call_end` or `_caller_outside_shell`. The existing test suite already imports `run_with_rate_limit_recovery` and builds minimal `classify`/`notify`/`ask_action`/`can_prompt`/`wait`/`prompt_lock`/`select_backend`/`current_backend_name` seams for other tests (see `test_claude_invoke_routes_through_shared_leaf` nearby). Reuse that pattern — a `run_once` that immediately calls `shell._caller_outside_shell()` or `shell._emit_call_end(...)` and returns a success classification. No real subprocess needed.

**Existing test that must remain unchanged:**

- `test_caller_lookup_returns_a_non_shell_frame` — asserts `shell._caller_outside_shell().startswith("test_shell.py:")`. This guards that direct callers (no `rate_limit_loop.py` on the stack) are still correctly attributed. No changes to this test.

**Green-before-done gate:** all three tests (both new ones plus the existing `test_caller_lookup_returns_a_non_shell_frame`) must pass before this step is considered done.

## Acceptance criteria

- `shell._caller_outside_shell()` called directly from `tests/test_shell.py` returns a string starting with `test_shell.py:` (existing behavior, existing test).
- `shell._caller_outside_shell()` called from within `run_with_rate_limit_recovery` returns a string that does not start with `rate_limit_loop.py:`.
- The unsinked-call warning, when triggered from within `run_with_rate_limit_recovery`, does not contain `rate_limit_loop.py:` in the stderr output.
- The skip set used by `_caller_outside_shell` is built at module load time (not inside the function body). One way to verify: the set is a module-level constant or is computed in the module body before any function is called.
- All existing `TestUnsinkedCallWarning` tests remain green.
- `plan_tool/shell.py` and `tests/test_shell.py` are the only files changed.

## Applicable guardrails

The plan's **"## Scope guardrails"** fence restricts edits to `plan_tool/shell.py` and `tests/test_shell.py` only. This step must not touch `plan_tool/rate_limit_loop.py`, any other module, or any test file other than `tests/test_shell.py`.

The plan's **"## Out of scope"** section prohibits adding sinks to unsinked calls and changing the warning's phase names. The warning text, the `_warn_unsinked_call` logic, and the `_emit_call_end` signature must not change.

## Deferred

- Skipping other transport/infrastructure frames (`backend_runner.py`, `launcher.py`) that could appear on the stack — the plan is scoped to `rate_limit_loop.py` only; additional frame exclusions belong in a future step or BACKLOG item.
- Consolidating the skip-set construction with any sibling module that walks frames similarly — no such module exists today; route to reconcile if one appears.
